# SPDX-License-Identifier: GPL-3.0-or-later
"""Pictures of a drawing. Whatever is not on the screen now is made on a hidden copy of the file."""
import math
import os
from fractions import Fraction

from . import nodes, paths
from .errors import ToolError


def wanted_area(area, canvas):
    """An area in whole pixels inside the canvas. None means the whole canvas."""
    if area is None:
        return canvas
    numbers = isinstance(area, list) and len(area) == 4 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in area)
    if not numbers or area[2] <= 0 or area[3] <= 0:
        raise ToolError("area must be [x, y, width, height], with a width and height above 0.")
    x, y, width, height = area
    left, top = max(math.floor(x), canvas[0]), max(math.floor(y), canvas[1])
    right = min(math.ceil(x + width), canvas[0] + canvas[2])
    bottom = min(math.ceil(y + height), canvas[1] + canvas[3])
    if right <= left or bottom <= top:
        raise ToolError(f"The area {area} is outside the drawing, which covers {canvas}.")
    return [left, top, right - left, bottom - top]


def scaled_size(width, height, max_side):
    """The size of the picture, never larger than the area itself."""
    if max_side is None or max(width, height) <= max_side:
        return width, height
    scale = Fraction(max_side, max(width, height))
    return max(1, round(width * scale)), max(1, round(height * scale))


def show_only(parent, ids):
    """Hide every layer except the ones with these ids, what is in them, and the folders around them.

    Masks are left alone, because they belong to how their layer looks. Returns whether anything
    in `parent` is shown.
    """
    any_shown = False
    for node in parent.childNodes():
        if node.type().endswith("mask"):
            any_shown = any_shown or nodes.layer_id(node) in ids        # a chosen mask shows its layer
            continue
        shown = nodes.layer_id(node) in ids or show_only(node, ids)
        node.setVisible(shown)
        any_shown = any_shown or shown
    return any_shown


def picture(doc, area, chosen=None, frame=None):
    """A generator that returns a QImage of this area, without changing what is seen on screen."""
    yield from nodes.idle(doc)
    if chosen is None and frame in (None, doc.currentTime()):
        return doc.projection(*area)
    ids = {nodes.layer_id(nodes.find(doc, name)) for name in chosen or []}
    while not doc.tryBarrierLock():         # a copy may only be made while nothing is painted
        yield from nodes.breathe(doc, "waiting")
    copy = doc.clone()
    doc.unlock()
    try:
        copy.setAutosave(False)
        if chosen is not None:
            show_only(copy.rootNode(), ids)
        if frame is not None:
            copy.setCurrentTime(frame)
        yield from nodes.idle(copy)
        copy.waitForDone()              # layers that are painted a little later, such as fill layers
        copy.refreshProjection()
        return copy.projection(*area)
    finally:
        copy.close()


def write_png(image, max_side, out=None):
    """Scale a picture and write it. Returns the path and the scale."""
    from PyQt5.QtCore import Qt         # here, so that the rest of this file can be tested without Krita
    size = scaled_size(image.width(), image.height(), max_side)
    scale = size[0] / image.width() if image.width() >= image.height() else size[1] / image.height()
    if size != (image.width(), image.height()):
        image = image.scaled(*size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    path = out or paths.temporary_png()
    if out:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        paths.keep_previous(out)
    if not image.save(path, "PNG", 80):         # 80 compresses a little less and is much faster
        raise ToolError(f"The picture could not be written to {path}.")
    return path, scale


def raw(image):
    """The pixels of a QImage as bytes, 4 for each."""
    bits = image.constBits()
    bits.setsize(image.byteCount())
    return bytes(bits)


def patched(image, source, area):
    """A copy of `image` in which `area` comes from `source`."""
    from PyQt5.QtGui import QPainter
    result = image.copy()
    painter = QPainter(result)
    painter.setCompositionMode(QPainter.CompositionMode_Source)
    painter.drawImage(area[0], area[1], source, *area)
    painter.end()
    return result
