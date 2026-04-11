"""Character window: transparent undecorated overlay with sprite and bubble."""
from __future__ import annotations

from typing import Callable

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk

from .bubble_widget import BubbleWidget
from .character_view import CharacterView


class CharacterWindow(Gtk.Window):
    """An undecorated, transparent window showing a character sprite with a speech bubble.

    Layout (vertical Box):
      - BubbleWidget (top, hidden by default)
      - CharacterView (bottom)

    CSS class: "character-window"
    """

    def __init__(
        self,
        sprite_dir: str,
        on_click: Callable | None = None,
    ) -> None:
        super().__init__()

        # Undecorated, transparent, always on top
        self.set_decorated(False)
        self.add_css_class("character-window")

        # Make window transparent
        self.set_opacity(1.0)
        # Try to get compositing / alpha channel
        display = Gdk.Display.get_default()
        if display is not None:
            monitor = display.get_monitors().get_item(0)
            if monitor is not None:
                pass  # compositor support detected

        # Build layout
        self._box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self._box.set_halign(Gtk.Align.CENTER)

        self._bubble = BubbleWidget()
        self._bubble.set_halign(Gtk.Align.CENTER)
        self._box.append(self._bubble)

        self._character_view = CharacterView(
            sprite_dir=sprite_dir,
            frame_count=8,
            on_click=on_click,
        )
        self._character_view.set_hexpand(False)
        self._character_view.set_vexpand(False)
        self._box.append(self._character_view)

        self.set_child(self._box)

        # Set a compact default size
        self.set_default_size(80, 100)

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def move_to(self, x: int, y: int) -> None:
        """Attempt to position the window.

        Works on X11 via the surface move API. On Wayland this is a no-op
        (Wayland does not allow apps to control their own position).
        """
        try:
            surface = self.get_surface()
            if surface is not None and hasattr(surface, "move"):
                surface.move(x, y)
        except Exception:
            pass

    def update_sprite(self, frame: int, facing_right: bool) -> None:
        """Delegate sprite frame/direction update to CharacterView."""
        self._character_view.set_frame(frame)
        self._character_view.set_facing_right(facing_right)

    # ------------------------------------------------------------------
    # Bubble delegation helpers (used by controller)
    # ------------------------------------------------------------------

    @property
    def bubble(self) -> BubbleWidget:
        """Access the bubble widget directly."""
        return self._bubble

    @property
    def character_view(self) -> CharacterView:
        """Access the character view directly."""
        return self._character_view
