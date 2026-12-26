# SPDX-License-Identifier: GPL-3.0-or-later
"""What agents did, until Krita closes: for the tool `undo`, and to notice when the user pressed Ctrl+Z.

The strokes in the file do not change when the user presses Ctrl+Z, only the pixels do. So for every
moment of a layer that we know, its checksum and its strokes are remembered here. When the pixels are
those of an earlier moment, the strokes of that moment are taken back.
"""
from collections import OrderedDict

from . import changes, loader, nodes, store
from .errors import ToolError

STEPS_KEPT = 20             # calls for each layer
MOMENTS_KEPT = 60

moments = {}                # (doc id, layer id) -> {checksum: (strokes, made frames, pixels in the index)}
seen_frames = {}            # (doc id, layer id) -> digests after our last change
steps = {}                  # doc id -> [Step], oldest first
_calls = 0


class Step:
    """What one call did to one layer or folder."""

    def __init__(self, call, layer):
        self.call, self.layer = call, layer
        self.snapshots = []         # (frame, snapshot id), for calls that painted
        self.new_frames = []        # frames that did not exist before
        self.before = self.after = None         # checksums, for calls that painted
        self.strokes = ([], [], None)           # (strokes, made frames, pixels in the index) before the call
        self.area = None
        self.back = None            # for calls that did not paint: a function that takes it back


def new_call():
    global _calls
    _calls += 1
    return _calls


def key(doc, node):
    return nodes.layer_id(doc.rootNode()), nodes.layer_id(node)


def remember(doc, node, checksum, strokes, made, pixels):
    known = moments.setdefault(key(doc, node), OrderedDict())
    known[checksum] = (strokes, made, pixels)
    known.move_to_end(checksum)
    while len(known) > MOMENTS_KEPT:
        known.popitem(last=False)


def state(doc, node, trusted=False):
    """A generator that returns (in sync, checksum) of a layer, after taking a Ctrl+Z of the user into account.

    In sync means that the stored strokes explain all pixels. An empty layer without strokes is in sync.
    With `trusted`, the frames of an animated layer that we painted last are not read again.
    """
    section = store.section(doc, node)
    known = seen_frames.get(key(doc, node))
    if trusted and section and known and node.animated() and store.combined(known) == section["pixels"]:
        return True, section["pixels"]
    digests = yield from store.digests(doc, node)
    checksum = store.combined(digests)
    seen_frames[key(doc, node)] = digests
    strokes, made = store.content(doc, node)
    if section and section["pixels"] == checksum:
        remember(doc, node, checksum, strokes, made, checksum)
        return True, checksum
    earlier = moments.get(key(doc, node), {}).get(checksum)
    if earlier:
        old_strokes, old_made, pixels = earlier
        if (old_strokes, old_made) != (strokes, made) or (section and section["pixels"] != pixels):
            store.put(doc, node, old_strokes, pixels, old_made)
        return pixels == checksum, checksum
    empty = section is None and nodes.area(node) == [0, 0, 0, 0] and not node.animated()
    remember(doc, node, checksum, strokes, made, checksum if empty else store.BY_HAND)
    return empty, checksum


def unchanged(doc, plans, marks=()):
    """For loader.paint: do these layers, as (node, checksum, frame), still have the pixels they had? Without this,
    a stroke of the user could be wiped out by a call that paints the whole layer again.

    `marks` has for each plan what loader.seen said before the checksum of the plan was made, or None. When the
    library saw the same at the moment of its copy, nothing has written to the layer in between, so the
    checksum is not made a second time. For a large layer that is a third of all checksums of a call.
    """
    def look(now=()):
        for i, (node, before, frame) in enumerate(plans):
            if i < len(marks) and i < len(now) and marks[i] and marks[i] == now[i] and not node.animated():
                continue
            known = seen_frames.get(key(doc, node))
            if store.combined((yield from store.digests(doc, node, known if node.animated() else None, frame))) != before:
                return False
        return True
    return look


def on_new_pixels(work):
    """A generator: run `work`, and run it again from the start when the user changed the layer in the meantime."""
    for _ in range(3):
        try:
            return (yield from work())
        except loader.Again:
            yield "waiting"
    raise ToolError("The user is changing this layer all the time, so nothing was placed. Try again later.")


def painted(doc, node, step, in_sync, strokes, made, frame=None):
    """A generator: after painting, store the strokes and remember the moment and the step. Returns the numbers."""
    known = seen_frames.get(key(doc, node)) if frame is not None else None
    digests = yield from store.digests(doc, node, known, frame)
    step.after = store.combined(digests)
    pixels = step.after if in_sync else store.BY_HAND
    numbers = store.put(doc, node, strokes, pixels, made)
    seen_frames[key(doc, node)] = digests
    remember(doc, node, step.after, *store.content(doc, node), pixels)
    yield from forget_undone(doc, step)
    yield from keep(doc, step)
    yield from changes.painted(doc, node, step.before, step.after, step.area)
    return numbers


def keep(doc, step):
    """A generator: add a step, and forget the oldest ones of its layer when there are too many calls."""
    every = steps.setdefault(nodes.layer_id(doc.rootNode()), [])
    every.append(step)
    calls = sorted({s.call for s in every if s.layer == step.layer})
    for old in [s for s in every if s.layer == step.layer and s.call in calls[:-STEPS_KEPT]]:
        yield from forget(doc, old)


def forget_undone(doc, step):
    """A generator: when the user pressed Ctrl+Z before this step, the steps that went are no longer there to undo."""
    mine = [s for s in steps.get(nodes.layer_id(doc.rootNode()), []) if s.layer == step.layer and s.after]
    at = next((i for i in range(len(mine) - 1, -1, -1) if mine[i].after == step.before), None)
    if at is None and mine and mine[0].before == step.before:
        at = -1
    for gone in mine[at + 1:] if at is not None else []:
        yield from forget(doc, gone)


def forget(doc, step):
    id = nodes.layer_id(doc.rootNode())
    steps[id].remove(step)
    for frame, snapshot in step.snapshots:
        yield from loader.when_free("core_snapshot", id, step.layer, frame, "drop", snapshot)


def close_missing():
    """Free what belongs to drawings that are closed."""
    from krita import Krita
    open_now = {nodes.layer_id(doc.rootNode()) for doc in Krita.instance().documents()}
    for id in [id for id in steps if id not in open_now]:
        for step in steps.pop(id):
            for frame, snapshot in step.snapshots:
                loader.call("core_snapshot", id, step.layer, frame, "drop", snapshot)
    for one in (moments, seen_frames):
        for old in [k for k in one if k[0] not in open_now]:
            del one[old]


# ---- undo ----

def take_back(doc, layer, count):
    """A generator: take back the last calls on a layer, or on a folder and everything in it."""
    top = nodes.find(doc, layer)
    inside = {nodes.layer_id(node): node for node in [top, *(node for _, node in nodes.walk(top))]}
    id = nodes.layer_id(doc.rootNode())
    for one, node in inside.items():
        yield from _follow_user(doc, node, [s for s in steps.get(id, []) if s.layer == one and s.after])
    here = [s for s in steps.get(id, []) if s.layer in inside]
    calls = sorted({s.call for s in here}, reverse=True)[:count]
    if not calls:
        raise ToolError(f"There is nothing to undo on {layer}. Only what agents did since Krita was opened can be taken back.")
    areas = []
    for call in calls:
        for step in reversed([s for s in here if s.call == call]):
            if step.after:
                yield from _unpaint(doc, inside[step.layer], step)
                areas.append(step.area)
            else:
                step.back()
                doc.setModified(True)
            yield from forget(doc, step)
    return len(calls), [area for area in areas if area and area[2]]


def _follow_user(doc, node, mine):
    """Forget the steps that the user took back with Ctrl+Z. Refuse when the user painted after the last step."""
    if not mine:
        return
    _, now = yield from state(doc, node)
    at = next((i for i in range(len(mine) - 1, -1, -1) if mine[i].after == now), None)
    if at is None and mine[0].before != now:
        raise ToolError(f"{node.name()} was changed by hand after the last call, and undo would remove that work too. "
                        "Paint over it, or ask the user to press Ctrl+Z.")
    for step in mine[0 if at is None else at + 1:]:
        yield from forget(doc, step)


def _unpaint(doc, node, step):
    id = nodes.layer_id(doc.rootNode())
    _, now = yield from state(doc, node)
    for frame, snapshot in step.snapshots:
        yield from loader.when_free("core_snapshot", id, step.layer, frame, "restore", snapshot)
    for frame in step.new_frames:
        yield from loader.when_free("core_frame", id, step.layer, frame, "remove")
    digests = yield from store.digests(doc, node)
    checksum = store.combined(digests)
    strokes, made, pixels = step.strokes
    # a layer has another checksum than before when it got its first frame in between
    pixels = store.BY_HAND if pixels == store.BY_HAND else checksum
    store.put(doc, node, strokes, pixels, made)
    seen_frames[key(doc, node)] = digests
    remember(doc, node, checksum, strokes, made, pixels)
    yield from changes.painted(doc, node, now, checksum, step.area)
