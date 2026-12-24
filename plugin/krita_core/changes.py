# SPDX-License-Identifier: GPL-3.0-or-later
"""What the user changed since the agent last looked, and the message from "Send to agent".

A look remembers a checksum of every layer and the whole picture. `render`, `changes` and `wait`
take a new look. What agents change themselves is added to the looks, so it is not reported as the
user's work:

    before = yield from look(doc)       # right before placing
    ...place...
    yield from absorb(doc, before)

`painted` does the same for a layer that was only painted on, without reading all the others.
"""
import math
import time

from . import nodes, pictures, store
from .errors import ToolError

LONGEST_WAIT = 44           # seconds; just under the time after which jobs.py answers itself
STILL_DRAWING = 600         # after ten minutes without the button, the agent may stop
AROUND = 20                 # pixels shown around a change
SMALL = 800                 # the long side of the pictures before and after

seen = {}           # (session, path) -> look. The session is None when it has ended.
messages = {}       # path -> note, until an agent takes it
waiting = set()     # (session, path) of agents that wait for the button
worked = {}         # path -> the session that worked on it last
first_wait = {}     # (session, path) -> (when it began to wait, when it last waited)


def look(doc):
    """A generator that returns the drawing as it is now."""
    yield from nodes.idle(doc)
    layers = {}
    for name, node in list(nodes.walk(doc.rootNode())):
        pixels = None if node.type() == "grouplayer" else (yield from store.checksum(doc, node))
        layers[nodes.layer_id(node)] = (name, pixels, node.visible(), node.opacity(), node.blendingMode())
    yield from nodes.idle(doc)
    return {"layers": layers, "frame": doc.currentTime(), "picture": doc.projection(*nodes.rectangle(doc.bounds()))}


def remember(session, doc):
    """A generator: from now on, `changes` compares with this moment."""
    now = yield from look(doc)
    open_now = nodes.open_documents()
    for key in [key for key in seen if key[1] not in open_now]:     # closed drawings need no memory
        del seen[key]
    seen[session, nodes.path_of(doc)] = now


def absorb(doc, before):
    """A generator: what changed since `before` was done by an agent."""
    path = nodes.path_of(doc)
    after = yield from look(doc)
    mine = {id for id in {*before["layers"], *after["layers"]} if before["layers"].get(id) != after["layers"].get(id)}
    area = changed_part(before["picture"], after["picture"])
    for (_, seen_path), old in seen.items():
        if seen_path != path:
            continue
        for id in mine:
            if id in after["layers"]:
                old["layers"][id] = after["layers"][id]
            else:
                old["layers"].pop(id, None)
        if old["picture"].size() != after["picture"].size():
            old["picture"], old["frame"] = after["picture"].copy(), after["frame"]
        elif area and old["frame"] == after["frame"]:
            old["picture"] = pictures.patched(old["picture"], after["picture"], area)


def painted(doc, node, before, after, area):
    """A generator: an agent painted on one layer. `before` and `after` are checksums of its pixels."""
    path = nodes.path_of(doc)
    watched = [old for (_, seen_path), old in seen.items() if seen_path == path]
    if not watched:
        return
    yield from nodes.idle(doc)
    canvas, id = nodes.rectangle(doc.bounds()), nodes.layer_id(node)
    now = {nodes.layer_id(one): (name, None, one.visible(), one.opacity(), one.blendingMode()) for name, one in nodes.walk(doc.rootNode())}
    now[id] = (now[id][0], after, *now[id][2:])
    picture = doc.projection(*canvas)
    for old in watched:
        known = old["layers"].get(id)
        if known is None or known[1] == before:         # otherwise the user changed this layer too, and that is still news
            old["layers"][id] = now[id]
        above = node.parentNode()
        while above is not None and above.parentNode() is not None:         # folders that draw made
            old["layers"].setdefault(nodes.layer_id(above), now[nodes.layer_id(above)])
            above = above.parentNode()
        if area and area[2] and old["frame"] == doc.currentTime() and old["picture"].size() == picture.size():
            old["picture"] = pictures.patched(old["picture"], picture, [area[0] - canvas[0], area[1] - canvas[1], area[2], area[3]])


def session_ended(session):
    """Keep what the session saw, for the next agent that continues its work."""
    for one, path in [key for key in seen if key[0] is session]:
        seen[None, path] = seen.pop((one, path))
    for path in [p for p, s in worked.items() if s is session]:
        del worked[path]
    for key in [k for k in first_wait if k[0] is session]:
        del first_wait[key]


def changed_layers(before, after):
    """Names of layers that were added, removed, renamed, painted on or set differently."""
    names = [layer[0] for id, layer in after.items() if before.get(id) != layer]
    return names + [layer[0] for id, layer in before.items() if id not in after]


def changed_part(before, after):
    """The smallest [x, y, width, height] in which two QImages differ. None if they are equal."""
    if before.size() != after.size():
        return [0, 0, after.width(), after.height()]
    return changed_area(pictures.raw(before), pictures.raw(after), after.width())


def changed_area(before, after, width):
    """The same for raw pixels of 4 bytes."""
    row = width * 4
    rows = [y for y in range(len(after) // row) if before[y * row:(y + 1) * row] != after[y * row:(y + 1) * row]]
    if not rows:
        return None
    left, right = width, 0
    for y in rows:
        a, b = before[y * row:(y + 1) * row], after[y * row:(y + 1) * row]
        left = min(left, same_start(a, b) // 4)
        right = max(right, width - same_start(a[::-1], b[::-1]) // 4)
    return [left, rows[0], right - left, rows[-1] + 1 - rows[0]]


def same_start(a, b):
    """How many bytes at the start are equal, found by halving. a and b differ somewhere."""
    low, high = 0, len(a)
    while high - low > 1:
        middle = (low + high) // 2
        if a[low:middle] == b[low:middle]:
            low = middle
        else:
            high = middle
    return low


def changes(session, doc):
    """The tool: what is different from the last look, with pictures before and after."""
    doc = nodes.document(doc)
    path = nodes.path_of(doc)
    old = seen.get((session, path)) or seen.get((None, path))
    now = yield from look(doc)
    seen[session, path] = now
    nothing = {"changed": [], "area": None, "before": None, "after": None}
    if old is None:
        return nothing
    canvas = nodes.rectangle(doc.bounds())
    after = now["picture"]
    if now["frame"] != old["frame"]:            # the user looks at another frame: compare the old one
        after = yield from pictures.picture(doc, canvas, frame=old["frame"])
    names = changed_layers(old["layers"], now["layers"])
    part = changed_part(old["picture"], after)
    if part is None:
        return {**nothing, "changed": names}
    if old["picture"].size() != after.size():
        area = canvas
        before = old["picture"]
    else:
        x, y, width, height = part
        x, y = x + canvas[0], y + canvas[1]
        area = pictures.wanted_area([x - AROUND, y - AROUND, width + 2 * AROUND, height + 2 * AROUND], canvas)
        inner = [area[0] - canvas[0], area[1] - canvas[1], area[2], area[3]]
        before, after = old["picture"].copy(*inner), after.copy(*inner)
    return {"changed": names, "area": area,
            "before": pictures.write_png(before, SMALL)[0], "after": pictures.write_png(after, SMALL)[0]}


def send(path, note):
    """The user pressed the button. Notes that no agent has read yet are kept too."""
    messages[path] = "\n".join(one for one in (messages.get(path), note) if one)


def is_for(session, path):
    """A message goes to the agent that worked on the drawing last, if it is waiting."""
    last = worked.get(path)
    return last is session or (last, path) not in waiting


def wait(session, doc, seconds=LONGEST_WAIT, clock=time.monotonic):
    """The tool: answers when the user presses the button."""
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds < 0:
        raise ToolError("seconds must be a number from 0.")
    name, doc = doc, nodes.document(doc)
    key = session, path = session, nodes.path_of(doc)
    end = clock() + min(seconds, LONGEST_WAIT)
    began, last = first_wait.get(key, (clock(), clock()))
    if clock() - last > 120:                    # the agent did something else in between
        began = clock()
    waiting.add(key)
    try:
        while True:
            if path in messages and is_for(session, path):
                note = messages.pop(path)
                first_wait.pop(key, None)
                try:
                    found = yield from changes(session, name)
                except BaseException:
                    messages.setdefault(path, note)     # not delivered, so keep it
                    raise
                return {"event": "sent", "note": note, **found}
            if clock() >= end:
                break
            yield from nodes.breathe(doc, "waiting")
    finally:
        waiting.discard(key)
    if clock() - began >= STILL_DRAWING:
        first_wait.pop(key, None)
        return {"event": "still drawing"}
    first_wait[key] = (began, clock())
    return {"event": "nothing yet"}
