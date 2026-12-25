# SPDX-License-Identifier: MIT
"""The five strokes of the target picture. usage: five.py <out.json>"""
import json, math, sys
def path(f, n=40): return [[round(v, 1) for v in f(i / n)] for i in range(n + 1)]
S = [dict(path=path(lambda u: (120 + 1320 * u, 160)), size=215, color="#d01010", seed=1, load=1.15),
     dict(path=path(lambda u: (100 + 780 * u, 590 - 200 * math.sin(math.pi * (.12 + .72 * u)))), size=180, color="#f3b70c", seed=2, load=1.1),
     dict(path=path(lambda u: (1050 + 420 * u, 440 + 20 * u)), size=215, color="#1a2a9c", seed=3, load=1),
     dict(path=path(lambda u: (60 + 600 * u, 850 - 60 * u)), size=200, color="#2a5a22", seed=4, load=1.5, pressure=[.3, .5, .75, .95, 1]),
     dict(path=path(lambda u: (890 + 580 * u, 740 - 30 * math.sin(3 * u))), size=230, color="#f3b70c", seed=5, load=1.3),
     dict(path=path(lambda u: (880 + 600 * u, 830 - 60 * u + 40 * math.sin(5 * u))), size=190, color="#1a2a9c", seed=6, load=1, mix=1)]
json.dump(S, open(sys.argv[1], "w"))
