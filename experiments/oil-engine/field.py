# SPDX-License-Identifier: MIT
"""A small painting with many overlapping strokes: evening field, tree, house. usage: field.py <out.json>"""
import json, math, random, sys
r = random.Random(11); S = []
def shade(c, d, warm=0): v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]; return "#%02x%02x%02x" % tuple(max(0, min(255, round(a + d + w))) for a, w in zip(v, (warm, 0, -warm)))
def stroke(pts, size, color, load=1.0, mix=.3, pressure=None): S.append(dict(path=[[round(a, 1), round(b, 1)] for a, b in pts], size=round(size, 1), color=color, seed=len(S) + 1, load=round(load, 2), mix=mix, **({"pressure": pressure} if pressure else {})))
def dab(x, y, length, angle, size, color, bend=0, **k):
    c, q = math.cos(angle), math.sin(angle); stroke([(x + length * (u - .5) * c - bend * length * 4 * u * (1 - u) * q, y + length * (u - .5) * q + bend * length * 4 * u * (1 - u) * c) for u in [i / 8 for i in range(9)]], size, color, **k)
n = lambda a: r.uniform(-a, a); W, H = 1100, 760
# first a thin, dark ground, so that no bare canvas shines through by accident
for y, c in ((60, "#7f8fb4"), (190, "#8b90b0"), (320, "#a08f9e"), (455, "#6d6a78"), (580, "#94803c"), (710, "#8a7434")): stroke([(-150, y), (W / 2, y - 8), (W + 500, y)], 175, c, load=1.6, mix=.5, pressure=[.8, .8])
for q in S: q["layer"] = "ground"        # its own layer, so it is dry
# sky: big strokes that turn around the sun, lighter and warmer near it
sun = (790, 215)
for size, count in ((95, 46), (58, 60)):
    for i in range(count):
        x, y = r.uniform(-20, W + 20), r.uniform(-10, 400); dx, dy = x - sun[0], y - sun[1]; d = math.hypot(dx, dy)
        c = "#f6dc8c" if d < 95 else "#f0b56a" if d < 190 else "#d99a86" if d < 300 else "#8f9fc0" if d < 480 else "#5f7fae"
        dab(x, y, size * 2.6, math.atan2(dx, -dy) + n(.25) + (math.pi if r.random() < .4 else 0), size, shade(c, n(12), n(8)), .10, load=r.uniform(.8, 1.2), mix=.3)
for k in range(3): stroke([(sun[0] + 26 * math.cos(a) * (1 - k * .3), sun[1] + 26 * math.sin(a) * (1 - k * .3)) for a in [k * 2 + 2 * math.pi * i / 20 for i in range(24)]], 30, ["#fbe9a8", "#fff3c4", "#fffbe2"][k], load=1.1, mix=.1)
# far hills
for i in range(34): x = r.uniform(-20, W); y = 372 + 22 * math.sin(x * .007) + r.uniform(0, 52); dab(x, y, 150, .14 * math.cos(x * .007) + n(.08), 38, shade(r.choice(["#5b6d97", "#6d7ba0", "#7c7f9c"]), n(9)), .04, load=.9, mix=.25)
# field: rows that run to a vanishing point, larger towards us
for i in range(230):
    t = r.random() ** .75; y = 432 + 330 * t; x = r.uniform(-60, W + 60); a = math.atan2(y - 395, x - 520); a = a if abs(x - 520) > 90 else a * .9
    row = math.sin((x - 520) / (y - 388) * 9); c = r.choice(["#c9a03a", "#dcb64c", "#b98a2e"]) if row > -.1 else r.choice(["#6d7f36", "#56702f", "#8a8a3c"])
    dab(x, y, 50 + 115 * t, a + n(.12), 15 + 32 * t, shade(c, n(12), n(8)), n(.08), load=r.uniform(.7, 1.2), mix=.3)
# house with a lit side
for i in range(9): dab(232 + n(3), 402 + 7.5 * i, 92, n(.03), 15, shade("#e9dcc0", n(8)), load=1.1, mix=.12)
for i in range(7): dab(302 + n(2), 402 + 9.5 * i, 44, n(.04), 15, shade("#a98f92", n(8)), load=1, mix=.12)
for i in range(6): dab(226 + i * 17, 372, 58, -1.05 + n(.05), 20, shade("#b0492f", n(12)), load=1.1, mix=.1)
dab(216, 438, 26, 1.57, 12, "#4a4a66", load=.8, mix=.05); dab(252, 436, 26, 1.57, 12, "#4a4a66", load=.8, mix=.05)
# tree: trunk, dark mass, light leaves on the side of the sun
stroke([(560, 640), (566, 560), (556, 480), (570, 400)], 34, "#4b3428", load=1.2, mix=.1, pressure=[1, .8, .7, .4])
for a, b in (((560, 480), (500, 380)), ((562, 450), (630, 350)), ((558, 500), (610, 420))): stroke([a, ((a[0] + b[0]) / 2 + n(8), (a[1] + b[1]) / 2 - 8), b], 15, "#4b3428", mix=.1)
for i in range(120):
    a, q = r.uniform(0, 6.28), math.sqrt(r.random()); x, y = 566 + 128 * q * math.cos(a), 330 + 112 * q * math.sin(a); lit = (x - 566) * .6 - (y - 330) * .8 + n(35)
    dab(x, y, 46, a + 1.57 + n(.6), 21, shade("#d8b04a" if lit > 80 else "#7f8f3a" if lit > 22 else "#4d6b38" if lit > -35 else "#2f4a3a", n(10), n(6)), n(.2), load=r.uniform(.9, 1.4), mix=.18)
for i in range(16): dab(560 - 20 - i * 14, 648 + i * 5 + n(4), 70, -.34 + math.pi + n(.1), 20, shade("#4f5a3f", n(8)), load=.9, mix=.4)
json.dump(S, open(sys.argv[1], "w"))
