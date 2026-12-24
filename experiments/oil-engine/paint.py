# SPDX-License-Identifier: MIT
"""Paints a scene (path, size, color, seed, optional pressure, load and mix) with the prototype. usage: paint.py <scene.json> <out.png> <width> <height> [background] [fineness]"""
import json, pathlib, subprocess, sys, tempfile
from PIL import Image
HERE = pathlib.Path(__file__).parent
def pressure(u, given):
    if given: t = u * (len(given) - 1); i = min(int(t), len(given) - 2); return given[i] + (given[i + 1] - given[i]) * (t - i)
    return .78 if u < .62 else .78 - .68 * ((u - .62) / .38) ** 1.3
def render(scene, w, h, back="#f3efe4", k=2):
    """Each layer dries before the next one, as in Krita: paint mixes only inside its own layer."""
    out = Image.new("RGBA", (w, h), back)
    for name in dict.fromkeys(s.get("layer") for s in scene): out.alpha_composite(layer([s for s in scene if s.get("layer") == name], w, h, k))
    return out.convert("RGB")
def layer(scene, w, h, k, exe=HERE / "build" / "render"):
    rows = [f"{w} {h} {k}"]
    for s in scene:
        p = s["path"]; c = [int(s["color"][i:i + 2], 16) / 255 for i in (1, 3, 5)]
        rows.append(" ".join(map(str, [s["size"], *c, s["seed"], s.get("load", 1), s.get("mix", .3), len(p), *(v for i, (x, y) in enumerate(p) for v in (x, y, round(pressure(i / (len(p) - 1), s.get("pressure")), 3)))])))
    with tempfile.TemporaryDirectory() as t:
        a, b = pathlib.Path(t) / "in.txt", pathlib.Path(t) / "out"; a.write_text("\n".join(rows)); print(subprocess.run([exe, a, b], capture_output=True, text=True, check=True).stdout, end="")
        return Image.frombytes("RGBA", (w, h), b.read_bytes())
if __name__ == "__main__":
    a = sys.argv[1:]; render(json.load(open(a[0])), int(a[2]), int(a[3]), *(a[4:5]), **({"k": int(a[5])} if len(a) > 5 else {})).save(a[1])
