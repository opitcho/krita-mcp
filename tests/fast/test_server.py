# SPDX-License-Identifier: MIT
"""The real server, started over stdio by the MCP client of the SDK, with a stand-in for Krita."""
import asyncio
import base64
import contextlib
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import warnings

import pytest
from mcp import Client, StdioServerParameters
from PIL import Image

from tests.stand_in import Refuse, StandIn

REPO = pathlib.Path(__file__).resolve().parents[2]


class Session:
    """One connected client, with short ways to call a tool."""

    def __init__(self, client, stand, folder):
        self.client, self.stand, self.folder = client, stand, folder
        self.doc = str(folder / "study.kra")

    async def raw(self, tool, **args):
        return await self.client.call_tool(tool, args)

    async def __call__(self, tool, **args):
        """The answer, with the picture if there is one."""
        r = await self.raw(tool, **args)
        assert not r.is_error, r.content[0].text
        return json.loads(r.content[0].text), picture(r)

    async def refused(self, tool, **args):
        r = await self.raw(tool, **args)
        assert r.is_error, r.content[0].text
        return r.content[0].text


def picture(result):
    images = [c for c in result.content if c.type == "image"]
    return Image.open(io.BytesIO(base64.b64decode(images[0].data))).convert("RGB") if images else None


def run(test, open_doc=True, mode="auto", environment={}, before=lambda stand: None, **options):
    """Run an async test with a server, a client and a stand-in."""
    async def go():
        home = pathlib.Path(tempfile.mkdtemp(prefix="km-", dir="/tmp"))          # a socket path must be short
        folder = home / "drawings"
        (folder / "images").mkdir(parents=True)
        stand = StandIn(home / "k.sock", **options)
        before(stand)
        env = {**os.environ, "KRITA_CORE_SOCKET": stand.path, "KRITA_CORE_DRAWINGS": str(folder), "PYTHONPATH": str(REPO), **environment}
        env.pop("KRITA_CORE_OPEN", None) if "KRITA_CORE_OPEN" not in environment else None
        try:
            async with Client(StdioServerParameters(command=sys.executable, args=["-m", "server.main"], env=env), mode=mode) as client:
                s = Session(client, stand, folder.resolve())
                if open_doc:
                    await s("open", doc="study.kra", width=400, height=300)
                await asyncio.wait_for(test(s), 40)
            assert stand.problems == []
        finally:
            with contextlib.suppress(OSError):
                stand.stop()
            shutil.rmtree(home)
            shutil.rmtree(stand.temp)
    asyncio.run(go())


LINE = {"points": [[10, 100], [200, 100]]}


def test_tools_are_as_in_the_plan():
    async def test(s):
        tools = {t.name: t for t in (await s.client.list_tools()).tools}
        plan = {
            "open": "doc width height fps", "save": "doc path frames layers area close", "draw": "doc layer strokes brush replace inside frame",
            "edit": "doc what group move scale turn mirror corners crop mask adjust opacity blend", "strokes": "doc layer frame",
            "undo": "doc layer steps", "view": "doc area layers frames grid beside colors changes wait", "brushes": "search name",
            "make_brush": "name base tip tip_is texture settings", "animate": "doc parts poses swaps", "krita": "doc calls"}
        assert {n: " ".join(t.input_schema["properties"]) for n, t in tools.items()} == plan
        assert all(len(t.description) > 80 and "\n        " not in t.description.split("\n")[1] for t in tools.values())
        assert tools["view"].annotations.read_only_hint and not tools["draw"].annotations.read_only_hint
    run(test, open_doc=False)


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_the_example_of_the_plan(mode):
    async def test(s):
        got, _ = await s("draw", doc="study.kra", layer="left/edge", brush={"name": "soft graphite", "size": 7},
                         strokes=[{"points": [[112, 140, 0.2], [148, 122.5, 0.6], [197, 131, 0.3]]}, {"points": [[114, 143, 0.1], [160, 125, 0.4]]}])
        assert got["strokes"] == [0, 1]
        got, _ = await s("draw", doc="study.kra", layer="left/edge", replace=[1], brush={"name": "soft graphite", "size": 7},
                         strokes=[{"path": "M 114 143 c 30 -20 50 -20 82 -9", "pressure": [0.1, 0.35, 0.15]}])
        assert got["strokes"] == [2]
        got, _ = await s("strokes", doc="study.kra", layer="left/edge")
        assert [x["n"] for x in got["strokes"]] == [0, 2] and got["in_sync"]
        path = got["strokes"][1]
        assert path["pressure"] == [[0, 0.1], [0.5, 0.35], [1, 0.15]] and path["on_line"][-1] == [196, 134]
        # what `strokes` returns can be sent back
        again, _ = await s("draw", doc="study.kra", layer="left/edge", replace=[2], strokes=[path])
        assert again["strokes"] == [3]
        got, _ = await s("open", doc="study.kra")
        assert [(l["name"], l["strokes"]) for l in got["layers"]] == [("left", 0), ("left/edge", 2)] and got["doc"] == "study.kra"
        got, _ = await s("open")
        assert got["docs"][0]["doc"] == "study.kra" and "path" not in got["docs"][0]
        await s("undo", doc="study.kra", layer="left/edge")
    run(test, mode=mode)


def test_view():
    async def test(s):
        await s("draw", doc="study.kra", layer="a", brush={"name": "x", "size": 11, "color": "red"}, strokes=[LINE])
        await s("draw", doc="study.kra", layer="b", brush={"name": "x", "size": 11, "color": "#0000ff"}, strokes=[{"points": [[10, 200], [200, 200]]}])
        got, im = await s("view", doc="study.kra")
        assert got["area"] == [0, 0, 400, 300] and got["scale"] == 2.5 and im.size == (1000, 750) and im.getpixel((250, 250)) == (255, 0, 0)
        got, im = await s("view", doc="study.kra", area=[50, 90, 100, 20], grid=10)
        assert got["scale"] == 8 and im.size == (838, 176)
        got, im = await s("view", doc="study.kra", layers=["b"], colors=[[50, 100], [50, 200], [900, 0]])
        assert [c["color"] for c in got["colors"]] == [None, "#0000ff", None] and im.getpixel((250, 250)) == (255, 255, 255)
        Image.new("RGB", (200, 150), "green").save(s.folder / "images/ref.png")
        got, im = await s("view", doc="study.kra", beside="images/ref.png", grid=100)
        assert got["beside_scale"] == 2 and max(im.size) <= 1568
        greens = sum(im.getpixel((im.width // 2, y)) == (0, 128, 0) for y in range(im.height))      # one below the other
        assert greens > im.height * 0.4
        got, im = await s("view", doc="study.kra", frames=[0, 12, 18])
        assert max(im.size) <= 1568
        assert "too fine" in await s.refused("view", doc="study.kra", grid=1)
        assert not os.listdir(s.stand.temp)                      # the pictures of the plugin were deleted
    run(test)


def test_large_drawings_are_scaled_down():
    async def test(s):
        await s("open", doc="big.kra", width=6000, height=3000)
        got, im = await s("view", doc="big.kra")
        assert im.size == (1568, 784) and got["scale"] == 0.2613
        got, im = await s("view", doc="big.kra", area=[5000, 2000, 3000, 3000], grid=250)
        assert got["area"] == [5000, 2000, 1000, 1000] and max(im.size) <= 1568
    run(test, open_doc=False)


def test_images_masks_and_svg():
    async def test(s):
        Image.new("RGB", (100, 50), "blue").save(s.folder / "images/leaf.png")
        (s.folder / "images/leaf.svg").write_text('<svg viewBox="0 0 10 10"><path d="M0 0L10 10M0 10L10 0" stroke="#ff0000"/>'
                                                  '<rect width="5" height="5" fill="lime"/><text>x</text></svg>')
        await s("draw", doc="study.kra", layer="leaf", strokes=[
            {"image": "images/leaf.png", "at": [200, 150], "width": 50, "turn": 90, "crop": [0, 0, 50, 50], "adjust": {"hue": 15}, "blend": "multiply"}])
        sent = s.stand.calls("draw")[-1]["strokes"][0]
        assert sent["pixels"] == [50, 50] and sent["blend"] == "multiply" and sent["image"].endswith("images/leaf.png")
        assert sent["matrix"] == pytest.approx([0, 1, -1, 0, 225, 125]) and sent["crop"] == [0, 0, 50, 50]
        got, _ = await s("draw", doc="study.kra", layer="lines", strokes=[{"svg": "images/leaf.svg", "at": [100, 100], "width": 100}])
        assert got["left_out_of_svg"] == ["text"]
        a, b, fill = s.stand.calls("draw")[-1]["strokes"]
        assert a["path"] == [["M", 50, 50], ["L", 150, 150]] and a["color"] == "#ff0000" and fill["fill"] == "#00ff00"
        await s("draw", doc="study.kra", layer="lines", strokes=[LINE], inside=[[0, 0], [50, 0], [50, 200]])
        await s("draw", doc="study.kra", layer="lines", strokes=[LINE], inside="leaf")
        await s("draw", doc="study.kra", layer="lines", strokes=[LINE], inside="images/leaf.png")
        got, _ = await s("draw", doc="study.kra", layer="more", strokes=[{"copy": "leaf", "move": [10, 0]}, {"copy": "lines", "strokes": [0], "mirror": "x", "size": 9}])
        image, line = s.stand.calls("draw")[-1]["strokes"]
        assert image["matrix"][4] == pytest.approx(235) and "n" not in image
        assert line["size"] == 9 and line["path"] == [["M", 150, 50], ["L", 50, 150]] and "seed" not in line
        got, _ = await s("open", doc="images/leaf.png")
        assert got["doc"] == "images/leaf.kra" and got["width"] == 100
    run(test)


def test_edit():
    async def test(s):
        await s("draw", doc="study.kra", layer="plant/a", brush={"name": "x", "size": 10}, strokes=[{"points": [[100, 100], [200, 100]]}])
        await s("draw", doc="study.kra", layer="plant/b", brush={"name": "x", "size": 10}, strokes=[{"points": [[100, 200], [200, 200]]}])
        await s("edit", doc="study.kra", what="plant", scale=0.5, move=[10, 0])
        got, _ = await s("strokes", doc="study.kra", layer="plant/a")
        assert sum(got["strokes"][0]["points"], []) == pytest.approx([135, 125, 185, 125]) and got["strokes"][0]["size"] == 5
        await s("edit", doc="study.kra", what=["plant/a"], crop=[120, 100, 30, 50], adjust={"brightness": 0.1}, opacity=0.5, group="g")
        sent = s.stand.calls("edit")[-1]
        assert "matrix" not in sent and sent["mask"].endswith(".png") and sent["group"] == "g"
        assert "Did you mean 'plant/a'" in await s.refused("edit", doc="study.kra", what=["plant/aa"], turn=3)
        assert "either corners" in await s.refused("edit", doc="study.kra", what="plant", turn=3, corners=[[0, 0], [9, 0], [9, 9], [0, 9]])
        assert "what to change" in await s.refused("edit", doc="study.kra", what="plant")
    run(test)


def test_save():
    async def test(s):
        await s("draw", doc="study.kra", layer="a", strokes=[LINE])
        got, _ = await s("save", doc="study.kra")
        assert got["path"] == "study.kra" and os.path.samefile(got["file"], s.folder / "study.kra")
        got, _ = await s("save", doc="study.kra", path="out/part.png", area=[0, 90, 100, 20], layers=["a"])
        assert os.path.samefile(got["file"], s.folder / "out/part.png")
        assert Image.open(s.folder / "out/part.png").size == (100, 20) and got["area"] == [0, 90, 100, 20]
        assert "without path" in await s.refused("save", doc="study.kra", path="out/part.png", close=True)
        for _ in range(2):
            got, _ = await s("save", doc="study.kra", path="out/clip.gif", frames=[0, 3])
        assert Image.open(s.folder / "out/clip.gif").size == (400, 300) and (s.folder / "out/clip.previous.gif").exists()
        assert "first and last" in await s.refused("save", doc="study.kra", path="clip.mp4")
        assert "must end in" in await s.refused("save", doc="study.kra", path="clip.avi")
        assert (await s("save", doc="study.kra", close=True))[0]["closed"]
    run(test)


def test_a_drawing_that_exists_keeps_its_size_and_says_so():
    async def test(s):
        got, _ = await s("open", doc="study.kra", width=900, height=700)
        assert next(iter(got)) == "warning" and "400 x 300" in got["warning"] and "[0, 0, 900, 700]" in got["warning"]
        assert (got["width"], got["height"]) == (400, 300)
        for same in (dict(width=400, height=300), {}):
            assert "warning" not in (await s("open", doc="study.kra", **same))[0]
        (s.folder / "study.kra").unlink()                       # still open in Krita, but the file is gone
        assert "warning" in (await s("open", doc="study.kra", width=900, height=700))[0]
        assert "warning" not in (await s("open", doc="new.kra", width=900, height=700))[0]
    run(test)


def test_brushes():
    async def test(s):
        got, _ = await s("brushes", search="pencil")
        assert len(got["brushes"]) == 2
        assert "no brush matches 'pencl'" in await s.refused("brushes", search="pencl")
        assert (await s("brushes", name="c) Pencil-2"))[0]["brush"]["settings"]
        assert "Did you mean 'c) Pencil-3 Large 4B'" in await s.refused("brushes", name="Pencil 3")
        Image.linear_gradient("L").save(s.folder / "images/bark.png")
        make = dict(name="bark", base="c) Pencil-2", tip="images/bark.png", texture="images/bark.png")
        text = await s.refused("make_brush", **make)
        assert "ink" in text and "height" in text and not s.stand.calls("make_brush")
        for kind in ("ink", "height"):
            got, sheet = await s("make_brush", **make, tip_is=kind, settings={"size_by_pressure": "0,0.3; 1,1", "spacing": 0.3})
            assert got["name"] == "bark" and sheet.size == (300, 200) and "png" not in got
        assert "needs a tip" in await s.refused("make_brush", name="b", base="c) Pencil-2", tip_is="ink")
        assert "curve" in await s.refused("make_brush", name="b", base="c) Pencil-2", settings={"size_by_pressure": "0,3"})
    run(test)


def test_animate():
    async def test(s):
        await s("draw", doc="study.kra", layer="arm/line", strokes=[{"points": [[100, 100], [200, 100]]}])
        await s("draw", doc="study.kra", layer="mouth/open", strokes=[LINE])
        await s("draw", doc="study.kra", layer="mouth/closed", strokes=[LINE])
        go = dict(doc="study.kra", parts=[{"name": "arm", "layers": ["arm"], "pivot": [100, 100]}], poses=[{"part": "arm", "at": 2, "turn": 90, "take": 4}],
                  swaps=[{"show": "mouth/open", "instead_of": "mouth/closed", "at": 5, "for": 2}])
        got, strip = await s("animate", **go)
        assert got["frames"] == [0, 3, 4, 5, 6, 7] and max(strip.size) <= 1568
        frames = s.stand.docs[s.doc]["layers"]["arm/line"]
        assert sorted(frames) == [0, 3, 4, 5, 6] and frames[6][0]["points"][1] == pytest.approx([100, 200])
        assert frames[6][0]["seed"] == 7                                  # the grain stays still
        assert s.stand.docs[s.doc]["layers"]["mouth/open"][0] == []
        assert "nothing moves" in (await s.refused("animate", doc="study.kra", parts=go["parts"], poses=[{"part": "arm", "at": 2, "turn": 0}])).lower()
        assert "Did you mean 'arm'" in await s.refused("animate", doc="study.kra", parts=go["parts"], poses=[{"part": "amr", "at": 2, "turn": 9}])
        s.stand.refuse["frame"] = Refuse("no")
        assert await s.refused("animate", **go)
    run(test)


def test_krita():
    async def test(s):
        got, _ = await s("krita", doc="study.kra", calls=[{"on": "layer:left/shade", "do": "setOpacity", "args": [180]}, {"on": "$0", "do": "name"}])
        assert len(got["results"]) == 2
        for bad in ("/etc/passwd", "../x.png", "images/../../x.png"):
            assert "outside the drawing folder" in await s.refused("krita", doc="study.kra", calls=[{"on": "doc", "do": "x", "args": [bad]}])
        assert "on must be" in await s.refused("krita", doc="study.kra", calls=[{"on": "window", "do": "x"}])
    run(test)


@pytest.mark.parametrize("args,text", [
    ({"strokes": [{"points": [[1, 2]], "colour": "red"}]}, "Did you mean 'color'"),
    ({"strokes": [{"points": [[1, 2, 1.5]]}]}, "strokes[0] point 0 pressure must be a number from 0 to 1"),
    ({"strokes": [LINE, {"points": [[1]]}]}, "strokes[1] point 0"),
    ({"strokes": [{"points": [[1, 2]], "path": "M0 0L1 1"}]}, "exactly one of"),
    ({"strokes": [{"path": "M0 0L5 5M9 9L1 1"}]}, "2 parts"),
    ({"strokes": [{"path": "M0 0L5 5", "pressure": [[0, 0.1], 0.5]}]}, "mixes"),
    ({"strokes": [{"points": [[1, 2], [3, 4]], "fill": "red"}]}, "3 different points"),
    ({"strokes": [LINE], "brush": {"nam": "x"}}, "Did you mean 'name'"),
    ({"strokes": [LINE], "brush": {"name": "x", "color": "greenish"}}, "#rrggbb"),
    ({"strokes": []}, "empty"),
    ({"strokes": "a line"}, "should be a valid list"),
    ({"stroke": [LINE]}, "Did you mean 'strokes'"),
    ({"strokes": [LINE], "layer": "/"}, "name of a section"),
    ({"strokes": [LINE] * 501}, "replace only in the first"),
    ({"strokes": [{"image": "images/laef.png"}]}, "Did you mean 'images/leaf.png'"),
    ({"strokes": [{"image": "../secret.png"}]}, "outside the drawing folder"),
    ({"strokes": [{"image": "images/link.png"}]}, "outside the drawing folder"),
    ({"strokes": [{"copy": "nothing"}]}, "no section named"),
    ({"strokes": [{"path": [1, 2]}]}, "a path is a list of"),
    ({"strokes": [{"path": 5}]}, "a path is a list of"),
    ({"strokes": [LINE], "inside": "nothing"}, "no section named"),
    ({"strokes": [LINE], "doc": "stduy.kra"}, "Did you mean 'study.kra'"),
    ({"strokes": [LINE], "frame": -1}, "frame must be"),
    ({"strokes": [{"image": "images/leaf.png", "corners": [[0, 0], [1, 1], [0, 1], [1, 0]]}]}, "corners must go round"),
])
def test_mistakes_get_helpful_sentences(args, text, shared):
    async def test(s):
        Image.new("RGB", (9, 9)).save(s.folder / "images/leaf.png")
        with contextlib.suppress(FileExistsError):
            os.symlink("/tmp/elsewhere.png", s.folder / "images/link.png")
        said = await s.refused("draw", **{"doc": "study.kra", "layer": "a", **args})
        assert text in said and said.endswith((".", "?")) and s.stand.painted == 0
    shared(test)


@pytest.fixture(scope="module")
def shared():
    """One server for many small tests, so that they are fast."""
    jobs, ready = {}, threading.Event()

    async def serve(s):
        jobs.update(loop=asyncio.get_running_loop(), end=asyncio.Event(), session=s)
        ready.set()
        await jobs["end"].wait()
    thread = threading.Thread(target=run, args=(serve,))
    thread.start()
    assert ready.wait(20)
    yield lambda test: asyncio.run_coroutine_threadsafe(test(jobs["session"]), jobs["loop"]).result(20)
    jobs["loop"].call_soon_threadsafe(jobs["end"].set)
    thread.join()


# --- slow calls, broken connections, the user ---------------------------------------------------

QUICK = {"KRITA_CORE_ANSWER_WITHIN": "0.6"}


def test_slow_calls_are_answered_in_time_and_painted_once():
    async def test(s):
        s.stand.slow["draw"] = 1.5
        call = dict(doc="study.kra", layer="a", strokes=[LINE])
        got, _ = await s("draw", **call)
        assert got["status"] == "painting" and got["id"] and "again" in got["next"]
        other = asyncio.create_task(s("draw", **{**call, "layer": "b"}))           # another call does not get in its way
        while "status" in got:
            got, _ = await s("draw", **call)
        assert got["strokes"] == [0] and len([c for c in s.stand.calls("draw") if c["layer"] == "a"]) == 1
        s.stand.slow["draw"] = 0
        while "status" in (await other)[0]:
            other = asyncio.create_task(s("draw", **{**call, "layer": "b"}))
        got, _ = await s("draw", **call)                                           # now it is a new call
        assert got["strokes"] == [1]
    run(test, environment=QUICK, answer_within=0.4)


def test_two_equal_calls_at_once_are_two_calls():
    async def test(s):
        call = dict(doc="study.kra", layer="a", strokes=[LINE])
        got = await asyncio.gather(s("draw", **call), s("draw", **call))
        assert sorted(g[0]["strokes"][0] for g in got) == [0, 1]
    run(test)


def test_broken_connection_repeats_the_same_id():
    async def test(s):
        s.stand.break_after = ["draw", "draw"]
        got, _ = await s("draw", doc="study.kra", layer="a", strokes=[LINE])
        ids = [m["id"] for m in s.stand.seen if m["tool"] == "draw"]
        assert got["strokes"] == [0] and s.stand.painted == 1 and len(ids) == 3 and len(set(ids)) == 1
        s.stand.break_after = ["draw"] * 9
        assert "connection to Krita broke" in await s.refused("draw", doc="study.kra", layer="a", strokes=[LINE])
        s.stand.break_after = []
        s.stand.stop()
        assert "Krita is not running" in await s.refused("open")
        s.stand.start()
        assert (await s("open"))[0]["docs"]
    run(test)


def test_opens_krita_when_it_is_closed():
    # the command stands for `open -b org.krita`: it makes the file for which the test waits, and then the stand-in starts
    async def test(s):
        mark = s.folder / "opened"

        async def krita():
            while not mark.exists():
                await asyncio.sleep(0.02)
            await asyncio.sleep(0.3)
            s.stand.start()
        starting = asyncio.create_task(krita())
        got = await asyncio.gather(s("open"), s("open"))
        await starting
        assert got[0][0] == {"docs": []}
    command = f"{sys.executable} -c \"import os; open(os.environ['KRITA_CORE_DRAWINGS'] + '/opened', 'x')\""
    run(test, open_doc=False, before=lambda stand: stand.stop(), environment={"KRITA_CORE_OPEN": command})


def test_wait_for_the_user():
    async def test(s):
        got, im = await s("view", doc="study.kra", wait=True)
        assert got["event"] == "nothing yet" and im is None
        waiting = asyncio.create_task(s("view", doc="study.kra", wait=True))
        await asyncio.sleep(0.1)
        s.stand.press_send(s.doc, "make the shadow softer")
        got, im = await waiting
        assert got["note"] == "make the shadow softer" and got["changed"] == ["mine"] and im.getpixel((im.width - 5, im.height - 5)) == (255, 0, 0)
        got, _ = await s("view", doc="study.kra", changes=True)
        assert got["changed"] == []
        # a program that gives up waiting does not lose the message
        waiting = asyncio.create_task(s("view", doc="study.kra", wait=True))
        await asyncio.sleep(0.1)
        waiting.cancel()
        await asyncio.sleep(0.1)
        s.stand.press_send(s.doc, "second")
        await asyncio.sleep(0.1)
        assert (await s("view", doc="study.kra", wait=True))[0]["note"] == "second"
        assert not os.listdir(s.stand.temp)
    run(test, environment={"KRITA_CORE_ANSWER_WITHIN": "2.5"})


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_subscribers_are_told(mode):
    told = asyncio.Queue()

    async def test(s):
        uri = "krita-drawing://open/study.kra"
        if mode == "legacy":
            async def heard(message):
                await told.put(message)
            s.client.session._message_handler = heard
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                await s.client.subscribe_resource(uri)
            s.stand.press_send(s.doc, "look")
            message = await asyncio.wait_for(told.get(), 5)
            assert uri in str(message)
        else:
            async with s.client.listen(resource_subscriptions=[uri]) as events:
                s.stand.press_send(s.doc, "look")
                event = await asyncio.wait_for(anext(aiter(events)), 5)
                assert event.uri == uri
        assert (await s("view", doc="study.kra", wait=True))[0]["note"] == "look"
        await s("draw", doc="study.kra", layer="a", strokes=[LINE])
        assert told.empty()                                       # the agent's own work is not news
    run(test, mode=mode)


def test_folders_that_are_not_for_drawings():
    """Some programs start their servers in the home folder or in /. That must not open every file to an agent."""
    async def test(s):
        assert "Set KRITA_CORE_DRAWINGS" in await s.refused("open", doc="a.kra", width=5, height=5)
        assert not (home / "logs").exists()
    home = pathlib.Path(tempfile.mkdtemp())
    for folder in ("/", str(home), str(home / "missing")):
        run(test, open_doc=False, environment={"KRITA_CORE_DRAWINGS": folder, "HOME": str(home)})
    home.rmdir()


def test_a_cancelled_call_is_not_painted_twice():
    async def test(s):
        s.stand.slow["draw"] = 0.4
        call = dict(doc="study.kra", layer="a", strokes=[LINE])
        first = asyncio.create_task(s("draw", **call))
        await asyncio.sleep(0.15)
        first.cancel()
        await asyncio.sleep(0.05)
        assert (await s("draw", **call))[0]["strokes"] == [0] and s.stand.painted == 1
    run(test)


def test_resources():
    async def test(s):
        await s("draw", doc="study.kra", layer="a", strokes=[LINE])
        listed = {r.uri: r for r in (await s.client.list_resources()).resources}
        assert "krita-drawing://open/study.kra" in listed
        drawing = (await s.client.read_resource("krita-drawing://open/study.kra")).contents[0]
        assert Image.open(io.BytesIO(base64.b64decode(drawing.blob))).size == (400, 300)
        for uri in [u for u in listed if u.startswith("skill://")]:
            assert (await s.client.read_resource(uri)).contents
        for bad in ("skill://krita-drawing/../README.md", "skill://krita-drawing/%2e%2e/README.md", "krita-drawing://open/../x.kra", "file:///etc/passwd"):
            with pytest.raises(Exception):
                await s.client.read_resource(bad)
    run(test)


def test_log():
    async def test(s):
        await s("draw", doc="study.kra", layer="a", strokes=[LINE])
        await s("view", doc="study.kra")
        await s.refused("view", doc="study.kra", grid=-1)
        file, = (s.folder / "logs").glob("*.jsonl")
        lines = [json.loads(line) for line in file.read_text().splitlines()]
        assert [l["tool"] for l in lines] == ["open", "draw", "view", "view"]
        assert all(l["time"] > 1.7e9 and 0 <= l["seconds"] < 10 for l in lines) and lines[1]["args"]["strokes"] == [LINE]
        assert "error" in lines[3] and "error" not in lines[2] and len(file.read_text()) < 2000
    run(test)


def test_oil_settings_of_a_stroke_are_checked():
    from server import checks
    good = checks.paint({"brush": {"name": "o) Oil", "taper": 0.8}, "load": 1.6, "colors": ["#7A93B5", "ultramarine"]}, "s")
    assert good["taper"] == 0.8 and good["load"] == 1.6 and good["colors"][0] == "#7a93b5" and len(good["colors"]) == 2
    for wrong in ({"grain": 2}, {"load": 0}, {"colors": []}, {"colors": "#ffffff"}, {"colors": ["#ffffff"] * 4}):
        with pytest.raises(ValueError, match=next(iter(wrong))):
            checks.paint(wrong, "s")
