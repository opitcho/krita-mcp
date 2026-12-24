# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_oil.py <name>
# Makes a thick oil brush from three greyscale height maps (work folder, brush-tests/ridge-1.png to ridge-3.png),
# checks it, and paints it beside two thick brushes that come with Krita.
import pathlib, random
from PyQt5.QtCore import QRect, Qt
from PyQt5.QtGui import QColor, QFont, QImage, QPainter
OUT = pathlib.Path(app.getAppDataLocation()).parents[3] / "brush-tests"
brush = lambda **k: call(lib.core_brush, json.dumps(k))
failed = []
def expect(ok, what): print(("ok    " if ok else "FAIL  ") + what); ok or failed.append(what)

def height_tip(i):
    """Black becomes no paint. Furrows cover less than ridges, so a brush that runs dry leaves streaks."""
    grey = QImage(str(OUT / f"ridge-{i}.png")).scaled(512, 512, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    tip = QImage(grey.size(), QImage.Format_ARGB32)
    for y in range(tip.height()):
        for x in range(tip.width()):
            v = QColor(grey.pixel(x, y)).red()
            tip.setPixelColor(x, y, QColor(v, v, v, 0 if v < 12 else int(v * .3) if v < 100 else min(255, int(30 + 225 * ((v - 100) / 130) ** 1.2))))
    path = str(OUT / f"ridge-{i}-tip.png"); tip.save(path); return path
TIPS = [height_tip(i) for i in (1, 2, 3)]
OIL = {"angle": 90, "angle_by_direction": "0,0; 1,1", "spacing": .03, "relief": .75, "over_thick": "add", "tip_order": "random",
       "size_by_pressure": "0,0.4; 1,1", "size_by_random": "0,0.97; 1,1", "opacity_by_pressure": "0,0.6; 1,1",
       "distance": 1200, "opacity_by_distance": "0,1; 0.05,0.5; 0.1,0.4; 0.6,0.35; 0.8,0.08; 1,0", "Texture/Pattern/Enabled": False}
make = lambda name, tip=TIPS, **s: brush(name=name, base="i) Wet Paint", tip=tip, tip_is="height", settings={**OIL, **s})
made = make("loaded oil"); print(json.dumps(made)); NAME = made["name"]
same = make("same oil", tip=TIPS[:1], opacity_by_distance="0,1; 1,1", size_by_random="0,1; 1,1", tip_order="random", spacing=.3)["name"]
wet = make("endless oil", opacity_by_distance="0,1; 0.1,0.4; 1,0.4")["name"]

def pts(f, n=400, p=lambda u: .8): return [[*f(i / n), p(i / n), 0, 0, i * 6] for i in range(n + 1)]
def painted(name, items, w=1500, h=400):
    d, l = newdoc(w, h); r = paint(d, l, items); assert r.get("done"), r; d.waitForDone(); return d, l, bytes(l.pixelData(0, 0, w, h))
def px(b, w, x, y): return b[(y * w + x) * 4:(y * w + x) * 4 + 4]
grey = lambda b, w, x, y: sum(px(b, w, x, y)[:3]) / 3

# 1. the black margin (this engine never paints the first stamp of a stroke, so one stamp needs a short stroke)
d, l, b = painted(NAME, [stroke([[190, 200, 1, 0, 0, 0], [205, 200, 1, 0, 0, 8]], preset=NAME, size=300)], 400, 400)
tip = QImage(TIPS[0]); corner = [px(b, 400, x, y)[3] for x in list(range(40, 54)) + list(range(347, 360)) for y in list(range(40, 54)) + list(range(347, 360))]
under = bytes(d.nodeByName("bg").pixelData(0, 0, 400, 400))
expect(max(corner) == 0 and px(b, 400, 200, 200)[3] > 50, f"the black margin leaves no paint ({max(corner)}), the middle does ({px(b, 400, 200, 200)[3]})")
d.refreshProjection(); d.waitForDone(); shown = bytes(d.pixelData(0, 0, 400, 400))
expect(all(px(shown, 400, x, y) == px(under, 400, x, y) for y in range(0, 400, 3) for x in range(0, 400, 3) if px(b, 400, x, y)[3] == 0), "the layer below is untouched there")

# 2. a long stroke does not repeat: compare it with itself, moved along
def likeness(name):
    _, _, b = painted(name, [stroke(pts(lambda u: (80 + 1340 * u, 200)), preset=name, size=120)])
    rows = []
    for y in range(160, 241, 8):
        r = [grey(b, 1500, x, y) for x in range(250, 1250)]
        r = [r[i] - sum(r[max(0, i - 60):i + 60]) / len(r[max(0, i - 60):i + 60]) for i in range(len(r))]; rows.append(r)
    power = sum(v * v for r in rows for v in r)
    return max(sum(r[i] * r[i + lag] for r in rows for i in range(1000 - lag)) / power * 1000 / (1000 - lag) for lag in range(25, 400))
a, c = likeness(wet), likeness(same)
expect(a < .5 and c > a, f"no repeating pattern: likeness {a:.2f}; one tip with wide spacing gives {c:.2f}")

# 3. the ridges follow the stroke: light changes more across it than along it, in three directions
for angle in (0, 35, 90):
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    _, _, b = painted(wet, [stroke(pts(lambda u: (400 + 640 * (u - .5) * ux, 400 + 640 * (u - .5) * uy)), preset=wet, size=140)], 800, 800)
    at = lambda s, t: grey(b, 800, int(400 + s * ux - t * uy), int(400 + s * uy + t * ux))
    along = across = 0
    for s in range(-150, 150, 5):
        for t in range(-40, 41, 4): along += abs(at(s + 6, t) - at(s, t)); across += abs(at(s, t + 6) - at(s, t))
    expect(across > 1.5 * along, f"ridges follow a stroke at {angle} degrees: {across / along:.1f} times more change across than along")

# 4. the paint runs out, at the same distance wherever the stroke starts
for x0 in (80, 250):
    _, _, b = painted(NAME, [stroke(pts(lambda u: (x0 + 1220 * u, 200)), preset=NAME, size=120)])
    cover = [sum(px(b, 1500, x, y)[3] for x in range(x0 + s, x0 + s + 20) for y in range(150, 250)) / 20 / 100 for s in (100, 600, 1000, 1190)]
    expect(min(cover[:2]) > 235 and cover[1] > cover[2] > cover[3] and cover[3] < 25, f"the paint runs out from x={x0}: {[round(v) for v in cover]}")

# 5. the same stroke twice gives the same pixels
twice = [painted(NAME, [stroke(pts(lambda u: (100 + 1200 * u, 200 + 60 * math.sin(6 * u))), preset=NAME, size=120, seed=7)])[2] for _ in range(2)]
expect(twice[0] == twice[1], "the oil brush repeats itself exactly")

# 6. the comparison
def scene(name, k):
    s = lambda f, size, color, seed, n=200, p=lambda u: .8: stroke(pts(f, n, p), preset=name, size=size * k, color=color, seed=seed)
    items = [s(lambda u: (90 + 1000 * u, 90), 110, "#b8452a", 1, 400),
             s(lambda u: (90 + 1000 * u, 290 + 55 * math.sin(9 * u)), 110, "#d9a437", 2, 400),
             s(lambda u: (330 + 330 * u, 200 + 190 * u), 100, "#2d5a8a", 3), s(lambda u: (760 + 280 * u, 400), 90, "#3b6b3a", 4, p=lambda u: .15 + .85 * u)]
    r = random.Random(5); jitter = lambda a: r.uniform(-a, a)
    def dab(x, y, length, angle, size, color, bend=0.0):
        c, q = math.cos(angle), math.sin(angle)
        items.append(s(lambda u: (x + length * (u - .5) * c - bend * length * (4 * u * (1 - u)) * q, y + length * (u - .5) * q + bend * length * (4 * u * (1 - u)) * c), size, color, 20 + len(items), 60, lambda u: .75 + .25 * u))
    for i in range(70): dab(1240 + 95 * (i % 6) + jitter(35), 30 + 31 * (i // 6) + jitter(10), 170, .5 + jitter(.5), 62, r.choice(["#4c6a70", "#5d7f80", "#3f5a66", "#6d8a80"]), jitter(.12))
    for i in range(26): dab(1240 + 95 * (i % 6) + jitter(35), 400 + 22 * (i // 6) + jitter(6), 220, jitter(.12), 52, r.choice(["#8c5a33", "#b07a45", "#7a4a2b", "#c08a50"]), jitter(.05))
    dab(1580, 432, 190, .02, 46, "#4b2d20", .03); dab(1560, 446, 150, .02, 34, "#5a3626", .03)
    for color, x, w, size in (("#7d6f2a", 62, 1, 58), ("#a89136", 36, .8, 60), ("#cfae3c", 4, .5, 62), ("#dcc04c", -26, .6, 58), ("#ead067", -52, .9, 48)):
        for k in range(3):                                       # long strokes that follow the outline, dark side first
            o = x + jitter(7); items.append(s(lambda u, o=o, w=w: (1490 + o * (.3 + .7 * math.sin(math.pi * .9 * u ** 1.5)) + 3 * w, 150 + 262 * u + 6 * k), size - 8 * k, color, 200 + len(items), 90, lambda u: .55 + .45 * math.sin(math.pi * u)))
    dab(1452, 325, 46, 1.5, 26, "#fbf3c4", -.12); dab(1490, 128, 66, -1.2, 18, "#4a3420", .12)
    return items
names = [("Our brush, from three height maps: loaded oil", NAME, 1), ("Krita: m) RGBA 02 Thickpaint", "m) RGBA 02 Thickpaint", 1.15), ("Krita: m) RGBA 04 Impasto", "m) RGBA 04 Impasto", 1.6)]
sheet = QImage(1800, 3 * 540, QImage.Format_RGB32); sheet.fill(Qt.white); p = QPainter(sheet); p.setFont(QFont("Helvetica", 20))
for i, (label, name, k) in enumerate(names):
    d, l, _ = painted(name, scene(name, k), 1800, 490); d.refreshProjection(); d.waitForDone()
    p.drawText(16, i * 540 + 34, label); p.drawImage(0, i * 540 + 48, d.projection(0, 0, 1800, 490))
p.end(); sheet.save(str(OUT.parent / "brush-comparison.png"))
print("FAILED:" if failed else "all ok", failed or "")
