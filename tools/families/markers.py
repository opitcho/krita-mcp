# SPDX-License-Identifier: MIT
import math, random
from . import even, line, oval, rows

TITLE, MOTIF = "Markers", "A mug"
INTRO = "Five brushes for flat marker colour, where overlapping strokes stay visible. The same mug, coloured with each of them:"
W, H, COLUMNS = 700, 640, 5


def draw(name, s=56, d=14, p=.8, dark=.8, tilt=None, o=1, ink=.9, step=.72, passes=1, down=False):
    r = random.Random(3)
    m = s * .42
    inside = lambda x, y: 184 + m < x < 458 - m and 186 + m * .5 + 24 * math.sin(math.pi * (x - 170) / 300) < y < 512 + 16 * math.sin(math.pi * (x - 190) / 260) - m * .6
    body = [even(q, p, tilt) for q in rows(inside, (150, 150, 490, 550), s * step, 90, r, 1.5)]
    side = [even(q, dark, tilt) for q in rows(lambda x, y: inside(x, y) and x > 345 + 10 * math.sin(y / 60), (330, 170, 490, 550), s * step, 90, r, 2)]
    handle = [even([(462, 250), (530, 236), (566, 290), (548, 364), (448, 410)], p, tilt)]
    drink = [even(q, p, tilt) for q in rows(lambda x, y: ((x - 320) / (142 - m * .8)) ** 2 + ((y - 172) / max(6, 32 - m * .5)) ** 2 < 1, (180, 130, 460, 210), max(6, s * step * (.6 if down else .3)), 90 if down else 0, r)]
    shadow = [even([(200, 556 + i * s * .5), (420, 560 + i * s * .5), (620 - i * 40, 552 + i * s * .5)], p * .9, tilt) for i in range(2)]
    if down:
        shadow = [even([(x, 544), (x + 4, 562), (x, 580)], p, tilt) for x in range(220, 610, 34)]
    outline = [line(oval(320, 172, 150, 36), ink, ink, r, .5), line([(170, 176), (178, 300), (188, 430), (202, 508), (250, 530), (320, 536), (392, 530), (438, 508), (452, 430), (462, 300), (470, 176)], ink * .8, ink, r, .5),
               line([(466, 226), (530, 208), (594, 250), (600, 320), (560, 396), (448, 440)], ink * .8, ink, r, .5), line([(462, 278), (512, 264), (538, 296), (524, 344), (454, 380)], ink * .8, ink, r, .5)]
    steam = [line([(x, 110), (x - 14, 84), (x + 12, 58), (x - 4, 26)], ink * .5, ink * .8, r, .5) for x in (270, 324, 376)]
    return [("shadow", {"size": s, "color": "#c9c4d6", "opacity": o}, shadow), ("color", {"size": s, "color": "#3fa7a0", "opacity": o}, (handle + body) * passes),
            ("color", {"size": s, "color": "#247a80", "opacity": o * .75}, side * passes), ("color", {"size": max(8, s * .4), "color": "#6b3f2a", "opacity": o}, drink * passes),
            ("lines", {"size": d, "color": "#23222b"}, (outline + steam) * passes)]


BRUSHES = {
    "e) Marker Chisel Smooth": dict(
        how=dict(tilt=60, s=60, d=50, step=0.6, down=True), sheet=60,
        what="A flat, wide nib. Tilted to the side it gives broad strokes downwards and thin ones sideways. With an upright pen it gives a thin line.",
        sets="Tilt is the main control. At tilt 0 the line is about a tenth of `size`; at `tilt_x` 60 the nib is as wide as it gets, and the direction of the stroke decides how much of it shows. Pressure changes how dark the paint is, not the width.",
        mix="At tilt 0, as on this sheet, it leaves thin yellow lines that cover blue well. Layers get darker. It picks up no paint from below.",
        good="lettering, broad vertical bands", weak="broad strokes show fine cross lines"),
    "e) Marker Details": dict(
        how=dict(s=50, d=12), sheet=20,
        what="A smooth, solid line with a round, slightly soft edge.",
        sets="Pressure changes how dark the paint is and, a little, the width: pale at 0.2, solid at 0.9. Tilt does nothing.",
        mix="Covers well at pressure 0.6. Two layers are solid. It picks up no paint from below.",
        good="outlines and even fills with one brush", weak="no texture, no visible overlaps at high pressure"),
    "e) Marker Dry": dict(
        how=dict(tilt=60, s=50, d=11, step=0.62, p=0.9, dark=0.9, ink=1), sheet=35,
        what="A flat, see-through band with straight ends. Overlaps stay visible as darker stripes.",
        sets="Pressure changes how dark the paint is: nothing at 0.2, pale at 0.5, dark at 0.9. The width stays the same. On the sheet, tilt changes almost nothing.",
        mix="Covers little at pressure 0.6: the colour below shines through. Five layers of one colour are nearly solid. It picks up no paint from below.",
        good="coloured areas that look like felt pen", weak="invisible below pressure 0.3"),
    "e) Marker Medium (mypaint)": dict(
        how=dict(s=44, d=9, p=1, dark=1, ink=1, step=0.5, passes=3), sheet=20,
        what="A pale, see-through band with soft edges. It takes up colour from what lies below.",
        sets="Pressure changes nearly nothing. The paint stays pale even at `opacity` 1; the example paints every stroke three times. Tilt does nothing.",
        mix="Mixes: yellow over blue turns grey-green, and it carries blue a little way out of the blue area. Even five layers stay pale.",
        good="soft tints, colours that run into each other", weak="cannot make dark lines"),
    "e) Marker Plain (mypaint)": dict(
        how=dict(s=44, d=9, p=0.8, dark=0.8), sheet=36,
        what="A see-through band with straight ends and fine stripes across it.",
        sets="Pressure changes how dark the paint is: pale at 0.2, dark at 0.9. The width stays the same. Tilt does nothing.",
        mix="Covers about half at pressure 0.6. Layers get darker, five are nearly solid. It picks up no paint from below.",
        good="coloured areas with visible strokes", weak="curves show fine rays at large sizes"),
}
