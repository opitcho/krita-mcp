# SPDX-License-Identifier: MIT
import random
from . import even, fill, oval, rect

TITLE, MOTIF = "Shapes", "Three rows of silhouettes in mist"
INTRO = "Five brushes for quick silhouettes: one fills the shape that the stroke goes round, four scatter hard-edged shapes. The same three rows, far to near, with each of them:"
W, H, COLUMNS = 800, 560, 3
ROWS = (("far", "#a9b9c6", 300), ("middle", "#6f8799", 380), ("near", "#2f4256", 480))


def draw(name, s=(120, 170, 230), p=1, closed=False, lift=.12):
    r = random.Random(9)
    out = [("sky", None, [rect(0, 0, W, H, "#e9e4d8"), fill(oval(610, 130, 44, 44), "#f6cf8f", 6)])]
    for (layer, color, y), size in zip(ROWS, s):
        if closed:                                                        # one closed way round the whole row
            way, x = [(-20, H + 20), (-20, y - 10)], -20
            while x < W + 20:
                step = r.uniform(50, 130)
                way += [(x + step * r.uniform(.4, .6), y - r.uniform(40, 130)), (x + step, y - r.uniform(-14, 24))]
                x += step
            out.append((layer, {"color": color}, [even(way + [(x, H + 20)], p) | {"straight": True}]))
            continue
        up = size * lift
        strokes = [even([(x, y - up + r.uniform(-8, 8)) for x in range(-20, W + 60, 80)], p),
                   even([(x, y - up * 2.4 + r.uniform(-14, 14)) for x in range(40, 330, 60)], p), even([(x, y - up * 2.4 + r.uniform(-14, 14)) for x in range(520, 800, 60)], p)]
        out += [(layer, None, [rect(0, y, W, H - y, color)]), (layer, {"size": size, "color": color}, strokes)]
    return out


BRUSHES = {
    "t) Shapes Fill": dict(how=dict(closed=True), sheet=30, sized=False),
    "t) Shapes Mecha": dict(how=dict(), sheet=60),
    "t) Shapes Rounded": dict(how=dict(), sheet=60),
    "t) Shapes Spikes": dict(how=dict(), sheet=60),
    "t) Shapes Square": dict(how=dict(s=(50, 60, 75), lift=.3), sheet=60),
}
for b in BRUSHES.values():
    b.update(what="", sets="", mix="", good="", weak="")
