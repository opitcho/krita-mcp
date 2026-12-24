# SPDX-License-Identifier: MIT
import math, random
from . import even, fill, line, oval, rows

TITLE, MOTIF = "Textures", "A ball, shaded with strokes that stay inside it, and one open stroke below"
INTRO = "Sixteen brushes that repeat a texture: screentones, surfaces and scattered marks. The same ball, shaded with each of them, and one stroke on plain paper:"
W, H, COLUMNS = 600, 700, 4
CX, CY, Q = 300, 260, 205


def draw(name, s=110, p=.7, dark="#2c2f45", light="#f7ecd2", o=.8, lit=True, low=None, base="#c08457", step=.55, tilt=None, below=None):
    r = random.Random(12)
    ball = lambda x, y: math.hypot(x - CX, y - CY) < Q - 6
    shade = lambda x, y: ball(x, y) and (x - CX) * .62 + (y - CY) * .78 > -10
    core = lambda x, y: ball(x, y) and (x - CX) * .62 + (y - CY) * .78 > 95
    glow = lambda x, y: math.hypot(x - CX + 78, y - CY + 88) < 78
    box = (CX - Q, CY - Q, CX + Q, CY + Q)
    inside = [[round(x, 1), round(y, 1)] for x, y in oval(CX, CY, Q, Q, n=60)]
    strokes = [even(q, p * .75, tilt) for q in rows(shade, box, s * step, -38, r, 3)] + [even(q, p, tilt) for q in rows(core, box, s * step, -38, r, 3)]
    out = [("shadow", None, [fill(oval(330, 478, 190, 26), "#8d8494", 16, .55)]), ("ball", None, [fill(oval(CX, CY, Q, Q), base)]),
           ("texture", {"size": s, "color": dark, "opacity": o}, strokes, {"inside": inside})]
    if lit:
        out.append(("light", {"size": s, "color": light, "opacity": o}, [even(q, p * .8, tilt) for q in rows(glow, box, s * step, -38, r, 3)], {"inside": inside}))
    k = low or s
    out.append(("stroke", {"size": k, "color": below or dark}, [line([(70, 610), (190, 588), (310, 612), (430, 632), (530, 604)], p * .5, min(1, p * 1.2), r)]))
    return out


BRUSHES = {
    "y) Screentone Moire": dict(how=dict(p=.8, o=1), sheet=60),
    "y) Screentone Pressure": dict(how=dict(s=60, p=.6, o=1), sheet=55),
    "y) Screentones Regular": dict(how=dict(s=60, p=.8, o=1), sheet=40),
    "y) Texture Big": dict(how=dict(s=260, low=140, p=.7), sheet=60),
    "y) Texture Crackles": dict(how=dict(s=200, low=130, p=.8), sheet=60),
    "y) Texture Hair": dict(how=dict(s=70, p=.7), sheet=60),
    "y) Texture Large Splat": dict(how=dict(s=170, low=110, p=.6), sheet=60),
    "y) Texture Noise": dict(how=dict(s=120, low=100, p=.85, o=1), sheet=60),
    "y) Texture Random Particles": dict(how=dict(s=150, low=110, p=.7), sheet=60),
    "y) Texture Reptile": dict(how=dict(s=100, p=.7), sheet=60),
    "y) Texture Snow Pile": dict(how=dict(s=110, low=90, p=.7), sheet=60),
    "y) Texture Spines": dict(how=dict(s=130, low=110, p=.7), sheet=60),
    "y) Texture Splat": dict(how=dict(s=120, low=110, p=1, o=1, step=.16), sheet=60),
    "y) Texture Spray": dict(how=dict(s=100, p=.6, low=40), sheet=60),
    "y) Texture Starfield": dict(how=dict(s=160, low=120, p=1, o=1, step=.12, base="#1b2140", dark="#9fb4ff", light="#fff0c8"), sheet=60),
    "y) Texture Wood Fiber": dict(how=dict(s=80, p=.7), sheet=60),
}
for b in BRUSHES.values():
    b.update(what="", sets="", mix="", good="", weak="")
