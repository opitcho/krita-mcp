# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_mixing.py <name>
# 1. Does "mix_with: all" pick up paint from a layer below on our hidden copy? 2. Does MyPaint's pigment mode mix yellow and blue to green?
brush = lambda **k: call(lib.core_brush, json.dumps(k))
W, H = 600, 300
def mean(l, x, y, n=20):
    b = bytes(l.pixelData(x, y, n, n)); a = sum(b[3::4]) or 1
    return [round(sum(b[i + c] * b[i + 3] for i in range(0, len(b), 4)) / a) for c in (2, 1, 0)] + [round(sum(b[3::4]) / n / n)]
def line(name, color, x0, x1, y=150, size=80, seed=1): return stroke([[x0 + (x1 - x0) * i / 200, y, 1, 0, 0, i * 8] for i in range(201)], preset=name, size=size, color=color, seed=seed)

# A red bar lies on the layer below. The brush only smears: it adds no paint of its own.
smear = {"color_rate": 0, "opacity": 1, "smudge": 1, "Texture/Pattern/Enabled": False}
for name, mix in (("mix own", "own layer"), ("mix all", "all")):
    made = brush(name=name, base="i) Wet Paint", settings={**smear, "mix_with": mix}); preset = made["name"]
    for way in ("our hidden copy", "Krita itself"):
        d, l = newdoc(W, H); low = d.nodeByName("bg")
        low.setPixelData(b"\0" * (W * H * 4), 0, 0, W, H)
        paint(d, low, [line("b) Basic-5 Size", "#d02020", 100, 250, size=120)]); d.refreshProjection(); d.waitForDone()
        if way == "our hidden copy": paint(d, l, [line(preset, "#2040d0", 150, 500)])
        else:
            d.setActiveNode(l); v = app.activeWindow().activeView(); QApplication.processEvents()
            v.setCurrentBrushPreset(app.resources("preset")[preset]); v.setBrushSize(80); QApplication.processEvents()
            l.paintLine(QPoint(150, 150), QPoint(500, 150), 1.0, 1.0)
        d.waitForDone(); print(f"{mix:9} {way:16} upper layer beside the bar, red green blue alpha:", mean(l, 330, 140))

# Yellow, then blue over it at half strength. Pigment gives green, light gives grey.
base = "i) Wet Paint Plus (mypaint)"
old = call(lib.core_presets, json.dumps(dict(name=base)))["brush"]["settings"]["MyPaint/json"]
print("paint_mode in the installed brush:", json.loads(old)["settings"].get("paint_mode"))
for mode, opaque in ((0.0, .5), (1.0, .5), (0.0, .2)):          # the last one shows that a change to these settings does arrive
    j = json.loads(old); j["settings"]["paint_mode"] = {"base_value": mode, "inputs": {}}
    for k in ("smudge", "smudge_length"): j["settings"][k] = {"base_value": .5, "inputs": {}}
    j["settings"]["opaque"] = {"base_value": opaque, "inputs": {}}
    name = brush(name=f"pigment {int(mode)}", base=base, settings={"MyPaint/json": json.dumps(j)})
    d, l = newdoc(W, H)
    paint(d, l, [line("b) Basic-5 Size", "#f0d010", 50, 550, size=160)])
    q = paint(d, l, [line(name["name"], "#1040c0", 100, 500, size=60)]); d.waitForDone()
    print(f"paint_mode {mode}, opaque {opaque}: along the blue stroke:", [mean(l, x, 145, 8)[:3] for x in (110, 150, 200, 300, 450)])
r = []
for k in range(4):
    d, l = newdoc(W, H); low = d.nodeByName("bg"); paint(d, low, [line("b) Basic-5 Size", "#d02020", 100, 250, size=120)]); d.waitForDone()
    paint(d, l, [line("mix all@1", "#2040d0", 150, 500), line("mix all@1", "#2040d0", 500, 120, y=190, seed=2)]); d.waitForDone(); r.append(hash(bytes(l.pixelData(0, 0, W, H))))
print("picking up other layers repeats exactly:", len(set(r)) == 1)
