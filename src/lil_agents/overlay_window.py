"""Single overlay window for all characters.

NOTE: Characters render perfectly with background blending at this point.
Avoid modifying window opacity, CSS background properties, or adding
EventControllerMotion — previous attempts broke the rendering. Dock
integration should use a different approach (e.g., GNOME Shell extension).
"""
from __future__ import annotations

import subprocess

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk

from .overlay_canvas import OverlayCanvas

# Overlay window height
_OVERLAY_HEIGHT = 120


def _detect_dock_height() -> int:
    """Estimate GNOME dock height from icon size + padding."""
    try:
        result = subprocess.run(
            ["gsettings", "get",
             "org.gnome.shell.extensions.dash-to-dock", "dash-max-icon-size"],
            capture_output=True, text=True, timeout=2,
        )
        icon_size = int(result.stdout.strip())
        return icon_size + 20  # icon + padding/margins
    except Exception:
        return 70  # reasonable default


class OverlayWindow(Gtk.Window):
    """Full-width window positioned just above the GNOME dock."""

    def __init__(
        self,
        canvas: OverlayCanvas,
        screen_width: int,
        screen_height: int,
    ) -> None:
        super().__init__()
        self.set_decorated(False)
        self.set_resizable(False)
        self.add_css_class("overlay-window")
        self.set_default_size(screen_width, _OVERLAY_HEIGHT)

        self._canvas = canvas
        self._screen_width = screen_width
        self._screen_height = screen_height
        self._dock_height = _detect_dock_height()

        self.set_child(canvas)

        # Try to use layer-shell for bottom anchoring
        self._try_layer_shell()

        # Position on X11 after window is mapped
        self.connect("realize", self._on_realize)

    @property
    def canvas(self) -> OverlayCanvas:
        return self._canvas

    def _try_layer_shell(self) -> None:
        """Try to use gtk4-layer-shell for Wayland bottom anchoring."""
        try:
            from ctypes import CDLL
            CDLL("libgtk4-layer-shell.so")
            import gi as _gi
            _gi.require_version("Gtk4LayerShell", "1.0")
            from gi.repository import Gtk4LayerShell as LayerShell

            if LayerShell.is_supported():
                LayerShell.init_for_window(self)
                LayerShell.set_layer(self, LayerShell.Layer.TOP)
                LayerShell.set_anchor(self, LayerShell.Edge.BOTTOM, True)
                LayerShell.set_anchor(self, LayerShell.Edge.LEFT, True)
                LayerShell.set_anchor(self, LayerShell.Edge.RIGHT, True)
                LayerShell.set_exclusive_zone(self, -1)
                LayerShell.set_keyboard_mode(self, LayerShell.KeyboardMode.NONE)
                LayerShell.set_namespace(self, "lil-agents")
                LayerShell.set_margin(self, LayerShell.Edge.BOTTOM, 0)
        except Exception:
            pass  # layer-shell not available, use fallback

    def _on_realize(self, widget) -> None:
        """Position window near the bottom of the screen on X11."""
        y = self._screen_height - 100 - _OVERLAY_HEIGHT
        try:
            surface = self.get_surface()
            if surface is not None and hasattr(surface, "move"):
                surface.move(0, y)
        except Exception:
            pass

        # Fallback: try Xlib directly if surface.move didn't work
        try:
            import ctypes
            xlib = ctypes.cdll.LoadLibrary("libX11.so.6")
            display_ptr = xlib.XOpenDisplay(None)
            if display_ptr:
                xid = surface.get_xid() if hasattr(surface, "get_xid") else None
                if xid:
                    xlib.XMoveWindow(display_ptr, xid, 0, y)
                    xlib.XFlush(display_ptr)
                xlib.XCloseDisplay(display_ptr)
        except Exception:
            pass
