# SPDX-License-Identifier: MIT
"""Curves, SVG and shapes as plain numbers. No NumPy or Pillow: Krita's Python runs this file too.

A path is a list of ["M", x, y], ["L", x, y], ["C", x1, y1, x2, y2, x, y] and ["Z"], always absolute.
A matrix is [a, b, c, d, e, f] as in SVG: x' = a*x + c*y + e and y' = b*x + d*y + f.
"""
import bisect
import math
import re
import xml.etree.ElementTree as ET

SAME = 1e-6          # points closer than this are the same point
SHARP = math.cos(math.radians(14))   # a turn of more than 14 degrees counts as a corner
MOST = 1e7           # numbers above this are mistakes


# --- matrices ---------------------------------------------------------------------------------

IDENTITY = [1, 0, 0, 1, 0, 0]


def multiply(second, first):
    """The matrix that does `first` and then `second`."""
    a, b, c, d, e, f = second
    g, h, i, j, k, l = first
    return [a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f]


def apply(matrix, x, y):
    a, b, c, d, e, f = matrix
    return a * x + c * y + e, b * x + d * y + f


def change(center, move=None, scale=None, turn=None, mirror=None):
    """One matrix that scales, turns (degrees, clockwise on screen) and mirrors around `center`, then moves."""
    cx, cy = center
    m = [1, 0, 0, 1, -cx, -cy]
    if scale is not None:
        m = multiply([scale, 0, 0, scale, 0, 0], m)
    if turn:
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        m = multiply([c, s, -s, c, 0, 0], m)
    if mirror:                                  # "x" swaps left and right, "y" swaps top and bottom
        m = multiply([-1 if mirror == "x" else 1, 0, 0, -1 if mirror == "y" else 1, 0, 0], m)
    dx, dy = move or (0, 0)
    return multiply([1, 0, 0, 1, cx + dx, cy + dy], m)


def size_of(matrix):
    """How much a matrix enlarges, as one number."""
    a, b, c, d, _, _ = matrix
    return math.sqrt(abs(a * d - b * c))


def quad_matrix(box, corners):
    """Three rows of three numbers that map the box [x, y, width, height] onto four corners, in perspective.

    The corners are top left, top right, bottom right, bottom left.
    """
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = corners
    bx, by, bw, bh = box
    if bw <= 0 or bh <= 0:
        raise ValueError("the area has no width or height, so it cannot be fitted to four corners")
    turns = []
    for p, q, r in (((x0, y0), (x1, y1), (x2, y2)), ((x1, y1), (x2, y2), (x3, y3)),
                    ((x2, y2), (x3, y3), (x0, y0)), ((x3, y3), (x0, y0), (x1, y1))):
        turns.append((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0]))
    if not (all(t > SAME for t in turns) or all(t < -SAME for t in turns)):
        raise ValueError("corners must go round a four-sided shape without dents: top left, top right, bottom right, bottom left")
    # the known solution for the unit square (Heckbert, 1989)
    dx1, dx2, sx = x1 - x2, x3 - x2, x0 - x1 + x2 - x3
    dy1, dy2, sy = y1 - y2, y3 - y2, y0 - y1 + y2 - y3
    det = dx1 * dy2 - dx2 * dy1
    g, h = (sx * dy2 - dx2 * sy) / det, (dx1 * sy - sx * dy1) / det
    square = [[x1 - x0 + g * x1, x3 - x0 + h * x3, x0], [y1 - y0 + g * y1, y3 - y0 + h * y3, y0], [g, h, 1]]
    return [[r[0] / bw, r[1] / bh, r[2] - r[0] * bx / bw - r[1] * by / bh] for r in square]


def quad(box, corners):
    """The same as a function place(x, y)."""
    (a, b, c), (d, e, f), (g, h, i) = quad_matrix(box, corners)

    def place(x, y):
        w = g * x + h * y + i
        if w <= SAME:
            raise ValueError("a point lies too far outside the area for these corners")
        return (a * x + b * y + c) / w, (d * x + e * y + f) / w
    return place


# --- a smooth curve through points ------------------------------------------------------------

def same(p, q):
    return abs(p[0] - q[0]) < SAME and abs(p[1] - q[1]) < SAME


def through(points, straight=False, closed=False):
    """The curve through points, as a path. This is curve rule 1: a centripetal Catmull-Rom curve.

    The same point twice in a row makes a sharp corner. At an end or a corner, the missing neighbour
    is the next point mirrored through this one, so a line between two corners is straight.
    """
    q, corner = [], []
    for p in points:
        if q and same(q[-1], p):
            corner[-1] = True
        else:
            q.append((p[0], p[1]))
            corner.append(False)
    if closed and len(q) > 1 and same(q[0], q[-1]):     # the shape was already closed by hand
        q.pop()
        corner[0] = corner.pop() or corner[0]
    path = [["M", *q[0]]]
    n = len(q)
    for i in range(n if closed and n > 1 else n - 1):
        j = (i + 1) % n
        before = None if straight or corner[i] or (i == 0 and not closed) else q[i - 1]
        after = None if straight or corner[j] or (j == n - 1 and not closed) else q[(j + 1) % n]
        path.append(_catmull_rom(before, q[i], q[j], after))
    if closed:
        path.append(["Z"])
    return path


def _catmull_rom(p0, p1, p2, p3):
    if p0 is None and p3 is None:
        return ["L", *p2]
    p0 = p0 or (2 * p1[0] - p2[0], 2 * p1[1] - p2[1])
    p3 = p3 or (2 * p2[0] - p1[0], 2 * p2[1] - p1[1])
    d1, d2, d3 = math.dist(p0, p1), math.dist(p1, p2), math.dist(p2, p3)
    r1, r2, r3 = math.sqrt(d1), math.sqrt(d2), math.sqrt(d3)    # square roots make it centripetal
    c1 = [(d1 * p2[k] - d2 * p0[k] + (2 * d1 + 3 * r1 * r2 + d2) * p1[k]) / (3 * r1 * (r1 + r2)) for k in (0, 1)]
    c2 = [(d3 * p1[k] - d2 * p3[k] + (2 * d3 + 3 * r3 * r2 + d2) * p2[k]) / (3 * r3 * (r3 + r2)) for k in (0, 1)]
    return ["C", *c1, *c2, *p2]


# --- paths ------------------------------------------------------------------------------------

def warp(path, place):
    """The path with every point, also the control points, moved by the function `place(x, y)`."""
    out = []
    for seg in path:
        new = [seg[0]]
        for i in range(1, len(seg), 2):
            new += place(seg[i], seg[i + 1])
        out.append(new)
    return out


def transform(path, matrix):
    return warp(path, lambda x, y: apply(matrix, x, y))


def split(path):
    """The separate parts of a path. Each begins with M."""
    parts = []
    for seg in path:
        if seg[0] == "M":
            parts.append([])
        parts[-1].append(seg)
    return parts


def curves(path):
    """Every piece as (p0, p1, p2, p3), or (p0, p3) for a straight line. Closing lines are included."""
    x = y = sx = sy = 0
    for seg in path:
        if seg[0] == "M":
            x, y = sx, sy = seg[1:]
        elif seg[0] == "Z":
            if not same((x, y), (sx, sy)):
                yield (x, y), (sx, sy)
            x, y = sx, sy
        elif seg[0] == "L":
            yield (x, y), tuple(seg[1:])
            x, y = seg[1:]
        else:
            yield (x, y), tuple(seg[1:3]), tuple(seg[3:5]), tuple(seg[5:])
            x, y = seg[5:]


def _bezier(p0, p1, p2, p3, t):
    u = 1 - t
    a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]


def _polygon_length(piece):
    return sum(math.dist(p, q) for p, q in zip(piece, piece[1:]))


def cut(path, step=8):
    """The same path in short curves, each at most about `step` pixels, so that it can bend."""
    out = []
    for part in split(path):
        out.append(list(part[0]))
        for piece in curves(part):
            if len(piece) == 2:
                (ax, ay), (bx, by) = piece
                piece = (piece[0], (ax + (bx - ax) / 3, ay + (by - ay) / 3),
                         (bx - (bx - ax) / 3, by - (by - ay) / 3), piece[1])
            n = min(4096, max(1, math.ceil(_polygon_length(piece) / step)))
            for i in range(n):                          # cut off the first 1/(n-i) of what is left
                t, (p0, p1, p2, p3) = 1 / (n - i), piece
                mix = lambda p, q: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                a, b, c = mix(p0, p1), mix(p1, p2), mix(p2, p3)
                d, e = mix(a, b), mix(b, c)
                f = mix(d, e) if i < n - 1 else p3
                out.append(["C", *a, *d, *f])
                piece = (f, e, c, p3)
        if part[-1][0] == "Z":
            out.append(["Z"])
    return out


def bounds(path):
    """The exact [x, y, width, height] around a path, without the width of a brush."""
    xs, ys = [s[-2] for s in path if s[0] == "M"], [s[-1] for s in path if s[0] == "M"]
    for piece in curves(path):
        for axis, out in ((0, xs), (1, ys)):
            v = [p[axis] for p in piece]
            out.append(v[-1])
            if len(v) == 4:
                a, b, c = v[3] - 3 * v[2] + 3 * v[1] - v[0], 2 * (v[2] - 2 * v[1] + v[0]), v[1] - v[0]
                for t in _roots(a, b, c):
                    if 0 < t < 1:
                        u = 1 - t
                        out.append(u * u * u * v[0] + 3 * u * u * t * v[1] + 3 * u * t * t * v[2] + t * t * t * v[3])
    return [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]


def _roots(a, b, c):
    if abs(a) < 1e-9:
        return [-c / b] if abs(b) > 1e-12 else []
    d = b * b - 4 * a * c
    return [] if d < 0 else [(-b + s * math.sqrt(d)) / (2 * a) for s in (1, -1)]


def join(boxes):
    """The box around several boxes."""
    x, y = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return [x, y, max(b[0] + b[2] for b in boxes) - x, max(b[1] + b[3] for b in boxes) - y]


class Line:
    """One part of a path as many short steps, to ask for lengths and positions."""

    def __init__(self, part):
        self.points, self.at = [tuple(part[0][1:])], [0.0]
        self.joints, self.corners = [0.0], []            # distances where a piece ends, and where the line turns sharply
        for piece in curves(part):
            first = len(self.points)
            if len(piece) == 2:
                steps = [piece[1]]
            else:
                n = min(4096, max(16, math.ceil(_polygon_length(piece))))
                steps = [_bezier(*piece, i / n) for i in range(1, n)] + [piece[3]]
            for p in steps:
                d = math.dist(p, self.points[-1])
                if d > 1e-9:
                    self.points.append(p)
                    self.at.append(self.at[-1] + d)
            if first > 1 and len(self.points) > first and self._sharp(first - 1):
                self.corners.append(self.at[first - 1])
            self.joints.append(self.at[-1])
        self.length = self.at[-1]

    def _sharp(self, i):
        (ax, ay), (bx, by), (cx, cy) = self.points[i - 1:i + 2]
        ux, uy, vx, vy = bx - ax, by - ay, cx - bx, cy - by
        return ux * vx + uy * vy < SHARP * math.hypot(ux, uy) * math.hypot(vx, vy)

    def point(self, distance):
        i = min(max(bisect.bisect_left(self.at, distance), 1), len(self.at) - 1)
        if len(self.at) == 1:
            return self.points[0]
        a, b = self.at[i - 1], self.at[i]
        t = min(1.0, max(0.0, (distance - a) / (b - a)))
        (px, py), (qx, qy) = self.points[i - 1], self.points[i]
        return px + (qx - px) * t, py + (qy - py) * t

    def even(self, spacing):
        """Distances about `spacing` apart. Corners and both ends are always among them."""
        if self.length == 0:
            return [0.0]
        out, stops = [0.0], [0.0, *self.corners, self.length]
        for a, b in zip(stops, stops[1:]):
            n = max(1, math.ceil((b - a) / spacing - 1e-9))
            out += [a + (b - a) * i / n for i in range(1, n)] + [b]
        return out


def blend(pairs, position):
    """The value at a position in a sorted list of [position, value]. A value is a number or a list of numbers."""
    i = bisect.bisect_right([p[0] for p in pairs], position)
    if i == 0:
        return pairs[0][1]
    if i == len(pairs):
        return pairs[-1][1]
    (a, v), (b, w) = pairs[i - 1], pairs[i]
    t = (position - a) / (b - a)
    if isinstance(v, (list, tuple)):
        return [p + (q - p) * t for p, q in zip(v, w)]
    return v + (w - v) * t


# --- SVG path text ----------------------------------------------------------------------------

_NUMBER = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")
_GAP = re.compile(r"[\s,]*")
_COUNT = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def svg_path(text, several=False):
    """SVG path text as a path of M, L, C and Z in absolute numbers.

    A line must be one continuous path. With `several`, as for a fill, it may have more parts.
    """
    out = []
    x = y = sx = sy = 0.0                               # the pen, and where this part began
    last = None                                         # (command, control point) for S and T
    for cmd, v in _commands(text):
        up, rel = cmd.upper(), cmd.islower()
        if not out and up != "M":
            raise ValueError(f"an SVG path starts with M, not with {cmd}")
        if out and out[-1][0] == "Z" and up not in "MZ":
            out.append(["M", x, y])                     # drawing goes on after Z: a new part
        if up == "Z":
            if out[-1][0] != "Z":
                out.append(["Z"])
            x, y, last = sx, sy, None
            continue
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if up == "H":
            x, last = v[0] + ox, None
            out.append(["L", x, y])
            continue
        if up == "V":
            y, last = v[0] + oy, None
            out.append(["L", x, y])
            continue
        if up == "A":
            ex, ey = v[5] + ox, v[6] + oy
            out += _arc(x, y, v[0], v[1], v[2], v[3], v[4], ex, ey)
            x, y, last = ex, ey, None
            continue
        p = [(v[i] + ox, v[i + 1] + oy) for i in range(0, len(v), 2)]
        kind = None
        if up == "M":
            sx, sy = p[0]
            out.append(["M", *p[0]])
        elif up == "L":
            out.append(["L", *p[0]])
        elif up in "CS":
            if up == "S":                               # the first control point mirrors the last one
                p.insert(0, (2 * x - last[1][0], 2 * y - last[1][1]) if last and last[0] == "C" else (x, y))
            out.append(["C", *p[0], *p[1], *p[2]])
            kind = ("C", p[1])
        else:
            if up == "T":
                p.insert(0, (2 * x - last[1][0], 2 * y - last[1][1]) if last and last[0] == "Q" else (x, y))
            (qx, qy), (ex, ey) = p
            out.append(["C", x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y), ex + 2 / 3 * (qx - ex), ey + 2 / 3 * (qy - ey), ex, ey])
            kind = ("Q", p[0])
        x, y = p[-1]
        last = kind
    parts = [p for p in split(out) if len(p) > 1]
    if not parts:
        raise ValueError("the SVG path draws nothing: after M it needs at least one line or curve")
    if len(parts) > 1 and not several:
        raise ValueError(f"a line is one continuous path, but this SVG path has {len(parts)} parts. "
                         "Make one stroke for each part; only a fill can have several")
    return [seg for part in parts for seg in part]


def _commands(text):
    """Split path text into (command, numbers). Repeated numbers repeat the command."""
    i, cmd = _GAP.match(text).end(), None
    while i < len(text):
        c = text[i]
        if c.upper() in _COUNT and c.isascii():
            cmd, i = c, _GAP.match(text, i + 1).end()
            if c in "Zz":
                yield c, []
                cmd = None
                continue
        elif cmd is None:
            raise ValueError(f"unexpected {c!r} at position {i} in the SVG path")
        values = []
        for k in range(_COUNT[cmd.upper()]):
            if cmd in "Aa" and k in (3, 4):             # flags are one digit and may touch the next number
                if text[i:i + 1] not in ("0", "1"):
                    raise ValueError(f"an arc flag at position {i} in the SVG path is not 0 or 1")
                values.append(int(text[i]))
                i += 1
            else:
                m = _NUMBER.match(text, i)
                if not m:
                    raise ValueError(f"{cmd} needs {_COUNT[cmd.upper()]} numbers, near position {i} in the SVG path")
                values.append(float(m.group()))
                if not abs(values[-1]) < MOST:
                    raise ValueError(f"the number {m.group()} in the SVG path is too large")
                i = m.end()
            i = _GAP.match(text, i).end()
        yield cmd, values
        cmd = {"M": "L", "m": "l"}.get(cmd, cmd)        # more numbers after M are lines


def _arc(x1, y1, rx, ry, turn, large, sweep, x2, y2):
    """An SVG arc as curves of at most 90 degrees. The steps are those of the SVG standard, appendix B.2.4."""
    if same((x1, y1), (x2, y2)):
        return []
    rx, ry = abs(rx), abs(ry)
    if rx < SAME or ry < SAME:
        return [["L", x2, y2]]
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    px, py = c * dx + s * dy, -s * dx + c * dy
    grow = (px / rx) ** 2 + (py / ry) ** 2
    if grow > 1:                                        # too small to reach: enlarge the ellipse
        rx, ry = rx * math.sqrt(grow), ry * math.sqrt(grow)
    q = (rx * py) ** 2 + (ry * px) ** 2
    k = math.sqrt(max(0.0, ((rx * ry) ** 2 - q) / q)) * (-1 if large == sweep else 1)
    qx, qy = k * rx * py / ry, -k * ry * px / rx
    cx, cy = c * qx - s * qy + (x1 + x2) / 2, s * qx + c * qy + (y1 + y2) / 2
    start = math.atan2((py - qy) / ry, (px - qx) / rx)
    angle = math.atan2((-py - qy) / ry, (-px - qx) / rx) - start
    if sweep and angle < 0:
        angle += 2 * math.pi
    elif not sweep and angle > 0:
        angle -= 2 * math.pi
    n = max(1, math.ceil(abs(angle) / (math.pi / 2) - 1e-9))
    h = 4 / 3 * math.tan(angle / n / 4)
    frame = [c * rx, s * rx, -s * ry, c * ry, cx, cy]
    out = []
    for i in range(n):
        a, b = start + angle * i / n, start + angle * (i + 1) / n
        p1 = apply(frame, math.cos(a) - h * math.sin(a), math.sin(a) + h * math.cos(a))
        p2 = apply(frame, math.cos(b) + h * math.sin(b), math.sin(b) - h * math.cos(b))
        out.append(["C", *p1, *p2, *apply(frame, math.cos(b), math.sin(b))])
    out[-1][5:] = [x2, y2]                              # end exactly where the text says
    return out


# --- SVG files --------------------------------------------------------------------------------

_UNITS = {"": 1, "px": 1, "pt": 96 / 72, "pc": 16, "in": 96, "cm": 96 / 2.54, "mm": 96 / 25.4, "q": 96 / 101.6}
_LENGTH = re.compile(r"\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*([a-zA-Z%]*)\s*$")
_HIDDEN = {"defs", "symbol", "clipPath", "mask", "marker", "pattern", "linearGradient", "radialGradient",
           "title", "desc", "metadata", "script", "filter", "namedview"}
_STYLES = ("fill", "stroke", "display", "visibility")


def safe_svg(data):
    """Parse an SVG from bytes or text. Refuses entities and anything that points outside the file."""
    if isinstance(data, bytes):
        try:
            data = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("the SVG file is not UTF-8 text") from None
    kind = re.search("<!DOCTYPE", data, re.I)
    if kind:                                            # a plain one is harmless, and expat would not follow it
        start, end = kind.start(), data.find(">", kind.start())
        if end < 0 or "[" in data[start:end]:
            raise ValueError("the SVG file defines entities, which are not allowed")
        data = data[:start] + data[end + 1:]
    if re.search("<!ENTITY|<!DOCTYPE", data, re.I):
        raise ValueError("the SVG file defines entities, which are not allowed")
    if re.search(r"<\?xml-stylesheet|@import", data, re.I):
        raise ValueError("the SVG file loads a style sheet from outside, which is not allowed")
    data = re.sub(r"^\s*<\?xml[^>]*\?>", "", data)      # its encoding no longer applies
    try:
        root = ET.fromstring(data)
    except ET.ParseError as err:
        raise ValueError(f"the SVG file cannot be read: {err}") from None
    if _tag(root) != "svg":
        raise ValueError("this is not an SVG file")
    for node in root.iter():
        for key, value in node.attrib.items():
            outside = key.split("}")[-1] in ("href", "src") and not re.match(r"\s*(#|data:|$)", value) and _tag(node) != "a"
            if outside or _links_out(value):
                raise ValueError(f"the SVG file refers to something outside itself ({value.strip()[:60]!r}), which is not allowed")
        if _tag(node) == "style" and _links_out(node.text or ""):
            raise ValueError("the SVG file loads something from outside in its styles, which is not allowed")
    return root


def _links_out(text):
    """Does a style point outside the file? Written without patterns that a hostile file can make slow."""
    return any(not text[m.end():m.end() + 100].lstrip(" \t\r\n'\"").lower().startswith(("#", "data:"))
               for m in re.finditer(r"url\(", text, re.I))


def _tag(node):
    return node.tag.split("}")[-1] if isinstance(node.tag, str) else ""


def _length(text, whole=0, default=0.0):
    if text is None or text.strip() in ("", "auto"):
        return default
    m = _LENGTH.match(text) if len(text) < 100 else None
    if not m or (m[2] != "%" and m[2].lower() not in _UNITS):
        raise ValueError(f"the SVG file has a length that cannot be read: {text[:30]!r}")
    value = float(m[1]) * (whole / 100 if m[2] == "%" else _UNITS[m[2].lower()])
    if not abs(value) < MOST:
        raise ValueError(f"the SVG file has a number that is too large: {text[:30]!r}")
    return value


def _numbers(text):
    out = [float(n) for n in _NUMBER.findall(text or "")]
    if not all(abs(n) < MOST for n in out):
        raise ValueError("the SVG file has a number that is too large")
    return out


def svg_transform(text):
    """The matrix of an SVG `transform` attribute."""
    m, rest = IDENTITY, text or ""
    for name, inner in re.findall(r"\b([a-zA-Z]+)[ \t\r\n]{0,9}\(([^()]*)\)", rest):
        v = _numbers(inner)
        rad = [math.radians(n) for n in v]
        try:
            if name == "matrix":
                a, b, c, d, e, f = v
                step = [a, b, c, d, e, f]
            elif name == "translate":
                step = [1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0]
            elif name == "scale":
                step = [v[0], 0, 0, v[-1], 0, 0]
            elif name == "rotate":
                step = change((v[1], v[2]) if len(v) == 3 else (0, 0), turn=v[0])
            elif name == "skewX":
                step = [1, 0, math.tan(rad[0]), 1, 0, 0]
            elif name == "skewY":
                step = [1, math.tan(rad[0]), 0, 1, 0, 0]
            else:
                raise ValueError
        except (ValueError, IndexError):
            raise ValueError(f"the SVG file has a transform that cannot be read: {name}({inner})") from None
        m = multiply(m, step)
    return m


def _ellipse(cx, cy, rx, ry):
    if rx <= 0 or ry <= 0:
        return None
    k = 4 / 3 * math.tan(math.pi / 8)
    path = [["M", 1, 0], ["C", 1, k, k, 1, 0, 1], ["C", -k, 1, -1, k, -1, 0],
            ["C", -1, -k, -k, -1, 0, -1], ["C", k, -1, 1, -k, 1, 0], ["Z"]]
    return transform(path, [rx, 0, 0, ry, cx, cy])


def _shape(node, width, height):
    """The path of one basic shape, or None if it draws nothing."""
    kind = _tag(node)
    across = lambda k: _length(node.get(k), width)
    down = lambda k: _length(node.get(k), height)
    if kind == "path":
        return svg_path(node.get("d"), several=True) if (node.get("d") or "").strip() not in ("", "none") else None
    if kind == "circle":
        r = _length(node.get("r"), math.hypot(width, height) / math.sqrt(2))
        return _ellipse(across("cx"), down("cy"), r, r)
    if kind == "ellipse":
        rx, ry = _length(node.get("rx"), width, None), _length(node.get("ry"), height, None)
        return _ellipse(across("cx"), down("cy"), ry if rx is None else rx, rx if ry is None else ry) if (rx or ry) else None
    if kind == "line":
        return [["M", across("x1"), down("y1")], ["L", across("x2"), down("y2")]]
    if kind in ("polyline", "polygon"):
        v = _numbers(node.get("points"))
        if len(v) < 4:
            return None
        path = [["L", v[i], v[i + 1]] for i in range(0, len(v) - 1, 2)]
        path[0][0] = "M"
        return path + ([["Z"]] if kind == "polygon" else [])
    x, y, w, h = across("x"), down("y"), across("width"), down("height")
    if w <= 0 or h <= 0:
        return None
    rx, ry = _length(node.get("rx"), width, None), _length(node.get("ry"), height, None)
    rx, ry = (ry or 0) if rx is None else rx, (rx or 0) if ry is None else ry
    rx, ry = min(max(rx, 0), w / 2), min(max(ry, 0), h / 2)
    if not rx or not ry:
        return [["M", x, y], ["L", x + w, y], ["L", x + w, y + h], ["L", x, y + h], ["Z"]]
    return svg_path(f"M{x + rx} {y}H{x + w - rx}A{rx} {ry} 0 0 1 {x + w} {y + ry}V{y + h - ry}A{rx} {ry} 0 0 1 {x + w - rx} {y + h}"
                    f"H{x + rx}A{rx} {ry} 0 0 1 {x} {y + h - ry}V{y + ry}A{rx} {ry} 0 0 1 {x + rx} {y}Z")


def svg_file(data):
    """The shapes of an SVG file, in painting order.

    Returns {"box": [x, y, width, height], "shapes": [{"path", "fill", "stroke"}], "left_out": [names]}.
    `fill` and `stroke` are the texts in the file, or None when the file does not say. Positions are in the
    units of the viewBox, and `box` is the visible area. `left_out` names what cannot become a line.
    """
    root = safe_svg(data)
    view = _numbers(root.get("viewBox"))
    if len(view) == 4 and view[2] > 0 and view[3] > 0:
        box = view
    else:
        box = [0, 0, _length(root.get("width"), 0), _length(root.get("height"), 0)]
    ids = {n.get("id"): n for n in root.iter() if n.get("id")}
    shapes, left_out, seen = [], set(), 0
    stack = [(root, IDENTITY, {}, 0)]
    while stack:
        node, matrix, style, uses = stack.pop()
        seen += 1
        if seen > 20000:
            raise ValueError("the SVG file has too many parts")
        kind = _tag(node)
        if not kind or (kind in _HIDDEN and not (kind == "symbol" and uses)):
            continue
        given = dict(p.split(":", 1) for p in (node.get("style") or "").split(";") if ":" in p)
        given = {k.strip(): v.replace("!important", "").strip() for k, v in given.items()}
        style = {**style, **{k: node.get(k).strip() for k in _STYLES if node.get(k)}, **{k: given[k] for k in _STYLES if k in given}}
        style = {k: v for k, v in style.items() if v != "inherit"}
        if style.get("display") == "none":
            continue
        matrix = multiply(matrix, svg_transform(node.get("transform")))
        if kind in ("path", "rect", "circle", "ellipse", "line", "polyline", "polygon"):
            path = _shape(node, box[2], box[3])
            if path and style.get("visibility") not in ("hidden", "collapse"):
                shapes.append({"path": transform(path, matrix), "fill": style.get("fill"), "stroke": style.get("stroke")})
        elif kind == "use":
            link = next((v for k, v in node.attrib.items() if k.split("}")[-1] == "href"), "")
            target = ids.get(link.strip()[1:])
            if uses > 8:
                raise ValueError("the SVG file has parts that use each other without end")
            if target is not None:
                shift = [1, 0, 0, 1, _length(node.get("x"), box[2]), _length(node.get("y"), box[3])]
                stack.append((target, multiply(matrix, shift), style, uses + 1))
        elif kind in ("svg", "g", "a", "switch", "symbol"):
            if kind == "svg" and node is not root and (node.get("viewBox") or node.get("x") or node.get("y")):
                left_out.add("svg inside svg")
                continue
            stack += [(child, matrix, style, uses) for child in reversed(node)]
        else:
            left_out.add(kind)
    if not shapes:
        raise ValueError("the SVG file has no lines or shapes")
    if box[2] <= 0 or box[3] <= 0:
        box = join([bounds(s["path"]) for s in shapes])
    return {"box": box, "shapes": shapes, "left_out": sorted(left_out)}
