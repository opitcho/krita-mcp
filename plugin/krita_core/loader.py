# SPDX-License-Identifier: GPL-3.0-or-later
"""The only place that talks to the C++ library.

The library is loaded when Krita starts, because it brings our own paint as brushes. A small file, the
guard, says what is going on: "loading", "loaded", or "used" after an agent has called it. The file is
removed when Krita closes normally. If it is there at the next start and says "loading" or "used", the
library may have crashed Krita, so it stays off until the user turns it on again in the Agent panel.
A crash of a Krita in which no agent did anything does not count.

    call("core_paint", {"doc": ..., "layer": ..., "items": [...]})   -> {"job": 7}
    call("core_place", [7, 8])  -> {"done": False}, with "busy" while the user draws and "again" when the
                                   layer has changed, or {"done": True, "areas": [...], "snapshots": [12, 13]}
    call("core_cancel", 7)      -> {...}
    call("core_seen", doc_id, layer_id)     -> {"seen": "..."}, which is another text after every change of the layer's pixels.
                                   core_paint answers the same text as "seen" when the layer is as it was then
    call("core_snapshot", doc_id, layer_id, 0, "restore", 12)        "keep", "restore" or "drop"
    call("core_frame", doc_id, layer_id, 12, "blank")                -> {"done": True, "frame": 12}
    call("core_brush", {...}), call("core_presets", {...})           make a brush, list brushes
    call("core_look", doc_id, {"relief": 1})         how the thickness of all oil paint is shown
    call("core_store_paint", doc_id)                 puts the paint behind the pixels into the document, before saving
    call("core_brush_file", {"name": ..., "action": "save", "path": ...})    "save" or "load" one brush as a file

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
import os

from .errors import ToolError

BUILT_FOR = "5.3.5"
FUNCTIONS = ("core_paint", "core_place", "core_cancel", "core_seen", "core_snapshot", "core_frame",
             "core_brush", "core_presets", "core_brush_file", "core_look", "core_store_paint", "core_engines", "core_water_dry")
library = None
reason = None           # why there is no library
crashed = False         # the user can turn it on again
marked = None           # what the guard file says now


def library_path():
    """Next to the plugin in the repository, or where KRITA_CORE_LIBRARY says."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    return os.environ.get("KRITA_CORE_LIBRARY") or os.path.join(root, "build", "lib", "libkrita_core.dylib")


def load(krita_version, guard):
    """Load the library, or remember why not. `guard` is the file that shows a crash at the next start."""
    global crashed
    path = library_path()
    if krita_version.split()[0].split("-")[0] != BUILT_FOR:
        refuse(f"The painting library is made for Krita {BUILT_FOR}, and this is Krita {krita_version}. It has to be built again.")
    elif not os.path.isfile(path):
        refuse("The painting library is not built. See docs/building.md.")
    elif is_left_over(guard):
        crashed = True
        refuse("Krita crashed the last time the painting library was used, so it is off. "
               "Ask the user to press \"Turn painting on\" in the Agent panel in Krita.")
    else:
        mark(guard, "loading")
        try:
            connect(ctypes.CDLL(path))
        except (OSError, AttributeError) as err:
            os.unlink(guard)
            refuse(f"The painting library cannot be loaded: {err}")
            return
        try:
            call("core_engines")                # our own paint, as brushes of Krita
        except ToolError as err:                # everything else works without it
            print("krita-mcp: our own paint is missing:", err)
        mark(guard, "loaded")


def mark(guard, state):
    """Write into the guard file what the library is doing in this Krita."""
    global marked
    marked = state
    with open(guard, "w") as f:
        f.write(f"{os.getpid()} {state}")


def is_left_over(guard):
    """Is the guard file from a Krita that crashed while the library was loading or in use?"""
    try:
        with open(guard) as f:
            pid, state = (f.read().split() + ["used"])[:2]
        os.kill(int(pid), 0)
    except FileNotFoundError:
        return False
    except ValueError:
        return True
    except OSError:
        return state != "loaded"
    return False


def connect(loaded):
    """Use this library. The replies are addresses, because core_free needs them back."""
    global library, reason
    for name in FUNCTIONS:
        getattr(loaded, name).restype = ctypes.c_void_p
    loaded.core_free.argtypes = [ctypes.c_void_p]
    library, reason = loaded, None


def refuse(why):
    global library, reason
    library, reason = None, why


def guard_file():
    from .listen import socket_path
    return socket_path() + ".guard"


def ready():
    """Load the library at the first use. True, or a sentence that says why it cannot be used."""
    if library is None and reason is None:
        from krita import Krita
        load(Krita.instance().version(), guard_file())
    return True if library else reason


def turn_on():
    """The user wants to try again after a crash."""
    global reason, crashed
    if os.path.exists(guard_file()):
        os.unlink(guard_file())
    reason, crashed = None, False
    return ready()


def closed_normally():
    """Krita closes, so the next start is safe. After a crash the file stays until the user decides."""
    if library and os.path.exists(guard_file()):
        os.unlink(guard_file())


def call(function, *args):
    if ready() is not True:
        raise ToolError(reason)
    if marked == "loaded" and function != "core_engines":
        mark(guard_file(), "used")
    given = [json.dumps(a).encode() if isinstance(a, (dict, list)) else a.encode() if isinstance(a, str) else a for a in args]
    address = getattr(library, function)(*given)
    if not address:
        raise ToolError(f"The C++ library gave no answer to {function}.")
    try:
        answer = json.loads(ctypes.string_at(address))
    finally:
        library.core_free(address)
    if "error" in answer:
        raise ToolError(answer["error"], answer.get("closest", ()))
    return answer


def when_free(function, *args):
    """A generator: call a function again until the user is not drawing. Returns its answer."""
    while (answer := call(function, *args)).get("busy"):
        yield "waiting"
    return answer


def seen(doc_id, layer_id):
    """A text that is another one after every change of the pixels of this layer."""
    return call("core_seen", doc_id, layer_id)["seen"]


class Again(Exception):
    """The user changed the layer while it was painted. Nothing was placed: look at the layer again first."""


def paint(jobs, paused=lambda: False, unchanged=None):
    """A generator: paint jobs of one drawing, place them together, and return the last answer.

    While `paused()` is true nothing is placed, because core_place is not called. `unchanged` is a
    generator function. It runs when the library has its copies, and returns whether the layers still
    are what the jobs were made for. It gets what core_seen says about the layer of each job, as it was
    when the copy was made.
    """
    numbers, seen = [], []
    try:
        for job in jobs:
            answer = call("core_paint", job)
            numbers.append(answer["job"])
            seen.append(answer.get("seen"))
            yield "painting"
        if unchanged and not (yield from unchanged(seen)):
            raise Again
        while True:
            state = "painting"
            if not paused():
                asked, numbers = numbers, []        # after an error or when done, the library has dropped them
                answer = call("core_place", asked)
                if answer["done"]:
                    return answer
                numbers = asked
                if answer.get("again"):
                    raise Again
                state = "ready" if answer.get("busy") else "painting"
            yield state
    finally:
        for number in numbers:                      # one job was refused, or the request was dropped
            call("core_cancel", number)
