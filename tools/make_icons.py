#!/usr/bin/env python3
"""Draws the site icons as pixel art and writes them to the repo root.

    python3 tools/make_icons.py

favicon.png           96x96, a 16x16 grid at 6x (scales cleanly to 16, 32, 48)
apple-touch-icon.png  180x180, the same mark on a full-bleed tile (iOS rounds it)

The link preview image, preview.png, is a screenshot of tools/preview.html;
see the note at the top of that file.
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TILE, EDGE, MARK = "#151c30", "#2c3859", "#ffd23f"

# A spade on a 14x14 grid.
SPADE = [
    "......xx......",
    ".....xxxx.....",
    "....xxxxxx....",
    "...xxxxxxxx...",
    "..xxxxxxxxxx..",
    ".xxxxxxxxxxxx.",
    "xxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxx",
    "xxxxxxxxxxxxxx",
    ".xxxx.xx.xxxx.",
    "..xx..xx..xx..",
    ".....xxxx.....",
    "....xxxxxx....",
]


def rgba(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def mark(grid, pad, rounded):
    """A grid x grid image: tile, optional rim with cut corners, spade in the middle."""
    img = Image.new("RGBA", (grid, grid), TILE)
    px = img.load()
    if rounded:
        for i in range(grid):
            for j in (0, grid - 1):
                px[i, j] = px[j, i] = rgba(EDGE)
        for x, y in ((0, 0), (grid - 1, 0), (0, grid - 1), (grid - 1, grid - 1)):
            px[x, y] = (0, 0, 0, 0)
    for y, row in enumerate(SPADE):
        for x, c in enumerate(row):
            if c == "x":
                px[pad + x, pad + y] = rgba(MARK)
    return img


def main():
    mark(16, 1, True).resize((96, 96), Image.NEAREST).save(ROOT / "favicon.png")
    mark(18, 2, False).resize((180, 180), Image.NEAREST).convert("RGB").save(ROOT / "apple-touch-icon.png")
    print("wrote favicon.png and apple-touch-icon.png")


if __name__ == "__main__":
    main()
