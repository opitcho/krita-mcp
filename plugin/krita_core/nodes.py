# SPDX-License-Identifier: GPL-3.0-or-later
"""Open drawings, and layers by name. `left/edge` is the layer `edge` in the folder `left`."""
import time
import os

from . import paths
from .errors import ToolError, nearest

MAX_SIDE = 16384
MAX_PIXELS = 100_000_000


def layer_id(node):
    return node.uniqueId().toString()       # "{8f2c...}"


def walk(parent, before=""):
    """Every layer, folder and mask as (name, node), in the order of Krita's layer list."""
    for node in reversed(parent.childNodes()):
        name = before + node.name()
        yield name, node
        yield from walk(node, name + "/")


def find(doc, name):
    """The one layer with this name. Refuses when two have it."""
    wanted = str(name).strip("/")
    everything = list(walk(doc.rootNode()))
    found = [node for n, node in everything if n.strip("/") == wanted]
    if not found:
        raise ToolError(f"There is no section named {name}.", nearest(wanted, [n for n, _ in everything]))
    if len(found) > 1:
        both = " and ".join(f"a {node.type()} at {area(node)}" for node in found)
        raise ToolError(f"{len(found)} layers are named {name}: {both}. Rename one of them first.")
    return found[0]


def area(node):
    return rectangle(node.bounds())


def rectangle(rect):
    """A QRect as [x, y, width, height]. An empty one is always [0, 0, 0, 0]."""
    if rect.width() <= 0 or rect.height() <= 0:
        return [0, 0, 0, 0]
    return [rect.x(), rect.y(), rect.width(), rect.height()]


def breathe(doc, state=None):
    """Give Krita a moment. The user may close the drawing meanwhile, and then its layers must not be used."""
    yield state
    if doc.width() == 0:
        raise ToolError("The drawing was closed in Krita before this was finished.")


def idle(doc):
    """Wait until Krita has finished its work on this drawing and the user is not in the middle of a stroke."""
    while not doc.tryBarrierLock():
        yield from breathe(doc, "waiting")
    doc.unlock()


def shown(doc, seconds=0.3):
    """Wait until Krita has also drawn the picture on the screen. If an image becomes smaller while updates of the
    larger one are still on their way to the graphics card, Krita 5.3.5 stops with an assert."""
    yield from idle(doc)
    doc.waitForDone()
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        yield from breathe(doc, "waiting")
    yield from idle(doc)


def saved(doc, save, seconds=20):
    """Call save() until it works. Krita refuses to save while it is still writing its own automatic copy."""
    end = time.monotonic() + seconds
    while not save():
        if time.monotonic() > end:
            return False
        pause = time.monotonic() + 0.2
        while time.monotonic() < pause:
            yield from breathe(doc, "waiting")
    return True


def open_documents():
    """Open drawings in the drawing folder, as {full path: Document}."""
    from krita import Krita
    found = {}
    for doc in Krita.instance().documents():
        if doc.fileName() and paths.is_inside(doc.fileName()):
            found.setdefault(paths.real(doc.fileName()), doc)
    return found


def document(name):
    """The open drawing with this file name."""
    if not isinstance(name, str) or "\0" in name:
        raise ToolError("doc must be the file name of a drawing.")
    found = open_documents()
    full = paths.real(os.path.join(paths.folder(), name))
    if full not in found:
        names = [os.path.relpath(path, paths.folder()) for path in found]
        text = f"{name} is not open in Krita. " + (f"Open drawings: {', '.join(sorted(names))}." if names else "No drawing is open.")
        raise ToolError(text, nearest(os.path.relpath(full, paths.folder()), names))
    return found[full]


def path_of(doc):
    return paths.real(doc.fileName())


def check_size(width, height):
    for side in (width, height):
        if type(side) is not int or not 1 <= side <= MAX_SIDE:
            raise ToolError(f"width and height must be whole numbers from 1 to {MAX_SIDE}.")
    if width * height > MAX_PIXELS:
        raise ToolError(f"{width} x {height} is too large. The limit is {MAX_PIXELS // 1_000_000} million pixels.")
