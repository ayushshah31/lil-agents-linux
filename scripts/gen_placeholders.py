#!/usr/bin/env python3
"""Generate placeholder sprite frames for testing."""
import os
import math
import cairo

CHARACTERS = {
    "goose": {"body": (0.2, 0.6, 1.0), "feet": (0.15, 0.45, 0.75)},
    "gemini": {"body": (1.0, 0.4, 0.7), "feet": (0.75, 0.3, 0.5)},
}
SIZE = 64
FRAMES = 8


def generate():
    """Generate sprite frames for all characters."""
    for name, colors in CHARACTERS.items():
        out_dir = f"assets/sprites/{name}"
        os.makedirs(out_dir, exist_ok=True)
        r, g, b = colors["body"]
        fr, fg, fb = colors["feet"]
        for i in range(FRAMES):
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
            ctx = cairo.Context(surface)
            ctx.set_operator(cairo.OPERATOR_CLEAR)
            ctx.paint()
            ctx.set_operator(cairo.OPERATOR_OVER)
            # Body circle with bob
            bob = (i % 4 - 2) * 1.5
            ctx.arc(SIZE / 2, SIZE / 2 - 4 + bob, SIZE / 3, 0, 2 * math.pi)
            ctx.set_source_rgba(r, g, b, 0.9)
            ctx.fill()
            # Eyes
            eye_y = SIZE / 2 - 8 + bob
            for ex in [-6, 6]:
                ctx.arc(SIZE / 2 + ex, eye_y, 3, 0, 2 * math.pi)
                ctx.set_source_rgba(1, 1, 1, 0.95)
                ctx.fill()
                ctx.arc(SIZE / 2 + ex + 1, eye_y, 1.5, 0, 2 * math.pi)
                ctx.set_source_rgba(0.1, 0.1, 0.1, 0.95)
                ctx.fill()
            # Feet
            foot_y = SIZE * 0.78
            phase = i * (2 * math.pi / FRAMES)
            for fx in [
                SIZE / 2 - 8 + math.sin(phase) * 4,
                SIZE / 2 + 8 + math.sin(phase + math.pi) * 4,
            ]:
                ctx.arc(fx, foot_y, 4, 0, 2 * math.pi)
                ctx.set_source_rgba(fr, fg, fb, 0.9)
                ctx.fill()
            surface.write_to_png(os.path.join(out_dir, f"{name}_walk_{i+1:02d}.png"))
            surface.finish()
        print(f"Generated {FRAMES} frames for {name}")


if __name__ == "__main__":
    generate()
