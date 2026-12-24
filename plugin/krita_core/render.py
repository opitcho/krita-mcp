# SPDX-License-Identifier: GPL-3.0-or-later
"""The tool `render`: a picture of a drawing, or of a part of it."""
from . import changes, nodes, paths, pictures
from .errors import ToolError


def render(session, doc, area=None, layers=None, frame=None, max_side=None, out=None):
    doc = nodes.document(doc)
    if max_side is not None and (type(max_side) is not int or max_side < 1):
        raise ToolError("max_side must be a whole number above 0.")
    if frame is not None and (type(frame) is not int or not 0 <= frame <= 100000):
        raise ToolError("frame must be a whole number from 0.")
    if layers is not None and (not isinstance(layers, list) or not layers):
        raise ToolError("layers must be a list of names, such as [\"left\", \"hat/brim\"].")
    out = paths.inside(out, [".png"]) if out else None
    area = pictures.wanted_area(area, nodes.rectangle(doc.bounds()))
    yield from changes.remember(session, doc)
    image = yield from pictures.picture(doc, area, layers, frame)
    path, scale = pictures.write_png(image, max_side, out)
    return {"png": path, "area": area, "scale": scale}
