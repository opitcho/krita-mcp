# SPDX-License-Identifier: MIT
"""Strokes in their stored form (docs/formats.md, part 3): read, write, check, move and turn into pen positions.

No NumPy or Pillow: Krita's Python runs this file too. Functions that change a stroke return a new one.
"""
import json
import math
import zlib

from . import formats
from . import geometry as g

VERSION = 1
CURVE = 1                    # the version of the rule in geometry.through
SPACING = 2                  # pixels between pen positions
MS_PER_PIXEL = 4             # the speed of a stroke that gives no times
INDEX = "krita-mcp/index"


# --- read and write ---------------------------------------------------------------------------

def section_key(layer_id):
    return f"krita-mcp/section/{layer_id}"


def brush_key(name):
    """`name` is written with its version, as in "soft graphite@1"."""
    return f"krita-mcp/brush/{name}"


def image_key(checksum):
    return f"krita-mcp/image/{checksum}"


def new_index():
    return {"version": VERSION, "next_order": 0, "sections": {}}


def pack_index(index):
    return json.dumps(index, separators=(",", ":"), ensure_ascii=False).encode()


def read_index(data):
    """The index from the annotation's bytes. Older versions are brought up to date here."""
    index = json.loads(bytes(data).decode())
    if index.get("version", 0) > VERSION:
        raise ValueError(f"this drawing was made with a newer krita-mcp (format {index['version']}, this one reads {VERSION})")
    formats.need(index.get("version") == VERSION, "unknown version of the stored strokes")
    return index


def pack(section):
    return zlib.compress(json.dumps(section, separators=(",", ":"), ensure_ascii=False).encode())


def read(data):
    try:
        section = json.loads(zlib.decompress(bytes(data)).decode())
    except (zlib.error, ValueError):
        raise ValueError("the stored strokes of this section are damaged") from None
    for stroke in section["strokes"]:
        check(stroke)
    return section


def is_mark(stroke):
    """Not a stroke, but something between strokes of watercolour: {"wait": 100}, {"dry": True} or {"tilt": [0, 8]}."""
    return not any(k in stroke for k in ("points", "path", "image"))


def check(stroke):
    """Raise ValueError unless this is a stroke as it is stored."""
    need, number = formats.need, formats.number
    formats.check_stroke(stroke)
    if is_mark(stroke):
        return
    if "points" in stroke:
        need(stroke["points"] and all(2 <= len(p) <= 6 and all(map(number, p)) for p in stroke["points"]),
             "a point is 2 to 6 numbers")
    elif "path" in stroke:
        path = stroke["path"]
        size = {"M": 3, "L": 3, "C": 7, "Z": 1}
        need(isinstance(path, list) and path and all(isinstance(s, list) and s and isinstance(s[0], str) for s in path)
             and path[0][0] == "M" and all(size.get(s[0]) == len(s) and all(map(number, s[1:])) for s in path),
             "a path is a list of M, L, C and Z in absolute numbers and starts with M")
        need("fill" in stroke or sum(s[0] == "M" for s in path) == 1, "a line is one continuous path")
        for key in ("pressure", "tilt", "time"):
            pairs = stroke.get(key) or []
            need(all(len(p) == 2 and 0 <= p[0] <= 1 for p in pairs) and pairs == sorted(pairs, key=lambda p: p[0]),
                 f"{key} is a list of [position, value] with rising positions from 0 to 1")
    else:
        need(len(stroke.get("matrix", ())) == 6 and len(stroke.get("pixels", ())) == 2,
             "an image has a matrix of six numbers and its pixels [width, height]")


# --- from the stored form to shapes and pens --------------------------------------------------

def outline(stroke):
    """The exact path of a stroke or fill."""
    if "path" in stroke:
        return stroke["path"]
    return g.through(stroke["points"], stroke.get("straight", False), closed="fill" in stroke)


def _tracks(stroke, line):
    """Pressure, tilt and time along the line, as pairs of [distance, value]."""
    if "path" in stroke:
        scaled = lambda key: [[p * line.length, v] for p, v in stroke.get(key) or []]
        return scaled("pressure"), scaled("tilt"), scaled("time")
    pts, at, joint = stroke["points"], [0.0], 0
    for p, q in zip(pts, pts[1:]):
        joint += not g.same(p, q)                       # a doubled point adds no length
        at.append(line.joints[joint])
    timed = all(len(p) > 5 for p in pts)
    return ([[a, p[2] if len(p) > 2 else 1] for a, p in zip(at, pts)],
            [[a, [p[3] if len(p) > 3 else 0, p[4] if len(p) > 4 else 0]] for a, p in zip(at, pts)],
            [[a, p[5]] for a, p in zip(at, pts)] if timed else [])


def pens(stroke, spacing=SPACING):
    """Dense pen positions [x, y, pressure, tilt_x, tilt_y, milliseconds] for the C++ library."""
    line = g.Line(outline(stroke))
    pressure, tilt, time = _tracks(stroke, line)
    out, last = [], 0.0
    for d in line.even(spacing):
        x, y = line.point(d)
        p = g.blend(pressure, d) if pressure else 1
        tx, ty = g.blend(tilt, d) if tilt else (0, 0)
        last = max(last, g.blend(time, d) if time else d * MS_PER_PIXEL)    # time never runs back
        out.append([x, y, min(1, max(0, p)), min(60, max(-60, tx)), min(60, max(-60, ty)), last])
    return out


def contours(stroke, spacing=SPACING):
    """The outline of a fill as closed lists of points for the C++ library."""
    out = []
    for part in g.split(outline(stroke)):
        line = g.Line(part)
        pts = [list(line.point(d)) for d in line.even(spacing)]
        if len(pts) > 1 and g.same(pts[0], pts[-1]):
            pts.pop()
        if len(pts) > 2:
            out.append(pts)
    return out


def bounds(stroke, brush=False):
    """The area [x, y, width, height]. With `brush`, it includes the width of the brush or the soft edge."""
    if "image" in stroke:
        w, h = stroke["pixels"]
        pts = [g.apply(stroke["matrix"], x, y) for x, y in ((0, 0), (w, 0), (w, h), (0, h))]
        return g.bounds([["M", *pts[0]]] + [["L", *p] for p in pts[1:]])
    x, y, w, h = g.bounds(outline(stroke))
    edge = (stroke.get("soften", 0) if "fill" in stroke else stroke.get("size", 0) / 2) if brush else 0
    return [x - edge, y - edge, w + 2 * edge, h + 2 * edge]


# --- change strokes ---------------------------------------------------------------------------

def _enlarge(stroke, factor):
    for key in ("size", "soften"):
        if "image" not in stroke and key in stroke:
            stroke[key] = stroke[key] * factor
    return stroke


def _lean(matrix, tx, ty):
    """Tilt turns and mirrors with the stroke, but does not grow."""
    k = g.size_of(matrix) or 1
    a, b, c, d, _, _ = matrix
    return [min(60, max(-60, v)) for v in ((a * tx + c * ty) / k, (b * tx + d * ty) / k)]


def moved(stroke, matrix):
    """The stroke moved, turned, scaled or mirrored. The brush size and the soft edge scale with it."""
    if is_mark(stroke):
        return dict(stroke)
    new = _enlarge(dict(stroke), g.size_of(matrix))
    if stroke.get("inside"):                            # the mask it was painted through moves along
        new["inside_matrix"] = g.multiply(matrix, stroke.get("inside_matrix") or g.IDENTITY)
    if "image" in stroke:
        new["matrix"] = g.multiply(matrix, stroke["matrix"])
    elif "path" in stroke:
        new["path"] = g.transform(stroke["path"], matrix)
        if stroke.get("tilt"):
            new["tilt"] = [[p, _lean(matrix, *v)] for p, v in stroke["tilt"]]
    else:
        new["points"] = []
        for p in stroke["points"]:
            q = [*g.apply(matrix, p[0], p[1]), *p[2:]]
            if len(p) > 3:
                q[3:5] = _lean(matrix, p[3], p[4] if len(p) > 4 else 0)
            new["points"].append(q)
    return new


def warped(stroke, place, factor=1):
    """The stroke with every point moved by the function `place(x, y)`, for bends and four corners.

    Points become a path of short pieces, so that points and paths bend in the same way. A mask is left out.
    """
    if "image" in stroke:
        raise ValueError("an image cannot bend")
    old = outline(stroke)
    short = g.cut(old)
    new = _enlarge({k: v for k, v in stroke.items() if k not in ("points", "straight", "inside", "inside_matrix")}, factor)
    new["path"] = g.warp(short, place)
    if "fill" in stroke:
        return new
    before, after = g.Line(short), g.Line(new["path"])
    tracks = _tracks(stroke, g.Line(old))
    ends = [[a, b] for a, b in zip(before.joints, after.joints)]
    for key, pairs in zip(("pressure", "tilt", "time"), tracks):
        if pairs:                                       # a pressure stays at the same spot of the line
            new[key] = [[min(1.0, max(0.0, g.blend(ends, d) / after.length)) if after.length else 0.0, v] for d, v in pairs]
    return new


def fitted(stroke, box, corners):
    """The stroke in perspective: the box lands on four corners."""
    if is_mark(stroke):
        return dict(stroke)
    place = g.quad(box, corners)
    x, y, w, h = bounds(stroke)
    cx, cy = x + w / 2, y + h / 2                       # how much it grows at its own centre
    (ax, ay), (bx, by), (dx, dy) = place(cx, cy), place(cx + .5, cy), place(cx, cy + .5)
    factor = math.sqrt(abs((bx - ax) * (dy - ay) - (by - ay) * (dx - ax))) * 2
    return warped(stroke, place, factor)
