"""Single overlay canvas drawing all characters.

NOTE: Characters render perfectly with background blending at this point.
Do NOT modify the rendering pipeline (draw function, CSS, or window
opacity) without testing thoroughly — previous attempts at transparency
and dock sync via set_opacity() broke the rendering.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk, Pango, PangoCairo

try:
    import cairo
    _CAIRO_AVAILABLE = True
except ImportError:
    _CAIRO_AVAILABLE = False

from .character import Character
from .themes import get_theme, parse_hex_color

THINKING_PHRASES = [
    "Thinking...",
    "Hmm...",
    "Let me check...",
    "On it...",
    "Working...",
    "One moment...",
]


@dataclass
class BubbleState:
    visible: bool = False
    text: str = ""


@dataclass
class CharacterSlot:
    name: str
    character: Character
    sprite_dir: str
    on_click: Callable[[], None] | None = None
    bubble_state: BubbleState = field(default_factory=BubbleState)
    sprites: list = field(default_factory=list)  # list of cairo.ImageSurface
    sprite_size: int = 96  # per-slot override of display size


class OverlayCanvas(Gtk.DrawingArea):
    """Draws all characters on a single transparent canvas."""

    SPRITE_SIZE = 96  # display size for sprites
    BUBBLE_MARGIN = 8

    def __init__(self, slots: list[CharacterSlot], theme_name: str = "peach") -> None:
        super().__init__()
        self._slots = slots
        self._theme_name = theme_name

        # Load sprites for each slot
        for slot in self._slots:
            slot.sprites = self._load_sprites(slot.sprite_dir)

        self.set_draw_func(self._draw)
        self.set_hexpand(True)
        self.set_vexpand(True)

        # Left-click detection
        click = Gtk.GestureClick()
        click.connect("pressed", self._on_pressed)
        self.add_controller(click)

        # Right-click detection for context menu
        right_click = Gtk.GestureClick()
        right_click.set_button(3)  # right mouse button
        right_click.connect("pressed", self._on_right_click)
        self.add_controller(right_click)

        # Popover menu (set later by controller)
        self._popover_menu: Gtk.PopoverMenu | None = None

    def update_theme(self, name: str) -> None:
        self._theme_name = name
        self.queue_draw()

    def _load_sprites(self, sprite_dir: str) -> list:
        """Load sprite PNGs from directory, sorted by name."""
        if not _CAIRO_AVAILABLE:
            return []
        path = Path(sprite_dir)
        if not path.exists():
            return []
        files = sorted(path.glob("*_walk_*.png"))
        if not files:
            files = sorted(path.glob("*.png"))
        surfaces = []
        for f in files:
            try:
                surfaces.append(cairo.ImageSurface.create_from_png(str(f)))
            except Exception:
                pass
        return surfaces

    def _draw(
        self, area: Gtk.DrawingArea, cr, width: int, height: int
    ) -> None:
        if not _CAIRO_AVAILABLE:
            return

        # Clear to fully transparent
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        theme = get_theme(self._theme_name)

        for slot in self._slots:
            if not slot.character.visible or not slot.sprites:
                continue

            sz = slot.sprite_size
            sprite_y = max(0, height - sz - 2)  # align to bottom

            char = slot.character
            frame_idx = char.sprite_frame % len(slot.sprites)
            surface = slot.sprites[frame_idx]
            img_w = surface.get_width()
            img_h = surface.get_height()
            scale = sz / max(img_w, img_h)

            cr.save()
            cr.translate(char.x, sprite_y)

            if not char.facing_right:
                cr.translate(sz, 0)
                cr.scale(-scale, scale)
            else:
                cr.scale(scale, scale)

            cr.set_source_surface(surface, 0, 0)
            cr.paint()
            cr.restore()

            # Draw bubble if visible
            if slot.bubble_state.visible and slot.bubble_state.text:
                self._draw_bubble(
                    cr, char.x, sprite_y, slot.bubble_state.text, theme, sz
                )

    def _draw_bubble(
        self, cr, char_x: float, sprite_y: float, text: str, theme, sprite_size: int = 96
    ) -> None:
        """Draw a speech bubble above the character."""
        # Create Pango layout for text measurement
        layout = PangoCairo.create_layout(cr)
        font_desc = Pango.FontDescription.from_string("Sans 10")
        layout.set_font_description(font_desc)
        layout.set_text(text, -1)

        ink_rect, logical_rect = layout.get_pixel_extents()
        text_w = logical_rect.width
        text_h = logical_rect.height

        pad_x, pad_y = 10, 4
        bubble_w = text_w + pad_x * 2
        bubble_h = text_h + pad_y * 2
        bubble_x = char_x + sprite_size / 2 - bubble_w / 2
        bubble_y = sprite_y - bubble_h - self.BUBBLE_MARGIN

        # Parse theme bubble_radius (strip "px" suffix if present)
        raw_radius = theme.bubble_radius
        try:
            radius = min(float(raw_radius.rstrip("px")), 12)
        except (ValueError, AttributeError):
            radius = 8.0

        bg = parse_hex_color(theme.bubble_bg)
        border = parse_hex_color(theme.bubble_border)
        text_color = parse_hex_color(theme.bubble_text)

        self._rounded_rect(cr, bubble_x, bubble_y, bubble_w, bubble_h, radius)
        cr.set_source_rgba(*bg)
        cr.fill_preserve()
        cr.set_source_rgba(*border)
        cr.set_line_width(1)
        cr.stroke()

        # Draw text
        cr.move_to(bubble_x + pad_x, bubble_y + pad_y)
        cr.set_source_rgba(*text_color)
        PangoCairo.show_layout(cr, layout)

    def _rounded_rect(
        self,
        cr,
        x: float,
        y: float,
        w: float,
        h: float,
        r: float,
    ) -> None:
        """Draw a rounded rectangle path."""
        cr.new_path()
        cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        cr.arc(x + w - r, y + r, r, 1.5 * math.pi, 2 * math.pi)
        cr.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi)
        cr.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi)
        cr.close_path()

    def _on_pressed(
        self, gesture: Gtk.GestureClick, n_press: int, x: float, y: float
    ) -> None:
        """Hit test both characters."""
        height = self.get_height()
        # Check in reverse order (last drawn = on top)
        for slot in reversed(self._slots):
            if not slot.character.visible or not slot.sprites:
                continue

            sz = slot.sprite_size
            sprite_y = height - sz - 4
            char = slot.character
            if (
                char.x <= x <= char.x + sz
                and sprite_y <= y <= sprite_y + sz
            ):
                if _CAIRO_AVAILABLE:
                    # Check alpha
                    frame_idx = char.sprite_frame % len(slot.sprites)
                    surface = slot.sprites[frame_idx]
                    img_w = surface.get_width()
                    img_h = surface.get_height()
                    scale = sz / max(img_w, img_h)

                    local_x = (x - char.x) / scale
                    local_y = (y - sprite_y) / scale

                    if not char.facing_right:
                        local_x = img_w - local_x

                    ix, iy = int(local_x), int(local_y)
                    if 0 <= ix < img_w and 0 <= iy < img_h:
                        try:
                            data = surface.get_data()
                            if data:
                                stride = surface.get_stride()
                                offset = iy * stride + ix * 4
                                if offset + 3 < len(data):
                                    alpha = data[offset + 3]
                                    if alpha > 30:
                                        if slot.on_click:
                                            slot.on_click()
                                        return
                        except Exception:
                            pass

                # Fallback: accept click in center 60%
                margin = sz * 0.2
                if char.x + margin <= x <= char.x + sz - margin:
                    if slot.on_click:
                        slot.on_click()
                    return

    def set_menu(self, menu: "Gio.Menu") -> None:
        """Attach a context menu that appears on right-click."""
        from gi.repository import Gio
        self._popover_menu = Gtk.PopoverMenu.new_from_model(menu)
        self._popover_menu.set_parent(self)
        self._popover_menu.set_has_arrow(False)

    def _on_right_click(
        self, gesture: Gtk.GestureClick, n_press: int, x: float, y: float
    ) -> None:
        """Show context menu on right-click."""
        if self._popover_menu is not None:
            rect = Gdk.Rectangle()
            rect.x = int(x)
            rect.y = int(y)
            rect.width = 1
            rect.height = 1
            self._popover_menu.set_pointing_to(rect)
            self._popover_menu.popup()
