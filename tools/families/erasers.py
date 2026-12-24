# SPDX-License-Identifier: MIT
import math, random
from . import even, fill, line, oval, rect, rows

TITLE, MOTIF = "Erasers", "Moonlight taken out of a dark layer"
INTRO = "Three brushes that remove paint instead of adding it. The color of the brush does not matter. The same dark layer, with the moon, the clouds and the light on the water taken out by each of them:"
W, H, COLUMNS = 700, 700, 3


def draw(name, s, p, soft=False):
    r = random.Random(4)
    dark = [rect(0, 0, W, H, "#27324a"), rect(0, 440, W, 260, "#1b2438")]
    disc = [even(q, p[1]) for q in rows(lambda x, y: math.hypot(x - 430, y - 190) < 72 - s[0] * .42, (340, 100, 520, 280), s[0] * .4)] + [even(oval(430, 190, 72 - s[0] * .42, 72 - s[0] * .42), p[1])]
    clouds = [line([(x, y), (x + w * .3, y - h), (x + w * .6, y - h * .3), (x + w, y)], p[0] * .3, p[0], r, 2)
              for x, y, w, h in ((40, 270, 330, 22), (90, 292, 280, 10), (470, 318, 200, 16), (430, 336, 250, 8), (20, 130, 210, 16), (60, 150, 160, 8))]
    water = []
    for i in range(40):
        y = 452 + i * 6.1
        w = 24 + i * 3.1 * r.uniform(.5, 1.2)
        x = 430 + r.uniform(-1, 1) * (12 + i * 1.7)
        water.append(line([(x - w / 2, y), (x, y + r.uniform(-1.5, 1.5)), (x + w / 2, y)], p[2] * .3, p[2] * r.uniform(.6, 1), r, .5))
    return [("night", None, dark), ("night", {"size": s[0]}, disc), ("night", {"size": s[1], "opacity": .7}, clouds), ("night", {"size": s[2]}, water)]


BRUSHES = {
    "a) Eraser Circle": dict(
        how=dict(s=(30, 22, 9), p=(.6, .9, .75)), sheet=50,
        what="A round, hard-edged hole. Removes everything it touches.",
        sets="Pressure changes the width, not how much is removed. `opacity` below 1 leaves a part of the paint. Tilt does nothing.",
        mix="It removes every colour in the same way, thick paint too, down to the empty layer.",
        good="clean edges, highlights with a clear shape", weak="no soft transition"),
    "a) Eraser Small": dict(
        how=dict(s=(25, 20, 8), p=(.7, 1, .8)), sheet=25,
        what="A square, hard-edged hole. Corners stay visible: the moon in the picture is not quite round.",
        sets="Pressure changes the width, not how much is removed. `opacity` below 1 leaves a part of the paint. Tilt does nothing.",
        mix="It removes every colour in the same way, thick paint too, down to the empty layer.",
        good="straight cuts, small corrections", weak="curves and large sizes show the square tip"),
    "a) Eraser Soft": dict(
        how=dict(s=(50, 46, 14), p=(.7, 1, .85)), sheet=60,
        what="A round hole with a blurred edge. Light pressure removes only a part of the paint.",
        sets="Pressure changes how much is removed, and the width a little. At pressure 0.6 about a third of the paint is left. Tilt does nothing.",
        mix="It thins every colour in the same way. One stroke at pressure 0.6 does not go down to the empty layer.",
        good="mist, glow, soft light", weak="no sharp edge at any size"),
}
