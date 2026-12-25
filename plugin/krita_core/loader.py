# SPDX-License-Identifier: GPL-3.0-or-later
"""The only place that talks to the C++ library.

The library is loaded when it is first needed. Before that, a small file is written, and it is
removed when Krita closes normally. If the file is there at the next start, Krita has crashed. Then
the library stays off until the user turns it on again in the Agent panel.

    call("core_paint", {"doc": ..., "layer": ..., "items": [...]})   -> {"job": 7}
    call("core_place", [7, 8])  -> {"done": False}, with "busy" while the user draws and "again" when the
                                   layer has changed, or {"done": True, "areas": [...], "snapshots": [12, 13]}
    call("core_cancel", 7)      -> {...}
    call("core_snapshot", doc_id, layer_id, 0, "restore", 12)        "keep", "restore" or "drop"
    call("core_frame", doc_id, layer_id, 12, "blank")                -> {"done": True, "frame": 12}
    call("core_brush", {...}), call("core_presets", {...})           make a brush, list brushes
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
FUNCTIONS = ("core_paint", "core_place", "core_cancel", "core_snapshot", "core_frame",
             "core_brush", "core_presets", "core_brush_file", "core_water_engine", "core_water_dry", "core_store_paint")
WATER_FILE = "w_watercolour.kpp"
library = None
reason = None           # why there is no library
crashed = False         # the user can turn it on again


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
        with open(guard, "w") as f:
            f.write(str(os.getpid()))
        try:
            connect(ctypes.CDLL(path))
            try:
                call("core_water_engine")       # our brush engine, and its brush if Krita does not have it yet
            except ToolError as err:
                print("krita-mcp: no watercolour:", err)
        except (OSError, AttributeError) as err:
            os.unlink(guard)
            refuse(f"The painting library cannot be loaded: {err}")


def is_left_over(guard):
    """Is the guard file from a Krita that no longer runs?"""
    try:
        with open(guard) as f:
            os.kill(int(f.read()), 0)
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True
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


def load_if_used_before():
    """When Krita starts: our watercolour brush only works by hand while the library is loaded."""
    from krita import Krita
    try:
        folder = os.path.join(Krita.instance().getAppDataLocation(), "paintoppresets")
        if os.path.exists(os.path.join(folder, WATER_FILE)):
            ready()
    except Exception as err:                    # Krita must start in any case
        print("krita-mcp:", err)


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


class Again(Exception):
    """The user changed the layer while it was painted. Nothing was placed: look at the layer again first."""


def paint(jobs, paused=lambda: False, unchanged=None):
    """A generator: paint jobs of one drawing, place them together, and return the last answer.

    While `paused()` is true nothing is placed, because core_place is not called. `unchanged` is a
    generator function. It runs when the library has its copies, and returns whether the layers still
    are what the jobs were made for.
    """
    numbers = []
    try:
        for job in jobs:
            numbers.append(call("core_paint", job)["job"])
            yield "painting"
        if unchanged and not (yield from unchanged()):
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
