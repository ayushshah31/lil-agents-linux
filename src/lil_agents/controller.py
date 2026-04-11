"""Controller: orchestration and tick loop for lil-agents-linux."""
from __future__ import annotations

import os
import random
from typing import TYPE_CHECKING

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk

from .character import Character, CharacterState
from .character_window import CharacterWindow
from .chat_window import ChatWindow
from .config import Config, DEFAULT_CONFIG_PATH
from .sessions.gemini_session import GeminiSession
from .sessions.goose_session import GooseSession
from .themes import get_css_for_theme

# Minimum horizontal separation between the two characters (pixels)
_MIN_SEPARATION = 120
# Tick interval in milliseconds (≈60 fps)
_TICK_MS = 16
# Default sprite size
_SPRITE_SIZE = 80


def _assets_sprite_dir(name: str) -> str:
    """Return path to bundled sprite directory for a character."""
    pkg_dir = os.path.dirname(__file__)
    return os.path.join(pkg_dir, "..", "..", "assets", "sprites", name)


class Controller:
    """Central coordinator for the lil-agents application.

    Manages:
    - GooseSession + GeminiSession
    - Two Character state machines
    - Two CharacterWindow + ChatWindow pairs
    - The 16ms GLib tick loop
    - Theme CSS loading
    - Screen geometry
    """

    def __init__(self, app: Gtk.Application, config: Config) -> None:
        self.app = app
        self.config = config

        # --- Sessions ---
        self._goose_session = GooseSession()
        self._gemini_session = GeminiSession()

        # --- Character models ---
        self._goose_char = Character(name="goose", role="agent")
        self._gemini_char = Character(name="gemini", role="chat")

        # --- Screen geometry ---
        self._screen_width, self._screen_height = self._get_screen_size()

        # Place characters at sensible starting positions
        self._goose_char.x = self._screen_width * 0.25
        self._goose_char.y = self._screen_height - _SPRITE_SIZE - 48
        self._gemini_char.x = self._screen_width * 0.75
        self._gemini_char.y = self._screen_height - _SPRITE_SIZE - 48

        # --- Windows ---
        goose_sprite_dir = _assets_sprite_dir("goose")
        gemini_sprite_dir = _assets_sprite_dir("gemini")

        self._goose_window = CharacterWindow(
            sprite_dir=goose_sprite_dir,
            on_click=self._on_goose_clicked,
        )
        self._goose_window.set_application(app)

        self._gemini_window = CharacterWindow(
            sprite_dir=gemini_sprite_dir,
            on_click=self._on_gemini_clicked,
        )
        self._gemini_window.set_application(app)

        self._goose_chat = ChatWindow(
            title="Goose Agent",
            session=self._goose_session,
            on_clear=self._on_goose_clear,
        )
        self._goose_chat.set_application(app)

        self._gemini_chat = ChatWindow(
            title="Gemini Chat",
            session=self._gemini_session,
            on_clear=self._on_gemini_clear,
        )
        self._gemini_chat.set_application(app)

        # Wire session callbacks to drive bubbles
        self._wire_bubble_callbacks()

        # Apply initial theme
        self._css_provider = Gtk.CssProvider()
        self._load_theme(config.theme)

        # Tick timer id
        self._tick_timer_id: int | None = None

        # Track last tick time
        self._last_tick_us: int = GLib.get_monotonic_time()

        # Apply initial visibility from config
        goose_vis = config.characters.get("goose")
        if goose_vis is not None:
            self._goose_char.visible = goose_vis.visible

        gemini_vis = config.characters.get("gemini")
        if gemini_vis is not None:
            self._gemini_char.visible = gemini_vis.visible

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start sessions, present windows, begin tick loop."""
        self._goose_session.start()
        self._gemini_session.start()

        if self._goose_char.visible:
            self._goose_window.present()
        if self._gemini_char.visible:
            self._gemini_window.present()

        self._tick_timer_id = GLib.timeout_add(_TICK_MS, self._tick)

    def stop(self) -> None:
        """Stop tick loop and terminate sessions."""
        if self._tick_timer_id is not None:
            GLib.source_remove(self._tick_timer_id)
            self._tick_timer_id = None

        self._goose_session.terminate()
        self._gemini_session.terminate()

    def set_theme(self, name: str) -> None:
        """Reload CSS with the named theme and persist to config."""
        self.config.theme = name
        self._load_theme(name)
        try:
            self.config.save(DEFAULT_CONFIG_PATH)
        except Exception:
            pass

    def toggle_character(self, name: str) -> None:
        """Show/hide a character window and persist the config."""
        char_cfg = self.config.characters.get(name)
        if char_cfg is None:
            return

        char_cfg.visible = not char_cfg.visible

        if name == "goose":
            self._goose_char.visible = char_cfg.visible
            if char_cfg.visible:
                self._goose_window.present()
            else:
                self._goose_window.set_visible(False)
                self._goose_chat.set_visible(False)

        elif name == "gemini":
            self._gemini_char.visible = char_cfg.visible
            if char_cfg.visible:
                self._gemini_window.present()
            else:
                self._gemini_window.set_visible(False)
                self._gemini_chat.set_visible(False)

        try:
            self.config.save(DEFAULT_CONFIG_PATH)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Click handlers
    # ------------------------------------------------------------------

    def _on_goose_clicked(self) -> None:
        """Toggle goose chat window; close gemini chat."""
        self._gemini_chat.set_visible(False)
        visible = self._goose_chat.get_visible()
        self._goose_chat.set_visible(not visible)
        if not visible:
            self._goose_chat.present()

    def _on_gemini_clicked(self) -> None:
        """Toggle gemini chat window; close goose chat."""
        self._goose_chat.set_visible(False)
        visible = self._gemini_chat.get_visible()
        self._gemini_chat.set_visible(not visible)
        if not visible:
            self._gemini_chat.present()

    def _on_goose_clear(self) -> None:
        """Clear goose session history."""
        self._goose_session.history.clear()

    def _on_gemini_clear(self) -> None:
        """Clear gemini session history."""
        self._gemini_session.history.clear()

    # ------------------------------------------------------------------
    # Tick loop
    # ------------------------------------------------------------------

    def _tick(self) -> bool:
        """Main update tick called every ~16ms. Returns True to keep timer."""
        now_us = GLib.get_monotonic_time()
        dt = (now_us - self._last_tick_us) / 1_000_000.0
        self._last_tick_us = now_us
        # Clamp dt to avoid huge jumps after suspend/resume
        dt = min(dt, 0.1)

        self._update_character(self._goose_char, self._goose_window)
        self._update_character(self._gemini_char, self._gemini_window)

        # Enforce minimum separation between characters
        self._enforce_separation()

        # Start random walks when idle
        if self._goose_char.is_idle_and_ready:
            self._start_random_walk(self._goose_char)
        if self._gemini_char.is_idle_and_ready:
            self._start_random_walk(self._gemini_char)

        # Update character models
        self._goose_char.update(dt)
        self._gemini_char.update(dt)

        return True  # keep timer running

    def _update_character(self, char: Character, window: CharacterWindow) -> None:
        """Sync character model state to its window."""
        if not char.visible:
            return

        window.update_sprite(char.sprite_frame, char.facing_right)
        window.move_to(int(char.x), int(char.y))

    def _enforce_separation(self) -> None:
        """Nudge characters apart if they are too close."""
        dx = self._gemini_char.x - self._goose_char.x
        if abs(dx) < _MIN_SEPARATION:
            if dx >= 0:
                # Push gemini right, goose left
                half = (_MIN_SEPARATION - dx) / 2
                self._goose_char.x = max(0, self._goose_char.x - half)
                self._gemini_char.x = min(
                    self._screen_width - _SPRITE_SIZE,
                    self._gemini_char.x + half,
                )
            else:
                # Push goose right, gemini left
                half = (_MIN_SEPARATION + dx) / 2
                self._gemini_char.x = max(0, self._gemini_char.x - half)
                self._goose_char.x = min(
                    self._screen_width - _SPRITE_SIZE,
                    self._goose_char.x + half,
                )

    def _start_random_walk(self, char: Character) -> None:
        """Start a random walk for a character, clamped to screen bounds."""
        max_distance = self._screen_width * 0.3
        distance = random.uniform(-max_distance, max_distance)

        new_x = char.x + distance
        new_x = max(0, min(self._screen_width - _SPRITE_SIZE, new_x))
        actual_distance = new_x - char.x

        if abs(actual_distance) < 10:
            return  # Skip tiny walks

        char.start_walk(char.x, actual_distance)

    # ------------------------------------------------------------------
    # Bubble callback wiring
    # ------------------------------------------------------------------

    def _wire_bubble_callbacks(self) -> None:
        """Wrap session callbacks to also drive the speech bubbles."""
        goose_bubble = self._goose_window.bubble
        gemini_bubble = self._gemini_window.bubble

        # Goose: show thinking when session is busy
        orig_goose_text = self._goose_session.on_text
        orig_goose_complete = self._goose_session.on_complete

        def goose_on_text(text: str) -> None:
            goose_bubble.show_thinking()
            if orig_goose_text:
                orig_goose_text(text)

        def goose_on_complete() -> None:
            # Find last assistant text from session history
            last_text = ""
            for msg in reversed(self._goose_session.history):
                from .sessions.base import MessageRole
                if msg.role == MessageRole.ASSISTANT:
                    last_text = msg.content[:60]
                    break
            goose_bubble.show_completion(last_text or "Done!", duration_ms=3000)
            if orig_goose_complete:
                orig_goose_complete()

        self._goose_session.on_text = goose_on_text
        self._goose_session.on_complete = goose_on_complete

        # Gemini
        orig_gemini_text = self._gemini_session.on_text
        orig_gemini_complete = self._gemini_session.on_complete

        def gemini_on_text(text: str) -> None:
            gemini_bubble.show_thinking()
            if orig_gemini_text:
                orig_gemini_text(text)

        def gemini_on_complete() -> None:
            last_text = ""
            for msg in reversed(self._gemini_session.history):
                from .sessions.base import MessageRole
                if msg.role == MessageRole.ASSISTANT:
                    last_text = msg.content[:60]
                    break
            gemini_bubble.show_completion(last_text or "Done!", duration_ms=3000)
            if orig_gemini_complete:
                orig_gemini_complete()

        self._gemini_session.on_text = gemini_on_text
        self._gemini_session.on_complete = gemini_on_complete

        # Also wire to chat windows (which will wrap these callbacks further)
        # The chat window wires itself in __init__, so we need to pass through
        # the chat window's wire step now that we've set callbacks
        self._goose_chat._wire_session()
        self._gemini_chat._wire_session()

    # ------------------------------------------------------------------
    # Theme / CSS
    # ------------------------------------------------------------------

    def _load_theme(self, name: str) -> None:
        """Load and apply theme CSS to the default display."""
        css = get_css_for_theme(name)
        try:
            self._css_provider.load_from_string(css)
        except Exception:
            try:
                self._css_provider.load_from_data(css.encode())
            except Exception:
                pass

        display = Gdk.Display.get_default()
        if display is not None:
            try:
                Gtk.StyleContext.add_provider_for_display(
                    display,
                    self._css_provider,
                    Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
                )
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Screen geometry
    # ------------------------------------------------------------------

    def _get_screen_size(self) -> tuple[int, int]:
        """Get the primary monitor's geometry."""
        display = Gdk.Display.get_default()
        if display is None:
            return 1920, 1080
        monitors = display.get_monitors()
        if monitors.get_n_items() == 0:
            return 1920, 1080
        monitor = monitors.get_item(0)
        if monitor is None:
            return 1920, 1080
        geom = monitor.get_geometry()
        return geom.width, geom.height
