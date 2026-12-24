# SPDX-License-Identifier: MIT
"""Tests in a real Krita, started with tools/test_krita.sh. Run: uv run pytest -q tests/krita

KRITA_CORE_TEST_NAME says which test Krita (default b). KRITA_CORE_WORK is the work folder.
"""
import itertools
import json
import os
import pathlib
import shutil
import socket
import subprocess
import time
import uuid

import pytest

from common import formats

ROOT = pathlib.Path(__file__).parents[2]
NAME = os.environ.get("KRITA_CORE_TEST_NAME", "b")
WORK = pathlib.Path(os.environ.get("KRITA_CORE_WORK", pathlib.Path.home() / "programming" / "krita-mcp.work"))
HOME = WORK / f"home-{NAME}"
DRAWINGS = WORK / f"drawings-{NAME}"
SOCKET = f"/tmp/krita-core-{NAME}.sock"
AUTOSAVE = 6        # seconds, in the settings of the test Krita only


class Link:
    """A session, as the server has one."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(50)
        self.sock.connect(SOCKET)
        self.lines = self.sock.makefile("rb")

    def send(self, tool, id=None, **args):
        request = {"id": id or str(uuid.uuid4()), "tool": tool, "args": args}
        self.sock.sendall(json.dumps(request).encode() + b"\n")
        return request["id"]

    def read(self):
        reply = json.loads(self.lines.readline())
        formats.check_reply(reply)
        return reply

    def ask(self, tool, **args):
        id = self.send(tool, **args)
        reply = self.read()
        assert reply["id"] == id
        return reply

    def ok(self, tool, **args):
        reply = self.ask(tool, **args)
        assert "ok" in reply, reply
        return reply["ok"]

    def error(self, tool, **args):
        reply = self.ask(tool, **args)
        assert "error" in reply, reply
        return reply

    def close(self):
        self.lines.close()
        self.sock.close()


def in_krita(code):
    """Run code inside the test Krita, as the user would do something. Returns `result`."""
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(50)
        sock.connect(f"/tmp/krita-core-dev-{NAME}.sock")
        code = "import json\nresult = None\n" + code + "\nprint('RESULT' + json.dumps(result))"
        sock.sendall(json.dumps(code).encode() + b"\n")
        printed = json.loads(sock.makefile().readline())
    assert "RESULT" in printed, printed
    return json.loads(printed.rpartition("RESULT")[2])


def shell(command):
    subprocess.run([ROOT / "tools" / "test_krita.sh", command, NAME], check=True, timeout=90,
                   env={**os.environ, "KRITA_CORE_WORK": str(WORK)})


def is_ours():
    """Does the test Krita with this name run the plugin of this folder? Another agent may have started it."""
    plugin = HOME / "Library/Application Support/krita/pykrita/krita_core"
    running = subprocess.run(["pgrep", "-f", "--", f"--resource-location {HOME}/"], capture_output=True).returncode == 0
    return not running or plugin.resolve() == ROOT / "plugin/krita_core"


@pytest.fixture(scope="session")
def krita():
    if not is_ours():
        pytest.exit(f"The test Krita {NAME} runs the plugin of another folder. Use another KRITA_CORE_TEST_NAME, or wait.")
    shell("stop")
    shutil.rmtree(DRAWINGS, ignore_errors=True)
    DRAWINGS.mkdir(parents=True)
    for file in HOME.rglob("*-autosave.kra"):       # Krita would ask what to do with them, and wait for an answer
        file.unlink()
    settings = HOME / "Library/Preferences/kritarc"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(f"AutoSaveInterval={AUTOSAVE}\n\n[python]\nenable_krita_core=true\nenable_krita_core_dev=true\n")
    shell("start")
    yield
    if is_ours() and not os.environ.get("KRITA_CORE_TEST_KEEP"):
        shell("stop")


@pytest.fixture
def link(krita):
    one = Link()
    yield one
    one.close()


numbers = itertools.count(1)


@pytest.fixture
def doc(link):
    """A new drawing of 400 x 300 with a folder `left` that holds `edge` and `shade`."""
    path = link.ok("open", path=f"test-{next(numbers)}.kra", width=400, height=300)["doc"]
    link.ok("krita", doc=path, calls=[
        {"on": "doc", "do": "createGroupLayer", "args": ["left"]},
        {"on": "layer:/", "do": "addChildNode", "args": ["$0", None]},
        {"on": "doc", "do": "createNode", "args": ["edge", "paintlayer"]},
        {"on": "$0", "do": "addChildNode", "args": ["$2", None]},
        {"on": "doc", "do": "createNode", "args": ["shade", "paintlayer"]},
        {"on": "$0", "do": "addChildNode", "args": ["$4", None]}])
    yield path
    close(path)


FIND = """
from krita_core import nodes, store, changes, panel
doc = nodes.document({path!r})
"""


def close(path):
    """Krita crashes when a script closes a drawing whose layer list still has an update to show, so wait first."""
    in_krita(FIND.format(path=path) + "doc.waitForDone()")
    time.sleep(0.4)
    in_krita(FIND.format(path=path) + "doc.setModified(False); doc.close()")


def paint(path, layer, area, color="ff0000ff"):
    """Play the user: fill a rectangle. The color is blue, green, red, alpha in hex."""
    x, y, width, height = area
    in_krita(FIND.format(path=path) + f"""
node = nodes.find(doc, {layer!r})
node.setPixelData(bytes.fromhex({color!r}) * {width * height}, {x}, {y}, {width}, {height})
doc.refreshProjection()
doc.setModified(True)
""")


def store_strokes(path, layer, count=1, frame=0):
    """Store strokes as the draw tool will do, with the checksum of the pixels now."""
    stroke = {"frame": frame, "painter": "krita", "opacity": 1, "points": [[1, 2, 0.5], [3, 4, 0.5]], "brush": "ink@1",
              "size": 3, "color": "#000000", "seed": 1, "erase": False, "curve": 1}
    return in_krita(FIND.format(path=path) + f"""
node = nodes.find(doc, {layer!r})
work = store.checksum(doc, node)
try:
    while True: next(work)
except StopIteration as stop:
    pixels = stop.value
result = store.put(doc, node, store.strokes(doc, node) + [{stroke!r}] * {count}, pixels)
""")
