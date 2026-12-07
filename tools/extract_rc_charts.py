"""Read RangeConverter chart images into per-hand action frequencies.

Each image holds up to five 13x13 hand grids. A cell is orange (raise),
green (call) or blue (fold); a mixed hand is split left to right in
proportion to its frequencies. Under each grid is a footer bar with the
overall frequency of each action, which is used as a checksum elsewhere.

Usage: python3 -I extract_rc_charts.py LAYOUT.png IMAGE.png [IMAGE.png ...] > charts.json
LAYOUT.png is any chart image with five fully coloured grids (the grid
positions are read from it; every chart image in the PDF shares them).
Also writes IMAGE.strips.png: the title and footer of every grid, stacked,
so the titles and footer numbers can be read by eye.
"""
import json
import sys

import numpy as np
from PIL import Image

RANKS = "AKQJT98765432"


def classify(rgb):
    """Per-pixel class: 0 background/text, 1 raise (orange), 2 call (green), 3 fold (blue)."""
    a = rgb.astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn
    sat = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    hue = np.zeros_like(mx)
    m = d > 1e-6
    rm, gm, bm = m & (mx == r), m & (mx == g) & (mx != r), m & (mx == b) & (mx != r) & (mx != g)
    hue[rm] = (60 * ((g - b) / np.maximum(d, 1e-6)) % 360)[rm]
    hue[gm] = (60 * ((b - r) / np.maximum(d, 1e-6)) + 120)[gm]
    hue[bm] = (60 * ((r - g) / np.maximum(d, 1e-6)) + 240)[bm]
    out = np.zeros(mx.shape, np.uint8)
    cell = (mx > 0.40) & (sat > 0.45)
    out[cell & (hue >= 15) & (hue < 42)] = 1  # the yellow titles sit near hue 47
    out[cell & (hue >= 120) & (hue < 178)] = 2
    out[cell & (hue >= 178) & (hue < 225)] = 3
    return out


def spans(profile, thresh, min_len, join=6):
    """Stretches where the profile is above thresh, joining gaps under `join` px."""
    out, start, last = [], None, None
    for i, v in enumerate(profile):
        if v > thresh:
            if start is None:
                start = i
            elif i - last > join:
                out.append((start, last + 1))
                start = i
            last = i
    if start is not None:
        out.append((start, last + 1))
    return [r for r in out if r[1] - r[0] >= min_len]


def split13(span):
    a, b = span
    step = (b - a) / 13.0
    return [(a + i * step, a + (i + 1) * step) for i in range(13)]


def layout(path):
    """Grid geometry of an image whose charts are fully coloured: a list of
    (grid rows span, footer span, [chart column spans]) per block of charts."""
    cls = classify(np.asarray(Image.open(path).convert("RGB")))
    mask = cls > 0
    W = mask.shape[1]
    # Each block of charts is one tall band (the 13 cell rows, 1px apart)
    # followed by a short band (the footer bars).
    bands = spans(mask.sum(1), W * 0.02, 20)
    out = []
    for n, r in enumerate(bands):
        if r[1] - r[0] > 400:
            footer = bands[n + 1]
            assert 30 < footer[1] - footer[0] < 70, (path, bands)
            out.append((r, footer, spans(mask[r[0]:r[1]].sum(0), (r[1] - r[0]) * 0.3, 400)))
    return out


def extract(path, geom):
    """Read every chart in `path`, using the grid geometry `geom` (all the
    PDF's chart images share one layout). Per hand: the share of each action
    among the coloured part of the cell, and `weight`, how much of the cell is
    coloured at all. The facing-a-3-bet charts leave a cell dark when the hand
    was never opened, so weight 0 means the spot does not arise."""
    img = Image.open(path).convert("RGB")
    cls = classify(np.asarray(img))
    charts = []
    strips = []
    for b, (grid, footer, chart_spans) in enumerate(geom):
        y0 = grid[0]
        rows = split13(grid)
        for k, cspan in enumerate(chart_spans):
            fx0, fx1 = cspan
            fcls = cls[(footer[0] + footer[1]) // 2, fx0:fx1]
            if (fcls > 0).sum() < 0.5 * (fx1 - fx0):
                continue  # no chart in this slot
            cols = split13(cspan)
            hands = {}
            for i, (ya, yb) in enumerate(rows):
                for j, (xa, xb) in enumerate(cols):
                    cell = cls[int(round(ya)) + 2:int(round(yb)) - 2, int(round(xa)) + 2:int(round(xb)) - 2]
                    # Majority class of each pixel column, so label text does not skew the split.
                    counts = np.stack([(cell == c).sum(0) for c in (1, 2, 3)])
                    col_cls = counts.argmax(0)
                    valid = counts.sum(0) >= 3
                    n = int(valid.sum())
                    weight = float((cell > 0).sum()) / cell.size
                    key = RANKS[i] * 2 if i == j else (RANKS[i] + RANKS[j] + "s" if i < j else RANKS[j] + RANKS[i] + "o")
                    if n < 0.5 * cell.shape[1] or weight < 0.04:
                        hands[key] = {"raise": 0.0, "call": 0.0, "fold": 0.0, "weight": 0.0}
                        continue
                    fr = [float(((col_cls == c) & valid).sum()) / n for c in (0, 1, 2)]
                    hands[key] = {"raise": round(fr[0], 3), "call": round(fr[1], 3), "fold": round(fr[2], 3), "weight": round(weight, 3)}
            bar = {name: float((fcls == c).sum()) / max(1, (fcls > 0).sum()) for name, c in (("raise", 1), ("call", 2), ("fold", 3))}
            charts.append({"image": path.split("/")[-1], "block": b, "index": k, "hands": hands, "footer_bar": bar})
            strips.append(img.crop((fx0, max(0, y0 - 44), fx1, y0)))
            strips.append(img.crop((fx0, footer[0], fx1, footer[1])))
    sw = max(s.width for s in strips)
    sheet = Image.new("RGB", (sw, sum(s.height for s in strips)), (0, 0, 0))
    y = 0
    for s in strips:
        sheet.paste(s, (0, y))
        y += s.height
    sheet.save(path.rsplit(".", 1)[0] + ".strips.png")
    return charts


if __name__ == "__main__":
    # First argument: an image with five fully coloured charts, used for layout only.
    geom = layout(sys.argv[1])
    out = []
    for p in sys.argv[2:]:
        out.extend(extract(p, geom))
    json.dump(out, sys.stdout)
