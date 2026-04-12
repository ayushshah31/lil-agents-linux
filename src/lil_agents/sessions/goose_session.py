"""GooseSession: per-message Goose CLI subprocess session with stream-json output.

NOTE: Uses `goose run` mode (not ACP) since ACP requires complex MCP initialization.
Each message spawns a new goose process with --output-format stream-json.
"""
from __future__ import annotations

import json
import subprocess
import threading
from typing import Any

from .base import AgentMessage, AgentSession, MessageRole
from ..shell_env import build_process_env, find_binary

try:
    from gi.repository import GLib
    _GLIB_AVAILABLE = True
except ImportError:
    _GLIB_AVAILABLE = False


class GooseSession(AgentSession):
    """Manages per-message spawning of `goose run` subprocess with stream-json output."""

    def __init__(self) -> None:
        super().__init__()
        self._current_process: subprocess.Popen | None = None
        self._goose_bin: str | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Find the goose binary and mark session as running."""
        self._goose_bin = find_binary("goose")
        if self._goose_bin is None:
            self._emit_error(
                "Goose CLI not found. Install it:\n"
                "curl -fsSL https://github.com/block/goose/releases/download/stable/download_cli.sh | bash"
            )
            return
        self.is_running = True

    def send(self, message: str) -> None:
        """Append a user message to history and spawn a new goose process for it."""
        self.history.append(AgentMessage(role=MessageRole.USER, content=message))
        self.is_busy = True

        thread = threading.Thread(
            target=self._run_message, args=(message,), daemon=True, name="goose-sender"
        )
        thread.start()

    def terminate(self) -> None:
        """Kill the current goose subprocess if running."""
        if self._current_process is not None:
            self._current_process.kill()
            self._current_process = None
        self.is_running = False
        self.is_busy = False

    # ------------------------------------------------------------------
    # JSON-RPC helpers (kept for test compatibility)
    # ------------------------------------------------------------------

    def _build_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Build a JSON-RPC 2.0 request dict (used by tests)."""
        return {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": 1,
        }

    # ------------------------------------------------------------------
    # Background message runner
    # ------------------------------------------------------------------

    def _run_message(self, message: str) -> None:
        """Spawn a goose subprocess for this message and read its streamed output."""
        if self._goose_bin is None or not self.is_running:
            self._dispatch(self._emit_error, "Session not initialized")
            self._dispatch(self._emit_complete)
            return

        env = build_process_env()

        cmd = [
            self._goose_bin, "run",
            "-t", message,
            "--provider", "anthropic",
            "--model", "claude-sonnet-4-20250514",
            "--output-format", "stream-json",
            "--no-session",
        ]

        try:
            self._current_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )

            assert self._current_process is not None
            for line in self._current_process.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue

                self._dispatch(self._handle_response, event)

        except Exception as e:
            self._dispatch(self._emit_error, f"Failed to run goose: {e}")
        finally:
            self._current_process = None
            self._dispatch(self._emit_complete)

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    def _handle_response(self, data: dict[str, Any]) -> None:
        """Parse a goose stream-json event and emit appropriate callbacks.

        Goose run stream-json format:
        {"type":"message","message":{"role":"assistant","content":[{"type":"text","text":"..."}]}}
        {"type":"complete","total_tokens":123}
        """
        event_type = data.get("type")

        if event_type == "message":
            msg = data.get("message", {})
            role = msg.get("role", "")

            # Skip non-assistant messages
            if role != "assistant":
                return

            content_blocks = msg.get("content", [])
            if isinstance(content_blocks, list):
                for block in content_blocks:
                    if isinstance(block, dict):
                        block_type = block.get("type", "")
                        if block_type == "text":
                            self._emit_text(block.get("text", ""))
                        elif block_type == "tool_use":
                            self._emit_tool_use(
                                block.get("name", "unknown"),
                                block.get("input", {}),
                            )
                        elif block_type == "tool_result":
                            content = block.get("content", "")
                            is_error = block.get("is_error", False)
                            self._emit_tool_result(str(content), not is_error)

        elif event_type == "complete":
            # Final event — completion handled in _run_message finally block
            pass

        elif event_type == "error":
            self._emit_error(data.get("message", "Unknown goose error"))

    def _dispatch(self, fn, *args) -> None:
        """Dispatch a callback to the main thread (GLib) or call directly."""
        if _GLIB_AVAILABLE:
            GLib.idle_add(fn, *args)
        else:
            fn(*args)
