"""GooseSession: ACP / JSON-RPC subprocess session for the Goose agent."""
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
    """Manages a long-lived `goose acp` subprocess communicating via JSON-RPC 2.0."""

    def __init__(self) -> None:
        super().__init__()
        self._process: subprocess.Popen | None = None
        self._reader_thread: threading.Thread | None = None
        self._request_id: int = 0

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Find the goose binary and spawn the ACP subprocess."""
        goose_bin = find_binary("goose")
        if goose_bin is None:
            self._emit_error("goose binary not found on PATH")
            return

        env = build_process_env()
        self._process = subprocess.Popen(
            [goose_bin, "acp", "--with-builtin", "developer"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        self.is_running = True

        self._reader_thread = threading.Thread(
            target=self._read_loop, daemon=True, name="goose-reader"
        )
        self._reader_thread.start()

    def send(self, message: str) -> None:
        """Append a user message to history and send it via JSON-RPC."""
        self.history.append(AgentMessage(role=MessageRole.USER, content=message))
        self.is_busy = True
        self._send_request("session/prompt", {"message": message})

    def terminate(self) -> None:
        """Kill the goose subprocess."""
        if self._process is not None:
            self._process.kill()
            self._process = None
        self.is_running = False
        self.is_busy = False

    # ------------------------------------------------------------------
    # JSON-RPC helpers
    # ------------------------------------------------------------------

    def _build_request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        """Build a JSON-RPC 2.0 request dict with an auto-incrementing id."""
        self._request_id += 1
        return {
            "jsonrpc": "2.0",
            "method": method,
            "params": params,
            "id": self._request_id,
        }

    def _send_request(self, method: str, params: dict[str, Any]) -> None:
        """Serialize a JSON-RPC request and write it to the subprocess stdin."""
        if self._process is None or self._process.stdin is None:
            return
        req = self._build_request(method, params)
        line = json.dumps(req) + "\n"
        self._process.stdin.write(line)
        self._process.stdin.flush()

    # ------------------------------------------------------------------
    # Background reader thread
    # ------------------------------------------------------------------

    def _read_loop(self) -> None:
        """Read lines from stdout in a background thread and dispatch responses."""
        assert self._process is not None
        try:
            for line in self._process.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if _GLIB_AVAILABLE:
                    GLib.idle_add(self._handle_response, data)
                else:
                    self._handle_response(data)
        except Exception:
            pass
        finally:
            if _GLIB_AVAILABLE:
                GLib.idle_add(self._on_process_exit)
            else:
                self._on_process_exit()

    # ------------------------------------------------------------------
    # Response parsing
    # ------------------------------------------------------------------

    def _handle_response(self, data: dict[str, Any]) -> None:
        """Parse a JSON-RPC response and emit appropriate events."""
        if "error" in data:
            err = data["error"]
            message = err.get("message", str(err)) if isinstance(err, dict) else str(err)
            self._emit_error(message)
            self._emit_complete()
            return

        result = data.get("result", {})
        if not isinstance(result, dict):
            self._emit_complete()
            return

        blocks: list[dict[str, Any]] = result.get("message", [])
        for block in blocks:
            block_type = block.get("type")
            if block_type == "text":
                self._emit_text(block.get("text", ""))
            elif block_type == "tool_request":
                name = block.get("tool_name", "")
                params = block.get("tool_params", {})
                self._emit_tool_use(name, params)
            elif block_type == "tool_response":
                output = block.get("tool_result", "")
                success = block.get("success", True)
                self._emit_tool_result(str(output), bool(success))

        self._emit_complete()

    def _on_process_exit(self) -> None:
        """Called when the goose process exits."""
        self.is_running = False
        self._emit_error("goose process exited unexpectedly")
