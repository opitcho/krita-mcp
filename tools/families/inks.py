# SPDX-License-Identifier: MIT
import math, random
from . import line, oval

TITLE, MOTIF = "Inks", "A snail"
INTRO = "Seven brushes for ink lines: even pens, pens that swell with pressure, rough pens, and brushes. The same snail, drawn with each of them:"
W, H, COLUMNS = 800, 600, 4


def draw(name, s=5, p=.8, thin=.18, hatch=1, blot=1, step=9):
    r, cx, cy = random.Random(6), 330, 300
    R = lambda a: 168 * math.exp(-.0021 * a)                                   # a spiral, a in degrees from the opening
    at = lambda a, k=1: (cx + k * R(a) * 1.08 * math.cos(math.radians(38 - a)), cy + k * R(a) * math.sin(math.radians(38 - a)))
    P = lambda k: p * k
    lines = []
    for a in range(0, 1000, 250):
        lines.append(line([at(a + d) for d in range(0, 271, 18)], P(.35), P(1), r, .5))
    ribs = []
    for a in range(10, 560, 13):
        k = .985 - .42 * (R(a + 360) / R(a)) * 1.0
        q = R(a + 360) / R(a)
        ribs.append(line([at(a, .97), at(a + 4, .97 - (1 - q) * r.uniform(.25, .55))], P(.55), P(thin), r, .5))
    body = [line([(474, 402), (556, 374), (610, 320), (628, 268), (640, 230), (668, 214), (694, 226), (700, 262), (684, 316), (650, 376), (600, 420), (520, 440)], P(.35), P(1), r),
            line([(520, 440), (400, 446), (280, 444), (170, 446), (62, 462)], P(.3), P(.95), r),
            line([(62, 462), (120, 428), (190, 402), (226, 392)], P(.25), P(.8), r),
            line([(662, 214), (668, 170), (684, 128)], P(.45), P(.7), r), line([(688, 220), (706, 182), (734, 150)], P(.45), P(.7), r),
            line([(698, 252), (722, 258), (742, 272)], P(.4), P(.5), r), line([(676, 262), (684, 270), (696, 270)], P(.3), P(.6), r, .3)]
    eyes = [line(oval(x, y, 4, 4, n=8), P(.8), P(1), r, .3) for x, y in ((686, 122), (739, 145))]
    skin = []
    for i in range(int(56 * hatch)):
        t = i / (56 * hatch)
        x = 120 + 460 * t
        skin.append(line([(x, 440 - r.uniform(0, 3)), (x + 7, 428 - 8 * t), (x + 16, 418 - 16 * t - r.uniform(0, 12))], P(thin), P(.45), r, .5))
    for i in range(9):
        skin.append(line([(684 - i * 3, 288 + i * 14), (672 - i * 4, 292 + i * 14), (656 - i * 5, 290 + i * 14)], P(thin), P(.5), r, .4))
    ground = [line([(x, 470 + dy), (x + w * .5, 472 + dy), (x + w, 470 + dy)], P(.15), P(.8), r) for x, w, dy in ((40, 260, 2), (330, 220, 6), (590, 160, 0), (110, 330, 14), (480, 180, 16))]
    grass = [line([(x, 470), (x + l * .4, 470 - t * .6), (x + l, 470 - t)], P(.95), P(.1), r) for x, l, t in ((52, -18, 90), (66, 8, 120), (78, 30, 80), (740, -16, 70), (752, 10, 100))]
    for g in grass:
        n = len(g["points"])
        for i, q in enumerate(g["points"]):
            q[2] = round(P(.95) * (1 - i / n) + .05, 2)
    return [("shell", {"size": s, "color": "#1d1b22"}, lines + ribs), ("body", {"size": s, "color": "#1d1b22"}, body + eyes + skin), ("ground", {"size": s, "color": "#1d1b22"}, ground + grass)]


BRUSHES = {
    "d) Ink-1 Precision": dict(
        how=dict(s=3), sheet=3,
        what="A thin, even line.",
        sets="Pressure does nothing. At a third of its size, about one pixel, the line breaks up into dots. Large sizes have blurred edges. A setting makes fast strokes thinner; the sheet does not test it. Tilt does nothing.",
        mix="Covers completely. It picks up no paint from below.",
        good="technical lines, fine even hatching", weak="no swelling, no darker or lighter lines"),
    "d) Ink-2 Fineliner": dict(
        how=dict(s=5), sheet=5,
        what="An even line with round ends, like a felt pen.",
        sets="Pressure changes the width only a little. A setting makes fast strokes thinner; the sheet does not test it. Tilt does nothing.",
        mix="Covers completely, also thick paint. It picks up no paint from below.",
        good="outlines of one width, hatching", weak="nearly no swelling"),
    "d) Ink-3 Gpen": dict(
        how=dict(s=8, p=0.95), sheet=5,
        what="A smooth line that swells strongly with pressure.",
        sets="Pressure changes the width: a hairline at 0.2, the full width at 0.9. The line stays black. Tilt does nothing.",
        mix="Covers completely, also thick paint. It picks up no paint from below.",
        good="outlines that go from thin to thick", weak="below pressure 0.25 lines almost disappear"),
    "d) Ink-4 Pen Rough": dict(
        how=dict(s=9, p=0.95, thin=0.3), sheet=7,
        what="A line that swells with pressure and has a rough edge.",
        sets="Pressure changes the width evenly over the whole range. The rough edge shows best at larger sizes. Tilt does nothing.",
        mix="Covers completely. The rough edge stays visible in every layer. It picks up no paint from below.",
        good="lines that look like a nib on rough paper", weak="the roughness is lost below size 5"),
    "d) Ink-7 Brush Rough": dict(
        how=dict(s=17, p=0.75, thin=0.3), sheet=25,
        what="A black brush line that swells strongly. In a long stroke the paint runs dry and paper grain appears.",
        sets="Pressure changes the width: nearly nothing at 0.2, the full width at 0.9. The patch in the picture is one long stroke: its first quarter is solid, the rest is grainy. Tilt does nothing.",
        mix="Covers completely as long as the stroke is short. It picks up no paint from below.",
        good="bold outlines, brush lettering, long dry strokes", weak="pale at the end of light strokes"),
    "d) Ink-8 Sumi-e": dict(
        how=dict(s=26, p=0.8, thin=0.35), sheet=60,
        what="A line made of separate hairs. Light strokes are thin and solid, strong ones split into streaks and grain.",
        sets="Pressure spreads the hairs: one thin line at 0.2, several loose streaks at 0.9. `size` gives a much thinner line than the number says: size 60 at pressure 0.6 is roughly 15 pixels wide. Tilt does nothing.",
        mix="Covers where a hair touches; gaps between the hairs stay open. It picks up no paint from below.",
        good="expressive strokes, fur, dry grass", weak="outlines look fuzzy at medium pressure"),
    "d) Ink pen (mypaint)": dict(
        how=dict(s=5, p=0.7), sheet=5,
        what="An even black line that starts with a small blot.",
        sets="Pressure does nothing on the sheet. The blot at the start grows with the size. `opacity` makes the line paler. Tilt does nothing.",
        mix="Covers completely, also thick paint. It picks up no paint from below.",
        good="even lines with a drop of ink at the start", weak="short strokes are mostly blot"),
}
