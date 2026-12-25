# SPDX-License-Identifier: GPL-3.0-or-later
# The same scenes with Krita's watercolour brushes, through our C++ core. Runs inside a test Krita (tests/krita/run.py).
# FOLDER and SCENES are set by the caller.
names = app.resources("preset")
WET, DRY = PRESETS
for scene in SCENES:
    data = json.load(open(f"{FOLDER}/{scene}.json")); w, h = data["size"]; d, l = newdoc(w, h); items = []
    d.nodeByName("bg").setPixelData(bytes([240, 249, 251, 255]) * (w * h), 0, 0, w, h)
    for i in data["items"]:
        if i["kind"] in ("dry", "wait") or i.get("krita") == "skip": continue
        o = min(1, i["strength"])
        if i["kind"] == "fill":
            items.append(dict(kind="fill", contours=[[p[:2] for p in i["pens"]]], color=i["color"], opacity=o * .85, soften=1)); continue
        pens = []; P = i["pens"]
        for a, b in zip(P, P[1:] or P): pens += [[a[0] + (b[0] - a[0]) * t / 3, a[1] + (b[1] - a[1]) * t / 3, a[2] + (b[2] - a[2]) * t / 3, 0, 0, len(pens) * 8 + t * 8] for t in range(3)]
        lift = i["kind"] == "lift"
        items.append(stroke(pens, preset="b) Airbrush Soft" if lift else DRY if i.get("krita") == "dry" else WET, size=i["size"], color=i["color"], opacity=o, seed=i["seed"], erase=lift))
    t = time.time(); r = paint(d, l, items); d.waitForDone(); d.refreshProjection()
    print(scene, "error" in r and r, f"{time.time() - t:.2f} s", d.exportImage(f"{FOLDER}/{scene}-krita{TAG}.png", InfoObject())); d.setModified(False); d.close()
