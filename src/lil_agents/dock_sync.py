"""Dock synchronization — show/hide characters in sync with the GNOME dock.

Reads dock settings via gsettings (dash-to-dock / ubuntu-dock) and uses
pointer enter/leave events on the overlay window to match the dock's
autohide behavior with the same timing.
"""

from __future__ import annotations

import subprocess
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk


def detect_dock_autohide() -> bool:
    """Check if the GNOME dock has autohide enabled."""
    try:
        result = subprocess.run(
            ["gsettings", "get",
             "org.gnome.shell.extensions.dash-to-dock", "autohide"],
            capture_output=True, text=True, timeout=2,
        )
        return result.stdout.strip() == "true"
    except Exception:
        return False


def get_dock_timing() -> tuple[int, int]:
    """Get dock show/hide delay in milliseconds.

    Returns (show_delay_ms, hide_delay_ms).
    """
    show_delay = 250
    hide_delay = 200
    try:
        result = subprocess.run(
            ["gsettings", "get",
             "org.gnome.shell.extensions.dash-to-dock", "show-delay"],
            capture_output=True, text=True, timeout=2,
        )
        show_delay = int(float(result.stdout.strip()) * 1000)
    except Exception:
        pass
    try:
        result = subprocess.run(
            ["gsettings", "get",
             "org.gnome.shell.extensions.dash-to-dock", "hide-delay"],
            capture_output=True, text=True, timeout=2,
        )
        hide_delay = int(float(result.stdout.strip()) * 1000)
    except Exception:
        pass
    return show_delay, hide_delay


class DockSync:
    """Syncs overlay window visibility with the GNOME dock's autohide.

    Usage:
        sync = DockSync(overlay_window)
        sync.start()
        # ... later ...
        sync.stop()

    If dock autohide is disabled, this is a no-op (characters always visible).
    """

    def __init__(self, window: Gtk.Window) -> None:
        self._window = window
        self._autohide = detect_dock_autohide()
        self._show_delay_ms, self._hide_delay_ms = get_dock_timing()

        self._dock_visible = not self._autohide
        self._show_timer_id: int | None = None
        self._hide_timer_id: int | None = None

        # Wire pointer events on the overlay window
        if self._autohide:
            motion = Gtk.EventControllerMotion()
            motion.connect("enter", self._on_enter)
            motion.connect("leave", self._on_leave)
            window.add_controller(motion)

    @property
    def autohide_enabled(self) -> bool:
        return self._autohide

    def start(self) -> None:
        """Apply initial visibility state."""
        if self._autohide:
            # Start hidden — will show when pointer enters dock zone
            self._window.set_opacity(0.0)
            self._dock_visible = False

    def stop(self) -> None:
        """Cancel pending timers."""
        self._cancel_show()
        self._cancel_hide()

    def _on_enter(self, controller, x, y) -> None:
        """Pointer entered the overlay window area."""
        self._cancel_hide()
        if self._dock_visible:
            return
        if self._show_timer_id is not None:
            return  # already scheduled

        def do_show() -> bool:
            self._show_timer_id = None
            self._dock_visible = True
            self._window.set_opacity(1.0)
            return False

        self._show_timer_id = GLib.timeout_add(self._show_delay_ms, do_show)

    def _on_leave(self, controller) -> None:
        """Pointer left the overlay window area."""
        self._cancel_show()
        if not self._dock_visible:
            return
        if self._hide_timer_id is not None:
            return  # already scheduled

        def do_hide() -> bool:
            self._hide_timer_id = None
            self._dock_visible = False
            self._window.set_opacity(0.0)
            return False

        self._hide_timer_id = GLib.timeout_add(self._hide_delay_ms, do_hide)

    def _cancel_show(self) -> None:
        if self._show_timer_id is not None:
            GLib.source_remove(self._show_timer_id)
            self._show_timer_id = None

    def _cancel_hide(self) -> None:
        if self._hide_timer_id is not None:
            GLib.source_remove(self._hide_timer_id)
            self._hide_timer_id = None
