# SPDX-License-Identifier: MIT
"""The request list, without Krita."""
import pytest

from common.formats import check_reply
from krita_core.errors import ToolError
from krita_core.jobs import REMEMBERED, SLICE, Jobs


class Session:
    def __init__(self):
        self.got = []

    def send(self, message):
        check_reply(message)
        self.got.append(message)


class World:
    """Jobs with a clock that the test moves."""

    def __init__(self):
        self.now, self.dialog, self.painted, self.finish = 0, None, [], False
        tools = {"paint": self.paint, "look": lambda session: {"seen": True}, "wait": self.wait,
                 "bad": self.bad, "exit": self.exit, "slow": self.slow}
        self.jobs = Jobs(tools, beside=("wait",), changing=("paint",), blocked=lambda: self.dialog, clock=lambda: self.now)

    def paint(self, session, layer, size=1):
        self.painted.append(layer)
        return {"layer": layer}

    def slow(self, session):
        self.painted.append("slow")
        while not self.finish:
            yield "painting"
        return {"done": True}

    def wait(self, session):
        while not self.finish:
            yield "waiting"
        return {"event": "sent"}

    def bad(self, session):
        yield
        raise ToolError("no section named x", ["y"])

    def exit(self, session):
        raise SystemExit

    def ask(self, session, id, tool, **args):
        self.jobs.submit(session, {"id": id, "tool": tool, "args": args})

    def steps(self, count=5):
        for _ in range(count):
            self.jobs.step()


@pytest.fixture
def world():
    return World()


def test_one_at_a_time_in_order(world):
    a, b = Session(), Session()
    world.ask(a, "1", "slow")
    world.ask(b, "2", "paint", layer="left")
    world.steps()
    assert world.painted == ["slow"] and not b.got
    world.finish = True
    world.steps()
    assert a.got == [{"id": "1", "ok": {"done": True}}] and b.got == [{"id": "2", "ok": {"layer": "left"}}]
    assert not world.jobs.pending()


def test_many_small_pieces_in_one_step_but_not_longer_than_a_slice(world):
    done = []

    def pieces(session):
        for n in range(30):
            done.append(n)
            world.now += SLICE / 10
            yield
        return {}

    world.jobs.tools["pieces"] = pieces
    world.ask(Session(), "1", "pieces")
    world.jobs.step()
    assert 9 <= len(done) <= 11         # not one for each step, and not all of them


def test_a_state_ends_the_step(world):
    seen = []

    def painting(session):
        for n in range(3):
            seen.append(n)
            yield "painting"
        return {}

    world.jobs.tools["painting"] = painting
    world.ask(Session(), "1", "painting")
    world.jobs.step()
    assert seen == [0]                  # Krita must get its turn first


def test_state_after_45_seconds_then_result(world):
    a = Session()
    world.ask(a, "1", "slow")
    world.ask(a, "2", "paint", layer="x")
    world.steps()
    world.now = 44
    world.steps()
    assert not a.got
    world.now = 45
    world.steps()
    assert a.got == [{"id": "2", "state": "waiting"}, {"id": "1", "state": "painting"}]
    world.ask(a, "3", "result", of="1")
    world.finish = True
    world.steps()
    assert a.got[2:] == [{"id": "3", "ok": {"done": True}}]
    world.ask(a, "4", "result", of="2")
    assert a.got[-1] == {"id": "4", "ok": {"layer": "x"}}
    world.ask(a, "5", "result", of="nothing")
    assert "no request" in a.got[-1]["error"]


def test_the_same_id_paints_once(world):
    a, b = Session(), Session()
    world.ask(a, "1", "paint", layer="x")
    world.ask(b, "1", "paint", layer="x")
    world.steps()
    world.ask(a, "1", "paint", layer="x")
    assert world.painted == ["x"] and len(a.got) == 2 and a.got[0] == a.got[1] == b.got[0]


def test_only_the_last_ids_are_kept(world):
    a = Session()
    for n in range(REMEMBERED + 5):
        world.ask(a, str(n), "look")
        world.steps(1)
    assert len(world.jobs.known) == REMEMBERED and "4" not in world.jobs.known and "5" in world.jobs.known


def test_wait_does_not_hold_up_others(world):
    a, b = Session(), Session()
    world.ask(a, "1", "wait")
    world.steps()
    world.ask(b, "2", "look")
    world.steps()
    assert b.got and not a.got


def test_a_session_that_ends_cancels_what_waits(world):
    a, b = Session(), Session()
    world.ask(b, "1", "slow")
    world.steps()
    world.ask(a, "2", "paint", layer="x")
    world.ask(a, "3", "wait")
    world.steps()
    world.jobs.session_ended(a)
    world.finish = True
    world.steps()
    assert world.painted == ["slow"] and not a.got and b.got and not world.jobs.pending()
    world.ask(b, "4", "result", of="2")
    assert "session" in b.got[-1]["error"]


def test_a_running_request_is_finished_when_its_session_ends(world):
    a, b = Session(), Session()
    world.ask(a, "1", "slow")
    world.steps()
    world.jobs.session_ended(a)
    world.finish = True
    world.steps()
    world.ask(b, "2", "result", of="1")
    assert b.got == [{"id": "2", "ok": {"done": True}}]


def test_pause_holds_changes_but_not_looking(world):
    a = Session()
    world.jobs.paused = True
    world.ask(a, "1", "paint", layer="x")
    world.ask(a, "2", "look")
    world.steps()
    assert [m["id"] for m in a.got] == ["2"]
    world.jobs.paused = False
    world.steps()
    assert world.painted == ["x"]


def test_a_dialog_is_named_after_45_seconds(world):
    a = Session()
    world.dialog = "Krita shows a dialog."
    world.ask(a, "1", "look")
    world.steps()
    assert not a.got
    world.now = 44.5
    world.steps()
    assert a.got == [{"id": "1", "error": "Krita shows a dialog."}]


@pytest.mark.parametrize("message, part", [
    ([], "id"), ({"id": 3, "tool": "look"}, "id"), ({"id": "1", "tool": "lok", "args": {}}, "no tool"),
    ({"id": "1", "tool": ["look"], "args": {}}, "no tool"), ({"id": "1", "tool": "look", "args": []}, "object"),
    ({"id": "1", "tool": "paint", "args": {}}, "needs"), ({"id": "1", "tool": "paint", "args": {"layr": 1}}, "no argument"),
    ({"id": "1", "tool": "result", "args": {"of": {}}}, "no request")])
def test_wrong_messages_get_a_sentence(world, message, part):
    a = Session()
    world.jobs.submit(a, message)
    assert part in a.got[0]["error"]


def test_nothing_escapes(world, capsys):
    a = Session()
    world.ask(a, "1", "bad")
    world.ask(a, "2", "exit")
    world.steps()
    assert a.got[0] == {"id": "1", "error": "no section named x", "closest": ["y"]}
    assert "SystemExit" in a.got[1]["error"]


def test_a_step_inside_a_step_does_nothing(world):
    a = Session()
    world.jobs.tools["look"] = lambda session: world.jobs.step() or {}
    world.ask(a, "1", "look")
    world.ask(a, "2", "paint", layer="x")
    world.jobs.step()
    assert len(a.got) == 1 and not world.painted
