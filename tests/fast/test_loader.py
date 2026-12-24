# SPDX-License-Identifier: MIT
"""The calls into the C++ library, with a stand-in for it."""
import ctypes

import pytest

from krita_core import drawing, loader
from krita_core.errors import ToolError


def run(generator):
    try:
        while True:
            next(generator)
    except StopIteration as stop:
        return stop.value


class Function:
    def __init__(self, work):
        self.work = work

    def __call__(self, *args):
        return self.work(*args)


class Library:
    """Answers like the real one: addresses of text that must be given back."""

    def __init__(self, answers):
        self.answers, self.calls, self.alive = answers, [], {}
        for name in loader.FUNCTIONS:
            setattr(self, name, Function(lambda *args, name=name: self.reply(name, *args)))
        self.core_free = Function(self.alive.pop)

    def reply(self, name, *args):
        self.calls.append((name, *args))
        answers = self.answers.get(name)
        buffer = ctypes.create_string_buffer(answers.pop(0) if answers else b"{}")
        self.alive[ctypes.addressof(buffer)] = buffer
        return ctypes.addressof(buffer)

    def cancelled(self):
        return [call[1] for call in self.calls if call[0] == "core_cancel"]


@pytest.fixture
def library():
    def make(**answers):
        one = Library(answers)
        loader.connect(one)
        return one
    yield make
    loader.refuse("not loaded")


DONE = b'{"done": true, "areas": [[1, 2, 3, 4], [5, 6, 7, 8]], "snapshots": [12, 13]}'


def test_jobs_are_placed_together_when_the_user_is_done(library):
    one = library(core_paint=[b'{"job": 7}', b'{"job": 8}'], core_place=[b'{"done": false}', b'{"done": false, "busy": true}', DONE])
    paused = [True, False, False, False]
    work = loader.paint([{"doc": "x"}, {"doc": "x"}], lambda: paused.pop(0))
    assert [next(work) for _ in range(5)] == ["painting"] * 4 + ["ready"]
    assert run(work)["snapshots"] == [12, 13]
    assert one.calls[0] == ("core_paint", b'{"doc": "x"}') and one.calls[-1] == ("core_place", b"[7, 8]")
    assert not one.cancelled() and not one.alive


def test_a_dropped_or_refused_call_is_cancelled(library):
    one = library(core_paint=[b'{"job": 7}', b'{"job": 8}', b'{"error": "no such brush"}'], core_place=[b'{"done": false}'])
    work = loader.paint([{}])
    next(work), next(work)
    work.close()
    with pytest.raises(ToolError, match="no such brush"):
        run(loader.paint([{}, {}]))
    assert one.cancelled() == [7, 8] and not one.alive


def test_after_an_error_the_library_has_dropped_the_jobs(library):
    one = library(core_paint=[b'{"job": 7}'], core_place=[b'{"error": "the layer is gone"}'])
    with pytest.raises(ToolError, match="layer is gone"):
        run(loader.paint([{}]))
    assert not one.cancelled()


def test_waiting_until_the_user_is_done(library):
    one = library(core_snapshot=[b'{"done": false, "busy": true}', b'{"done": true}'])
    work = loader.when_free("core_snapshot", "{d}", "{l}", 0, "restore", 12)
    assert next(work) == "waiting" and run(work) == {"done": True}
    assert one.calls[0] == ("core_snapshot", b"{d}", b"{l}", 0, b"restore", 12)


def test_only_the_last_20_steps_of_a_layer_are_kept(library, monkeypatch):
    monkeypatch.setattr(drawing, "history", {})
    one = library()
    for n in range(22):
        run(drawing.keep_step("{d}", "{l}", 0, n))
    assert [call[-1] for call in one.calls] == [0, 1] and len(drawing.history["{d}", "{l}"]) == 20


def test_without_the_library_there_is_a_sentence():
    loader.refuse("The library is not loaded.")
    assert loader.status() == "The library is not loaded."
    with pytest.raises(ToolError, match="not loaded"):
        loader.call("core_paint", {})
