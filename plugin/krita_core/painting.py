# SPDX-License-Identifier: GPL-3.0-or-later
"""From what an agent sends to strokes as they are stored, and from stored strokes to jobs for the C++ library."""
import math
import random
import re

from . import assets, nodes, paths
from .common import geometry as g
from .common import strokes as st
from .errors import ToolError, nearest

KEPT = ("points straight path pressure tilt time fill soften opacity size color erase seed brush image prepared pixels matrix "
        "blend crop clear mask corners adjust inside inside_matrix").split()
SETTINGS = ("name", "size", "color", "opacity", "erase")
DEFAULTS = {"size": 10, "color": "#000000", "opacity": 1, "erase": False}
_names = {}                 # name as an agent writes it -> name in Krita
_in_parts = {}              # name in Krita -> repaints_in_parts


# ---- brushes ----

def brush_name(stored):
    """`soft graphite@2` -> `soft graphite`"""
    return re.sub(r"@\d+$", "", stored)


def find_brush(name):
    """The name as Krita knows it. Some names are written with _ for a space."""
    from krita import Krita
    if name not in _names:
        every = Krita.instance().resources("preset")
        found = [one for one in (name, name.replace(" ", "_"), name.replace("_", " ")) if one in every]
        if not found:
            raise ToolError(f"There is no brush {name}.", nearest(name, every))
        _names[name] = found[0]
    return _names[name]


def repaints_in_parts(name):
    """Can a part of a layer be painted again alone? Not when the brush picks up colour from around it, when its
    marks land far from the line, or when we are not sure."""
    from krita import Krita, Preset
    if name not in _in_parts:
        xml = Preset(Krita.instance().resources("preset")[find_brush(name)]).toXML()
        engine = re.search(r'paintopid="(\w+)"', xml)
        far = re.search(r'name="(?:PressureScatter|MaskingBrush/Enabled)"[^>]*>\s*(?:<!\[CDATA\[)?true', xml)
        _in_parts[name] = bool(engine) and engine[1] == "paintbrush" and not far
    return _in_parts[name]


# ---- to stored strokes ----

def complete(doc, entries, brush, last, inside, frame):
    """Strokes in their stored form, without numbers. Nothing in the drawing has changed yet, except kept pictures.

    `brush` is for the whole call, `last` the stroke that was painted last on this layer.
    """
    if not isinstance(entries, list) or not all(isinstance(one, dict) for one in entries):
        raise ToolError("strokes must be a list of objects.")
    brush = brush or {}
    if not isinstance(brush, dict) or not set(brush) <= set(SETTINGS):
        raise ToolError(f"brush must be an object with some of: {', '.join(SETTINGS)}.")
    before = {"name": brush_name(last["brush"]), "size": last["size"], "color": last["color"], "opacity": last["opacity"]} if last else {}
    base = {**DEFAULTS, **before, **{k: v for k, v in brush.items() if v is not None}}
    mask = None
    if inside is not None:
        if not assets.is_mask_of(paths.picture_file(inside), doc.width(), doc.height()):
            raise ToolError("The mask of inside must have the size of the drawing.")
        mask = assets.keep_file(doc, inside)
    done = []
    for number, entry in enumerate(entries):
        try:
            stroke = _complete_one(doc, {k: entry[k] for k in KEPT if entry.get(k) is not None}, entry, brush, base)
            stroke.update(frame=frame, painter="krita")
            if mask and stroke.get("inside"):               # a copied stroke that had a mask of its own
                stroke["inside"] = assets.both_masks(doc, assets.mask_file(doc, stroke), paths.picture_file(inside))
                stroke.pop("inside_matrix", None)
            elif mask:
                stroke["inside"] = mask
            st.check({"n": 0, "order": 0, **stroke})
        except (ToolError, ValueError, TypeError, KeyError) as err:
            raise ToolError(f"strokes[{number}]: {err}", getattr(err, "closest", ()))
        done.append(stroke)
    return done


def _complete_one(doc, stroke, entry, brush, base):
    if "image" in stroke:
        if entry.get("png"):                                # new: the original, and the picture the server prepared
            original = paths.inside(stroke["image"], paths.PICTURES, must_exist=True)
            stroke["image"] = assets.keep_file(doc, original)
            stroke["prepared"] = assets.keep_file(doc, paths.picture_file(entry["png"]))
        elif not assets.has(doc, stroke.get("prepared")):
            raise ToolError("this picture is not stored in this drawing. Give its file name")
        return {"opacity": 1, "blend": "normal", **stroke}
    if "fill" in stroke:
        return {"opacity": brush.get("opacity") or 1, "soften": 0, **stroke}
    named = stroke.get("brush") or base.get("name")
    if not named:
        raise ToolError('say which brush to use, such as brush={"name": "c) Pencil-3 Large 4B"}. Nothing was painted on this section before')
    stroke = {**{k: base[k] for k in DEFAULTS}, "seed": random.randrange(1, 2 ** 31), **stroke, "curve": st.CURVE}
    stroke["brush"] = find_brush(brush_name(named)) + "@1"
    if not 0 < stroke["size"] <= 10000 or not 0 <= stroke["opacity"] <= 1:
        raise ToolError("size must be above 0, and opacity from 0 to 1")
    return stroke


# ---- to jobs ----

def items(doc, strokes):
    """A generator that returns what the C++ library paints for these strokes."""
    out = []
    for stroke in strokes:
        out.append(_item(doc, stroke))
        yield from nodes.breathe(doc)
    return [item for item in out if item]


def _item(doc, stroke):
    item = {"opacity": stroke["opacity"], "inside": assets.mask_file(doc, stroke)}
    if "image" in stroke:
        return {**item, "kind": "image", "png": assets.file(doc, stroke["prepared"]), "matrix": stroke["matrix"], "blend": stroke["blend"]}
    if "fill" in stroke:
        contours = st.contours(stroke)
        return {**item, "kind": "fill", "contours": contours, "color": stroke["fill"], "soften": stroke["soften"]} if contours else None
    pens = [[round(x, 3), round(y, 3), round(p, 4), round(tx, 2), round(ty, 2), round(ms, 1)] for x, y, p, tx, ty, ms in st.pens(stroke)]
    return {**item, "kind": "stroke", "preset": brush_name(stroke["brush"]), "size": stroke["size"], "color": stroke["color"],
            "erase": stroke["erase"], "seed": stroke["seed"], "pens": pens}


def job(doc, node, frame, painted, clear, area=None):
    return {"doc": nodes.layer_id(doc.rootNode()), "layer": nodes.layer_id(node), "frame": frame, "clear": clear, "inside": None,
            "items": painted, **({"area": area} if area else {})}


def covers(strokes):
    """The area [x, y, width, height] that these strokes can touch, in whole pixels. None without strokes.

    Brush marks can be wider than their size, for example when a square tip is turned.
    """
    boxes = []
    for stroke in strokes:
        x, y, w, h = st.bounds(stroke, brush=True)
        edge = 2 * stroke.get("soften", 0) + 3 if "fill" in stroke else 3 if "image" in stroke else 0.5 * stroke["size"] + 4
        boxes.append([x - edge, y - edge, w + 2 * edge, h + 2 * edge])
    if not boxes:
        return None
    x, y, w, h = g.join(boxes)
    left, top = math.floor(x), math.floor(y)
    return [left, top, math.ceil(x + w) - left, math.ceil(y + h) - top]


def touch(one, other):
    return one[0] < other[0] + other[2] and other[0] < one[0] + one[2] and one[1] < other[1] + other[3] and other[1] < one[1] + one[3]


def smallest_repaint(changed, visible):
    """How to paint `visible` when only `changed` strokes are new or gone: (strokes to paint, area). The area is None for everything."""
    if not all("brush" not in s or repaints_in_parts(brush_name(s["brush"])) for s in [*changed, *visible]):
        return visible, None
    area = covers(changed)
    if area is None:
        return visible, None
    return [s for s in visible if touch(covers([s]), area)], area


def in_canvas(doc, area):
    """The part of an area that is in the drawing. [0, 0, 0, 0] if there is none."""
    if area is None:
        return [0, 0, 0, 0]
    canvas = nodes.rectangle(doc.bounds())
    if not touch(area, canvas):
        return [0, 0, 0, 0]
    left, top = max(area[0], canvas[0]), max(area[1], canvas[1])
    right, bottom = min(area[0] + area[2], canvas[0] + canvas[2]), min(area[1] + area[3], canvas[1] + canvas[3])
    return [left, top, right - left, bottom - top]
