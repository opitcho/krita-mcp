# SPDX-License-Identifier: GPL-3.0-or-later
"""The tools that paint. `strokes` works; the others wait for the C++ library.

How to fill them in: `loader.paint` paints and places jobs, `keep_step` keeps the snapshots for undo,
`store.put` stores the strokes with the `store.checksum` of the layer afterwards, and `changes.look`
and `changes.absorb` around the placing keep agents' work out of what is reported as the user's.
"""
from . import loader, nodes, store
from .errors import ToolError

STEPS_KEPT = 20     # undo steps for each layer
history = {}        # (doc id, layer id) -> [(frame, snapshot), ...], oldest first


def keep_step(doc_id, layer_id, frame, snapshot):
    """A generator: remember a snapshot from core_place for `undo`, and drop the ones that are too old."""
    steps = history.setdefault((doc_id, layer_id), [])
    steps.append((frame, snapshot))
    while len(steps) > STEPS_KEPT:
        old_frame, old = steps.pop(0)
        yield from loader.when_free("core_snapshot", doc_id, layer_id, old_frame, "drop", old)


def not_yet():
    if loader.library is None:
        raise ToolError(loader.reason)
    raise ToolError("This tool is not connected to the C++ library yet.")


def draw(session, doc, layer, strokes=None, brush=None, replace=None, inside=None, frame=0):
    not_yet()


def edit(session, doc, what, group=None, matrix=None, corners=None, mask=None, adjust=None, opacity=None, blend=None):
    not_yet()


def undo(session, doc, layer, steps=1):
    not_yet()


def make_brush(session, name, base, tip=None, texture=None, settings=None):
    not_yet()


def frame(session, doc, layer, frame, action, strokes=None):
    not_yet()


def brushes(session, search=None, name=None):
    raise ToolError("Listing brushes is not built yet.")


def strokes(session, doc, layer, frame=0):
    """The stored strokes of one frame of a section, and whether the pixels still match them."""
    doc = nodes.document(doc)
    node = nodes.find(doc, layer)
    yield from nodes.idle(doc)
    found = [s for s in store.strokes(doc, node) if s["frame"] == frame]
    return {"strokes": found, "in_sync": (yield from store.in_sync(doc, node))}
