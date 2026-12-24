# SPDX-License-Identifier: MIT
import math, random
from . import even, line, oval, rect

TITLE, MOTIF = "Chalk and charcoal", "A pumpkin on brown paper"
INTRO = "Six dry, grainy brushes. The same pumpkin with each of them, dark strokes for the shadow and light ones for the highlight, on a brown layer:"
W, H, COLUMNS = 760, 620, 3


def draw(name, s=30, d=10, tone=.5, ink=.8, light=.7, gap=10):
    r, cx, cy = random.Random(8), 360, 370
    rib = lambda k, a: (cx + k * 235 * math.sin(math.radians(a)), cy - 150 * math.cos(math.radians(a)) + 22 * (1 - abs(k)) * (1 if a < 90 else 0) * math.cos(math.radians(a)))
    lines = [line([rib(k, a) for a in range(4, 177, 14)], ink * .35, ink, r) for k in (-1, -.62, -.22, .2, .6, 1)]
    stalk = [line([(350, 240), (338, 190), (306, 146), (282, 140)], ink * .6, ink, r), line([(386, 240), (372, 184), (340, 128), (300, 108), (282, 140)], ink * .6, ink, r),
             line([(366, 236), (354, 186), (322, 136)], ink * .3, ink * .7, r)]
    lines += [line([(372, 214), (430, 190), (470, 204), (468, 232), (440, 234), (446, 206), (510, 176), (560, 186)], ink * .3, ink * .7, r)]
    shade = []
    for a0, a1, reach in ((-.62, -1, .4), (-.22, -.62, .55), (.2, -.22, .5), (.6, .2, .8), (1, .6, 1)):          # each rib is dark along its right edge
        k = 0
        while k < 1:
            q = a0 + (a1 - a0) * k * .55
            shade.append(line([rib(q, a) for a in range(26, 165, 17)], tone * .15, tone * reach * (1 - k * .8), r, 2))
            k += gap / 48
    ground = [line([(x, 524 + y), (x + w / 2, 530 + y), (x + w, 522 + y)], tone * .2, tone * 1.25, r, 2) for x, w, y in ((210, 420, 0), (290, 380, 10), (350, 330, 18), (260, 300, 5), (400, 300, 12))]
    shine = [line([rib(k, a) for a in range(a0, a1, 9)], light * .25, light, r, 2) for k, a0, a1 in ((-.86, 38, 100), (-.80, 46, 90), (-.45, 26, 96), (-.40, 34, 80), (-.05, 24, 82), (.38, 28, 72))]
    return [("paper", None, [rect(0, 0, W, H, "#b99b78")]), ("shading", {"size": s, "color": "#3a2a26"}, ground + shade), ("light", {"size": s * .7, "color": "#fbeed8"}, shine), ("lines", {"size": d, "color": "#2c2020"}, lines + stalk)]


BRUSHES = {
    "h) Chalk Details": dict(how=dict(s=40, d=16), sheet=60),
    "h) Chalk Grainy": dict(how=dict(s=46, d=16, tone=.6, ink=.9), sheet=60),
    "h) Chalk Soft": dict(how=dict(s=50, d=16, tone=.5), sheet=60),
    "h) Charcoal Pencil Medium": dict(how=dict(s=22, d=12, tone=.7, ink=.9, gap=7), sheet=12),
    "h) Charcoal Pencil Thin": dict(how=dict(s=10, d=6, tone=.85, ink=1, light=1, gap=4), sheet=6),
    "h) Charcoal pencil large": dict(how=dict(s=34, d=13, tone=.6, ink=.9), sheet=32),
}
for b in BRUSHES.values():
    b.update(what="", sets="", mix="", good="", weak="")
