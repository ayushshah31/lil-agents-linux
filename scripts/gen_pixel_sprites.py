#!/usr/bin/env python3
"""Generate pixel art walk cycle sprites for Goose and Gemini characters.

Goose: A cute 8-bit goose (white body, orange beak/feet, dark eye)
Gemini: A sparkly 8-bit star/gem character (purple/blue with sparkle accents)

Each character gets 8 frames of walk animation at 48x48 pixels.
"""

import math
import os

import cairo

SIZE = 48  # sprite size in pixels
FRAMES = 8
PIXEL = 2  # each "pixel art pixel" is 2x2 real pixels for crispness


def draw_pixel(ctx, px, py, r, g, b, a=1.0):
    """Draw a single pixel-art pixel (PIXEL x PIXEL block)."""
    ctx.rectangle(px * PIXEL, py * PIXEL, PIXEL, PIXEL)
    ctx.set_source_rgba(r, g, b, a)
    ctx.fill()


def generate_goose(out_dir: str):
    """Generate 8-frame walk cycle for a pixel art goose."""
    os.makedirs(out_dir, exist_ok=True)

    # Colors
    WHITE = (0.95, 0.95, 0.95)
    CREAM = (0.98, 0.96, 0.90)
    ORANGE = (1.0, 0.6, 0.15)
    DARK_ORANGE = (0.85, 0.45, 0.1)
    EYE = (0.1, 0.1, 0.15)
    WING = (0.85, 0.85, 0.82)
    OUTLINE = (0.3, 0.3, 0.35)

    for frame in range(FRAMES):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
        ctx = cairo.Context(surface)

        # Clear transparent
        ctx.set_operator(cairo.OPERATOR_SOURCE)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)

        # Bob animation
        bob = int(math.sin(frame * math.pi / 4) * 1)

        # Body (oval shape)
        body_y = 8 + bob
        for dy in range(10):
            width = 5 if dy in (0, 9) else (6 if dy in (1, 8) else 7)
            start_x = 12 - width // 2
            for dx in range(width):
                # Outline
                if dy == 0 or dy == 9 or dx == 0 or dx == width - 1:
                    draw_pixel(ctx, start_x + dx, body_y + dy, *OUTLINE)
                else:
                    draw_pixel(ctx, start_x + dx, body_y + dy, *WHITE)

        # Neck (going up)
        neck_x = 14
        for ny in range(3):
            draw_pixel(ctx, neck_x, body_y - ny - 1, *WHITE)
            draw_pixel(ctx, neck_x + 1, body_y - ny - 1, *OUTLINE)
            draw_pixel(ctx, neck_x - 1, body_y - ny - 1, *OUTLINE)

        # Head
        head_y = body_y - 5
        for dy in range(3):
            for dx in range(4):
                if dy == 0 and (dx == 0 or dx == 3):
                    continue  # rounded corners
                if dy == 0 or dy == 2 or dx == 0 or dx == 3:
                    draw_pixel(ctx, 12 + dx, head_y + dy, *OUTLINE)
                else:
                    draw_pixel(ctx, 12 + dx, head_y + dy, *WHITE)

        # Eye
        draw_pixel(ctx, 14, head_y + 1, *EYE)

        # Beak
        draw_pixel(ctx, 16, head_y + 1, *ORANGE)
        draw_pixel(ctx, 17, head_y + 1, *ORANGE)
        draw_pixel(ctx, 16, head_y + 2, *DARK_ORANGE)

        # Wing (small)
        wing_bob = 1 if frame % 4 < 2 else 0
        draw_pixel(ctx, 9, body_y + 3 + wing_bob, *WING)
        draw_pixel(ctx, 9, body_y + 4 + wing_bob, *WING)
        draw_pixel(ctx, 8, body_y + 4 + wing_bob, *OUTLINE)

        # Tail
        draw_pixel(ctx, 8, body_y + 1, *WHITE)
        draw_pixel(ctx, 7, body_y, *OUTLINE)

        # Legs & feet (walking animation)
        leg_y = body_y + 10
        phase = frame * (2 * math.pi / FRAMES)

        # Left leg
        left_offset = int(math.sin(phase) * 2)
        draw_pixel(ctx, 10 + left_offset, leg_y, *ORANGE)
        draw_pixel(ctx, 10 + left_offset, leg_y + 1, *ORANGE)
        draw_pixel(ctx, 9 + left_offset, leg_y + 2, *DARK_ORANGE)
        draw_pixel(ctx, 10 + left_offset, leg_y + 2, *DARK_ORANGE)
        draw_pixel(ctx, 11 + left_offset, leg_y + 2, *DARK_ORANGE)

        # Right leg
        right_offset = int(math.sin(phase + math.pi) * 2)
        draw_pixel(ctx, 13 + right_offset, leg_y, *ORANGE)
        draw_pixel(ctx, 13 + right_offset, leg_y + 1, *ORANGE)
        draw_pixel(ctx, 12 + right_offset, leg_y + 2, *DARK_ORANGE)
        draw_pixel(ctx, 13 + right_offset, leg_y + 2, *DARK_ORANGE)
        draw_pixel(ctx, 14 + right_offset, leg_y + 2, *DARK_ORANGE)

        path = os.path.join(out_dir, f"goose_walk_{frame + 1:02d}.png")
        surface.write_to_png(path)
        surface.finish()

    print(f"Generated {FRAMES} goose frames in {out_dir}")


def generate_gemini(out_dir: str):
    """Generate 8-frame walk cycle for a pixel art Gemini star character."""
    os.makedirs(out_dir, exist_ok=True)

    # Colors
    PURPLE = (0.55, 0.3, 0.85)
    LIGHT_PURPLE = (0.7, 0.5, 0.95)
    BLUE = (0.3, 0.45, 0.95)
    SPARKLE = (1.0, 1.0, 0.85)
    DARK_PURPLE = (0.35, 0.15, 0.55)
    EYE_WHITE = (0.95, 0.95, 1.0)
    PUPIL = (0.15, 0.1, 0.3)
    OUTLINE = (0.25, 0.12, 0.45)
    BLUSH = (0.85, 0.45, 0.65, 0.6)
    FEET = (0.45, 0.25, 0.7)

    for frame in range(FRAMES):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
        ctx = cairo.Context(surface)

        # Clear transparent
        ctx.set_operator(cairo.OPERATOR_SOURCE)
        ctx.set_source_rgba(0, 0, 0, 0)
        ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)

        bob = int(math.sin(frame * math.pi / 4) * 1)

        # Body — gem/crystal shape (wider in middle, pointed top)
        body_x, body_y = 8, 6 + bob

        # Gem body shape (diamond-ish with flat bottom)
        gem_rows = [
            (11, 13, LIGHT_PURPLE),   # row 0: narrow top
            (10, 14, LIGHT_PURPLE),   # row 1
            (9, 15, PURPLE),          # row 2
            (8, 16, PURPLE),          # row 3: widest
            (8, 16, PURPLE),          # row 4
            (8, 16, BLUE),            # row 5
            (9, 15, BLUE),            # row 6
            (9, 15, DARK_PURPLE),     # row 7
            (10, 14, DARK_PURPLE),    # row 8: bottom
        ]

        for i, (x_start, x_end, color) in enumerate(gem_rows):
            for x in range(x_start, x_end):
                if x == x_start or x == x_end - 1:
                    draw_pixel(ctx, x, body_y + i, *OUTLINE)
                elif i == 0 or i == len(gem_rows) - 1:
                    draw_pixel(ctx, x, body_y + i, *OUTLINE)
                else:
                    draw_pixel(ctx, x, body_y + i, *color)

        # Sparkle/shine on body
        draw_pixel(ctx, 10, body_y + 2, *SPARKLE)
        draw_pixel(ctx, 11, body_y + 1, *SPARKLE)

        # Face — two big cute eyes
        eye_y = body_y + 3
        # Left eye
        draw_pixel(ctx, 10, eye_y, *EYE_WHITE)
        draw_pixel(ctx, 11, eye_y, *EYE_WHITE)
        draw_pixel(ctx, 10, eye_y + 1, *EYE_WHITE)
        draw_pixel(ctx, 11, eye_y + 1, *PUPIL)

        # Right eye
        draw_pixel(ctx, 13, eye_y, *EYE_WHITE)
        draw_pixel(ctx, 14, eye_y, *EYE_WHITE)
        draw_pixel(ctx, 13, eye_y + 1, *PUPIL)
        draw_pixel(ctx, 14, eye_y + 1, *EYE_WHITE)

        # Blush
        draw_pixel(ctx, 9, eye_y + 2, *BLUSH)
        draw_pixel(ctx, 15, eye_y + 2, *BLUSH)

        # Mouth (small smile)
        draw_pixel(ctx, 12, body_y + 6, *DARK_PURPLE)

        # Legs (little stubby legs)
        leg_y = body_y + 9
        phase = frame * (2 * math.pi / FRAMES)

        left_off = int(math.sin(phase) * 1.5)
        right_off = int(math.sin(phase + math.pi) * 1.5)

        # Left leg
        draw_pixel(ctx, 10 + left_off, leg_y, *FEET)
        draw_pixel(ctx, 10 + left_off, leg_y + 1, *FEET)
        draw_pixel(ctx, 9 + left_off, leg_y + 2, *OUTLINE)
        draw_pixel(ctx, 10 + left_off, leg_y + 2, *OUTLINE)

        # Right leg
        draw_pixel(ctx, 13 + right_off, leg_y, *FEET)
        draw_pixel(ctx, 13 + right_off, leg_y + 1, *FEET)
        draw_pixel(ctx, 13 + right_off, leg_y + 2, *OUTLINE)
        draw_pixel(ctx, 14 + right_off, leg_y + 2, *OUTLINE)

        # Floating sparkle particles (rotate around the character)
        sparkle_angle = frame * (2 * math.pi / FRAMES)
        for s in range(3):
            angle = sparkle_angle + s * (2 * math.pi / 3)
            sx = int(12 + math.cos(angle) * 9)
            sy = int(body_y + 4 + math.sin(angle) * 7)
            if 0 <= sx < SIZE // PIXEL and 0 <= sy < SIZE // PIXEL:
                alpha = 0.4 + 0.4 * math.sin(frame * math.pi / 4 + s)
                draw_pixel(ctx, sx, sy, 1.0, 1.0, 0.85, alpha)

        path = os.path.join(out_dir, f"gemini_walk_{frame + 1:02d}.png")
        surface.write_to_png(path)
        surface.finish()

    print(f"Generated {FRAMES} gemini frames in {out_dir}")


if __name__ == "__main__":
    base = os.path.join(os.path.dirname(__file__), "..", "assets", "sprites")
    generate_goose(os.path.join(base, "goose"))
    generate_gemini(os.path.join(base, "gemini"))
    print("Done! Pixel art sprites generated.")
