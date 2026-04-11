"""Controller: orchestration and tick loop for lil-agents-linux."""
from __future__ import annotations

import os
import random
import subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, GLib, Gtk

from .character import Character, CharacterState
from .chat_window import ChatWindow
from .config import Config, DEFAULT_CONFIG_PATH
from .overlay_canvas import BubbleState, CharacterSlot, OverlayCanvas
from .overlay_window import OverlayWindow
from .sessions.base import MessageRole
from .sessions.gemini_session import GeminiSession
from .sessions.goose_session import GooseSession
from .themes import get_css_for_theme

# Minimum horizontal separation between the two characters (pixels)
_MIN_SEPARATION = 120
# Tick interval in milliseconds (~60 fps)
_TICK_MS = 16
# Default sprite size (must match OverlayCanvas.SPRITE_SIZE)
_SPRITE_SIZE = 64
# Overlay window height
_OVERLAY_HEIGHT = 120

# Dock sync settings
_DOCK_TRIGGER_ZONE = 5       # pixels from bottom edge to trigger show
_DOCK_ACTIVE_ZONE = 80       # pixels from bottom to keep visible (dock area)
_DOCK_SHOW_DELAY_MS = 250    # delay before showing (match dock's show-delay)
_DOCK_HIDE_DELAY_MS = 200    # delay before hiding (match dock's hide-delay)


def _assets_sprite_dir(name: str) -> str:
    """Return path to bundled sprite directory for a character."""
    pkg_dir = os.path.dirname(__file__)
    return os.path.join(pkg_dir, "..", "..", "assets", "sprites", name)


class Controller:
    """Central coordinator for the lil-agents application.

    Manages:
    - GooseSession + GeminiSession
    - Two Character state machines
    - Single OverlayWindow + OverlayCanvas
    - Two ChatWindow instances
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

        # Place characters at sensible starting X positions within the canvas
        self._goose_char.x = self._screen_width * 0.25
        self._gemini_char.x = self._screen_width * 0.75

        # --- Bubble states ---
        self._goose_bubble = BubbleState()
        self._gemini_bubble = BubbleState()

        # --- Character slots ---
        goose_sprite_dir = _assets_sprite_dir("goose")
        gemini_sprite_dir = _assets_sprite_dir("gemini")

        self._goose_slot = CharacterSlot(
            name="goose",
            character=self._goose_char,
            sprite_dir=goose_sprite_dir,
            on_click=self._on_goose_clicked,
            bubble_state=self._goose_bubble,
        )
        self._gemini_slot = CharacterSlot(
            name="gemini",
            character=self._gemini_char,
            sprite_dir=gemini_sprite_dir,
            on_click=self._on_gemini_clicked,
            bubble_state=self._gemini_bubble,
        )

        # --- Dock sync state (must be before overlay window creation) ---
        self._dock_autohide = self._detect_dock_autohide()
        self._dock_visible = not self._dock_autohide
        self._dock_show_timer_id: int | None = None
        self._dock_hide_timer_id: int | None = None
        self._pointer_in_zone = False

        # --- Overlay window ---
        self._overlay_canvas = OverlayCanvas(
            slots=[self._goose_slot, self._gemini_slot],
            theme_name=config.theme,
        )
        self._overlay_window = OverlayWindow(
            canvas=self._overlay_canvas,
            screen_width=self._screen_width,
            screen_height=self._screen_height,
        )
        self._overlay_window.set_application(app)

        # --- Dock sync: wire pointer enter/leave ---
        if self._dock_autohide:
            self._overlay_window.on_pointer_enter = self._on_overlay_pointer_enter
            self._overlay_window.on_pointer_leave = self._on_overlay_pointer_leave
            # Start hidden if dock autohides
            self._overlay_window.set_opacity(0.0)

        # --- Chat windows ---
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

        # Apply initial theme CSS
        self._css_provider = Gtk.CssProvider()
        self._load_theme(config.theme)

        # Tick timer id
        self._tick_timer_id: int | None = None

        # Track last tick time
        self._last_tick_us: int = GLib.get_monotonic_time()

        # Per-character thinking timer ids
        self._goose_thinking_timer_id: int | None = None
        self._gemini_thinking_timer_id: int | None = None

        # Thinking phrase rotation indices
        self._goose_thinking_index: int = 0
        self._gemini_thinking_index: int = 0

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
        """Start sessions, present window, begin tick loop."""
        self._goose_session.start()
        self._gemini_session.start()

        # Show overlay if at least one character is visible
        if self._goose_char.visible or self._gemini_char.visible:
            self._overlay_window.present()

        self._tick_timer_id = GLib.timeout_add(_TICK_MS, self._tick)

    def stop(self) -> None:
        """Stop tick loop and terminate sessions."""
        if self._tick_timer_id is not None:
            GLib.source_remove(self._tick_timer_id)
            self._tick_timer_id = None

        self._cancel_thinking_timer("goose")
        self._cancel_thinking_timer("gemini")

        self._goose_session.terminate()
        self._gemini_session.terminate()

    def set_theme(self, name: str) -> None:
        """Reload CSS with the named theme and persist to config."""
        self.config.theme = name
        self._load_theme(name)
        self._overlay_canvas.update_theme(name)
        try:
            self.config.save(DEFAULT_CONFIG_PATH)
        except Exception:
            pass

    def toggle_character(self, name: str) -> None:
        """Show/hide a character and persist the config."""
        char_cfg = self.config.characters.get(name)
        if char_cfg is None:
            return

        char_cfg.visible = not char_cfg.visible

        if name == "goose":
            self._goose_char.visible = char_cfg.visible
            if not char_cfg.visible:
                self._goose_chat.set_visible(False)

        elif name == "gemini":
            self._gemini_char.visible = char_cfg.visible
            if not char_cfg.visible:
                self._gemini_chat.set_visible(False)

        # Show overlay if any character is visible; hide if both hidden
        if self._goose_char.visible or self._gemini_char.visible:
            self._overlay_window.present()
        else:
            self._overlay_window.set_visible(False)

        self._overlay_canvas.queue_draw()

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

        # Redraw the canvas
        self._overlay_canvas.queue_draw()

        return True  # keep timer running

    def _enforce_separation(self) -> None:
        """Nudge characters apart if they are too close."""
        dx = self._gemini_char.x - self._goose_char.x
        if abs(dx) < _MIN_SEPARATION:
            if dx >= 0:
                half = (_MIN_SEPARATION - dx) / 2
                self._goose_char.x = max(0, self._goose_char.x - half)
                self._gemini_char.x = min(
                    self._screen_width - _SPRITE_SIZE,
                    self._gemini_char.x + half,
                )
            else:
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
    # Bubble management
    # ------------------------------------------------------------------

    def _cancel_thinking_timer(self, name: str) -> None:
        """Cancel the thinking rotation timer for the named character."""
        if name == "goose":
            if self._goose_thinking_timer_id is not None:
                GLib.source_remove(self._goose_thinking_timer_id)
                self._goose_thinking_timer_id = None
        elif name == "gemini":
            if self._gemini_thinking_timer_id is not None:
                GLib.source_remove(self._gemini_thinking_timer_id)
                self._gemini_thinking_timer_id = None

    def _show_thinking(self, bubble: BubbleState, name: str) -> None:
        """Start showing rotating thinking phrases for a character."""
        from .overlay_canvas import THINKING_PHRASES

        self._cancel_thinking_timer(name)

        if name == "goose":
            self._goose_thinking_index = 0
        else:
            self._gemini_thinking_index = 0

        bubble.text = THINKING_PHRASES[0]
        bubble.visible = True
        self._overlay_canvas.queue_draw()

        def rotate() -> bool:
            from .overlay_canvas import THINKING_PHRASES as _TP
            if name == "goose":
                self._goose_thinking_index = (
                    self._goose_thinking_index + 1
                ) % len(_TP)
                bubble.text = _TP[self._goose_thinking_index]
            else:
                self._gemini_thinking_index = (
                    self._gemini_thinking_index + 1
                ) % len(_TP)
                bubble.text = _TP[self._gemini_thinking_index]
            self._overlay_canvas.queue_draw()
            return True  # keep running

        timer_id = GLib.timeout_add(3000, rotate)
        if name == "goose":
            self._goose_thinking_timer_id = timer_id
        else:
            self._gemini_thinking_timer_id = timer_id

    def _show_completion(
        self, bubble: BubbleState, name: str, text: str, duration_ms: int = 3000
    ) -> None:
        """Show completion text for duration_ms then hide the bubble."""
        self._cancel_thinking_timer(name)
        bubble.text = text
        bubble.visible = True
        self._overlay_canvas.queue_draw()

        def hide() -> bool:
            bubble.visible = False
            bubble.text = ""
            self._overlay_canvas.queue_draw()
            return False  # don't repeat

        GLib.timeout_add(duration_ms, hide)

    # ------------------------------------------------------------------
    # Bubble callback wiring
    # ------------------------------------------------------------------

    def _wire_bubble_callbacks(self) -> None:
        """Wrap session callbacks to also drive the speech bubbles."""
        # --- Goose ---
        def goose_on_text(text: str) -> None:
            self._show_thinking(self._goose_bubble, "goose")

        def goose_on_complete() -> None:
            last_text = ""
            for msg in reversed(self._goose_session.history):
                if msg.role == MessageRole.ASSISTANT:
                    last_text = msg.content[:60]
                    break
            self._show_completion(
                self._goose_bubble, "goose", last_text or "Done!"
            )

        self._goose_session.on_text = goose_on_text
        self._goose_session.on_complete = goose_on_complete

        # --- Gemini ---
        def gemini_on_text(text: str) -> None:
            self._show_thinking(self._gemini_bubble, "gemini")

        def gemini_on_complete() -> None:
            last_text = ""
            for msg in reversed(self._gemini_session.history):
                if msg.role == MessageRole.ASSISTANT:
                    last_text = msg.content[:60]
                    break
            self._show_completion(
                self._gemini_bubble, "gemini", last_text or "Done!"
            )

        self._gemini_session.on_text = gemini_on_text
        self._gemini_session.on_complete = gemini_on_complete

        # Wire chat windows — they will wrap the callbacks set above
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
    # Dock sync (show/hide with dock)
    # ------------------------------------------------------------------

    def _detect_dock_autohide(self) -> bool:
        """Check if GNOME dock has autohide enabled."""
        try:
            result = subprocess.run(
                ["gsettings", "get",
                 "org.gnome.shell.extensions.dash-to-dock", "autohide"],
                capture_output=True, text=True, timeout=2,
            )
            return result.stdout.strip() == "true"
        except Exception:
            return False

    def _on_overlay_pointer_enter(self) -> None:
        """Pointer entered the overlay zone — schedule show."""
        if not self._dock_autohide:
            return
        # Cancel any pending hide
        if self._dock_hide_timer_id is not None:
            GLib.source_remove(self._dock_hide_timer_id)
            self._dock_hide_timer_id = None

        if self._dock_visible:
            return  # already visible

        if self._dock_show_timer_id is not None:
            return  # already scheduled

        def do_show() -> bool:
            self._dock_show_timer_id = None
            self._dock_visible = True
            self._overlay_window.set_opacity(1.0)
            self._overlay_canvas.queue_draw()
            return False

        self._dock_show_timer_id = GLib.timeout_add(_DOCK_SHOW_DELAY_MS, do_show)

    def _on_overlay_pointer_leave(self) -> None:
        """Pointer left the overlay zone — schedule hide."""
        if not self._dock_autohide:
            return
        # Cancel any pending show
        if self._dock_show_timer_id is not None:
            GLib.source_remove(self._dock_show_timer_id)
            self._dock_show_timer_id = None

        if not self._dock_visible:
            return  # already hidden

        if self._dock_hide_timer_id is not None:
            return  # already scheduled

        def do_hide() -> bool:
            self._dock_hide_timer_id = None
            self._dock_visible = False
            self._overlay_window.set_opacity(0.0)
            return False

        self._dock_hide_timer_id = GLib.timeout_add(_DOCK_HIDE_DELAY_MS, do_hide)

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
