# SPDX-License-Identifier: MIT
import math, random

TITLE, MOTIF = "Oil", "Two lemons on a blue cloth"
INTRO = "One brush with its own engine. It does not come with Krita: the krita-mcp plugin adds it. The paint has thickness and stays wet:"
W, H, COLUMNS = 900, 640, 1


def draw(name, s=60):
    r = random.Random(4)
    press = lambda n: [min(1, .55 + .35 * math.sin(math.pi * (i + .6) / n)) for i in range(n)]

    def stroke(points, size, color):
        points = [[round(x, 1), round(y, 1), round(p, 2)] for (x, y), p in zip(points, press(len(points)))]
        return {"points": points, "size": round(size * r.uniform(.85, 1.15), 1), "color": color}
    wall, cloth = [], []
    for x, y in sorted(((x, y) for y in range(0, 390, 40) for x in range(-60, 920, 105)), key=lambda _: r.random()):
        x, a, l = x + r.uniform(-50, 50), r.uniform(-1.3, .5), r.uniform(120, 230)
        wall.append(stroke([(x + l * t * math.cos(a), y + r.uniform(-14, 14) + l * t * math.sin(a) + 14 * math.sin(3 * t)) for t in (0, .25, .5, .75, 1)], s * 1.2, r.choice(("#8d8a6a", "#7d8468", "#a09468", "#94906f"))))
    for x, y in sorted(((x, y) for y in range(385, 680, 34) for x in range(-90, 900, 120)), key=lambda _: r.random()):
        x, l = x + r.uniform(-50, 50), r.uniform(170, 280)
        cloth.append(stroke([(x + l * t, y + r.uniform(-10, 10) + 16 * math.sin(2.6 * t + x)) for t in (0, .25, .5, .75, 1)], s, r.choice(("#2f4f86", "#3b5f9a", "#27406f", "#4a70a8"))))
    shadow = [stroke([(cx + d - 20, cy + k * 15), (cx + d + 70, cy + 4 + k * 15), (cx + d + 170 - 20 * k, cy + 2 + k * 14)], s * .6, "#1c2a4c") for cx, cy, d in ((300, 474, 0), (540, 522, 30)) for k in range(3)]

    def lemon(cx, cy, rx, ry, tilt):
        out, place = [], lambda x, y: (cx + x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt))
        shades = ("#7a5c1a", "#a87c1c", "#cf9c1e", "#e8bb25", "#f4d244")
        for turn in range(2):                                   # first the whole fruit, then broken strokes on the wet paint
            rows = [k / 4 for k in range(-4, 5)] if turn == 0 else [r.uniform(-.95, .95) for _ in range(26)]
            for v in rows:                                      # from tip to tip, as the skin is curved
                a, b = (-1.0, 1.0) if turn == 0 else sorted((r.uniform(-1, .3), r.uniform(-.3, 1)))
                if b - a < .5:
                    a, b = a - .25, b + .25
                u = [max(-.97, min(.97, a + (b - a) * i / 6)) for i in range(7)]
                points = [place(rx * .93 * x, ry * .8 * v * math.sqrt(1 - x * x)) for x in u]
                light = 2.1 - 1.7 * v - .9 * (a + b) / 2 + r.uniform(-.5, .5)
                out.append(stroke(points, s * (.55 if turn == 0 else .36), shades[min(4, max(0, round(light)))]))
        for way in (1, -1):
            x = way * rx * .98
            out.append(stroke([(cx + (x + way * q) * math.cos(tilt), cy + (x + way * q) * math.sin(tilt)) for q in (-24, 0, 20)], s * .42, "#d9a81f" if way < 0 else "#a87c1c"))
        return out
    lemons = lemon(330, 400, 128, 88, -.25) + lemon(580, 445, 122, 84, .35)
    shine = [stroke([(268, 372), (288, 354), (316, 342)], s * .38, "#fdf1a8"), stroke([(540, 392), (560, 386), (584, 390)], s * .36, "#fdf1a8")]
    look = {"size": s, "color": "#8d8a6a"}
    return [("wall", look, wall), ("cloth", look, cloth + shadow), ("lemons", look, lemons + shine)]


BRUSHES = {
    "o) Oil": dict(
        how=dict(s=60), sheet=30,
        what="A thick stroke with bristle marks, raised edges and a ragged end. Its paint runs out along the stroke.",
        sets="Pressure decides how many bristles touch: a light stroke splits into lines earlier. The width follows `size` only, unless the stroke has `taper`. At a size of 10 pixels the stroke is a plain line that gets thinner. Tilt does nothing. `opacity` below 1 makes a thin film without ridges. `taper`, `round`, `grain` and `colors` are explained in [SKILL.md](../../SKILL.md#oil-paint).",
        mix="Paint that is still wet is dragged along in streaks, and the two colours stay side by side. More layers of one colour get thicker, not darker. Paint that other brushes left counts as dry.",
        good="thick paint, visible strokes, wet colours next to each other", weak="no swirls, no fine lines"),
}
