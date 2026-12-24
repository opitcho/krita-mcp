# SPDX-License-Identifier: MIT
from . import rect

TITLE, MOTIF = "Pixel art", "A potion bottle of 48 by 48 pixels, shown 14 times larger"
INTRO = "Three brushes that leave whole pixels without soft edges: single pixels, a hard round tip, and a pattern. The same bottle, 48 pixels high, with each of them. Points in the middle of a pixel, such as 10.5, hit exactly that pixel:"
W, H, COLUMNS, ZOOM = 48, 48, 3, 14

GLASS = [(17, 13, 14), (16, 14, 16), (15, 15, 18), (14, 16, 20), (13, 17, 22), (12, 18, 24), (11, 19, 26)] + [(10, y, 28) for y in range(20, 38)] + [(11, 38, 26), (12, 39, 24), (13, 40, 22), (15, 41, 18)]


def row(x, y, w, color, p=1):
    if w == 1:
        return {"points": [[x + .5, y + .5, p]], "color": color}
    return {"points": [[x + .5, y + .5, p], [x + w - .5, y + .5, p]], "straight": True, "color": color}


def draw(name, kind="line", s=1):
    paint = [rect(0, 0, 48, 48, "#efe9dc")]
    outline = []
    for (x, y, w), above in zip(GLASS, [None] + GLASS):
        outline += [row(x - 1, y, 1, "#2a2440"), row(x + w, y, 1, "#2a2440")]
    outline += [row(16, 42, 16, "#2a2440"), row(20, 5, 8, "#2a2440"), row(19, 6, 1, "#2a2440"), row(28, 6, 1, "#2a2440")]
    outline += [row(19, y, 1, "#2a2440") for y in range(7, 13)] + [row(28, y, 1, "#2a2440") for y in range(7, 13)]
    if kind == "line":
        body = [row(x, y, w, "#cfe3ea" if y < 24 else "#7a3fa0") for x, y, w in GLASS]
        body += [row(20, y, 8, "#b98250" if y < 10 else "#cfe3ea") for y in range(6, 13)]
        body += [row(10, 24, 28, "#a565c9"), row(x := 12, 27, 3, "#c79be0"), row(12, 28, 2, "#c79be0"), row(12, 29, 2, "#c79be0"), row(12, 30, 1, "#c79be0")]
        body += [row(30, y, min(8, x + w - 30), "#5a2b80") for x, y, w in GLASS if y > 25]
        body += [row(x, y, 1, "#e4c8f2") for x, y in ((22, 33), (26, 29), (19, 36), (24, 27))] + [row(14, y, 2, "#ffffff") for y in range(18, 23)]
        return [("paper", None, paint), ("bottle", {"size": 1}, body + outline)]
    if kind == "block":
        n = 5                                                             # rows of a five pixel tip
        wide = {y: (x, w) for x, y, w in GLASS}
        def across(y, a, b, color):
            return {"points": [[a + 2.5, y + .5, 1], [b - 2.5, y + .5, 1]], "straight": True, "color": color}
        body = [across(y, 20, 28, "#b98250") for y in (7, 8)] + [across(y, 20, 28, "#cfe3ea") for y in (11, 12)]
        body += [across(y, wide[y][0], wide[y][0] + wide[y][1], "#cfe3ea") for y in range(15, 24)]
        body += [across(y, wide[y][0], wide[y][0] + wide[y][1], "#7a3fa0") for y in range(26, 40)]
        body += [across(y, 29, wide[y][0] + wide[y][1], "#5a2b80") for y in range(28, 40)]
        body += [{"points": [[14, 29, 1]], "color": "#c79be0"}, {"points": [[15, 19, 1]], "color": "#ffffff", "size": 3}, {"points": [[23, 34, 1]], "color": "#c79be0", "size": 3}]
        return [("paper", None, paint), ("bottle", {"size": n}, body)]
    flat = [rect(x, y, w, 1, "#cfe3ea" if y < 24 else "#7a3fa0") for x, y, w in GLASS] + [rect(20, 6, 8, 4, "#b98250"), rect(20, 10, 8, 3, "#cfe3ea")]
    pattern = [{"points": [[x, y, 1] for x, y in way], "color": c, "size": k} for way, c, k in
               ((((33, 26), (33, 40)), "#3d1c5c", 8), (((28, 27), (28, 40)), "#5a2b80", 5), (((12, 25), (36, 25)), "#cfa3e6", 4), (((14, 38), (30, 40)), "#5a2b80", 5))]
    return [("paper", None, paint), ("flat", None, flat), ("pattern", {"size": 8}, pattern, {"inside": "flat"}),
            ("outline", {"name": "u) Pixel Art", "size": 1}, outline)]


BRUSHES = {
    "u) Pixel Art": dict(
        how=dict(kind='line'), sheet=4,
        what="Whole pixels of one colour, without soft edges.",
        sets="Pressure and tilt do nothing. At size 1 a stroke is one pixel wide. At larger sizes the tip is round, with stepped edges. `opacity` works.",
        mix="Covers completely. It picks up no paint from below.",
        good="outlines, single pixels, fills row by row", weak="large round areas have stepped edges"),
    "u) Pixel Art Fill": dict(
        how=dict(kind='block'), sheet=12,
        what="A hard, round tip without soft edges.",
        sets="Pressure changes the width: two pixels at 0.2, nearly the full size at 0.9. Tilt does nothing.",
        mix="Covers completely. It picks up no paint from below.",
        good="filling areas quickly", weak="corners get round: a size of 5 leaves them out"),
    "u) Pixel Art Dithering": dict(
        how=dict(kind='pattern'), sheet=12,
        what="A chessboard pattern: every second pixel is painted, the others stay as they are.",
        sets="Pressure changes the width, not the pattern. The pattern keeps its place on the canvas, so strokes fit together. Tilt does nothing.",
        mix="Two colours mix only for the eye. More layers change nothing, because they hit the same pixels. It picks up no paint from below.",
        good="steps between two colours in pixel art", weak="shows as flat grey when the picture is not enlarged"),
}
