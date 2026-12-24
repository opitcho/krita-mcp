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
    "h) Chalk Details": dict(
        how=dict(s=40, d=16), sheet=60,
        what="A dark line with a dry, streaky edge that swells with pressure.",
        sets="Pressure changes width and strength: nothing visible at 0.2, dark at 0.9. Tilt does nothing.",
        mix="Covers well at pressure 0.6. Two layers are nearly solid. It picks up no paint from below.",
        good="lines from thin to thick, sharp highlights", weak="needs a pressure above 0.3"),
    "h) Chalk Grainy": dict(
        how=dict(s=46, d=16, tone=0.6, ink=0.9), sheet=60,
        what="A broad band with fine scratches along the stroke.",
        sets="Pressure changes how dark it is: barely visible at 0.2, nearly solid at 0.9. The width stays the same. Large sizes show more scratches. Tilt does nothing.",
        mix="Covers partly: the colour below shows between the scratches. Five layers are nearly solid. It picks up no paint from below.",
        good="broad tone, side of the chalk", weak="lines are heavy and do not taper"),
    "h) Chalk Soft": dict(
        how=dict(s=50, d=16, tone=0.5), sheet=60,
        what="A dark, dotted line with the weave of the paper in it.",
        sets="Pressure decides how much paper stays open: a few dots at 0.2, solid at 0.9. The width stays the same. Tilt does nothing.",
        mix="Covers well, with open dots at the edges. Five layers are solid. It picks up no paint from below.",
        good="chalk on rough paper, visible weave", weak="no smooth tone and no fine lines"),
    "h) Charcoal Pencil Medium": dict(
        how=dict(s=22, d=12, tone=0.7, ink=0.9, gap=7), sheet=12,
        what="A grey, grainy line that gets black with pressure.",
        sets="Pressure changes strength and, a little, the width: pale at 0.2, speckled grey at 0.5, black at 0.9. Tilt does nothing.",
        mix="Covers partly: yellow over blue stays speckled. Layers get darker, five are nearly solid. It picks up no paint from below.",
        good="outlines and soft shadows with one brush", weak="broken lines at medium pressure"),
    "h) Charcoal Pencil Thin": dict(
        how=dict(s=10, d=6, tone=0.85, ink=1, light=1, gap=4), sheet=6,
        what="A thin version of the charcoal pencil, with coarse speckles for its size.",
        sets="Pressure changes strength and, a little, the width: pale at 0.2, broken grey at 0.5, black at 0.9. Tilt does nothing.",
        mix="Covers partly, with gaps. Layers get darker. It picks up no paint from below.",
        good="fine lines, hatching", weak="broken lines below pressure 0.6"),
    "h) Charcoal pencil large": dict(
        how=dict(s=34, d=13, tone=0.6, ink=0.9), sheet=32,
        what="A soft grey line with fine grain that gets black with pressure.",
        sets="Pressure changes strength and, a little, the width: hardly visible at 0.2, grey at 0.5, black at 0.9. Tilt does nothing.",
        mix="Covers partly and evenly. Layers get darker, five are nearly solid. It picks up no paint from below.",
        good="soft shading over larger areas", weak="pale at medium pressure"),
}
