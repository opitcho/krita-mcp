# SPDX-License-Identifier: GPL-3.0-or-later
"""The tools that paint: `draw`, `strokes`, `undo` and `frame`. `edit` is in editing.py.

A call is painted on hidden copies and placed in one step (loader.py). The strokes are stored right
after that (store.py), and what is needed to take the call back is remembered (history.py).
"""
from . import brushes, history, loader, nodes, painting, store
from .common import geometry as g
from .errors import ToolError


def paused():               # listen.py puts the real one here
    return False


# ---- layers to paint on ----

def section_layer(doc, name, kind="paintlayer"):
    """The layer with this name. Missing ones, and missing folders, are made. Returns (layer, made layers)."""
    parent, made, parts = doc.rootNode(), [], str(name).strip("/").split("/")
    if not all(part.strip() for part in parts):
        raise ToolError(f"{name} is not a name for a section, such as left/edge.")
    for i, part in enumerate(parts):
        wanted, so_far = kind if i == len(parts) - 1 else "grouplayer", "/".join(parts[:i + 1])
        found = [node for node in parent.childNodes() if node.name() == part and not node.type().endswith("mask")]
        if len(found) > 1:
            nodes.find(doc, so_far)             # says which layers have the same name
        if found and found[0].type() != wanted:
            only = "only paint layers can be painted on" if wanted == "paintlayer" else "only folders can hold layers"
            raise ToolError(f"{so_far} is a {found[0].type()}, and {only}.")
        if found:
            node = found[0]
        else:
            node = doc.createNode(part, wanted)
            parent.addChildNode(node, None)
            made.append(node)
        parent = node
    return parent, made


def remove_layers(doc, made):
    if doc.width():                             # 0 when the user has closed the drawing
        for node in reversed(made):
            node.remove()


def refuse_locked(node):
    above = node
    while above is not None:
        if above.locked():
            raise ToolError(f"{above.name()} is locked in Krita, so nothing can be painted on it. The user can unlock it.")
        above = above.parentNode()


def shown_in(strokes, made, frame):
    """The strokes that are visible in one frame, in the order in which they are painted.

    When `animate` has repainted frame 0, the strokes as first drawn are kept beside the moved ones.
    """
    of_frame = [s for s in strokes if s["frame"] == frame]
    return [s for s in of_frame if s.get("made")] if frame == 0 and 0 in made else of_frame


def need_frame(doc, node, frame):
    """A generator: make sure that this frame has a drawing of its own. Returns the frames that are new."""
    if (frame == 0 and not node.animated()) or node.hasKeyframeAtTime(frame):
        return []
    yield from loader.when_free("core_frame", nodes.layer_id(doc.rootNode()), nodes.layer_id(node), frame, "blank")
    yield from nodes.idle(doc)
    return [frame]


def check_frame(frame):
    if type(frame) is not int or not 0 <= frame <= 100000:
        raise ToolError("frame must be a whole number from 0.")


def begin(doc, node, before, in_sync, call=None):
    """A step that knows how the layer was."""
    step = history.Step(call or history.new_call(), nodes.layer_id(node))
    step.before, step.strokes = before, (*store.content(doc, node), before if in_sync else store.BY_HAND)
    return step


# ---- draw ----

def draw(session, doc, layer, strokes=None, brush=None, replace=None, inside=None, frame=0):
    doc = nodes.document(doc)
    if loader.ready() is not True:
        raise ToolError(loader.reason)
    check_frame(frame)
    if not strokes and not replace:
        raise ToolError("strokes is empty. Only together with replace can it be empty, to remove strokes.")
    yield from nodes.idle(doc)
    history.close_missing()
    old = [node for name, node in nodes.walk(doc.rootNode()) if name == str(layer).strip("/")]
    earlier = [s for s in store.strokes(doc, old[0]) if "brush" in s] if len(old) == 1 else []
    new = painting.complete(doc, strokes or [], brush, earlier[-1] if earlier else None, inside, frame)
    kept = [] if replace == "all" else earlier
    if {"watercolour", "oilpaint"} <= {brushes.engine_of(s["brush"]) for s in kept + new if "brush" in s}:
        raise ToolError("One section cannot have both oil and watercolour. Use two sections.")
    node, made_layers = section_layer(doc, layer)
    if made_layers and any(brushes.is_water(s["brush"]) for s in new if "brush" in s):
        node.setBlendingMode("multiply")        # the layers below shine through, as through real glazes
    try:
        yield from nodes.idle(doc)
        return (yield from history.on_new_pixels(lambda: _draw(doc, node, new, replace, frame)))
    except BaseException:
        remove_layers(doc, made_layers)         # a call that fails changes nothing
        raise


def _draw(doc, node, new, replace, frame):
    refuse_locked(node)
    yield from nodes.idle(doc)                  # also when this runs again: a stroke of the user must not be half done at the mark
    mark = loader.seen(nodes.layer_id(doc.rootNode()), nodes.layer_id(node))       # before the checksum is made
    in_sync, before = yield from history.state(doc, node)
    step = begin(doc, node, before, in_sync)
    stored, made, _ = step.strokes
    if frame == 0 and 0 in made:
        raise ToolError("animate has repainted frame 0 of this section, so draw on it before you animate, or use another section.")
    here = shown_in(stored, made, frame)
    others = [s for s in stored if s["frame"] != frame]
    clear, area = bool(replace), None
    if replace == "all":
        gone, kept, to_paint = here, new, new
        in_sync = in_sync or not node.animated()
    elif replace:
        gone, kept = _replaced(here, new, replace, in_sync)
        to_paint, area = painting.smallest_repaint([*gone, *new], kept)
    else:
        gone, kept, to_paint = [], here + new, new
    step.area = painting.in_canvas(doc, painting.covers([*gone, *new]))
    painted = yield from painting.items(doc, to_paint)
    step.new_frames = yield from need_frame(doc, node, frame)
    if step.new_frames:                         # the layer has another checksum now, although nothing was painted
        _, before = yield from history.state(doc, node)
    try:
        answer = yield from loader.paint([painting.job(doc, node, frame, painted, clear, area)], paused,
                                         history.unchanged(doc, [(node, before, frame)], [mark]))
    except BaseException:
        if doc.width():
            for one in step.new_frames:
                loader.call("core_frame", nodes.layer_id(doc.rootNode()), step.layer, one, "remove")
        raise
    step.snapshots = [(frame, answer["snapshots"][0])]
    everything = others + kept
    numbers = yield from history.painted(doc, node, step, in_sync, everything, made)
    return {"strokes": [n for n, s in zip(numbers, everything) if "n" not in s], "area": step.area}


def _replaced(here, new, replace, in_sync):
    """The strokes that go, and the list afterwards. New strokes take the place of the first one that goes."""
    if not isinstance(replace, list):
        raise ToolError('replace must be a list of stroke numbers, or "all".')
    numbers = [s["n"] for s in here]
    for n in replace:
        if n not in numbers:
            raise ToolError(f"This section has no stroke {n} in this frame. It has: {', '.join(map(str, numbers)) or 'none'}.")
    if not in_sync:
        raise ToolError("Somebody changed this layer by hand, so single strokes cannot be replaced without losing that work. "
                        'Add strokes on top, or start the section again with replace="all".')
    gone = [s for s in here if s["n"] in replace]
    at = here.index(gone[0])
    placed = [{**s, "order": gone[0]["order"]} for s in new]
    return gone, here[:at] + placed + [s for s in here[at:] if s["n"] not in replace]


# ---- strokes and undo ----

def strokes(session, doc, layer, frame=0):
    """The stored strokes of one frame, and whether they still explain the pixels. Frame 0 is as first drawn."""
    doc = nodes.document(doc)
    node = nodes.find(doc, layer)
    yield from nodes.idle(doc)
    in_sync, _ = yield from history.state(doc, node)
    found = [s for s in store.strokes(doc, node) if s["frame"] == frame and not (frame == 0 and s.get("made"))]
    return {"strokes": found, "in_sync": in_sync and store.section(doc, node) is not None}


def undo(session, doc, layer, steps=1):
    doc = nodes.document(doc)
    if type(steps) is not int or not 1 <= steps <= history.STEPS_KEPT:
        raise ToolError(f"steps must be a whole number from 1 to {history.STEPS_KEPT}.")
    yield from nodes.idle(doc)
    node = nodes.find(doc, layer)
    refuse_locked(node)
    undone, areas = yield from history.take_back(doc, layer, steps)
    yield from nodes.idle(doc)
    doc.refreshProjection()
    left = [s["n"] for one in [node, *(n for _, n in nodes.walk(node))] for s in store.strokes(doc, one)]
    return {"undone": undone, "strokes": left, "area": g.join(areas) if areas else [0, 0, 0, 0]}


# ---- frames, for `animate` ----

def frame(session, doc, layer, action, frame=None, strokes=None):
    """add: paint these strokes in a frame. copy: the drawing of frame 0. blank: nothing. remove: a frame, or
    without a number everything that was made with this tool."""
    doc = nodes.document(doc)
    node = nodes.find(doc, layer)
    if node.type() != "paintlayer":
        raise ToolError(f"{layer} is a {node.type()}. Only paint layers can have frames.")
    if action not in ("add", "copy", "blank", "remove"):
        raise ToolError("action must be add, copy, blank or remove.")
    if action != "remove" or frame is not None:
        check_frame(frame)
    if loader.ready() is not True:
        raise ToolError(loader.reason)
    refuse_locked(node)
    yield from nodes.idle(doc)
    return (yield from history.on_new_pixels(lambda: _frame(doc, node, layer, action, frame, strokes)))


def _frame(doc, node, layer, action, frame, strokes):
    in_sync, before = yield from history.state(doc, node, trusted=True)
    step = begin(doc, node, before, in_sync)
    stored, made, _ = step.strokes
    if action == "remove":
        yield from _remove_frames(doc, node, in_sync, stored, made, made if frame is None else [frame])
        return {"frame": frame}
    if frame and node.hasKeyframeAtTime(frame) and frame not in made:
        return {"frame": frame, "kept": True}           # drawn by hand
    if frame == 0 and not in_sync:
        raise ToolError(f"{layer} was changed by hand, so its frame 0 cannot be painted again without losing that work.")
    new = painting.complete(doc, strokes or [], None, None, None, frame) if action == "add" else []
    new = [{**s, "made": True} for s in new]
    ids = nodes.layer_id(doc.rootNode()), step.layer
    painted = yield from painting.items(doc, new)
    copied = (yield from loader.when_free("core_snapshot", *ids, 0, "keep", 0))["snapshot"] if action == "copy" else None
    step.new_frames = yield from need_frame(doc, node, frame)
    step.area = painting.in_canvas(doc, painting.covers(new) or nodes.rectangle(doc.bounds()))
    if action == "copy":
        kept = yield from loader.when_free("core_snapshot", *ids, frame, "keep", 0)
        yield from loader.when_free("core_snapshot", *ids, frame, "restore", copied)
        yield from loader.when_free("core_snapshot", *ids, 0, "drop", copied)
        step.snapshots = [(frame, kept["snapshot"])]
    else:
        placed = yield from loader.paint([painting.job(doc, node, frame, painted, True)], paused)
        step.snapshots = [(frame, placed["snapshots"][0])]
    left = [s for s in stored if s["frame"] != frame or (frame == 0 and not s.get("made"))]
    yield from history.painted(doc, node, step, in_sync, left + new, sorted({*made, frame}), frame)
    return {"frame": frame}


def _remove_frames(doc, node, in_sync, stored, made, frames):
    """Frames that go cannot come back with `undo`, because `animate` makes them again. Frame 0 goes back to how it was drawn."""
    if not frames:
        return
    ids = nodes.layer_id(doc.rootNode()), nodes.layer_id(node)
    if 0 in frames and 0 not in made:
        raise ToolError("Frame 0 is the drawing itself, so it cannot be removed.")
    if 0 in frames and not in_sync:
        raise ToolError("This section was changed by hand after it was animated, so frame 0 cannot be painted again as it was first drawn.")
    for step in [s for s in history.steps.get(ids[0], []) if s.layer == ids[1] and any(f in frames for f, _ in s.snapshots)]:
        yield from history.forget(doc, step)
    left = [s for s in stored if s["frame"] not in frames or (s["frame"] == 0 and not s.get("made"))]
    if 0 in frames:
        first = yield from painting.items(doc, [s for s in left if s["frame"] == 0])
        placed = yield from loader.paint([painting.job(doc, node, 0, first, True)], paused)
        yield from loader.when_free("core_snapshot", *ids, 0, "drop", placed["snapshots"][0])
    for one in sorted(frames, reverse=True):
        if one and node.hasKeyframeAtTime(one):
            yield from loader.when_free("core_frame", *ids, one, "remove")
    yield from nodes.idle(doc)
    digests = yield from store.digests(doc, node)
    pixels = store.combined(digests) if in_sync else store.BY_HAND
    left_made = [f for f in made if f not in frames]
    store.put(doc, node, left, pixels, left_made)
    history.seen_frames[ids] = digests
    history.remember(doc, node, store.combined(digests), left, left_made, pixels)


# ---- the light on thick paint ----

def paint_light(doc, light):
    """A generator: show the thickness of all paint in another way. The strokes stay as they are. Returns the layers that changed."""
    if loader.ready() is not True:
        raise ToolError(loader.reason)
    id, known = nodes.layer_id(doc.rootNode()), {}
    for name, node in nodes.walk(doc.rootNode()):
        if node.type() == "paintlayer" and store.section(doc, node):
            known[nodes.layer_id(node)] = (name, node, *(yield from history.state(doc, node)))
    done = yield from loader.when_free("core_look", id, light)
    yield from nodes.idle(doc)
    call, names = history.new_call(), []
    for layer, area, snapshot in zip(done["layers"], done["areas"], done["snapshots"]):
        if layer not in known:                          # painted by hand only
            yield from loader.when_free("core_snapshot", id, layer, 0, "drop", snapshot)
            continue
        name, node, in_sync, before = known[layer]
        step = begin(doc, node, before, in_sync, call)
        step.snapshots, step.area = [(0, snapshot)], painting.in_canvas(doc, area)
        yield from history.painted(doc, node, step, in_sync, *step.strokes[:2])
        names.append(name)
    return names
