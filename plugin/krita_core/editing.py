# SPDX-License-Identifier: GPL-3.0-or-later
"""The tool `edit`: change sections, folders and pictures that are on the canvas, together.

Moving paints the stored strokes again at their new place. Layers without stored strokes are moved as
pixels. Crop, mask and adjust become masks of Krita, so the paint under them stays.
"""
from . import assets, changes, drawing, history, loader, nodes, painting, paths, store
from .common import geometry as g
from .common import strokes as st
from .errors import ToolError

EMPTY = [0, 0, 0, 0]


def edit(session, doc, what, group=None, matrix=None, corners=None, mask=None, adjust=None, opacity=None, blend=None):
    doc = nodes.document(doc)
    if loader.ready() is not True:
        raise ToolError(loader.reason)
    yield from nodes.idle(doc)
    history.close_missing()
    items = _top_items(doc, what)
    leaves = _leaves(items)
    for node in [*items, *leaves]:
        drawing.refuse_locked(node)
    if opacity is not None and not (type(opacity) in (int, float) and 0 <= opacity <= 1):
        raise ToolError("opacity must be from 0 to 1.")
    if mask is not None and not assets.is_mask_of(paths.picture_file(mask), doc.width(), doc.height()):
        raise ToolError("The mask must have the size of the drawing.")
    if group is not None:
        _check_group(doc, items, group)
    call = history.new_call()
    if matrix is not None or corners is not None:
        yield from history.on_new_pixels(lambda: _move(doc, call, items, leaves, matrix, corners))
    if any(v is not None for v in (mask, adjust, opacity, blend, group)):
        watched = any(path == nodes.path_of(doc) for _, path in changes.seen)
        before = (yield from changes.look(doc)) if watched else None
        for step in _settings(doc, call, items, mask, adjust or {}, opacity, blend):
            yield from history.keep(doc, step)
            yield from nodes.idle(doc)
        if group is not None:
            for step in _put_together(doc, call, items, group):
                yield from history.keep(doc, step)
                yield from nodes.idle(doc)
        doc.setModified(True)
        doc.waitForDone()
        doc.refreshProjection()
        if before:
            yield from changes.absorb(doc, before)
    names = {nodes.layer_id(node): name for name, node in nodes.walk(doc.rootNode())}
    return {"areas": {names[nodes.layer_id(node)]: nodes.area(node) for node in leaves}}


# ---- which layers ----

def _top_items(doc, what):
    """The layers and folders that were named, without those that are inside another one. Top first."""
    if not isinstance(what, list) or not what:
        raise ToolError("what must be a list of sections or folders.")
    chosen = {nodes.layer_id(nodes.find(doc, name)) for name in what}

    def inside(node):
        above = node.parentNode()
        return above is not None and (nodes.layer_id(above) in chosen or inside(above))
    found = [node for _, node in nodes.walk(doc.rootNode()) if nodes.layer_id(node) in chosen and not inside(node)]
    for node in found:
        if node.type().endswith("mask"):
            raise ToolError(f"{node.name()} is a mask. Name the layer it is on.")
    return found


def _leaves(items):
    """The layers in these items, without folders and masks."""
    every = [node for item in items for node in [item, *(node for _, node in nodes.walk(item))]]
    return [node for node in every if node.type() != "grouplayer" and not node.type().endswith("mask")]


# ---- move, scale, turn, corners ----

def _move(doc, call, items, leaves, matrix, corners):
    for node in leaves:
        if node.type() != "paintlayer":
            raise ToolError(f"{node.name()} is a {node.type()}. edit can only move paint layers. Use krita for this one.")
    full = [node for node in leaves if nodes.area(node) != EMPTY or store.strokes(doc, node)]
    if all(nodes.area(node) == EMPTY for node in full):
        raise ToolError("These sections are empty, so there is nothing to move.")
    rows, change = _change(doc, full, matrix, corners)
    jobs, plans = [], []
    for node in full:
        in_sync, before = yield from history.state(doc, node)
        step = drawing.begin(doc, node, before, in_sync, call)
        stored, made, _ = step.strokes
        new = []
        for stroke in stored:
            new.append(change(stroke))
            yield from nodes.breathe(doc)
        by_strokes = bool(stored) and in_sync
        frames = sorted({s["frame"] for s in stored}) if by_strokes else [0]
        for frame in frames:
            if by_strokes:
                painted = yield from painting.items(doc, drawing.shown_in(new, made, frame))
                jobs.append(painting.job(doc, node, frame, painted, True))
            else:
                jobs.append(_pixels_job(doc, node, rows))
        step.area = painting.in_canvas(doc, painting.covers([*stored, *new])) if by_strokes else nodes.rectangle(doc.bounds())
        plans.append((node, step, by_strokes, new, made, frames))
    selections = [(one, one.selection()) for one in _crops_of(items)]
    selections = [(one, old, assets.moved_selection(old, rows, nodes.rectangle(doc.bounds()))) for one, old in selections if old]
    same = history.unchanged(doc, [(node, step.before, frame) for node, step, _, _, _, frames in plans for frame in frames])
    placed = yield from loader.paint(jobs, drawing.paused, same)
    snapshots = iter(placed["snapshots"])
    for node, step, by_strokes, new, made, frames in plans:
        step.snapshots = [(frame, next(snapshots)) for frame in frames]
        yield from history.painted(doc, node, step, by_strokes, new, made)
    for one, old, moved in selections:                  # a crop from before moves along
        one.setSelection(moved)
        yield from history.keep(doc, _step(call, one, lambda one=one, old=old: one.setSelection(old)))
    if selections:
        doc.refreshProjection()                         # Krita does not show a new selection of a mask by itself


def _change(doc, full, matrix, corners):
    """The change as three rows of numbers, and as a function for one stroke."""
    if corners is None:
        if not isinstance(matrix, list) or len(matrix) != 6 or abs(matrix[0] * matrix[3] - matrix[1] * matrix[2]) < 1e-9:
            raise ToolError("matrix must be six numbers that keep some size.")
        return assets.rows_of(matrix), lambda stroke: st.moved(stroke, matrix)
    box = g.join([nodes.area(node) for node in full if nodes.area(node) != EMPTY])
    try:
        rows = g.quad_matrix(box, corners)
    except (ValueError, TypeError) as err:
        raise ToolError(f"{err}.")
    return rows, lambda stroke: _fitted(doc, stroke, box, corners, rows)


def _fitted(doc, stroke, box, corners, rows):
    """A stroke or picture in perspective."""
    if "image" in stroke:
        whole = assets.times(rows, assets.rows_of(stroke["matrix"]))
        data, at, size = assets.fitted_picture(assets.file(doc, stroke["prepared"]), whole, nodes.rectangle(doc.bounds()))
        new = {**stroke, "prepared": assets.keep(doc, data), "matrix": [1, 0, 0, 1, *at], "pixels": size}
    else:
        new = st.fitted(stroke, box, corners)
    new.pop("inside_matrix", None)
    if stroke.get("inside"):
        new["inside"] = assets.fitted_mask(doc, stroke, rows)
    return new


def _pixels_job(doc, node, rows):
    if node.animated():
        raise ToolError(f"{node.name()} has frames but no stored strokes that match them, so it cannot be moved.")
    path, at = assets.pixels_file(node)
    data, at, _ = assets.fitted_picture(path, assets.times(rows, assets.rows_of([1, 0, 0, 1, *at])), nodes.rectangle(doc.bounds()))
    item = {"kind": "image", "png": assets.temporary(data), "matrix": [1, 0, 0, 1, *at], "opacity": 1, "blend": "normal"}
    return painting.job(doc, node, 0, [item], True)


def _crops_of(items):
    """Transparency masks on these layers and folders, and on everything in them."""
    return [node for item in items for _, node in nodes.walk(item) if node.type() == "transparencymask"]


# ---- masks, opacity, blend mode ----

def _step(call, node, back):
    step = history.Step(call, nodes.layer_id(node))
    step.back = back
    return step


def _settings(doc, call, items, mask, adjust, opacity, blend):
    """Do it, and yield a step for each change."""
    for node in items:
        for one in _new_masks(doc, mask, adjust):
            node.addChildNode(one, None)
            yield _step(call, node, lambda one=one: one.parentNode() and one.remove())
        if opacity is not None:
            old = node.opacity()
            node.setOpacity(round(opacity * 255))
            yield _step(call, node, lambda node=node, old=old: node.setOpacity(old))
        if blend is not None:
            old = node.blendingMode()
            node.setBlendingMode(blend)
            yield _step(call, node, lambda node=node, old=old: node.setBlendingMode(old))


def _new_masks(doc, mask, adjust):
    """Masks of Krita for crop, mask and adjust, made one by one."""
    from krita import Krita, Selection
    if mask is not None:
        crop = doc.createTransparencyMask("crop")
        crop.setSelection(assets.selection_from(mask))
        yield crop
    for name, filter_name, settings in filters_for(adjust):
        one = Krita.instance().filter(filter_name)
        known = one.configuration()
        for key, value in settings.items():
            known.setProperty(key, value)
        everywhere = Selection()
        everywhere.select(*nodes.rectangle(doc.bounds()), 255)
        yield doc.createFilterMask(name, one, everywhere)


def filters_for(adjust):
    """The filters of Krita that do what `adjust` asks: [(name of the mask, filter, settings)]."""
    found = []
    if adjust.get("brightness"):
        factor = max(0.0, 1 + adjust["brightness"])
        found.append(("brightness", "levels", _levels(0, 1 / factor, 0, 1) if factor > 1 else _levels(0, 1, 0, factor)))
    if adjust.get("contrast"):
        factor = max(0.0, 1 + adjust["contrast"])
        found.append(("contrast", "levels", _levels(0.5 - 0.5 / factor, 0.5 + 0.5 / factor, 0, 1) if factor > 1
                      else _levels(0, 1, 0.5 - 0.5 * factor, 0.5 + 0.5 * factor)))
    if adjust.get("saturation") or adjust.get("hue"):
        hue = (adjust.get("hue", 0) + 180) % 360 - 180
        found.append(("colour", "hsvadjustment", {"h": round(hue), "s": round(100 * min(1, adjust.get("saturation", 0))), "v": 0, "type": 1}))
    if adjust.get("blur"):
        radius = max(1, round((adjust["blur"] - 0.3) / 0.3))            # Krita's radius is about three times the blur
        found.append(("blur", "gaussian blur", {"horizRadius": radius, "vertRadius": radius, "lockAspect": True}))
    if adjust.get("sharpen"):
        found.append(("sharpen", "unsharp", {"halfSize": 2, "amount": adjust["sharpen"] * 1.5, "threshold": 0, "lightnessOnly": False}))
    return found


def _levels(black, white, out_black, out_white):
    return {"mode": "lightness", "lightness": f"{black:.4f};{white:.4f};1;{out_black:.4f};{out_white:.4f}"}


# ---- group ----

def _check_group(doc, items, group):
    names = {nodes.layer_id(node): name for name, node in nodes.walk(doc.rootNode())}
    for node in items:
        name = names[nodes.layer_id(node)]
        if group.startswith(name + "/") or (group == name and node.type() != "grouplayer"):
            raise ToolError(f"{name} cannot be put in {group}.")


def _put_together(doc, call, items, group):
    """Put the items in one folder, and yield a step for each. A new folder takes the place of the highest item when it can."""
    top = items[0]
    folder, made = drawing.section_layer(doc, group, "grouplayer")
    if folder in made and top.parentNode() == folder.parentNode():
        parent = top.parentNode()
        folder.remove()
        parent.addChildNode(folder, top)
    for one in made:
        yield _step(call, top, lambda one=one: one.parentNode() and not one.childNodes() and one.remove())
    for node in reversed(items):                        # from the lowest, so the order stays
        parent = node.parentNode()
        if node == folder or parent == folder:
            continue
        below = parent.childNodes()[node.index() - 1] if node.index() > 0 else None
        node.remove()
        folder.addChildNode(node, None)
        yield _step(call, node, lambda node=node, parent=parent, below=below: _put_back(node, parent, below))


def _put_back(node, parent, below):
    if node.parentNode() is not None:
        node.remove()
    others = parent.childNodes()
    if below is not None and below.parentNode() == parent:
        parent.addChildNode(node, below)
    elif others:                                        # it was the lowest: Krita can only add above another one
        parent.addChildNode(node, others[0])
        others[0].remove()
        parent.addChildNode(others[0], node)
    else:
        parent.addChildNode(node, None)
