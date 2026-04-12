"""GeminiSession: per-message Gemini CLI subprocess session with stream-json output."""
from __future__ import annotations

import json
import os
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


class GeminiSession(AgentSession):
    """Manages per-message spawning of `gemini` subprocess with stream-json output."""

    def __init__(self) -> None:
        super().__init__()
        self._current_process: subprocess.Popen | None = None
        self._gemini_bin: str | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Find the gemini binary and mark session as running."""
        self._gemini_bin = find_binary("gemini")
        if self._gemini_bin is None:
            self._emit_error("gemini binary not found on PATH")
            return
        self.is_running = True

    def send(self, message: str) -> None:
        """Append a user message to history and spawn a new gemini process for it."""
        self.history.append(AgentMessage(role=MessageRole.USER, content=message))
        self.is_busy = True

        thread = threading.Thread(
            target=self._run_message, args=(message,), daemon=True, name="gemini-sender"
        )
        thread.start()

    def terminate(self) -> None:
        """Kill the current gemini subprocess if running."""
        if self._current_process is not None:
            self._current_process.kill()
            self._current_process = None
        self.is_running = False
        self.is_busy = False

    # ------------------------------------------------------------------
    # Background message runner
    # ------------------------------------------------------------------

    def _run_message(self, message: str) -> None:
        """Spawn a gemini subprocess for this message and read its streamed output."""
        if self._gemini_bin is None or not self.is_running:
            self._emit_error("Session not initialized")
            self._emit_complete()
            return

        env = build_process_env()
        env["NO_COLOR"] = "1"

        try:
            self._current_process = subprocess.Popen(
                [self._gemini_bin, "-p", message, "--output-format", "stream-json"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=env,
            )

            # Read stdout line by line and parse JSON events
            assert self._current_process is not None
            for line in self._current_process.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if _GLIB_AVAILABLE:
                    GLib.idle_add(self._handle_stream_event, event)
                else:
                    self._handle_stream_event(event)

        except Exception as e:
            self._emit_error(f"Failed to run gemini: {e}")
        finally:
            self._current_process = None
            if _GLIB_AVAILABLE:
                GLib.idle_add(self._emit_complete)
            else:
                self._emit_complete()

    # ------------------------------------------------------------------
    # Stream event parsing
    # ------------------------------------------------------------------

    def _handle_stream_event(self, event: dict[str, Any]) -> None:
        """Parse a stream-json event and emit appropriate callbacks."""
        event_type = event.get("type")

        if event_type == "message":
            # Skip echoed user messages — only show assistant responses
            if event.get("role") == "user":
                return
            content = event.get("content", "")
            self._emit_text(content)

        elif event_type == "tool_use":
            name = event.get("name", "")
            params = event.get("params", {})
            self._emit_tool_use(name, params)

        elif event_type == "tool_result":
            output = event.get("output", "")
            success = event.get("success", True)
            self._emit_tool_result(str(output), bool(success))

        elif event_type == "error":
            message = event.get("message", "Unknown error")
            self._emit_error(message)

        elif event_type == "result":
            response = event.get("response", "")
            self._emit_text(response)
            self._emit_complete()
