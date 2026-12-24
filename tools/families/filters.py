# SPDX-License-Identifier: MIT
import math, random
from . import even, line, oval, rect, rows

TITLE, MOTIF = "Filters", "A flower in a meadow"
INTRO = "Two brushes that change the paint which is already there: one blurs, one sharpens. They work on their own layer only, so the paint and the filter strokes share a section. Both start from the same flower, painted a little soft:"
W, H, COLUMNS = 760, 620, 2


def draw(name, where="behind", s=60, p=1, times=1):
    r, cx, cy = random.Random(14), 380, 260
    paint = [rect(0, 0, W, H, "#7fa06a")]
    for i in range(210):
        x, y, t = r.uniform(-20, 780), r.uniform(60, 660), r.uniform(70, 190)
        paint.append(line([(x, y), (x + r.uniform(-14, 14), y - t * .5), (x + r.uniform(-40, 40), y - t)], .4, .9, r) | {"color": r.choice(["#5b8450", "#94b377", "#4a7148", "#a9c287", "#6f9560"]), "size": r.uniform(6, 16)})
    for i in range(26):
        x, y = r.uniform(0, 760), r.uniform(20, 600)
        paint.append(even([(x - 5, y), (x + 5, y + 2)], .9) | {"color": r.choice(["#f1e3a4", "#e7b7c2", "#ffffff"]), "size": r.uniform(12, 24)})
    paint.append(line([(382, 300), (372, 420), (392, 520), (380, 640)], .7, 1, r) | {"color": "#3c5f3a", "size": 16})
    for ring, reach, color in ((0, 178, "#d9d3ea"), (11, 160, "#ffffff")):
        for k in range(16):
            a = math.radians(k * 22.5 + ring)
            tip = (cx + reach * math.cos(a), cy + reach * .86 * math.sin(a))
            mid = (cx + reach * .55 * math.cos(a + .05), cy + reach * .47 * math.sin(a + .05))
            paint.append(line([(cx + 30 * math.cos(a), cy + 26 * math.sin(a)), mid, tip], .5, 1, r) | {"color": color, "size": 40})
            paint.append(line([(cx + 40 * math.cos(a), cy + 34 * math.sin(a)), mid], .3, .7, r) | {"color": "#a99cc9", "size": 6})
    paint.append(even([(cx - 4, cy), (cx + 4, cy)], 1) | {"color": "#c47a1c", "size": 74})
    for i in range(110):
        a, q = r.uniform(0, 6.283), 40 * math.sqrt(r.random())
        x, y = cx + q * math.cos(a), cy + q * .86 * math.sin(a)
        paint.append(even([(x, y), (x + 2, y + 2)], .9) | {"color": r.choice(["#f2b632", "#d98a1f", "#ffd766", "#b96d17"]), "size": 11})
    flower = lambda x, y, k=1: ((x - cx) / (190 * k)) ** 2 + ((y - cy) / (166 * k)) ** 2 < 1
    if where == "behind":
        test = lambda x, y: not flower(x, y, 1.13) and abs(x - 382) > 40 * (y > 380)
    else:
        test = lambda x, y: flower(x, y, .95)
    work = [even(q, p) for q in rows(test, (-20, -20, 780, 640), s * .5, 0, r) for _ in range(times)]
    return [("meadow", {"name": "b) Basic-5 Size"}, paint), ("meadow", {"size": s}, work)]


BRUSHES = {
    "x) Filter Blur": dict(
        how=dict(times=3), sheet=15,
        what="Blurs what lies under the stroke. It adds no paint.",
        sets="Pressure and `opacity` change how strongly the blurred picture replaces the sharp one. The blur itself is a few pixels wide at every size, so on the sheet it shows only as thin mixed lines where yellow meets blue. Several strokes over the same place blur more; the example has three.",
        mix="Mixes two colours only in a narrow strip along their edge. On flat colour nothing changes.",
        good="backgrounds, softer edges", weak="at the edge of the picture the paint gets a little see-through"),
    "x) Filter Sharpen": dict(
        how=dict(where='flower', p=0.8), sheet=15,
        what="Makes edges under the stroke harder: the light side gets lighter, the dark side darker. It adds no paint.",
        sets="Pressure and `opacity` change how strongly it works. The effect is a pixel or two wide at every size, so on the sheet it shows only as thin lines along the edges.",
        mix="Mixes nothing. On flat colour nothing changes.",
        good="a centre of attention, texture that looks too soft", weak="repeated strokes leave hard outlines"),
}
