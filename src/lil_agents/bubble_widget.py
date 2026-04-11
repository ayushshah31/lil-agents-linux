"""Bubble widget for displaying thinking/completion messages above characters."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

_THINKING_PHRASES = [
    "Thinking...",
    "Hmm...",
    "Let me see...",
    "Working on it...",
    "One moment...",
    "Processing...",
]


class BubbleWidget(Gtk.Label):
    """A speech-bubble label that can show thinking phrases or completion text.

    Uses CSS class "bubble" for styling.
    """

    def __init__(self) -> None:
        super().__init__()
        self.add_css_class("bubble")
        self.set_visible(False)
        self.set_wrap(True)
        self.set_max_width_chars(30)

        self._thinking_timer_id: int | None = None
        self._completion_timer_id: int | None = None
        self._thinking_index: int = 0

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def show_thinking(self) -> None:
        """Show rotating thinking phrases every 3 seconds."""
        self.stop()
        self._thinking_index = 0
        self.set_text(_THINKING_PHRASES[self._thinking_index])
        self.set_visible(True)

        self._thinking_timer_id = GLib.timeout_add(3000, self._rotate_thinking)

    def show_completion(self, text: str, duration_ms: int = 3000) -> None:
        """Show text for duration_ms then hide."""
        self.stop()
        self.set_text(text)
        self.set_visible(True)

        self._completion_timer_id = GLib.timeout_add(
            duration_ms, self._on_completion_timeout
        )

    def stop(self) -> None:
        """Hide the bubble and cancel any active timers."""
        if self._thinking_timer_id is not None:
            GLib.source_remove(self._thinking_timer_id)
            self._thinking_timer_id = None

        if self._completion_timer_id is not None:
            GLib.source_remove(self._completion_timer_id)
            self._completion_timer_id = None

        self.set_visible(False)

    # ------------------------------------------------------------------
    # Private timer callbacks
    # ------------------------------------------------------------------

    def _rotate_thinking(self) -> bool:
        """Advance to next thinking phrase. Returns True to keep timer running."""
        self._thinking_index = (self._thinking_index + 1) % len(_THINKING_PHRASES)
        self.set_text(_THINKING_PHRASES[self._thinking_index])
        return True  # keep the GLib timeout running

    def _on_completion_timeout(self) -> bool:
        """Hide bubble after completion duration. Returns False to stop timer."""
        self._completion_timer_id = None
        self.set_visible(False)
        return False  # don't repeat
