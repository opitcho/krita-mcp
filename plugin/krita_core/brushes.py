# SPDX-License-Identifier: GPL-3.0-or-later
"""The tools `brushes` and `make_brush`, and finding the brush of a stroke.

A brush that agents make has a version in its name: `soft graphite@2`. The name alone means the newest
version. Strokes keep the full name. A brush that came with Krita has no version. Every brush that is
used is also kept in the .kra, so the file can be changed on a computer that does not have it.
"""
import math
import re

from . import assets, loader, nodes, paths, pictures, store
from .common import strokes as st
from .errors import ToolError, nearest

_in_parts = {}              # name -> can a part of a layer be painted again alone?
SHEET = (1000, 640)
FIRST_ROW = (("light", 0.25), ("medium", 0.55), ("firm", 1))        # the first strokes of the test sheet
FAINT = 0.002               # the part of a stroke's band that has paint. Below this, a stroke can hardly be seen


def every():
    from krita import Krita
    return Krita.instance().resources("preset")


def find(doc, name):
    """The full name of a brush in Krita. A brush that only the drawing has is added to Krita."""
    if not isinstance(name, str) or not name:
        raise ToolError("the name of a brush must be text")
    known = _known()
    if name in _found:
        return _found[name]
    for one in (name, name.replace(" ", "_"), name.replace("_", " ")):
        if one in known:
            _found[name] = one
            return one
    versions = [int(one[len(name) + 1:]) for one in known if one.startswith(name + "@") and one[len(name) + 1:].isdigit()]
    if versions:
        _found[name] = f"{name}@{max(versions)}"
        return _found[name]
    data = store.read(doc, st.brush_key(name))
    if data is None:
        raise ToolError(f"There is no brush {name}.", nearest(name, known))
    loader.call("core_brush_file", {"name": name, "action": "load", "path": assets.temporary(data)})
    forget_names()
    return name


_names = None
_found = {}                 # what find answered, for as long as the list of names is the same


def _known():
    """All names. Krita needs some milliseconds for the list, so it is read once for many strokes."""
    global _names
    if _names is None:
        _names = set(every())
    return _names


def forget_names():
    global _names
    _names = None
    _found.clear()


def keep(doc, name):
    """Put a copy of this brush in the drawing, once."""
    if store.read(doc, st.brush_key(name)) is None:
        path = assets.temporary(name.encode())
        loader.call("core_brush_file", {"name": name, "action": "save", "path": path})
        with open(path, "rb") as f:
            store.write(doc, st.brush_key(name), f.read())


_engines = {}


def engine_of(name):
    """Krita's name of the engine of a brush."""
    from krita import Preset
    if name not in _engines:
        found = every().get(name)
        id = re.search(r'paintopid="(\w+)"', Preset(found).toXML()) if found else None
        _engines[name] = id[1] if id else ""
    return _engines[name]


def is_water(name):
    """Is it a brush of our watercolour engine?"""
    return engine_of(name) == "watercolour"


def repaints_in_parts(name):
    """Not when the brush picks up colour from around it, when its marks land far from the line, or when we are not sure."""
    from krita import Preset
    if name not in _in_parts:
        xml = Preset(every()[name]).toXML()
        engine = re.search(r'paintopid="(\w+)"', xml)
        other = re.search(r'name="(?:PressureScatter|MaskingBrush/Enabled|MergedPaint)"[^>]*>\s*(?:<!\[CDATA\[)?true', xml)
        _in_parts[name] = bool(engine) and engine[1] == "paintbrush" and not other
    return _in_parts[name]


# ---- the tools ----

def brushes(session, search=None, name=None):
    return loader.call("core_presets", {"name": name} if name else {"search": search or ""})


def make_brush(session, name, base, tip=None, tip_is=None, texture=None, settings=None):
    """Make a brush, and paint a test sheet with it."""
    if tip is not None:
        if not isinstance(tip, list) or not tip:
            raise ToolError("tip must be a list of pictures.")
        if tip_is not in ("ink", "height"):
            raise ToolError('tip needs tip_is: "ink" or "height".')
    asked = {"name": name, "base": base, "tip": [paths.picture_file(one) for one in tip] if tip else None, "tip_is": tip_is,
             "texture": paths.picture_file(texture) if texture else None, "settings": settings or {}}
    made = loader.call("core_brush", asked)
    forget_names()
    try:
        sheet, covered = yield from test_sheet(made["name"], own_size(made["name"]) or 20)
    except ToolError as err:
        raise ToolError(f"The brush {made['name']} was made, but its test sheet could not be painted: {err}")
    warning = faint(covered)
    return {**made, **({"warning": warning} if warning else {}), "png": sheet}


def own_size(name):
    """The size a brush was made with. None if its engine has no size."""
    return loader.call("core_presets", {"name": name})["brush"]["settings"].get("size")


def faint(covered):
    """A sentence about the test strokes that left almost nothing, or None. `covered` is from `test_sheet`."""
    weak = [f"{word} (pressure {pressure:g})" for (word, pressure), part in zip(FIRST_ROW, covered) if part < FAINT]
    if not weak:
        return None
    return (f"Almost nothing was painted by these test strokes: {', '.join(weak)}. If the brush is meant to paint, raise opacity or flow, or "
            "lower spacing. If only light strokes vanish, a setting follows the pressure: with a texture, try "
            'texture_strength_by_pressure "0,1; 1,1".')


def test_sheet(name, size):
    """A generator that returns the picture, and how much of each stroke of the first row is covered with paint, 0 to 1.

    The sheet has light, medium and firm strokes, tilt, hatching, a crossing in another colour and one long stroke.
    """
    from krita import Krita
    width, height = SHEET
    doc = Krita.instance().createDocument(width, height, "test sheet", "RGBA", "U8", "", 300.0)
    try:
        doc.setAutosave(False)
        node = doc.createNode("sheet", "paintlayer")
        doc.rootNode().addChildNode(node, None)
        yield from nodes.idle(doc)
        items = [{"kind": "stroke", "preset": name, "size": min(size, 90) * part, "color": color, "opacity": 1, "erase": False,
                  "seed": number + 1, "pens": pens} for number, (part, color, pens) in enumerate(_test_strokes(width))]
        yield from loader.paint([{"doc": nodes.layer_id(doc.rootNode()), "layer": nodes.layer_id(node), "frame": 0, "clear": True,
                                  "inside": None, "items": items}])
        yield from nodes.idle(doc)
        doc.refreshProjection()
        third, band = width // len(FIRST_ROW), 120
        covered = [sum(bytes(node.pixelData(i * third, 0, third, band))[3::4]) / 255 / ((third - 90) * min(size, 90)) for i in range(len(FIRST_ROW))]
        return pictures.write_png(doc.projection(0, 0, width, height), None)[0], covered
    finally:
        doc.setModified(False)
        doc.close()


def _test_strokes(width):
    """(part of the size, colour, pens) for every stroke of the test sheet."""
    dark, warm = "#2b2b2b", "#b8452a"

    def line(x0, y0, x1, y1, pressure, tilt=0, wave=0):
        n = max(2, int(math.dist((x0, y0), (x1, y1)) / 2))
        return [[x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + wave * math.sin(6.3 * i / n),
                 pressure(i / n) if callable(pressure) else pressure, tilt, 0, i * 8] for i in range(n + 1)]
    third = width / 3
    for i, (_, pressure) in enumerate(FIRST_ROW):
        yield 1, dark, line(50 + i * third, 60, third - 40 + i * third, 60, pressure, wave=12)
    yield 1, dark, line(50, 170, 470, 170, lambda at: math.sin(math.pi * at))
    yield 1, dark, line(540, 170, 940, 170, 0.6, tilt=50)
    for i in range(9):
        yield 0.5, dark, line(60 + i * 22, 360, 150 + i * 22, 260, 0.6)
    for i in range(6):
        yield 1, dark, line(420, 260 + i * 20, 640, 260 + i * 20, 0.8)
    yield 1, dark, line(720, 270, 940, 270, 0.9)
    yield 1, warm, line(830, 240, 830, 400, 0.9)
    yield 1, dark, line(50, 520, width - 50, 520, 0.8)
