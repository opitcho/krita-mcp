# SPDX-License-Identifier: MIT
"""Checks of what an agent sends. Each refusal is a sentence that says how to do it right."""
import os
import re
from difflib import get_close_matches

from common import geometry as g
from common.formats import need, number
from common import strokes as st
from common.paints import PAINTS

from . import pictures as pic

MOST_STROKES, MOST_POINTS, FAR, MOST_FRAME = 500, 2000, 100_000, 100_000
PICTURES = (".png", ".jpg", ".jpeg", ".webp")
OIL = {"load": (0.1, 2), "length": (0.5, 100), "mix": (0, 1), "relief": (0, 2), "bristles": (4, 400), "taper": (0, 1), "round": (0, 1), "grain": (0, 1)}
PAINT = ("brush", "color", "size", "opacity", "erase", "wet", "pigment", *OIL, "colors", "seed")
PLACE = ("at", "width", "height", "turn", "mirror")
KINDS = {                    # what each kind of entry in `strokes` can have
    "copy": ("copy", "strokes", "move", "scale", "turn", "mirror", *PAINT),
    "image": ("image", "crop", "clear", "mask", *PLACE, "corners", "adjust", "opacity", "blend"),
    "svg": ("svg", *PLACE, *PAINT),
    "path": ("path", "pressure", "tilt", "time", "fill", "soften", *PAINT),
    "points": ("points", "straight", "fill", "soften", *PAINT),
    "wait": ("wait",), "dry": ("dry",), "tilt": ("tilt",),      # between strokes of watercolour
}
REST_OF_POINT = (("pressure", 0, 1), ("tilt_x", -60, 60), ("tilt_y", -60, 60), ("milliseconds", 0, 3_600_000))
STORED = ("n", "order", "frame", "painter", "curve", "on_line")     # `strokes` returns these; sent back, they mean nothing


def closest(name, names):
    """' Did you mean ...?' or nothing. Upper and lower case count as the same."""
    lower = {str(n).lower(): str(n) for n in names}
    found = get_close_matches(str(name).lower(), lower, 3, 0.5)
    return f" Did you mean {' or '.join(repr(lower[f]) for f in found)}?" if found else ""


def known(given, names, where):
    need(isinstance(given, dict), f"{where} must be an object, such as {{...}}")
    for key in given:
        need(key in names, f"{where} has no {key!r}.{closest(key, names)} It can have: {', '.join(names)}")


def in_range(value, low, high, where):
    need(number(value) and low <= value <= high, f"{where} must be a number from {low:g} to {high:g}, not {value!r}")
    return value


def whole(value, low, high, where):
    need(number(value) and value == int(value) and low <= value <= high, f"{where} must be a whole number from {low} to {high}, not {value!r}")
    return int(value)


def point(p, where):
    need(isinstance(p, (list, tuple)) and len(p) == 2 and all(number(v) and abs(v) <= FAR for v in p),
         f"{where} must be a point [x, y] in document pixels, not {p!r}")
    return list(p)


def points(value, least, where):
    need(isinstance(value, list) and len(value) >= least, f"{where} must be a list of at least {least} points [x, y]")
    return [point(p, f"{where}[{i}]") for i, p in enumerate(value)]


def area(value, where="area"):
    need(isinstance(value, (list, tuple)) and len(value) == 4 and all(number(v) and abs(v) <= FAR for v in value),
         f"{where} must be [x, y, width, height] in pixels")
    need(value[2] > 0 and value[3] > 0, f"{where} needs a width and height above 0")
    return list(value)


def layer(name, where="layer"):
    need(isinstance(name, str) and name.strip("/ ") and all(p.strip() for p in name.strip("/").split("/")),
         f"{where} must be the name of a section, such as \"left/edge\", not {name!r}")
    return name.strip("/")


def names(value, where):
    value = [value] if isinstance(value, str) else value
    need(isinstance(value, (list, tuple)) and value, f"{where} must be a list of section or folder names")
    return [layer(n, f"{where}[{i}]") for i, n in enumerate(value)]


def change(entry, where, scale=True):
    """move, scale, turn and mirror, which mean the same everywhere."""
    if entry.get("move") is not None:
        point(entry["move"], f"{where} move")
    if scale and entry.get("scale") is not None:
        in_range(entry["scale"], 0.001, 1000, f"{where} scale")
    if entry.get("turn") is not None:
        in_range(entry["turn"], -36000, 36000, f"{where} turn (degrees, positive is clockwise)")
    need(entry.get("mirror") in (None, "x", "y"), f'{where} mirror must be "x" (swaps left and right) or "y" (swaps top and bottom)')


def corners(value, where):
    value = points(value, 4, where)
    need(len(value) == 4, f"{where} must be four points: top left, top right, bottom right, bottom left")
    g.quad([0, 0, 1, 1], value)
    return value


def adjust(value, where):
    known(value, pic.ADJUST, f"{where} adjust")
    for key, v in value.items():
        low, high = {"hue": (-360, 360), "blur": (0, 500), "sharpen": (0, 10)}.get(key, (-1, 5))
        in_range(v, low, high, f"{where} adjust {key}")
    return value


# --- strokes ----------------------------------------------------------------------------------

def color(value, key):
    """{key: "#rrggbb"}, and also paint when it is the name of a watercolour paint, such as "burnt sienna"."""
    name = " ".join(str(value).lower().replace("_", " ").split())
    if name in PAINTS:
        return {key: PAINTS[name], "paint": name}
    try:
        return {key: pic.color(value)}
    except ValueError as err:
        raise ValueError(f"{err}. A watercolour paint has a name, such as ultramarine.{closest(value, PAINTS)}") from None


def paint(entry, where):
    """Brush, colour, size, opacity and erase. A brush is a name, or an object that also holds the others."""
    out = {}
    if entry.get("brush") is not None:
        brush = entry["brush"]
        brush = {"name": brush} if isinstance(brush, str) else brush
        known(brush, ("name", *PAINT[1:-1]), f"{where} brush")
        need(brush.get("name") is None or (isinstance(brush["name"], str) and brush["name"].strip()), f"{where}: the brush name must be text")
        out = {**paint({k: v for k, v in brush.items() if k != "name"}, f"{where} brush"), **({"brush": brush["name"]} if brush.get("name") else {})}
    if entry.get("color") is not None:
        out.update(color(entry["color"], "color"))
    if entry.get("size") is not None:
        out["size"] = in_range(entry["size"], 0.01, 10000, f"{where} size")
    if entry.get("opacity") is not None:
        out["opacity"] = in_range(entry["opacity"], 0, 1, f"{where} opacity")
    for key, high in (("wet", 5), ("pigment", 4)):
        if entry.get(key) is not None:
            out[key] = in_range(entry[key], 0, high, f"{where} {key}")
    for key, limits in OIL.items():
        if entry.get(key) is not None:
            out[key] = in_range(entry[key], *limits, f"{where} {key}")
    if entry.get("colors") is not None:
        more = entry["colors"]
        need(isinstance(more, list) and 1 <= len(more) <= 3, f'{where} colors must be 1 to 3 colours beside color, such as ["#7a93b5", "#b0492f"]')
        out["colors"] = [color(one, "color")["color"] for one in more]
    if entry.get("erase") is not None:
        need(isinstance(entry["erase"], bool), f"{where} erase must be true or false")
        out["erase"] = entry["erase"]
    if entry.get("seed") is not None:
        out["seed"] = whole(entry["seed"], 0, 2 ** 32 - 1, f"{where} seed")
    return out


def along(value, where, check):
    """Values along a path as [position, value] pairs. Plain values are spread evenly."""
    if not isinstance(value, list):
        value = [value]
    need(value, f"{where} is empty")
    pair = lambda v: isinstance(v, list) and len(v) == 2 and (check is not tilt or isinstance(v[1], list))
    if all(pair(v) for v in value):
        out = [[in_range(p, 0, 1, f"{where} position"), check(v, where)] for p, v in value]
        need(all(a[0] <= b[0] for a, b in zip(out, out[1:])), f"{where}: the positions must rise from 0 to 1")
        return out
    need(not any(pair(v) for v in value), f"{where} mixes plain values with [position, value] pairs. Use one of the two")
    last = max(1, len(value) - 1)
    return [[i / last, check(v, where)] for i, v in enumerate(value)]


def pressure(v, where):
    return in_range(v, 0, 1, where)


def tilt(v, where):
    need(isinstance(v, list) and len(v) == 2, f"{where} values are [tilt_x, tilt_y] in degrees, evenly spread or as [position, [tilt_x, tilt_y]]")
    return [in_range(t, -60, 60, where) for t in v]


def time(v, where):
    return in_range(v, 0, 3_600_000, f"{where} (milliseconds)")


def stroke(entry, where):
    """One entry with points or a path, in the form that is sent to Krita."""
    out = paint(entry, where)
    filled = entry.get("fill") is not None
    if "points" in entry:
        pts = entry["points"]
        need(isinstance(pts, list) and pts, f"{where} points must be a list of [x, y, pressure, tilt_x, tilt_y, milliseconds]. Only x and y are required")
        need(len(pts) <= MOST_POINTS, f"{where} has {len(pts)} points. The most is {MOST_POINTS}")
        for i, p in enumerate(pts):
            spot = f"{where} point {i}"
            need(isinstance(p, list) and 2 <= len(p) <= 6, f"{spot} must be [x, y, pressure, tilt_x, tilt_y, milliseconds], not {p!r}")
            point(p[:2], spot)
            for v, (key, low, high) in zip(p[2:], REST_OF_POINT):
                in_range(v, low, high, f"{spot} {key}")
        need(not filled or len({(p[0], p[1]) for p in pts}) > 2, f"{where}: a fill needs at least 3 different points")
        out["points"] = pts
        if entry.get("straight") is not None:
            need(isinstance(entry["straight"], bool), f"{where} straight must be true or false")
            out["straight"] = entry["straight"]
    else:
        path = entry["path"]
        if isinstance(path, str):
            path = g.svg_path(path, several=filled)
        else:                                       # as `strokes` returns it
            st.check({"n": 0, "order": 0, "frame": 0, "painter": "krita", "opacity": 1, "path": path, "brush": "", "size": 1,
                      "color": "", "seed": 0, "erase": False, "curve": 1, **({"fill": ""} if filled else {})})
        need(len(path) <= MOST_POINTS, f"{where} has {len(path)} pieces. The most is {MOST_POINTS}")
        need(all(abs(v) <= FAR for s in path for v in s[1:]), f"{where}: the path goes more than {FAR} pixels away")
        out["path"] = path
        for key, check in (("pressure", pressure), ("tilt", tilt), ("time", time)):
            if entry.get(key) is not None:
                need(not filled, f"{where}: a fill has no {key}")
                out[key] = along(entry[key], f"{where} {key}", check)
    if filled:
        out.pop("paint", None)
        out.update(color(entry["fill"], "fill"))
        out["soften"] = in_range(entry.get("soften") or 0, 0, 1000, f"{where} soften")
        x, y, w, h = g.bounds(st.outline(out))
        need(w > 0 and h > 0, f"{where}: the filled shape has no area")
    else:
        need(entry.get("soften") is None, f"{where}: soften works only with fill")
    return out


def kind(entry, where):
    """Which kind of entry this is. Refuses unknown keys."""
    need(isinstance(entry, dict), f"{where} must be an object, such as {{\"points\": [[512, 340], [597, 331]]}}")
    found = [k for k in KINDS if k in entry and (k != "tilt" or "path" not in entry)]
    if "copy" in found:
        found = ["copy"]
    need(len(found) == 1, f"{where} needs exactly one of points, path, image, svg or copy; or, between strokes of watercolour, wait, dry or tilt")
    known({k: v for k, v in entry.items() if k not in STORED}, KINDS[found[0]], where)
    return found[0]


def mark(entry, where):
    """What happens between two strokes of watercolour."""
    if "wait" in entry:
        return {"wait": whole(entry["wait"], 1, 5000, f"{where} wait (steps of the water: 60 is a little, 150 is half dry)")}
    if "dry" in entry:
        need(entry["dry"] is True, f"{where} dry must be true")
        return {"dry": True}
    need(isinstance(entry["tilt"], (list, tuple)) and len(entry["tilt"]) == 2, f"{where} tilt must be [x, y] in degrees, such as [0, 8]: the paint runs down")
    return {"tilt": [in_range(v, -20, 20, f"{where} tilt") for v in entry["tilt"]]}


def image(entry, where):
    change(entry, where)
    for key in ("width", "height"):
        if entry.get(key) is not None:
            in_range(entry[key], 0.1, FAR, f"{where} {key}")
    if entry.get("at") is not None:
        point(entry["at"], f"{where} at")
    if entry.get("corners") is not None:
        corners(entry["corners"], f"{where} corners")
    if entry.get("opacity") is not None:
        in_range(entry["opacity"], 0, 1, f"{where} opacity")
    if entry.get("adjust") is not None:
        adjust(entry["adjust"], where)
    if entry.get("crop") is not None:
        crop(entry["crop"], f"{where} crop")
    if entry.get("clear") is not None:
        pic.color(entry["clear"])
    need(entry.get("blend") is None or isinstance(entry["blend"], str), f"{where} blend must be the name of a blend mode, such as \"multiply\"")


def crop(value, where):
    need(isinstance(value, list) and value, f"{where} must be [x, y, width, height] or a list of points")
    return points(value, 3, where) if isinstance(value[0], (list, tuple)) else area(value, where)


# --- brushes and animation --------------------------------------------------------------------

CURVE = re.compile(r"\s*[\d.]+\s*,\s*[\d.]+\s*(;\s*[\d.]+\s*,\s*[\d.]+\s*)+;?\s*$")


def settings(value):
    need(isinstance(value, dict), 'settings must be an object, such as {"spacing": 0.3, "size_by_pressure": "0,0.3; 1,1"}')
    for key, v in value.items():
        need(isinstance(v, (str, bool)) or number(v), f"the setting {key!r} must be a number, a text, or true or false")
        if re.search(r"_by_\w+$", key):
            ok = isinstance(v, str) and CURVE.match(v)
            try:
                ok = ok and all(0 <= float(n) <= 1 for n in re.split("[,;]", v) if n.strip())
            except ValueError:
                ok = False
            need(ok, f"the setting {key!r} must be a curve of input,output pairs from 0 to 1, such as \"0,0.3; 1,1\"")
    return value


def movement(parts, poses, swaps):
    """The three lists of `animate`, one by one. What does not fit together is checked in common/movement.py."""
    need(parts or swaps, "animate needs parts with poses, or swaps")
    for i, p in enumerate(parts):
        where = f"parts[{i}]"
        known(p, ("name", "layers", "pivot", "bend", "parent"), where)
        need(isinstance(p.get("name"), str) and p["name"], f"{where} needs a name")
        p["layers"] = names(p.get("layers"), f"{where} layers")
        need(p.get("pivot") is not None, f"{where} needs a pivot [x, y], the point it turns around")
        point(p["pivot"], f"{where} pivot")
        if p.get("bend") is not None:
            need(len(points(p["bend"], 2, f"{where} bend")) == 2, f"{where} bend must be two points: where it starts to move, and from where it moves fully")
    for i, p in enumerate(poses):
        where = f"poses[{i}]"
        known(p, ("part", "at", "take", "turn", "move", "scale"), where)
        need(isinstance(p.get("part"), str), f"{where} needs the name of a part")
        p["at"] = whole(p.get("at"), 0, MOST_FRAME, f"{where} at (the frame where it starts)")
        p["take"] = whole(p.get("take") or 0, 0, MOST_FRAME, f"{where} take (how many frames it takes)")
        need(any(p.get(k) is not None for k in ("turn", "move", "scale")), f"{where} needs turn, move or scale")
        change(p, where)
    for i, s in enumerate(swaps):
        where = f"swaps[{i}]"
        known(s, ("show", "instead_of", "at", "for"), where)
        s["show"], s["instead_of"] = layer(s.get("show"), f"{where} show"), layer(s.get("instead_of"), f"{where} instead_of")
        s["at"] = whole(s.get("at"), 0, MOST_FRAME, f"{where} at")
        s["for"] = whole(s.get("for"), 1, MOST_FRAME, f"{where} for (how many frames)")


# --- files ------------------------------------------------------------------------------------

class Folder:
    """The drawing folder. Every file name of an agent goes through here."""

    def __init__(self, root):
        self.root = os.path.realpath(os.path.expanduser(root))

    def usable(self):
        """Some programs start their servers in / or in the home folder. Those would open every file to an agent."""
        return os.path.isdir(self.root) and self.root not in ("/", os.path.realpath(os.path.expanduser("~")))

    def full(self, name, endings, what="file", must_exist=True):
        need(isinstance(name, str) and name.strip() and "\0" not in name, f"{what} must be a file name")
        need(self.usable(), "there is no drawing folder. Set KRITA_CORE_DRAWINGS, or \"drawings\" in config.json, to an existing folder that is only for drawings, and start the server again")
        path = os.path.realpath(os.path.join(self.root, name))
        need(path.startswith(self.root.rstrip(os.sep) + os.sep), f"{name} is outside the drawing folder. Only files inside it can be used")
        need(path.lower().endswith(tuple(endings)), f"{what} {name!r} must end in {' or '.join(endings)}")
        need(not os.path.isdir(path), f"{name} is a folder")
        if must_exist and not os.path.isfile(path):
            raise ValueError(f"there is no file {name} in the drawing folder.{closest(self.short(path), self.files(endings))}")
        return path

    def files(self, endings):
        found = []
        for folder, inside, files in os.walk(self.root):
            inside[:] = [d for d in inside if not d.startswith(".")]
            found += [self.short(os.path.join(folder, f)) for f in files if f.lower().endswith(tuple(endings))]
            if len(found) > 5000:
                break
        return found

    def short(self, path):
        return os.path.relpath(path, self.root)
