# SPDX-License-Identifier: GPL-3.0-or-later
"""Sections and strokes inside the .kra, as annotations. docs/formats.md, part 3, describes them.

A section belongs to a layer by the layer's hidden id, so renaming a layer in Krita renames the
section. When a layer is deleted, its strokes stay in the open file, because Ctrl+Z can bring the
layer back. They are removed when the file is opened the next time.
"""
import hashlib
import json
import zlib
from collections import OrderedDict

from . import nodes
from .common import strokes as st
from .errors import ToolError

SECTION = st.section_key("")
PAINT = "krita-mcp/paint/"  # thickness and unlit colour of a layer, written by the C++ library
BAND = 256                  # rows of pixels per step
BY_HAND = "by hand"         # instead of a checksum: the strokes do not explain all pixels of the layer
READ_KEPT = 64              # sections whose strokes are remembered as they were read

_read = OrderedDict()       # (doc id, key) -> (the stored bytes, strokes, made frames)


def read(doc, key):
    """One annotation as bytes, or None."""
    if key not in doc.annotationTypes():
        return None
    return bytes(doc.annotation(key))


def write(doc, key, data):
    """Store bytes. Krita does not see this as a change, so we say it, or autosave would skip it."""
    doc.setAnnotation(key, "krita-mcp", data)
    doc.setModified(True)


def index(doc):
    """The index, with the names the layers have now. Sections without a layer are kept in it."""
    data = read(doc, st.INDEX)
    if data is None:
        return st.new_index()
    try:
        stored = st.read_index(data)
    except (ValueError, KeyError, AttributeError) as err:
        raise ToolError(f"The list of sections in this file cannot be read: {err}. The picture itself is not affected.")
    return {**stored, "sections": _named(doc, stored["sections"].items())}


def _named(doc, sections):
    """Give every section the name its layer has now. Nothing is ever dropped here: when two
    layers have one name, or a deleted layer had it, the second key also gets the layer's id."""
    names = {nodes.layer_id(node): name for name, node in nodes.walk(doc.rootNode())}
    named = {}
    for old, section in sorted(sections, key=lambda one: one[1]["layer"] not in names):
        id = section["layer"]
        name = names.get(id, old.removesuffix(" " + id))
        named[f"{name} {id}" if name in named else name] = section
    return named


def section(doc, node):
    """What the index knows about this layer: layer, next_n and pixels. None if it has no strokes."""
    id = nodes.layer_id(node)
    return next((s for s in index(doc)["sections"].values() if s["layer"] == id), None)


def content(doc, node):
    """The stored strokes of a layer, oldest first, and the frames that `animate` made.

    One call of `draw` asks four times, and reading 5,000 strokes takes 40 ms. So the last answer is kept
    for as long as the stored bytes are the same. The lists are new each time; the strokes in them are not.
    """
    key = st.section_key(nodes.layer_id(node))
    data = read(doc, key)
    if not data:
        return [], []
    at = nodes.layer_id(doc.rootNode()), key
    known = _read.get(at)
    if known is None or known[0] != data:
        try:
            found = st.read(data)
        except (ValueError, KeyError, TypeError) as err:
            raise ToolError(f"The strokes of this section cannot be read: {err}. The picture itself is not affected.")
        known = _read[at] = (data, found["strokes"], found.get("made", []))
        while len(_read) > READ_KEPT:
            _read.popitem(last=False)
    _read.move_to_end(at)
    return list(known[1]), list(known[2])


def strokes(doc, node):
    return content(doc, node)[0]


def put(doc, node, new, pixels, made=()):
    """Store the whole list of strokes of a layer, and the checksum of its pixels now.

    Strokes without `n` get their `n` here, and an `order` if they have none. Numbers are never used
    twice, even after strokes were removed. Returns the `n` of every stroke in the list.
    """
    id = nodes.layer_id(node)
    now = index(doc)
    old = next((s for s in now["sections"].values() if s["layer"] == id), {"next_n": 0})
    next_n, next_order = old["next_n"], now["next_order"]
    numbered = []
    for stroke in new:
        if "n" not in stroke:
            stroke = {"n": next_n, "order": next_order, **stroke}
            next_n, next_order = next_n + 1, next_order + 1
        numbered.append(stroke)
    others = [(n, s) for n, s in now["sections"].items() if s["layer"] != id]
    sections = _named(doc, [*others, ("", {"layer": id, "next_n": next_n, "pixels": pixels})])
    write(doc, st.section_key(id), st.pack({"strokes": numbered, **({"made": sorted(made)} if made else {})}))
    write(doc, st.INDEX, st.pack_index({**now, "next_order": next_order, "sections": sections}))
    return [stroke["n"] for stroke in numbered]


def remove_lost(doc):
    """Forget sections whose layer is gone. Only right after opening, when nothing can bring it back."""
    if read(doc, st.INDEX) is None:
        return
    now = index(doc)
    ids = {nodes.layer_id(node) for _, node in nodes.walk(doc.rootNode())}
    keep = {name: s for name, s in now["sections"].items() if s["layer"] in ids}
    lost = [key for key in doc.annotationTypes() for start in (SECTION, PAINT) if key.startswith(start) and key[len(start):] not in ids]
    if lost or len(keep) < len(now["sections"]):
        for key in lost:
            doc.removeAnnotation(key)
        write(doc, st.INDEX, st.pack_index({**now, "sections": keep}))


# ---- the pixels of a layer ----

def digests(doc, node, known=None, frame=None):
    """A generator that returns {frame: checksum} for one layer, in short steps.

    A layer without animation has only "still". An animated one has every drawing of it, inside the
    canvas, so that the result does not depend on the frame that is shown. With `known`, only this
    one frame is read again.
    """
    canvas = nodes.rectangle(doc.bounds())
    if not node.animated():
        return {"still": (yield from _still(doc, node, canvas))}
    found = {}
    for time in range(doc.animationLength() + 1):
        if not node.hasKeyframeAtTime(time):
            continue
        if known and time != frame and time in known:
            found[time] = known[time]
            continue
        found[time] = hashlib.sha1(node.pixelDataAtTime(*canvas, time)).hexdigest()
        yield from nodes.breathe(doc)
    return found


def _still(doc, node, canvas):
    x, y, width, height = _near(nodes.area(node), canvas)
    total = hashlib.sha1(f"{x} {y} {width} {height}".encode())
    for top in range(y, y + height, BAND):
        total.update(node.pixelData(x, top, width, min(BAND, y + height - top)))
        yield from nodes.breathe(doc)
    return total.hexdigest()


def _near(area, canvas):
    """Leave out paint that is more than one canvas away, so that the work stays limited."""
    x, y, width, height = area
    cx, cy, cw, ch = canvas
    left, top = max(x, cx - cw), max(y, cy - ch)
    right, bottom = min(x + width, cx + 2 * cw), min(y + height, cy + 2 * ch)
    return [left, top, max(0, right - left), max(0, bottom - top)]


def combined(found):
    """One checksum from digests."""
    if "still" in found:
        return "sha1:" + found["still"]
    return "sha1:" + hashlib.sha1(json.dumps(sorted(found.items())).encode()).hexdigest()


def checksum(doc, node):
    """A generator that returns "sha1:..." for all pixels of one layer."""
    return combined((yield from digests(doc, node)))
