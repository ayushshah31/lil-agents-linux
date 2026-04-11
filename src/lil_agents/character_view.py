"""Cairo sprite rendering widget with pixel-perfect hit detection."""
from __future__ import annotations

import glob
import os
from typing import Callable

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gtk

try:
    import cairo
    _CAIRO_AVAILABLE = True
except ImportError:
    _CAIRO_AVAILABLE = False


class CharacterView(Gtk.DrawingArea):
    """A DrawingArea that renders sprite PNG frames via Cairo.

    Supports:
    - Loading sprite frames from a directory (glob *_walk_*.png)
    - Horizontal flip when facing left
    - Pixel-perfect hit detection on click (alpha > 30), with center-60% fallback
    """

    def __init__(
        self,
        sprite_dir: str,
        frame_count: int = 8,
        on_click: Callable | None = None,
    ) -> None:
        super().__init__()

        self._sprite_dir = sprite_dir
        self._frame_count = frame_count
        self._on_click = on_click
        self._current_frame = 0
        self._facing_right = True
        self._surfaces: list = []  # list of cairo.ImageSurface

        self._load_sprites()

        # Set a sensible default size
        self.set_content_width(64)
        self.set_content_height(64)

        # Set up the draw function
        self.set_draw_func(self._draw)

        # Set up click gesture
        gesture = Gtk.GestureClick.new()
        gesture.connect("pressed", self._on_pressed)
        self.add_controller(gesture)

    # ------------------------------------------------------------------
    # Sprite loading
    # ------------------------------------------------------------------

    def _load_sprites(self) -> None:
        """Load PNG sprite frames from sprite_dir, sorted by filename."""
        if not _CAIRO_AVAILABLE:
            return

        pattern = os.path.join(self._sprite_dir, "*_walk_*.png")
        paths = sorted(glob.glob(pattern))

        if not paths:
            # Fall back: any PNG files in directory
            pattern = os.path.join(self._sprite_dir, "*.png")
            paths = sorted(glob.glob(pattern))

        self._surfaces = []
        for path in paths[: self._frame_count]:
            try:
                surface = cairo.ImageSurface.create_from_png(path)
                self._surfaces.append(surface)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def set_frame(self, frame: int) -> None:
        """Set the current sprite frame index and queue a redraw."""
        self._current_frame = frame
        self.queue_draw()

    def set_facing_right(self, facing_right: bool) -> None:
        """Set facing direction and queue a redraw."""
        self._facing_right = facing_right
        self.queue_draw()

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def _draw(self, area: Gtk.DrawingArea, cr, width: int, height: int) -> None:
        """Cairo draw callback."""
        if not _CAIRO_AVAILABLE or not self._surfaces:
            # Draw a placeholder rectangle when no sprites available
            cr.set_source_rgba(0.5, 0.5, 0.5, 0.5)
            cr.rectangle(0, 0, width, height)
            cr.fill()
            return

        frame_idx = self._current_frame % len(self._surfaces)
        surface = self._surfaces[frame_idx]

        img_w = surface.get_width()
        img_h = surface.get_height()

        if img_w == 0 or img_h == 0:
            return

        # Scale to fit the widget
        scale_x = width / img_w
        scale_y = height / img_h
        scale = min(scale_x, scale_y)

        # Center in widget
        offset_x = (width - img_w * scale) / 2
        offset_y = (height - img_h * scale) / 2

        cr.save()

        if not self._facing_right:
            # Flip horizontally: translate to right edge, scale -1 in x
            cr.translate(offset_x + img_w * scale, offset_y)
            cr.scale(-scale, scale)
        else:
            cr.translate(offset_x, offset_y)
            cr.scale(scale, scale)

        cr.set_source_surface(surface, 0, 0)
        cr.paint()
        cr.restore()

    # ------------------------------------------------------------------
    # Hit detection
    # ------------------------------------------------------------------

    def _get_pixel_alpha(self, surface, img_x: int, img_y: int) -> int:
        """Get alpha value of pixel at (img_x, img_y) in the cairo surface."""
        if not _CAIRO_AVAILABLE:
            return 0
        w = surface.get_width()
        h = surface.get_height()
        if img_x < 0 or img_x >= w or img_y < 0 or img_y >= h:
            return 0
        try:
            data = surface.get_data()
            # Cairo ARGB32 format: bytes are B, G, R, A in memory (little-endian)
            stride = surface.get_stride()
            idx = img_y * stride + img_x * 4
            # Alpha is the high byte in ARGB32 (index 3 in little-endian BGRA)
            alpha = data[idx + 3]
            return alpha
        except Exception:
            return 0

    def _widget_coords_to_image_coords(
        self, wx: float, wy: float, surface
    ) -> tuple[int, int]:
        """Convert widget coordinates to image pixel coordinates."""
        width = self.get_width()
        height = self.get_height()
        img_w = surface.get_width()
        img_h = surface.get_height()

        scale = min(width / max(img_w, 1), height / max(img_h, 1))
        offset_x = (width - img_w * scale) / 2
        offset_y = (height - img_h * scale) / 2

        if not self._facing_right:
            # Mirrored: the image was flipped, so img_x is measured from right
            img_x = int((offset_x + img_w * scale - wx) / scale)
        else:
            img_x = int((wx - offset_x) / scale)

        img_y = int((wy - offset_y) / scale)
        return img_x, img_y

    def _is_hit(self, x: float, y: float) -> bool:
        """Return True if the click at (x, y) hits an opaque pixel."""
        width = self.get_width()
        height = self.get_height()

        if _CAIRO_AVAILABLE and self._surfaces:
            frame_idx = self._current_frame % len(self._surfaces)
            surface = self._surfaces[frame_idx]
            img_x, img_y = self._widget_coords_to_image_coords(x, y, surface)
            alpha = self._get_pixel_alpha(surface, img_x, img_y)
            return alpha > 30

        # Fallback: accept clicks in center 60% of bounds
        margin_x = width * 0.2
        margin_y = height * 0.2
        return (
            margin_x <= x <= width - margin_x
            and margin_y <= y <= height - margin_y
        )

    def _on_pressed(
        self,
        gesture: Gtk.GestureClick,
        n_press: int,
        x: float,
        y: float,
    ) -> None:
        """Handle click events with pixel-perfect hit detection."""
        if self._is_hit(x, y) and self._on_click is not None:
            self._on_click()
