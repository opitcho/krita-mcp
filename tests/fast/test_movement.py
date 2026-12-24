# SPDX-License-Identifier: MIT
import math

import pytest
from common import movement as mv

near = lambda v, tol=1e-6: pytest.approx(v, abs=tol)
ARM = {"name": "arm", "layers": ["arm"], "pivot": [0, 0]}
HAND = {"name": "hand", "layers": ["hand"], "pivot": [100, 0], "parent": "arm"}


def at(parts, poses, frame, name, point):
    return mv.places(parts, poses, frame)[name].point(*point)


def test_easing_and_poses():
    poses = [{"part": "arm", "at": 10, "turn": 90, "take": 4}, {"part": "arm", "at": 30, "turn": 0, "take": 8}]
    turn = lambda f: mv.value(poses, "turn", f)
    assert [turn(f) for f in (0, 10, 11, 12, 13, 14, 30, 34, 38, 99)] == near([0, 0, 90 * 5 / 32, 45, 90 * 27 / 32, 90, 90, 45, 0, 0])
    assert mv.value(poses, "scale", 12) == 1                             # poses that do not mention scale leave it alone
    assert mv.value([{"at": 5, "turn": 30}], "turn", 5) == 30            # without take it jumps
    early = [{"at": 0, "turn": 100, "take": 10}, {"at": 5, "turn": 0, "take": 10}]
    assert mv.value(early, "turn", 5) == near(50) and mv.value(early, "turn", 10) == near(25)


def test_child_follows_parent():
    poses = [{"part": "arm", "at": 0, "turn": 90}, {"part": "hand", "at": 0, "turn": 90}]
    assert at([ARM, HAND], poses[:1], 0, "hand", (110, 0)) == near((0, 110))
    assert at([HAND, ARM], poses, 0, "hand", (110, 0)) == near((-10, 100))   # the hand turns around its moved pivot
    grown = [{"part": "arm", "at": 0, "scale": 2, "move": [5, 0]}]
    assert at([ARM, HAND], grown, 0, "hand", (110, 0)) == near((225, 0))


def test_bend():
    arm = {**ARM, "bend": [[0, 0], [100, 0]]}
    poses = [{"part": "arm", "at": 0, "turn": 90}]
    p = lambda *xy: at([arm, HAND], poses, 0, "arm", xy)
    assert p(0, 0) == near((0, 0)) and p(-20, 5) == near((-20, 5))       # behind the first point nothing moves
    assert p(100, 0) == near((0, 100)) and p(120, 0) == near((0, 120))   # from the second point on it turns fully
    assert p(50, 0) == near((50 * math.cos(math.pi / 4), 50 * math.sin(math.pi / 4)))   # half the turn halfway
    assert at([arm, HAND], poses, 0, "hand", (110, 5)) == near((-5, 110))   # the hand moves with the end, and stays stiff
    line = {"points": [[0, 0], [100, 0]], "size": 4}
    new = mv.places([arm], poses, 0)["arm"].stroke(line)
    assert "path" in new and new["path"][-1][-2:] == near([0, 100]) and new["size"] == near(4)
    image = {"image": "x", "matrix": [1, 0, 0, 1, 90, -10], "pixels": [20, 20]}
    m = mv.places([arm], poses, 0)["arm"].stroke(image)["matrix"]
    assert m == near([0, 1, -1, 0, 10, 90])


def test_only_changing_frames_are_painted():
    poses = [{"part": "arm", "at": 12, "turn": 15, "take": 6}, {"part": "arm", "at": 30, "turn": 0, "take": 8}]
    parts = [{**ARM, "bend": [[0, 0], [100, 0]]}, HAND]
    frames = [f for f, layer, _ in mv.plan(parts, poses) if layer == "arm"]
    assert frames == [*range(13, 19), *range(31, 39)]
    assert {layer for _, layer, _ in mv.plan(parts, poses)} == {"arm", "hand"}
    assert mv.plan(parts, []) == [] and mv.plan(parts, [{"part": "arm", "at": 3, "turn": 0, "take": 5}]) == []


def test_swaps():
    swap = [{"show": "open", "instead_of": "closed", "at": 20, "for": 4}]
    frames = [(f, layer, place is not None) for f, layer, place in mv.plan([], [], swap)]
    assert frames == [(0, "open", False), (20, "open", True), (20, "closed", False), (24, "open", False), (24, "closed", True)]
    moving = [{"name": "head", "layers": ["closed", "open"], "pivot": [0, 0]}]
    done = mv.plan(moving, [{"part": "head", "at": 18, "move": [10, 0], "take": 4}], swap)
    assert [(f, p is None) for f, layer, p in done if layer == "closed"] == [(19, False), (20, True), (24, False)]
    assert [p for f, layer, p in done if (f, layer) == (24, "closed")][0].point(0, 0) == near((10, 0))


@pytest.mark.parametrize("parts,poses,swaps,text", [
    ([ARM, ARM], [], [], "same name"), ([ARM, {**HAND, "layers": ["arm"]}], [], [], "two parts"),
    ([{**HAND, "parent": "arn"}, ARM], [], [], "Did you mean 'arm'"), ([{**ARM, "parent": "hand"}, HAND], [], [], "own parent"),
    ([ARM], [{"part": "leg", "at": 0}], [], "leg"), ([{**ARM, "bend": [[1, 1], [1, 1]]}], [], [], "same"),
    ([], [], [{"show": "a", "instead_of": "a", "at": 0, "for": 1}], "itself")])
def test_impossible_movements_are_refused(parts, poses, swaps, text):
    with pytest.raises(ValueError, match=text):
        mv.plan(parts, poses, swaps)
