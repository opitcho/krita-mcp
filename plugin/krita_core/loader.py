# SPDX-License-Identifier: GPL-3.0-or-later
"""The only place that talks to the C++ library.

How to connect it: check Krita's version, load the library with ctypes.CDLL, and call
`connect(library)`. From then on the functions below work and `hello` says `core: true`. If loading
fails or is refused, call `refuse("<sentence>")` instead, and agents see that sentence.

    call("core_paint", {"doc": ..., "layer": ..., "items": [...]})   -> {"job": 7}
    call("core_place", [7, 8])  -> {"done": False}, with "busy" while the user draws and "again" when it is
                                   painted again, or {"done": True, "areas": [...], "snapshots": [12, 13]}
    call("core_cancel", 7)      -> {...}
    call("core_snapshot", doc_id, layer_id, 0, "restore", 12)        "keep", "restore" or "drop"
    call("core_frame", doc_id, layer_id, 12, "blank")                -> {"done": True, "frame": 12}

`doc_id` is the id of the root node. Dictionaries and lists become JSON text, and {"error": ...}
becomes a ToolError. Everything runs on Krita's main thread. All jobs of one core_place are placed as
one undo step, or none of them. Every core_place also hands the next strokes to Krita, so it must be
called every few milliseconds. The generators below do that, one call for each step of jobs.py:

    placed = yield from paint([job, job], paused)
    yield from when_free("core_snapshot", doc_id, layer_id, 0, "restore", 12)

A job may have "area" together with "clear": then only this area is cleared, painted and placed, and
the job must hold every stroke that touches it.
"""
import ctypes
import json

from .errors import ToolError

library = None
reason = "The C++ library is not loaded yet, so nothing can be painted."


FUNCTIONS = ("core_paint", "core_place", "core_cancel", "core_snapshot", "core_frame")


def connect(loaded):
    """Use this library. The replies are addresses, because core_free needs them back."""
    global library
    for name in FUNCTIONS:
        getattr(loaded, name).restype = ctypes.c_void_p
    loaded.core_free.argtypes = [ctypes.c_void_p]
    library = loaded


def refuse(why):
    global library, reason
    library, reason = None, why


def status():
    """For `hello`: True, or why not."""
    return True if library else reason


def call(function, *args):
    if library is None:
        raise ToolError(reason)
    ready = [json.dumps(a).encode() if isinstance(a, (dict, list)) else a.encode() if isinstance(a, str) else a for a in args]
    address = getattr(library, function)(*ready)
    if not address:
        raise ToolError(f"The C++ library gave no answer to {function}.")
    try:
        answer = json.loads(ctypes.string_at(address))
    finally:
        library.core_free(address)
    if "error" in answer:
        raise ToolError(answer["error"])
    return answer


def when_free(function, *args):
    """A generator: call a function again until the user is not drawing. Returns its answer."""
    while (answer := call(function, *args)).get("busy"):
        yield "waiting"
    return answer


def paint(jobs, paused=lambda: False):
    """A generator: paint jobs of one drawing, place them together, and return the last answer.

    While `paused()` is true nothing is placed, because core_place is not called.
    """
    numbers = []
    try:
        for job in jobs:
            numbers.append(call("core_paint", job)["job"])
            yield "painting"
        while True:
            state = "painting"
            if not paused():
                asked, numbers = numbers, []        # after an error or when done, the library has dropped them
                answer = call("core_place", asked)
                if answer["done"]:
                    return answer
                numbers = asked
                state = "ready" if answer.get("busy") else "painting"
            yield state
    finally:
        for number in numbers:                      # one job was refused, or the request was dropped
            call("core_cancel", number)
