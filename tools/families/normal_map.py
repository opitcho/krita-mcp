# SPDX-License-Identifier: MIT
import math
from . import even, oval, rect

TITLE, MOTIF = "Normal map", "A round button for a 3D program"
INTRO = "One brush that paints directions as colours. A 3D program reads such a picture as bumps and hollows:"
W, H, COLUMNS = 640, 640, 1


def draw(name, s=52):
    out = []
    for q, lean, p in ((214, 55, 1), (180, 38, 1), (146, 20, 1), (108, 8, 1)):
        for a in range(0, 360, 12):                                       # short strokes round the button, each leaning outwards
            way = oval(320, 320, q, q, a - 8, a + 8, 4)
            tx, ty = lean * math.cos(math.radians(a)), lean * math.sin(math.radians(a))
            out.append({"points": [[round(x, 1), round(y, 1), p, round(tx, 1), round(ty, 1)] for x, y in way]})
    flat = [even([(250 + d, 320 + e), (390 - d, 320 + e)], 1, 0) for d, e in ((30, -56), (0, -28), (-10, 0), (0, 28), (30, 56))]
    return [("flat", None, [rect(0, 0, W, H, "#8080ff")]), ("button", {"size": s}, out + flat)]


BRUSHES = {"w) Texture Normal Map": dict(how=dict(), sheet=60)}
for b in BRUSHES.values():
    b.update(what="", sets="", mix="", good="", weak="")
