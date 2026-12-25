# SPDX-License-Identifier: GPL-3.0-or-later
"""The tools `documents`, `open` and `save`. Krita never shows a dialog for them."""
import os
from contextlib import contextmanager

from krita import InfoObject, Krita
from PyQt5.QtWidgets import QApplication

from . import loader, nodes, paths, store
from .errors import ToolError

KRA = ".kra"
opened = set()       # drawings that an agent opened: only these can be closed by an agent


@contextmanager
def no_dialogs(doc=None):
    """Batch mode for Krita, and for one drawing, put back afterwards."""
    app = Krita.instance()
    before = app.batchmode(), doc and doc.batchmode()
    app.setBatchmode(True)
    if doc:
        doc.setBatchmode(True)
    try:
        yield
    finally:
        app.setBatchmode(before[0])
        if doc:
            doc.setBatchmode(before[1])


def documents(session):
    """The open drawings that are in the drawing folder."""
    return {"docs": [about(doc) for doc in nodes.open_documents().values()]}


def about(doc):
    path = nodes.path_of(doc)
    return {"doc": path, "path": path, "width": doc.width(), "height": doc.height(), "fps": doc.framesPerSecond()}


def layer_list(doc):
    """Every layer, folder and mask, from top to bottom, as in Krita's layer list."""
    return [{"name": name, "type": node.type(), "area": nodes.area(node), "visible": node.visible(),
             "strokes": len(store.strokes(doc, node))} for name, node in nodes.walk(doc.rootNode())]


def open(session, path, width=None, height=None, fps=None):
    """Open a drawing, or create one when a size is given. A drawing that is open already is reused."""
    full = paths.inside(path, [KRA, *paths.PICTURES])
    if fps is not None and (type(fps) is not int or not 1 <= fps <= 120):
        raise ToolError("fps must be a whole number from 1 to 120.")
    is_picture = not full.lower().endswith(KRA)
    target = os.path.splitext(full)[0] + KRA if is_picture else full    # a picture becomes a new drawing beside it
    doc = nodes.open_documents().get(target)
    if doc is None:
        for other in Krita.instance().documents():      # do not take the window away in the middle of a stroke
            yield from nodes.idle(other)
        if is_picture and os.path.exists(target):
            raise ToolError(f"{path} was made into a drawing before. Open {os.path.relpath(target, paths.folder())} instead.")
        if os.path.exists(full):
            doc = load(full, path)
        elif width is None or height is None or is_picture:
            paths.inside(path, [KRA, *paths.PICTURES], must_exist=True) if is_picture else missing(path, full)
        else:
            doc = create(target, width, height, fps or 24)
        show(doc)
        opened.add(nodes.layer_id(doc.rootNode()))
        if is_picture:
            doc.setFileName(target)
            doc.setModified(True)
        store.remove_lost(doc)
    yield from nodes.idle(doc)
    return {**about(doc), "layers": layer_list(doc)}


def missing(path, full):
    try:
        paths.inside(path, [KRA], must_exist=True)
    except ToolError as err:
        raise ToolError(f"{err} To create it, give width and height.", err.closest)


def load(full, path):
    for hidden in ("", "."):                # a setting of Krita decides whether the name starts with a dot
        autosave = os.path.join(os.path.dirname(full), f"{hidden}{os.path.basename(full)}-autosave.kra")
        if not os.path.isfile(autosave) or os.path.getmtime(autosave) <= os.path.getmtime(full):
            continue
        name = os.path.relpath(autosave, paths.folder())
        raise ToolError(f"Krita kept newer work on {path} that was never saved, in {name}. Open {name} and save it as "
                        f"{path} to continue from it, or let the user open {path} in Krita and choose.", [name])
    with no_dialogs():
        doc = Krita.instance().openDocument(full)
    if doc is None:
        raise ToolError(f"Krita cannot open {path}. The file may be damaged.")
    return doc


def create(full, width, height, fps):
    nodes.check_size(width, height)
    title = os.path.splitext(os.path.basename(full))[0]
    doc = Krita.instance().createDocument(width, height, title, "RGBA", "U8", "", 300.0)
    if doc is None:
        raise ToolError("Krita could not create the drawing.")
    doc.setFramesPerSecond(fps)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with no_dialogs(doc):
        if not doc.saveAs(full):
            doc.close()
            raise ToolError("Krita could not write the new file. Is the folder writable?")
    return doc


def show(doc):
    """Give the drawing a tab in a Krita window. From then on Krita owns it."""
    app = Krita.instance()
    window = app.activeWindow() or app.openWindow()
    window.addView(doc)


def save(session, doc, path=None, close=False):
    """Save the drawing, or write a copy as .kra or .png. The drawing keeps its own file name."""
    doc = nodes.document(doc)
    own = nodes.path_of(doc)
    if close and path is not None:
        raise ToolError("close works only when the drawing itself is saved, so without path.")
    if close and nodes.layer_id(doc.rootNode()) not in opened:
        raise ToolError("The user opened this drawing, so it stays open. Save it without close.")
    full = paths.inside(path, [KRA, ".png"]) if path is not None else own
    if full == own and not own.lower().endswith(KRA):
        raise ToolError("This is an open picture, not a .kra file, so its layers and strokes cannot be saved in it. "
                        "Give a path that ends in .kra.")
    if full != own and full in nodes.open_documents():
        raise ToolError(f"{path} is open as another drawing. Choose another name.")
    yield from nodes.idle(doc)
    if full.lower().endswith(KRA) and loader.library:
        yield from loader.when_free("core_store_paint", nodes.layer_id(doc.rootNode()))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    paths.keep_previous(full)
    settings = InfoObject()
    settings.setProperties({"alpha": True, "compression": 6, "forceSRGB": True, "indexed": False, "interlaced": False}
                           if full.lower().endswith(".png") else {})

    def write():
        with no_dialogs(doc):
            return doc.save() if full == own else doc.exportImage(full, settings)

    done = yield from nodes.saved(doc, write)
    if not done:
        raise ToolError(f"Krita could not write {os.path.relpath(full, paths.folder())}. The previous version is still there.")
    if close:
        while QApplication.mouseButtons():      # Krita ends when a drawing closes while the user drags something in it
            yield from nodes.breathe(doc, "waiting")
        yield from nodes.idle(doc)
        if doc.modified():
            raise ToolError("The drawing is saved, but somebody changed it in the meantime, so it stays open.")
        opened.discard(nodes.layer_id(doc.rootNode()))
        with no_dialogs(doc):
            doc.close()
    return {"path": full, **({"closed": True} if close else {})}
