#!/usr/bin/env python3
"""Draws the site icons as pixel art and writes them to the repo root.

    python3 tools/make_icons.py

favicon.png           96x96, a 16x16 grid at 6x (scales cleanly to 16, 32, 48)
apple-touch-icon.png  180x180, the same card with no outline (iOS rounds it)

The link preview image, preview.png, is a screenshot of tools/preview.html;
see the note at the top of that file.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CARD, LINE, RED = "#f4f1e8", "#05070d", "#e0304e"

# The ace of hearts: an A in the corner and one heart, both on the 16x16 grid.
ACE = [".xx.", "x..x", "xxxx", "x..x", "x..x"]
HEART = [".xx..xx.", "xxxxxxxx", "xxxxxxxx", "xxxxxxxx", ".xxxxxx.", "..xxxx..", "...xx..."]
PIPS = ((ACE, 2, 2), (HEART, 6, 7))


def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def card(grid, outline):
    """A grid x grid card face that fills the icon, pips centred on it."""
    img = Image.new("RGBA", (grid, grid), CARD)
    px = img.load()
    if outline:
        for i in range(grid):
            for j in (0, grid - 1):
                px[i, j] = px[j, i] = rgba(LINE)
        for x, y in ((0, 0), (grid - 1, 0), (0, grid - 1), (grid - 1, grid - 1)):
            px[x, y] = (0, 0, 0, 0)
    pad = (grid - 16) // 2
    for rows, x0, y0 in PIPS:
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == "x":
                    px[pad + x0 + x, pad + y0 + y] = rgba(RED)
    return img


def main():
    card(16, True).resize((96, 96), Image.NEAREST).save(ROOT / "favicon.png")
    card(18, False).resize((180, 180), Image.NEAREST).convert("RGB").save(ROOT / "apple-touch-icon.png")
    print("wrote favicon.png and apple-touch-icon.png")


if __name__ == "__main__":
    main()
