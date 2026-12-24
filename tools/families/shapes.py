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
    "t) Shapes Fill": dict(
        how=dict(closed=True), sheet=30, sized=False,
        what="Fills the shape that the stroke goes round, in one solid colour. It joins the last point to the first.",
        sets="Pressure, size and tilt do nothing. A straight stroke leaves nothing, because it goes round nothing. Where a stroke crosses itself, parts can stay empty.",
        mix="Covers completely. It picks up no paint from below.",
        good="flat silhouettes with sharp corners", weak="no line and no texture"),
    "t) Shapes Mecha": dict(
        how=dict(), sheet=60,
        what="Scatters outlines of machine parts: rings, plates, pipes.",
        sets="Pressure changes size and strength: pale and small at 0.2, black at 0.9. The parts and their directions are random. Below size 60 single parts cannot be recognised; the example uses 120 to 230. Tilt does nothing.",
        mix="Covers only where a part lies. Five layers grow together into a nearly solid band. It picks up no paint from below.",
        good="the skyline of a factory, machines in the distance", weak="many holes, no solid area"),
    "t) Shapes Rounded": dict(
        how=dict(), sheet=60,
        what="Scatters solid, bent shapes with round corners.",
        sets="Pressure changes size and strength: pale and small at 0.2, black at 0.9. Shapes and directions are random. The example uses sizes 120 to 230. Tilt does nothing.",
        mix="Covers only where a shape lies. Five layers are nearly solid. It picks up no paint from below.",
        good="bushes, rocks, creatures as silhouettes", weak="edges cannot be planned"),
    "t) Shapes Spikes": dict(
        how=dict(), sheet=60,
        what="Scatters hooks, claws and thorns with sharp points.",
        sets="Pressure changes size and strength: pale and small at 0.2, black at 0.9. Shapes and directions are random. The example uses sizes 120 to 230. Tilt does nothing.",
        mix="Covers little: wide gaps stay between the shapes. It picks up no paint from below.",
        good="thorns, roots, strange plants", weak="the loosest of the four, needs several layers"),
    "t) Shapes Square": dict(
        how=dict(s=(50, 60, 75), lift=0.3), sheet=60,
        what="Scatters see-through rectangles that follow the stroke.",
        sets="Pressure changes how far they scatter and how dark they are: a tidy pale band at 0.2, loose dark blocks at 0.9. Tilt does nothing.",
        mix="Covers partly. Layers get darker, five are nearly solid with loose edges. It picks up no paint from below.",
        good="walls, houses far away, blocky backgrounds", weak="no clean edge"),
}
