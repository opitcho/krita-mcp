# SPDX-License-Identifier: MIT
"""Build the calls that paint the two test sheets of a brush card. It paints nothing itself.

usage: python tools/brush_cards.py "c) Pencil-3 Large 4B" [--size 15] [--unpainted "NAME"]

Prints a JSON list of {"tool": "open" or "draw", "args": {...}}, to be sent to the krita-mcp server in this order.
Each part of a sheet is one section, always at the same place:

    settings   pressure (0.2, 0.5, 0.9) | size (a third, normal, 8 thirds) | opacity (0.3, 1)
               tilt (0, 30, 60 degrees) | patch
    mixing     over: yellow over blue | layers: blue over itself, 2 and 5 times | drag: yellow into blue
               edge: a brush without new paint over the edge of yellow and blue | thick: yellow over thick blue paint

--size       the normal size of the brush in pixels. The sheet grows with it, so every card has the same layout.
--unpainted  a version of the brush that adds no paint, for `edge`. Brushes that never add paint need none.
             Without it, the other brushes get no `edge`.
"""
import argparse, json, math, re

DARK, YELLOW, BLUE = "#2b2b2b", "#f4c81c", "#1f4fa8"
THICK = "m) RGBA 02 Thickpaint"
WIDTH, HEIGHT, SIZE = 1200, 700, 15         # the layout below is made for a brush of 15 pixels
BIG = SIZE * 8 / 3
NEEDS_PAINT = ("a)", "k)", "l)", "x)", "v) Clone", "v) Distort", "j) WaterC Water")   # shows nothing on empty paper
NO_OPACITY = ("o)",)                        # its strokes are paint, never see-through
NO_NEW_PAINT = ("k)", "x)", "v) Distort", "j) WaterC Water")


def wave(x, y, w, pressure=0.6, tilt=0):
    return {"points": [[x + w * i / 8, y + 12 * math.sin(i * math.pi / 2), pressure, tilt, 0] for i in range(9)]}


def zigzag(x, y, w, h, step, pressure=0.6):
    points = []
    for i in range(int(h / step) + 1):
        ends = [[x, y + i * step, pressure], [x + w, y + i * step, pressure]]
        points += ends if i % 2 == 0 else ends[::-1]
    return {"points": points, "straight": True}


def box(x, y, w, h, color):
    return {"points": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]], "straight": True, "fill": color}


def bands(x, y, w, h):
    return [box(x + w * i / 4, y, w / 4, h, (YELLOW, BLUE)[i % 2]) for i in range(4)]


def settings_sheet(name):
    parts = {
        "pressure": ((40, 60, 320, 260), [wave(60, y, 280, p) for y, p in ((100, 0.2), (190, 0.5), (280, 0.9))]),
        "size": ((440, 60, 320, 260), [wave(460, y, 280) | {"size": s} for y, s in ((100, SIZE / 3), (190, SIZE), (280, BIG))]),
        "opacity": ((840, 60, 320, 260), [wave(860, y, 280) | {"opacity": o} for y, o in ((100, 0.3), (190, 1))]),
        "tilt": ((40, 400, 320, 260), [wave(60, y, 280, tilt=t) for y, t in ((440, 0), (530, 30), (620, 60))]),
        "patch": ((440, 400, 320, 260), [zigzag(480, 440, 240, 180, SIZE / 2)]),
    }
    if name.startswith(NO_OPACITY):
        del parts["opacity"]
    under = name.startswith(NEEDS_PAINT)
    return [(layer, name, SIZE, DARK, (bands(*area) if under else []) + strokes) for layer, (area, strokes) in parts.items()]


def mixing_sheet(name, unpainted):
    thick = [wave(460, y, 280) | {"brush": {"name": THICK, "size": BIG, "color": BLUE}} for y in (450, 490, 530, 570, 610)]
    sheet = [
        ("over", name, BIG, YELLOW, [box(120, 60, 160, 220, BLUE), wave(60, 170, 280)]),
        ("layers", name, BIG, BLUE, [wave(460, 100, 280)] * 2 + [wave(460, 220, 280)] * 5),
        ("drag", name, BIG, YELLOW, [box(860, 60, 120, 220, YELLOW), box(980, 60, 160, 220, BLUE),
                                     {"points": [[880, 170, 0.6], [1000, 170, 0.6], [1120, 170, 0.6]]}]),
        ("thick", name, BIG, YELLOW, thick + [{"points": [[600, 420, 0.6], [600, 530, 0.6], [600, 640, 0.6]]}]),
    ]
    if unpainted:
        sheet.append(("edge", unpainted, BIG, YELLOW, [box(60, 420, 140, 220, YELLOW), box(200, 420, 140, 220, BLUE),
                                                       zigzag(160, 460, 80, 140, SIZE)]))
    return sheet


def grow(stroke, k):
    """The same stroke for a brush that is k times as large."""
    s = dict(stroke, points=[[round(p[0] * k, 2), round(p[1] * k, 2), *p[2:]] for p in stroke["points"]])
    if "size" in s:
        s["size"] = round(s["size"] * k, 2)
    if "brush" in s:
        s["brush"] = s["brush"] | {"size": round(s["brush"]["size"] * k, 2)}
    return s


def calls(name, size=SIZE, unpainted=None):
    k = size / SIZE
    if not 1 <= size <= 100:
        raise ValueError("size is 1 to 100: a sheet for a larger brush is larger than 8192 pixels")
    if unpainted is None and name.startswith(NO_NEW_PAINT):
        unpainted = name
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    out = []
    for sheet, parts in (("settings", settings_sheet(name)), ("mixing", mixing_sheet(name, unpainted))):
        doc = f"cards/{slug}-{sheet}.kra"
        out.append({"tool": "open", "args": {"doc": doc, "width": round(WIDTH * k), "height": round(HEIGHT * k)}})
        for layer, brush, s, color, strokes in parts:
            out.append({"tool": "draw", "args": {"doc": doc, "layer": layer, "strokes": [grow(x, k) for x in strokes],
                                                 "brush": {"name": brush, "size": round(s * k, 2), "color": color, "opacity": 1}}})
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("name")
    a.add_argument("--size", type=float, default=SIZE)
    a.add_argument("--unpainted")
    a = a.parse_args()
    print(json.dumps(calls(a.name, a.size, a.unpainted), indent=1))
