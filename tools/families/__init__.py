# SPDX-License-Identifier: MIT
"""The examples and texts of the brush cards, one module for each family. Painted by tools/make_family.py."""
import math, random


def line(points, low, high, rng=None, wobble=0.8, tilt=None):
    """A stroke that starts and ends lighter than its middle, as a hand does it."""
    rng, n = rng or random.Random(1), len(points) - 1
    out = []
    for i, (x, y) in enumerate(points):
        p = low + (high - low) * math.sin(math.pi * (i + 0.35) / (n + 0.7))
        out.append([round(x + rng.uniform(-wobble, wobble), 1), round(y + rng.uniform(-wobble, wobble), 1), round(min(1, max(0, p)), 2), *([tilt, 0] if tilt is not None else [])])
    return {"points": out}


def even(points, pressure, tilt=None):
    """A stroke with the same pressure everywhere, or from pressure[0] to pressure[1]."""
    a, b = pressure if isinstance(pressure, tuple) else (pressure, pressure)
    n = max(1, len(points) - 1)
    return {"points": [[round(x, 1), round(y, 1), round(min(1, max(0, a + (b - a) * i / n)), 2), *([tilt, 0] if tilt is not None else [])] for i, (x, y) in enumerate(points)]}


def oval(cx, cy, rx, ry, start=0, end=360, n=24):
    return [(cx + rx * math.cos(math.radians(start + (end - start) * i / n)), cy + ry * math.sin(math.radians(start + (end - start) * i / n))) for i in range(n + 1)]


def fill(points, color, soften=0, opacity=1):
    return {"points": [[round(x, 1), round(y, 1)] for x, y in points], "fill": color, "soften": soften, "opacity": opacity}


def rect(x, y, w, h, color):
    return {"points": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]], "straight": True, "fill": color}


def rows(inside, box, step, angle=0, rng=None, shake=0):
    """Parallel lines through a shape: inside(x, y) says what belongs to it. Returns lists of points."""
    rng = rng or random.Random(2)
    x0, y0, x1, y1 = box
    a, cx, cy, r = math.radians(angle), (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) / 2
    out, v = [], -r
    while v <= r:
        run, u = [], -r
        while u <= r:
            x, y = cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a)
            if inside(x, y):
                run.append((x + rng.uniform(-shake, shake), y + rng.uniform(-shake, shake)))
            elif len(run) > 1:
                out.append(run); run = []
            else:
                run = []
            u += 8
        if len(run) > 1:
            out.append(run)
        v += step
    return [[p for i, p in enumerate(r) if i % 4 == 0 or i == len(r) - 1] for r in out]
