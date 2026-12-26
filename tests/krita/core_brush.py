# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_brush.py <name>
# Copies five very different brushes, changes each, paints with both, and checks the pixels.
import pathlib
from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QColor, QImage, QPainter
OUT = pathlib.Path(app.getAppDataLocation()).parents[3] / "brush-tests"; OUT.mkdir(exist_ok=True)
brush = lambda **k: call(lib.core_brush, json.dumps(k))
presets = lambda **k: call(lib.core_presets, json.dumps(k))
W, H = 900, 300

def alpha(l, x=0, y=0, w=W, h=H): return bytes(l.pixelData(x, y, w, h))[3::4]
def picture(path, draw, size=64, back=Qt.white):
    i = QImage(size, size, QImage.Format_ARGB32); i.fill(back); p = QPainter(i); p.setPen(Qt.NoPen); draw(p); p.end(); i.save(str(path)); return str(path)
def line(name, size, y=150, p=.8, x0=100, x1=800, color="#2b2b2b"):
    return stroke([[x0 + (x1 - x0) * i / 350, y, p, 0, 0, i * 8] for i in range(351)], preset=name, size=size, color=color)
def paint_with(name, size, **k):
    d, l = newdoc(W, H); r = paint(d, l, [line(name, size, **k)]); assert r.get("done"), r; d.waitForDone(); return d, l
def show(d, name): d.refreshProjection(); d.waitForDone(); d.projection(0, 0, W, H).save(str(OUT / name))
failed = []
def expect(ok, what): print(("ok    " if ok else "FAIL  ") + what); ok or failed.append(what)

bar = picture(OUT / "bar.png", lambda p: (p.setBrush(Qt.black), p.drawRect(QRectF(28, 4, 8, 56))))
dots = [picture(OUT / f"dot-{i}.png", lambda p: (p.setBrush(Qt.black), p.drawEllipse(QRectF(8 + 12 * i, 20, 24, 24)))) for i in range(3)]
stripes = picture(OUT / "stripes.png", lambda p: (p.setBrush(Qt.black), [p.drawRect(QRectF(x, 0, 16, 64)) for x in (0, 32)]))

CASES = [
    ("c) Pencil-3 Large 4B", dict(texture=stripes, settings={"size": 60, "opacity": .9, "texture_scale": 1, "size_by_pressure": "0,0.2; 1,1", "relief": .5, "Texture/Pattern/isRandomOffsetX": False})),
    ("m) RGBA 04 Impasto", dict(settings={"size": 80, "relief": .2, "opacity_by_distance": "0,1; 0.5,1; 1,0", "distance": 500, "MaskingBrush/Enabled": False, "MaskingBrush/Preset/FlowValue": .5, "tip_order": "in turn"})),
    ("d) Ink-8 Sumi-e", dict(settings={"size": 50, "bristles": 80, "paint_load": 300, "relief": .8, "spacing": .4})),
    ("j) WaterC Basic Round-Grain", dict(settings={"size": 90, "opacity": .4, "blend": "multiply", "scatter": 0, "mix_with": "all"})),
    ("z) Stamp Leaves", dict(tip=dots, settings={"size": 60, "spacing": 1.2, "tip_order": "in turn", "angle_by_random": "0,0.5; 1,0.5", "ScatterValue": 3})),
]
for base, change in CASES:
    before = presets(name=base)["brush"]["settings"]
    r = brush(name="test " + base.split()[1], base=base, tip=change.get("tip"), tip_is="ink", texture=change.get("texture"), settings=change["settings"])
    print(json.dumps({k: v for k, v in r.items()})[:1500])
    if not isinstance(r.get("changed"), dict): expect(False, base + " is made"); continue
    size = change["settings"]["size"]
    d1, old = paint_with(base, size); d2, new = paint_with(r["name"], size)
    show(d1, f"five-{base.split()[1]}-base.png"); show(d2, f"five-{base.split()[1]}-changed.png")
    a, b = alpha(old), alpha(new)
    expect(max(b) > 20 and a != b, f"{base}: the copy paints, and paints something else")
    expect(presets(name=base)["brush"]["settings"] == before, f"{base}: the original is untouched")
    expect(alpha(paint_with(r["name"], size)[1]) == b, f"{base}: the copy repeats itself exactly")
    unused = {"c)": {"relief"}, "m)": {"MaskingBrush/Preset/FlowValue"}, "d)": {"relief", "spacing"}, "j)": {"mix_with", "scatter"}, "z)": {"ScatterValue"}}[base[:2]]
    expect(set(r["no_effect"]) == unused, f"{base}: no effect is reported for {sorted(unused)}, got {sorted(r['no_effect'])}")
    middle = lambda x: sum(b[y * W + x] for y in range(100, 200))
    if base[0] == "c":
        dark = sum(middle(x) for x in range(260, 640) if x % 32 < 16); light = sum(middle(x) for x in range(260, 640) if x % 32 >= 16)
        expect(dark > 3 * light, f"{base}: the dark stripes of the texture take the paint ({dark} and {light})")
    if base[0] in "md":
        expect(sum(middle(x) for x in range(150, 250)) > 10 * max(1, sum(middle(x) for x in range(700, 800))), f"{base}: the paint runs out")
    if base[0] == "z":
        rows = [x for x in range(W) if middle(x)]; expect(0 < len(rows) < 700, f"{base}: single stamps with gaps ({len(rows)} columns)")
for base in ("b) Basic-5 Size", "i) Wet Paint"):                 # several tips at random, in both engines that use them most
    name = brush(name="random tips", base=base, tip=dots, tip_is="ink", settings={"spacing": .5})["name"]
    first, second = [bytes(paint_with(name, 60)[1].pixelData(0, 0, W, H)) for _ in range(2)]
    expect(first == second and max(first), f"{base}: three random tips repeat exactly")

# In this pencil the strength of the texture follows the pressure, and less strength takes paint away.
def light(**settings):
    r = brush(name="light", base="c) Pencil-3 Large 4B", tip=dots[:1], tip_is="ink", texture=stripes, settings={"size": 20, "opacity": 1, "flow": .9, **settings})
    return r, sum(alpha(paint_with(r["name"], 20, p=.2)[1]))
(_, follows), (steady, flat), (_, half) = light(), light(texture_strength_by_pressure="0,1; 1,1"), light(texture_strength_by_pressure="0,1; 1,1", texture_strength=.5)
expect(flat > 5 * max(1, follows), f"a light stroke stays when the texture strength does not follow the pressure ({follows}, then {flat})")
expect(0 < half < flat, f"less texture_strength leaves less paint in this pencil ({half})")
expect("texture_strength_by_pressure" in steady["changed"] and not steady["no_effect"], "the change of the texture strength is reported")
expect("texture_strength" in light(**{"Texture/Pattern/Strength": .7})[0]["no_effect"].get("Texture/Pattern/Strength", ""), "the old name of the strength is not accepted in silence")
r = brush(name="no texture", base="b) Basic-5 Size", settings={"texture_strength": .5, "texture_strength_by_pressure": "0,0; 1,1"})
expect(set(r["no_effect"]) == {"texture_strength", "texture_strength_by_pressure"}, "without a texture its strength has no effect")
print("FAILED:" if failed else "all ok", failed or "")
