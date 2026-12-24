# SPDX-License-Identifier: GPL-3.0-or-later
"""Scenes for the watercolour experiment. Each is a list of items, for our engine and for Krita's brushes.
usage: scenes.py <scene> <folder>    writes <scene>.txt (engine) and <scene>.json (Krita)"""
import json, math, random, sys

class Scene:
    def __init__(self, w, h, seed=1): self.size, self.items, self.n, self.seed = (w, h), [], 0, seed
    def stroke(self, pts, size, color, strength=1, wet=1, wait=6, kind="stroke", krita=None, close=6):
        """Points are [x, y] or [x, y, pressure]. A smooth line through them, one point every few pixels."""
        self.n += 1; self.items.append(dict(kind=kind, pens=line(pts, close), size=size, color=color, strength=strength, wet=wet, wait=wait, seed=self.n, krita=krita))
    def fill(self, pts, color, strength=1, wet=1, wait=6):
        self.n += 1; self.items.append(dict(kind="fill", pens=line(pts + [pts[0]], 8), size=8, color=color, strength=strength, wet=wet, wait=wait, seed=self.n, krita=None))
    def dry(self): self.items.append(dict(kind="dry"))
    def wait(self, n): self.items.append(dict(kind="wait", n=n))
    def write(self, path):
        with open(path + ".txt", "w") as f:
            f.write(f"canvas {self.size[0]} {self.size[1]} {self.seed}\n")
            for i in self.items:
                if i["kind"] == "dry": f.write("dry\n")
                elif i["kind"] == "wait": f.write(f"wait {i['n']}\n")
                else:
                    c = [int(i["color"][k:k + 2], 16) / 255 for k in (1, 3, 5)]
                    f.write(" ".join(map(str, [i["kind"], i["size"], *c, i["strength"], i["wet"], i["seed"], i["wait"], len(i["pens"])])) + "\n")
                    f.write(" ".join(f"{x:.1f} {y:.1f} {p:.3f}" for x, y, p in i["pens"]) + "\n")
        json.dump(dict(size=self.size, items=self.items), open(path + ".json", "w"))

def line(pts, close=6):
    pts = [[*p, 1][:3] if len(p) < 3 else p for p in pts]
    if len(pts) < 2: return pts
    out = []; P = [pts[0]] + pts + [pts[-1]]
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        n = max(1, int(math.dist(b[:2], c[:2]) / close))
        for k in range(n):
            t = k / n; q = [.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(3)]
            q[2] = min(1, max(0, q[2])); out.append(q)
    return out + [pts[-1]]

def wash(s, x0, y0, x1, y1, size, color, strength=lambda u: 1, wet=1.0, wait=3, krita=None):
    """Side to side strokes from top to bottom, as with a real brush."""
    n = max(1, round((y1 - y0 - size) / (size * .62))); r = size / 2
    for k in range(n + 1):
        y = y0 + r + (y1 - y0 - size) * k / n; a, b = (x0 + r, x1 - r) if k % 2 == 0 else (x1 - r, x0 + r)
        s.stroke([[a, y], [(a + b) / 2, y + 1], [b, y]], size, color, strength(k / n), wet, wait, krita=krita)

def sheet():
    s = Scene(1500, 960); B, Y, R, G = "#2f5fa8", "#f0c21a", "#b8402c", "#3f7a4a"
    cell = lambda c, r: (40 + c * 490, 40 + r * 310)
    x, y = cell(0, 0); wash(s, x, y, x + 440, y + 230, 70, B, lambda u: .7)
    x, y = cell(1, 0); wash(s, x, y, x + 440, y + 230, 70, B, lambda u: 1.5 * (1 - u) ** 1.5 + .03)
    x, y = cell(2, 0); wash(s, x, y, x + 440, y + 230, 70, "#ffffff", lambda u: 0, krita="skip")
    for k, c in enumerate((B, R, Y, G)): s.stroke([[x + 70 + k * 100, y + 60], [x + 85 + k * 95, y + 165]], 44, c, 1.3, 1.25, 10)
    x, y = cell(0, 1); wash(s, x, y, x + 440, y + 230, 70, Y, lambda u: .6)
    x, y = cell(1, 1); wash(s, x, y, x + 440, y + 230, 70, G, lambda u: .9)
    s.wait(215)
    s.stroke([[x + 140, y + 110], [x + 146, y + 116]], 60, "#ffffff", 0, 2.6, 2, krita="skip"); s.stroke([[x + 310, y + 120], [x + 316, y + 122]], 46, "#ffffff", 0, 2.6, 60, krita="skip")
    x, y = cell(2, 1)
    for k in range(4): s.stroke([[x + 20, y + 40 + k * 52, .9], [x + 220, y + 30 + k * 52, 1], [x + 430, y + 44 + k * 52, .7]], 46, [B, R, G, "#3a3130"][k], 1, .28 - .07 * k, 1, krita="dry")
    s.dry()
    x, y = cell(0, 1); s.stroke([[x + 60, y + 170], [x + 160, y + 70], [x + 270, y + 150], [x + 390, y + 60]], 60, R, .9, 1, 5)
    x, y = cell(0, 2)
    for k in range(3): wash(s, x + k * 95, y + k * 22, x + 250 + k * 95, y + 170 + k * 22, 60, B, lambda u: .42); s.dry()
    x, y = cell(1, 2); wash(s, x, y, x + 235, y + 230, 70, Y, lambda u: .9); wash(s, x + 205, y, x + 440, y + 230, 70, B, lambda u: .8)
    x, y = cell(2, 2); wash(s, x, y, x + 440, y + 230, 70, B, lambda u: 1.0); s.dry()
    s.stroke([[x + 110, y + 115], [x + 180, y + 100], [x + 330, y + 120]], 60, "#ffffff", .8, 0, 0, kind="lift", krita="erase")
    return s

if __name__ == "__main__":
    import scenes_pictures
    {"sheet": sheet, "landscape": scenes_pictures.landscape, "pear": scenes_pictures.pear}[sys.argv[1]]().write(sys.argv[2] + "/" + sys.argv[1])
