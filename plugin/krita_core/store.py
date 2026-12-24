# SPDX-License-Identifier: GPL-3.0-or-later
"""Sections and strokes inside the .kra, as annotations. docs/formats.md, part 3, describes them.

A section belongs to a layer by the layer's hidden id, so renaming a layer in Krita renames the
section. When a layer is deleted, its strokes stay in the open file, because Ctrl+Z can bring the
layer back. They are removed when the file is opened the next time.
"""
import hashlib
import json
import zlib

from . import nodes
from .errors import ToolError

INDEX = "krita-mcp/index"
SECTION = "krita-mcp/section/"
VERSION = 1
BAND = 256      # rows of pixels per step


def read(doc, key):
    """One annotation as bytes, or None. Brushes and images can be kept in the same way."""
    if key not in doc.annotationTypes():
        return None
    return bytes(doc.annotation(key))


def write(doc, key, data):
    """Store bytes. Krita does not see this as a change, so we say it, or autosave would skip it."""
    doc.setAnnotation(key, "krita-mcp", data)
    doc.setModified(True)


def _parse(data, what):
    try:
        return json.loads(data)
    except (ValueError, zlib.error) as err:
        raise ToolError(f"The {what} stored in this file cannot be read ({err}). The picture itself is not affected.")


def index(doc):
    """The index, with the names the layers have now. Sections without a layer are kept in it."""
    data = read(doc, INDEX)
    if data is None:
        return {"version": VERSION, "next_order": 0, "sections": {}}
    stored = _parse(data, "list of sections")
    if stored["version"] > VERSION:
        raise ToolError("The strokes in this file were stored by a newer version of krita-mcp. Update the plugin.")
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


def _write_index(doc, now):
    write(doc, INDEX, json.dumps(now).encode())


def section(doc, node):
    """What the index knows about this layer: layer, next_n and pixels. None if it has no strokes."""
    id = nodes.layer_id(node)
    return next((s for s in index(doc)["sections"].values() if s["layer"] == id), None)


def strokes(doc, node):
    """The stored strokes of a layer, oldest first."""
    data = read(doc, SECTION + nodes.layer_id(node))
    if not data:
        return []
    try:
        data = zlib.decompress(data)
    except zlib.error as err:
        raise ToolError(f"The strokes stored for this section cannot be read ({err}). The picture itself is not affected.")
    return _parse(data, "strokes")["strokes"]


def put(doc, node, new, pixels):
    """Store the whole list of strokes of a layer, and the checksum of its pixels now.

    Strokes without `n` get their `n` and `order` here. Numbers are never used twice, even after
    strokes were removed. Returns the `n` of every stroke in the list.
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
    write(doc, SECTION + id, zlib.compress(json.dumps({"strokes": numbered}).encode()))
    _write_index(doc, {**now, "next_order": next_order, "sections": sections})
    return [stroke["n"] for stroke in numbered]


def remove_lost(doc):
    """Forget sections whose layer is gone. Only right after opening, when nothing can bring it back."""
    if read(doc, INDEX) is None:
        return
    now = index(doc)
    ids = {nodes.layer_id(node) for _, node in nodes.walk(doc.rootNode())}
    keep = {name: s for name, s in now["sections"].items() if s["layer"] in ids}
    lost = [key for key in doc.annotationTypes() if key.startswith(SECTION) and key[len(SECTION):] not in ids]
    if lost or len(keep) < len(now["sections"]):
        for key in lost:
            doc.removeAnnotation(key)
        _write_index(doc, {**now, "sections": keep})


def checksum(doc, node):
    """A generator that returns "sha1:..." for the pixels of one layer, in short steps.

    For an animated layer it covers every frame inside the canvas, so that it does not depend on
    the frame that is shown.
    """
    total = hashlib.sha1()
    canvas = nodes.rectangle(doc.bounds())
    if node.animated():
        for frame in range(doc.animationLength() + 1):
            if node.hasKeyframeAtTime(frame):
                total.update(f"frame {frame}".encode())
                total.update(node.pixelDataAtTime(*canvas, frame))
                yield from nodes.breathe(doc)
        return "sha1:" + total.hexdigest()
    x, y, width, height = _near(nodes.area(node), canvas)
    total.update(f"{x} {y} {width} {height}".encode())
    for top in range(y, y + height, BAND):
        total.update(node.pixelData(x, top, width, min(BAND, y + height - top)))
        yield from nodes.breathe(doc)
    return "sha1:" + total.hexdigest()


def _near(area, canvas):
    """Leave out paint that is more than one canvas away, so that the work stays limited."""
    x, y, width, height = area
    cx, cy, cw, ch = canvas
    left, top = max(x, cx - cw), max(y, cy - ch)
    right, bottom = min(x + width, cx + 2 * cw), min(y + height, cy + 2 * ch)
    return [left, top, max(0, right - left), max(0, bottom - top)]


def in_sync(doc, node):
    """A generator that returns whether the pixels still are what the stored strokes painted."""
    known = section(doc, node)
    if known is None:
        return False
    return (yield from checksum(doc, node)) == known["pixels"]
