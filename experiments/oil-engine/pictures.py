# SPDX-License-Identifier: MIT
"""The scenes with bent stroke pictures instead of brushes, for comparison. Needs NumPy, SciPy, and ribbon.py of the "lumps" experiment on the path. usage: pictures.py <strokes folder> <out folder>"""
import json, sys
import numpy as np
from PIL import Image
from ribbon import recolour, ribbon
src, out = sys.argv[1:]; cut = {}
for i in range(1, 9):
    a = np.asarray(Image.open(f"{src}/oil-stroke-{i}.png")).astype(float); on = a[..., 3] > 60; r = np.where(on.mean(1) > .01)[0]; c = np.where(on.any(0))[0]; cut[i] = a[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
rng = np.random.default_rng(3)
for name, size in (("five", (1536, 1024)), ("pear", (1800, 490)), ("field", (1100, 760))):
    page = Image.new("RGBA", size, "#f3efe4"); done = {}
    for n, s in enumerate(json.load(open(f"{out}/{name}.json"))):
        length = sum(np.hypot(*np.subtract(a, b)) for a, b in zip(s["path"], s["path"][1:])) / s["size"]
        i = int(rng.choice([1, 2] if length > 4 else [1, 2, 3, 8] if length > 2 else [3, 8])); key = i, s["color"]
        if key not in done: done[key] = recolour(cut[i], s["color"])
        im, at = ribbon(done[key], s["path"], s["size"], size, seed=n, **(dict(start=.8, end=1.1) if length > 4 else dict(start=1.0, end=1.3))); page.alpha_composite(im, at)
    page.convert("RGB").save(f"{out}/{name}-pictures.png"); print(name)
