# SPDX-License-Identifier: MIT
import math, random
from . import even, line, oval, rows

TITLE, MOTIF = "Basic", "Two cherries"
INTRO = "Eight brushes with a plain, round tip and no texture. They differ in what pressure changes: size, opacity, flow, or nothing. The same two cherries, painted with each of them:"
W, H, COLUMNS = 700, 700, 4


def draw(name, base=30, form=26, stem=13, p=(.9, .6, .8), soft=1):
    r, out = random.Random(5), []
    for cx, cy, q in ((245, 470, 118), (478, 500, 108)):
        inner = q - base * .42
        ball = [even(x, p[0]) | {"color": "#b3202c"} for x in rows(lambda x, y: math.hypot(x - cx, (y - cy) * 1.05) < inner, (cx - q, cy - q, cx + q, cy + q), base * .42, -20)]
        ball.append(even(oval(cx, cy, inner, inner / 1.05), p[0]) | {"color": "#b3202c"})
        out.append(("cherries", {"size": base}, ball))
        shade = [line(oval(cx, cy, q * k, q * k * .95, 10 + 12 * (1 - k), 128 - 14 * (1 - k), 8), p[1] * .35, p[1], r) | {"color": "#6d0f22", "opacity": .55} for k in (.84, .74, .64, .54)]
        light = [line(oval(cx, cy, q * k, q * k * .95, 196, 262, 6), p[1] * .3, p[1], r) | {"color": "#e8595a", "opacity": .5} for k in (.76, .64)]
        spark = [line([(cx - q * .46, cy - q * .36), (cx - q * .34, cy - q * .50), (cx - q * .18, cy - q * .57)], p[2] * .5, p[2], r, .3) | {"color": "#ffe9e4", "size": stem}]
        out.append(("cherries", {"size": form}, shade + light + spark))
    stems = [line([(248, 372), (268, 280), (318, 190), (392, 118)], p[2] * .45, p[2], r), line([(474, 408), (462, 300), (432, 200), (392, 118)], p[2] * .45, p[2], r),
             line([(384, 122), (394, 112), (408, 110)], p[2], p[2] * 1.05, r, .3) | {"size": stem * 1.6}]
    up = [(398, 122), (450, 84), (520, 72), (590, 92), (636, 136)]
    low = [(398, 122), (456, 146), (520, 166), (584, 162), (636, 136)]
    leaf = []
    for k in range(7):
        t = k / 6
        leaf.append(line([(a[0], a[1] * (1 - t) + b[1] * t) for a, b in zip(up, low)], p[0] * .4, p[0], r, .3))
    veins = [line([(402, 122), (470, 116), (550, 118), (630, 136)], p[2] * .35, p[2] * .8, r, .3)]
    veins += [line([(x, 118), (x + 24, 118 + d)], p[2] * .5, p[2] * .3, r, .3) for x in (455, 500, 545) for d in (-22, 26)]
    out += [("stem", {"size": stem, "color": "#5d6b2c"}, stems), ("leaf", {"size": base * .8, "color": "#4f8a3c"}, leaf), ("leaf", {"size": stem * .6, "color": "#2d5a2b"}, veins)]
    return out


BRUSHES = {
    "b) Airbrush Soft": dict(
        how=dict(base=70, form=70, stem=18, p=(1, 0.75, 1)), sheet=60,
        what="A soft, blurred line without any hard edge.",
        sets="Pressure changes how dark the paint is: pale at 0.2, nearly solid at 0.9. The visible line is much thinner than `size`, because the edge fades out over most of the tip. Tilt does nothing.",
        mix="Covers little: yellow over blue is a mist. Layers of one colour get darker, five are nearly solid in the middle. It picks up no paint from below.",
        good="soft shadows, glow, gradual changes of tone", weak="no sharp edge at any size"),
    "b) Basic-1": dict(
        how=dict(stem=8), sheet=40,
        what="A solid, even line with a hard round end.",
        sets="Pressure and tilt do nothing: every line is the same.",
        mix="Covers completely, also thick paint. It picks up no paint from below.",
        good="flat areas, clean even lines", weak="lines never swell or fade"),
    "b) Basic-2 Opacity": dict(
        how=dict(stem=8, p=(0.95, 0.6, 0.85)), sheet=40,
        what="An even line whose strength follows the pressure. The edge is hard.",
        sets="Pressure changes how see-through the paint is: pale at 0.2, nearly solid at 0.9. The width stays the same. Tilt does nothing.",
        mix="Covers partly at pressure 0.6: the colour below stays visible. Within one stroke the tone is even; a second stroke makes it darker, and five are solid. It picks up no paint from below.",
        good="glazes, flat shadows with an even tone", weak="overlaps of separate strokes stay visible"),
    "b) Basic-3 Flow": dict(
        how=dict(stem=8, p=(1, 0.7, 1)), sheet=40,
        what="A dark line with slightly soft ends. Overlaps build up quickly.",
        sets="Pressure changes how fast the paint builds up. From 0.5 the line is nearly solid. The width stays the same. Tilt does nothing.",
        mix="Covers well: yellow over blue stays yellow, with softer edges. It picks up no paint from below.",
        good="shading that builds up in one stroke, soft joins", weak="pale, even tones need a pressure below 0.3"),
    "b) Basic-4 Flow Opacity": dict(
        how=dict(stem=9, p=(1, 0.8, 1)), sheet=40,
        what="An even line that goes from very pale to dark with pressure.",
        sets="Pressure changes strength over the widest range of the basic brushes: barely visible at 0.2, dark at 0.9. The width stays the same. Tilt does nothing.",
        mix="Covers partly at pressure 0.6. Layers get darker, five are nearly solid. It picks up no paint from below.",
        good="soft form shadows, blending two colours in steps", weak="pale at medium pressure"),
    "b) Basic-5 Size": dict(
        how=dict(base=34, form=34, stem=15), sheet=40,
        what="A solid line that swells with pressure. The edge is hard.",
        sets="Pressure changes only the width: a hairline at 0.2, nearly the full size at 0.9. At 0.6 it has less than half of the full width. Tilt does nothing.",
        mix="Covers completely, also thick paint. It picks up no paint from below.",
        good="tapered lines, stems, clean shapes", weak="shading shows as separate stripes"),
    "b) Basic-5 Size Opacity": dict(
        how=dict(base=36, form=36, stem=15, p=(0.95, 0.7, 0.9)), sheet=40,
        what="A line that gets wider and darker with pressure.",
        sets="Pressure changes width and strength together: a thin pale line at 0.2, a wide solid one at 0.9. Tilt does nothing.",
        mix="Covers partly at pressure 0.6, fully at high pressure. Layers get darker. It picks up no paint from below.",
        good="painting with one brush: soft starts, strong middles", weak="no thin dark lines"),
    "b) Basic-6 Details": dict(
        how=dict(base=34, form=30, stem=14, p=(1, 0.7, 0.9)), sheet=7.5,
        what="A small, flat tip that turns with the stroke. Ends are cut off straight.",
        sets="Pressure changes width and strength: almost nothing at 0.2, dark at 0.9. Tilt does nothing.",
        mix="Covers partly at pressure 0.6. Layers get darker, five are solid. It picks up no paint from below.",
        good="small tapered details with straight ends", weak="the turned tip shows as steps on tight curves at large sizes"),
}
