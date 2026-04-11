"""Single transparent overlay window for all characters."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk

from .overlay_canvas import OverlayCanvas


class OverlayWindow(Gtk.Window):
    """Full-width transparent window at the bottom of the screen."""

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
        # Force exact size — set_default_size is just a hint on Wayland
        self.set_default_size(screen_width, 120)
        self.set_size_request(screen_width, 120)  # hard constraint

        self._canvas = canvas
        self._screen_width = screen_width
        self._screen_height = screen_height
        self._pointer_inside = False

        # Callbacks for dock sync
        self.on_pointer_enter: callable | None = None
        self.on_pointer_leave: callable | None = None

        self.set_child(canvas)

        # Detect pointer enter/leave for dock sync
        motion = Gtk.EventControllerMotion()
        motion.connect("enter", self._on_pointer_enter)
        motion.connect("leave", self._on_pointer_leave)
        self.add_controller(motion)

        # Try to use layer-shell for bottom anchoring
        self._try_layer_shell()

        # Fallback: position on X11 after window is mapped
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

    @property
    def pointer_inside(self) -> bool:
        """Whether the pointer is currently inside the overlay window."""
        return self._pointer_inside

    def _on_pointer_enter(self, controller, x, y) -> None:
        self._pointer_inside = True
        if self.on_pointer_enter:
            self.on_pointer_enter()

    def _on_pointer_leave(self, controller) -> None:
        self._pointer_inside = False
        if self.on_pointer_leave:
            self.on_pointer_leave()

    def _on_realize(self, widget) -> None:
        """Fallback positioning for X11."""
        try:
            surface = self.get_surface()
            if surface is not None and hasattr(surface, "move"):
                surface.move(0, self._screen_height - 120)
        except Exception:
            pass
