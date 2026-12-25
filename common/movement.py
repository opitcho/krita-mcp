# SPDX-License-Identifier: MIT
"""Movement as numbers: where each part of a drawing is at each frame, and which frames need painting.

Every frame starts from the strokes as first drawn, so nothing is ever moved twice.
"""
import math
from difflib import get_close_matches

from . import geometry as g
from . import strokes as st

NEUTRAL = {"turn": 0.0, "move": (0.0, 0.0), "scale": 1.0}


def ease(t):
    """0 to 1 with a gentle start and end."""
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _mix(a, b, t):
    return tuple(p + (q - p) * t for p, q in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * t


def value(poses, key, frame):
    """The turn, move or scale of one part at a frame. A pose without this key leaves it as it was."""
    now, target, start, take = NEUTRAL[key], NEUTRAL[key], 0, 0
    for pose in sorted((p for p in poses if p.get(key) is not None), key=lambda p: p["at"]):
        if pose["at"] > frame:
            break
        # a pose that starts before the last one ended goes on from where the part is by then
        now = _mix(now, target, ease((pose["at"] - start) / take)) if take else target
        target = tuple(pose[key]) if key == "move" else float(pose[key])
        start, take = pose["at"], pose.get("take") or 0
    return _mix(now, target, ease((frame - start) / take)) if take else target


class Place:
    """Where one part is at one frame."""

    def __init__(self, part, poses, frame, parent=None):
        self.pivot, self.bend = part["pivot"], part.get("bend")
        self.turn, self.move, self.scale = (value(poses, k, frame) for k in ("turn", "move", "scale"))
        self.outer = parent.stiff(self.pivot) if parent else g.IDENTITY

    def share(self, x, y):
        """How much of the movement this point gets: 0 before the first bend point, 1 after the second."""
        if not self.bend:
            return 1.0
        (ax, ay), (bx, by) = self.bend
        return ease(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2))

    def _own(self, share):
        move = [v * share for v in self.move]
        return g.multiply(self.outer, g.change(self.pivot, move, 1 + (self.scale - 1) * share, self.turn * share))

    def point(self, x, y):
        return g.apply(self._own(self.share(x, y)), x, y)

    def stiff(self, at):
        """The movement at one point as a matrix, for what is attached there: a child part or an image."""
        return self._own(self.share(*at))

    def bends(self):
        return bool(self.bend) and (self.turn != 0 or self.scale != 1 or any(self.move))

    def key(self):
        """Two places with the same key look the same."""
        own = (self.turn, *self.move, self.scale, *self.outer) if self.bends() else self._own(1)
        return tuple(round(v, 6) + 0.0 for v in own)

    def stroke(self, stroke):
        """One stroke, as first drawn, moved to this place."""
        if not self.bends():
            return st.moved(stroke, self.stiff(self.pivot) if self.bend else self._own(1))
        if st.is_mark(stroke):
            return dict(stroke)
        x, y, w, h = st.bounds(stroke)
        middle = self.stiff((x + w / 2, y + h / 2))
        if "image" in stroke:
            return st.moved(stroke, middle)
        return st.warped(stroke, self.point, g.size_of(middle))


def _known(name, names, what):
    if name not in names:
        near = get_close_matches(str(name), names, 1)
        raise ValueError(f"no part named {name!r} ({what})" + (f". Did you mean {near[0]!r}?" if near else ""))


def check(parts, poses, swaps):
    """Refuse movements that cannot work, with a sentence that says why."""
    names = [p["name"] for p in parts]
    if len(set(names)) != len(names):
        raise ValueError("two parts have the same name")
    owner = {}
    for p in parts:
        for layer in p["layers"]:
            if owner.setdefault(layer, p["name"]) != p["name"]:
                raise ValueError(f"layer {layer!r} is in two parts, {owner[layer]!r} and {p['name']!r}. Use a parent instead")
        if p.get("bend") and math.dist(*p["bend"]) < 1:
            raise ValueError(f"the two bend points of part {p['name']!r} are the same")
        if p.get("parent") is not None:
            _known(p["parent"], names, f"parent of {p['name']!r}")
    by_name = {p["name"]: p for p in parts}
    for p in parts:
        seen, up = {p["name"]}, p.get("parent")
        while up is not None:
            if up in seen:
                raise ValueError(f"part {p['name']!r} is its own parent, through {up!r}")
            seen.add(up)
            up = by_name[up].get("parent")
    for pose in poses:
        _known(pose["part"], names, "in poses")
    for s in swaps:
        if s["show"] == s["instead_of"]:
            raise ValueError(f"a swap shows {s['show']!r} instead of itself")


def places(parts, poses, frame):
    """The Place of every part at a frame, by name."""
    by_name, done = {p["name"]: p for p in parts}, {}

    def find(name):
        if name not in done:
            part = by_name[name]
            parent = find(part["parent"]) if part.get("parent") is not None else None
            done[name] = Place(part, [p for p in poses if p["part"] == name], frame, parent)
        return done[name]
    for name in by_name:
        find(name)
    return done


def visible(layer, swaps, frame):
    active = [s for s in swaps if s["at"] <= frame < s["at"] + s["for"]]
    if any(s["instead_of"] == layer for s in active):
        return False
    return all(s["show"] != layer for s in swaps) or any(s["show"] == layer for s in active)


def plan(parts, poses, swaps=()):
    """Which frames need painting: a list of (frame, layer, Place, or None for a blank frame), in order.

    Krita holds a drawing until the next one, so a frame is listed only where the layer changes.
    A layer that is only in swaps gets the Place of a part that never moves.
    """
    check(parts, poses, swaps)
    owner = {layer: p["name"] for p in parts for layer in p["layers"]}
    layers = list(dict.fromkeys([*owner, *(s[k] for s in swaps for k in ("show", "instead_of"))]))
    still = Place({"pivot": (0, 0)}, [], 0)
    end = max([0, *(p["at"] + (p.get("take") or 0) for p in poses), *(s["at"] + s["for"] for s in swaps)])
    out, before = [], {layer: still.key() for layer in layers}      # as drawn, before anything moves
    for frame in range(end + 1):
        now = places(parts, poses, frame)
        for layer in layers:
            place = (now[owner[layer]] if layer in owner else still) if visible(layer, swaps, frame) else None
            key = place.key() if place else None
            if key != before[layer]:
                before[layer] = key
                out.append((frame, layer, place))
    return out
