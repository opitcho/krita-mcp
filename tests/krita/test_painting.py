# SPDX-License-Identifier: MIT
"""An agent paints through the real MCP server over stdio, in the test Krita."""
import asyncio
import base64
import io
import json
import math
import os
import sys

import pytest
from conftest import DRAWINGS, FIND, HOME, ROOT, SOCKET, close, in_krita, paint, shell
from mcp import Client, StdioServerParameters
from PIL import Image

PENCIL = "c) Pencil-2"
PLAIN = "b) Basic-1"
PIXEL = "b) Basic-5 Size"       # its engine can repaint a part of a layer alone; for the others the whole layer is painted


class Agent:
    def __init__(self, client, doc):
        self.client, self.doc = client, doc

    async def raw(self, tool, **args):
        while True:
            answer = await self.client.call_tool(tool, {"doc": self.doc, **args})
            if answer.is_error or '"status": "painting"' not in answer.content[0].text:
                return answer

    async def __call__(self, tool, **args):
        answer = await self.raw(tool, **args)
        assert not answer.is_error, answer.content[0].text
        return json.loads(answer.content[0].text)

    async def refused(self, tool, **args):
        answer = await self.raw(tool, **args)
        assert answer.is_error, answer.content[0].text
        return answer.content[0].text

    async def view(self, **args):
        answer = await self.raw("view", **args)
        assert not answer.is_error, answer.content[0].text
        image = [c for c in answer.content if c.type == "image"][0]
        image = Image.open(io.BytesIO(base64.b64decode(image.data))).convert("RGB")
        x, y, width, height = json.loads(answer.content[0].text)["area"]
        return image.resize((width, height))                                # small drawings come back enlarged


names = iter(range(1, 1000))


def with_agent(test, width=1200, height=800, keep=False):
    async def main():
        server = StdioServerParameters(command=sys.executable, args=["-m", "server.main"], cwd=str(ROOT), env={
            **os.environ, "KRITA_CORE_SOCKET": SOCKET, "KRITA_CORE_DRAWINGS": str(DRAWINGS)})
        async with Client(server) as client:
            agent = Agent(client, f"painting-{next(names)}.kra")
            await agent("open", width=width, height=height)
            await test(agent)
            return agent.doc
    path = asyncio.run(asyncio.wait_for(main(), 100))
    if not keep:
        close(str(DRAWINGS / path))
    return str(DRAWINGS / path)


def pixels(agent, layer):
    """The exact pixels of a layer, as a checksum, and which cells of 20 x 20 have what in them."""
    return in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + f"""
import hashlib
doc.waitForDone()
node = nodes.find(doc, {layer!r})
w, h = doc.width(), doc.height()
data = bytes(node.pixelData(0, 0, w, h))
cells = {{}}
for y in range(0, h, 20):
    band = data[y * w * 4:(y + 20) * w * 4]
    for x in range(0, w, 20):
        cell = b''.join(band[r * w * 4 + x * 4:r * w * 4 + (x + 20) * 4] for r in range(20))
        if any(cell): cells[f'{{x}},{{y}}'] = hashlib.sha1(cell).hexdigest()[:10]
result = [hashlib.sha1(data).hexdigest(), cells]""")


def color(agent, layer, x, y):
    return in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + f"doc.waitForDone(); b = bytes(nodes.find(doc, {layer!r}).pixelData({x}, {y}, 1, 1)); result = [b[2], b[1], b[0], b[3]]")


def press_undo(agent, action="edit_undo"):
    in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + f"doc.waitForDone(); Krita.instance().action('{action}').trigger()")
    in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + "doc.waitForDone()")


def line(n):
    """A short curved line, in a grid of 20 by 15."""
    x, y = 30 + n % 20 * 57, 30 + n // 20 * 50
    return {"points": [[x, y, 0.3], [x + 20, y + 14, 0.9], [x + 42, y + 5, 0.4]]}


@pytest.mark.usefixtures("krita")
class TestPainting:
    @pytest.mark.parametrize("brush", [PENCIL, PIXEL])
    def test_300_strokes_then_one_replaced_then_undo(self, brush):
        async def test(agent):
            made = await agent("draw", layer="left/edge", strokes=[line(n) for n in range(300)],
                               brush={"name": brush, "size": 7, "color": "#2b2b2b"})
            assert made["strokes"] == list(range(300))
            before, cells = pixels(agent, "left/edge")
            assert len(cells) > 600
            in_parts = in_krita(f"from krita_core import brushes; result = brushes.repaints_in_parts(brushes.find(None, {brush!r}))")
            assert in_parts == (brush == PIXEL)
            changed = line(137)
            changed["points"][1][1] += 12
            new = await agent("draw", layer="left/edge", replace=[137], strokes=[{**changed, "color": "#c03020"}])
            assert new["strokes"] == [300]
            after, cells_after = pixels(agent, "left/edge")
            different = {c for c in {*cells, *cells_after} if cells.get(c) != cells_after.get(c)}
            x, y = 30 + 137 % 20 * 57, 30 + 137 // 20 * 50
            assert different and all(x - 30 <= int(c.split(",")[0]) <= x + 50 and y - 30 <= int(c.split(",")[1]) <= y + 40 for c in different)
            found = await agent("strokes", layer="left/edge")
            assert found["in_sync"] and [s["n"] for s in found["strokes"]][136:139] == [136, 300, 138]
            assert (await agent("undo", layer="left/edge"))["undone"] == 1
            assert pixels(agent, "left/edge")[0] == before
            found = await agent("strokes", layer="left/edge")
            assert found["in_sync"] and [s["n"] for s in found["strokes"]] == list(range(300))
        with_agent(test)

    def test_a_whole_repaint_is_the_same_too(self):
        """Replacing a stroke by itself, with its seed, changes nothing, also with a brush that smears."""
        async def test(agent):
            brush = {"name": "k) Blender Basic", "size": 20, "color": "#d06030"}
            await agent("draw", layer="a", strokes=[line(n) for n in range(5)], brush={**brush, "name": PLAIN})
            await agent("draw", layer="a", strokes=[line(n) for n in range(5)], brush=brush)
            before = pixels(agent, "a")[0]
            one = (await agent("strokes", layer="a"))["strokes"][7]
            await agent("draw", layer="a", replace=[7], strokes=[{k: one[k] for k in ("points", "brush", "size", "color", "seed")}])
            assert pixels(agent, "a")[0] == before
        with_agent(test, 1200, 200)

    def test_an_image_among_strokes(self):
        """Place an image, cut it with inside, paint over it, then move and resize it together with another section."""
        (DRAWINGS / "images").mkdir(exist_ok=True)
        Image.new("RGB", (400, 200), (30, 120, 220)).save(DRAWINGS / "images/leaf.png")

        async def test(agent):
            await agent("draw", layer="plant/leaf", strokes=[{"image": "images/leaf.png", "at": [300, 200], "width": 200}],
                        inside=[[200, 150], [300, 150], [300, 250], [200, 250]])
            assert color(agent, "plant/leaf", 250, 200) == [30, 120, 220, 255] and color(agent, "plant/leaf", 350, 200)[3] == 0
            await agent("draw", layer="plant/leaf", strokes=[{"points": [[210, 200], [390, 200]]}], brush={"name": PLAIN, "size": 20, "color": "#ff0000"})
            await agent("draw", layer="stem", strokes=[{"points": [[300, 300], [400, 300], [400, 340], [300, 340]], "straight": True, "fill": "#208040"}])
            assert color(agent, "plant/leaf", 250, 200)[:3] == [255, 0, 0]
            before = pixels(agent, "plant/leaf")[0], pixels(agent, "stem")[0]
            opened = {l["name"]: l["area"] for l in (await agent("open"))["layers"]}
            left, top = opened["plant/leaf"][0], opened["plant/leaf"][1]
            right, bottom = left + opened["plant/leaf"][2], opened["stem"][1] + opened["stem"][3]
            cx, cy = (left + right) / 2, (top + bottom) / 2
            put = lambda x, y: (round(cx + (x - cx) * 0.5 + 500), round(cy + (y - cy) * 0.5 + 100))
            done = await agent("edit", what=["plant/leaf", "stem"], group="whole", move=[500, 100], scale=0.5)
            assert set(done["areas"]) == {"whole/leaf", "whole/stem"}
            assert color(agent, "whole/leaf", *put(230, 170)) == [30, 120, 220, 255] and color(agent, "whole/leaf", 230, 170)[3] == 0
            assert color(agent, "whole/leaf", *put(350, 170))[3] == 0           # the cut moved along
            assert color(agent, "whole/leaf", *put(350, 200))[:3] == [255, 0, 0] and color(agent, "whole/stem", *put(350, 320)) == [32, 128, 64, 255]
            assert (await agent("strokes", layer="whole/leaf"))["in_sync"]
            await agent("undo", layer="whole")
            names_now = [l["name"] for l in (await agent("open"))["layers"]]
            assert "plant/leaf" in names_now and "stem" in names_now and "whole" not in names_now
            assert (pixels(agent, "plant/leaf")[0], pixels(agent, "stem")[0]) == before
        with_agent(test)

    def test_saved_strokes_can_be_continued_after_opening(self):
        async def test(agent):
            Image.new("RGB", (40, 40), (30, 120, 220)).save(DRAWINGS / "images/small.png")
            await agent("draw", layer="left/edge", strokes=[*[line(n) for n in range(20)], {"image": "images/small.png", "at": [600, 400]}],
                        brush={"name": PENCIL, "size": 7}, inside=[[0, 0], [1200, 0], [1200, 420], [0, 420]])
            await agent("save")
        (DRAWINGS / "images").mkdir(exist_ok=True)
        path = with_agent(test, keep=True)
        close(path)
        (DRAWINGS / "images/small.png").unlink()                            # the drawing has its own copy

        async def again():
            server = StdioServerParameters(command=sys.executable, args=["-m", "server.main"], cwd=str(ROOT), env={
                **os.environ, "KRITA_CORE_SOCKET": SOCKET, "KRITA_CORE_DRAWINGS": str(DRAWINGS)})
            async with Client(server) as client:
                agent = Agent(client, os.path.basename(path))
                await agent("open")
                found = await agent("strokes", layer="left/edge")
                assert found["in_sync"] and len(found["strokes"]) == 21
                before = color(agent, "left/edge", 600, 400), color(agent, "left/edge", 600, 419), color(agent, "left/edge", 610, 421)
                assert before[0][:3] == before[1][:3] == [30, 120, 220]
                await agent("draw", layer="left/edge", replace=[3], strokes=[])
                assert (color(agent, "left/edge", 600, 400), color(agent, "left/edge", 600, 419), color(agent, "left/edge", 610, 421)) == before
                assert len((await agent("strokes", layer="left/edge"))["strokes"]) == 20
                await agent("draw", layer="copy", strokes=[{"copy": "left/edge", "strokes": [20], "move": [100, 0]}])
                assert color(agent, "copy", 700, 400)[:3] == [30, 120, 220]
        asyncio.run(again())
        close(path)

    def test_the_users_work_is_noticed_and_kept(self):
        async def test(agent):
            brush = {"name": PLAIN, "size": 7}
            await agent("draw", layer="a", strokes=[line(0), line(1)], brush=brush)
            paint(str(DRAWINGS / agent.doc), "a", [500, 100, 20, 20], "0000ffff")
            assert (await agent("strokes", layer="a"))["in_sync"] is False
            assert "by hand" in await agent.refused("draw", layer="a", replace=[0], strokes=[line(5)])
            assert "by hand" in await agent.refused("undo", layer="a")
            await agent("draw", layer="a", strokes=[line(2)])               # adding is fine
            assert color(agent, "a", 510, 110) == [255, 0, 0, 255] and (await agent("strokes", layer="a"))["in_sync"] is False
            await agent("undo", layer="a")
            assert color(agent, "a", 510, 110) == [255, 0, 0, 255] and len((await agent("strokes", layer="a"))["strokes"]) == 2
            await agent("draw", layer="a", replace="all", strokes=[line(3)])
            assert (await agent("strokes", layer="a"))["in_sync"] is True and color(agent, "a", 510, 110)[3] == 0
            await agent("undo", layer="a")
            assert color(agent, "a", 510, 110) == [255, 0, 0, 255] and (await agent("strokes", layer="a"))["in_sync"] is False
        with_agent(test)

    def test_ctrl_z_takes_the_strokes_along(self):
        async def test(agent):
            brush = {"name": PLAIN, "size": 7}
            await agent("draw", layer="a", strokes=[line(0)], brush=brush)
            first = pixels(agent, "a")[0]
            await agent("draw", layer="a", strokes=[line(1), line(2)])
            second = pixels(agent, "a")[0]
            press_undo(agent)
            assert pixels(agent, "a")[0] == first
            found = await agent("strokes", layer="a")
            assert found["in_sync"] and [s["n"] for s in found["strokes"]] == [0]
            press_undo(agent, "edit_redo")
            assert pixels(agent, "a")[0] == second
            found = await agent("strokes", layer="a")
            assert found["in_sync"] and [s["n"] for s in found["strokes"]] == [0, 1, 2]
            press_undo(agent)
            assert (await agent("draw", layer="a", strokes=[line(5)]))["strokes"] == [3]        # numbers are never used twice
            assert (await agent("undo", layer="a", steps=2))["undone"] == 2
            assert (await agent("strokes", layer="a"))["strokes"] == [] and pixels(agent, "a")[1] == {}
            assert "nothing to undo" in await agent.refused("undo", layer="a")
        with_agent(test)

    def test_a_refused_call_changes_nothing(self):
        async def test(agent):
            assert "no brush" in await agent.refused("draw", layer="new/one", strokes=[line(0), {**line(1), "brush": "c) Pencil-9"}], brush={"name": PLAIN})
            assert "which brush" in await agent.refused("draw", layer="new/one", strokes=[line(0)])
            assert [l["name"] for l in (await agent("open"))["layers"]] == ["Background"]
            await agent("draw", layer="a", strokes=[line(0)], brush={"name": PLAIN, "size": 7})
            assert "no stroke 9" in await agent.refused("draw", layer="a", replace=[9], strokes=[])
            in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + "nodes.find(doc, 'a').setLocked(True)")
            assert "locked" in await agent.refused("draw", layer="a", strokes=[line(1)])
            assert "locked" in await agent.refused("edit", what=["a"], move=[5, 5])
            assert "folder" in await agent.refused("draw", layer="a/b", strokes=[line(1)], brush={"name": PLAIN})
        with_agent(test)

    def test_edit_with_corners_crop_adjust_opacity_and_undo(self):
        async def test(agent):
            Image.new("RGB", (100, 100), (200, 100, 50)).save(DRAWINGS / "images/tile.png")
            await agent("draw", layer="tile", strokes=[{"image": "images/tile.png", "at": [200, 200], "width": 100}])
            before = pixels(agent, "tile")[0]
            await agent("edit", what=["tile"], corners=[[300, 100], [500, 150], [500, 350], [300, 400]])
            assert color(agent, "tile", 400, 250)[:3] == [200, 100, 50] and color(agent, "tile", 200, 200)[3] == 0
            assert color(agent, "tile", 490, 130)[3] == 0 and color(agent, "tile", 310, 120)[3] == 255
            await agent("edit", what=["tile"], crop=[300, 100, 100, 300], opacity=0.5, blend="multiply")
            shown = await agent.view()
            assert shown.getpixel((350, 250)) == pytest.approx((227, 177, 152), abs=3) and shown.getpixel((450, 250)) == (255, 255, 255)
            await agent("edit", what=["tile"], move=[0, 200])               # the crop moves along
            shown = await agent.view()
            assert shown.getpixel((350, 450))[2] < 160 and shown.getpixel((450, 450)) == (255, 255, 255)
            for steps in (1, 1, 1):
                await agent("undo", layer="tile", steps=steps)
            assert pixels(agent, "tile")[0] == before and [l["name"] for l in (await agent("open"))["layers"]] == ["tile", "Background"]
            for adjust, check in ((dict(brightness=-0.5), lambda c: c[0] < 150), (dict(brightness=0.5), lambda c: c[0] > 210),
                                  (dict(contrast=1), lambda c: c[2] < 45 or c[0] > 205), (dict(saturation=-1), lambda c: max(c) - min(c) < 12),
                                  (dict(hue=120), lambda c: c[1] > c[0]), (dict(blur=10), lambda c: True), (dict(sharpen=1), lambda c: True)):
                await agent("edit", what=["tile"], adjust=adjust)
                now = await agent.view()
                assert check(now.getpixel((200, 200))), (adjust, now.getpixel((200, 200)))
                if "blur" in adjust:
                    assert 210 < now.getpixel((150, 200))[1] or now.getpixel((150, 200)) != (255, 255, 255)
                await agent("undo", layer="tile")
        (DRAWINGS / "images").mkdir(exist_ok=True)
        with_agent(test, 700, 700)

    def test_a_layer_painted_by_hand_is_moved_as_pixels(self):
        async def test(agent):
            in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + "doc.rootNode().addChildNode(doc.createNode('mine', 'paintlayer'), None)")
            paint(str(DRAWINGS / agent.doc), "mine", [100, 100, 60, 40], "0000ffff")
            await agent("edit", what=["mine"], move=[200, 50])
            assert color(agent, "mine", 330, 170) == [255, 0, 0, 255] and color(agent, "mine", 130, 120)[3] == 0
            await agent("undo", layer="mine")
            assert color(agent, "mine", 130, 120) == [255, 0, 0, 255] and color(agent, "mine", 330, 170)[3] == 0
        with_agent(test, 500, 300)

    def test_the_remembered_strokes_stay_as_they_are_stored(self):
        """store.content keeps what it read. No tool may change those strokes, also not one that fails halfway."""
        same = """
from krita_core.common import strokes as st
doc.waitForDone()
for name, node in nodes.walk(doc.rootNode()): store.content(doc, node)
mine = [(key, one) for key, one in store._read.items() if key[0] == nodes.layer_id(doc.rootNode())]
result = [len(mine), all((st.read(data)["strokes"], st.read(data).get("made", [])) == (strokes, made) and
          store.read(doc, key[1]) == data for key, (data, strokes, made) in mine)]
"""
        async def test(agent):
            async def then(tool, **args):
                await agent(tool, **args)
                found = in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + same)
                assert found[0] >= 1 and found[1], (tool, args)
            brush = {"name": PLAIN, "size": 10, "color": "#ff0000"}
            shape = {"points": [[300, 300], [400, 300], [400, 400]], "fill": "#22aa55"}
            await then("draw", layer="arm", strokes=[line(1), line(2), shape], brush=brush, inside=[[0, 0], [900, 0], [900, 700], [0, 700]])
            await then("draw", layer="arm", strokes=[line(3)], replace=[1])
            await then("draw", layer="other", strokes=[{"copy": "arm", "move": [40, 30], "turn": 20, "color": "#0000ff"}])
            await then("draw", layer="oil", strokes=[{**line(4), "taper": 0.8, "colors": ["#aa3322"]}, line(5)], brush={"name": "o) Oil", "size": 40})
            await then("draw", layer="oil", strokes=[{"copy": "oil", "move": [0, 90], "color": "#3355aa"}])
            await then("edit", what=["arm", "other"], move=[20, 10], scale=0.8)
            await then("edit", what=["other"], corners=[[100, 100], [500, 150], [500, 450], [100, 400]])
            await then("undo", layer="other")
            await agent.refused("draw", layer="arm", strokes=[line(1), {**line(2), "brush": "no such brush"}])
            await agent.refused("draw", layer="arm", strokes=[line(1)], replace=[9999])
            await then("animate", parts=[{"name": "arm", "layers": ["arm"], "pivot": [100, 100]}], poses=[{"part": "arm", "at": 2, "turn": 90, "take": 4}])
            await then("draw", layer="other", strokes=[line(6)], frame=8)
        with_agent(test)

    def test_animate_and_draw_on_a_frame(self):
        async def test(agent):
            brush = {"name": PLAIN, "size": 10, "color": "#ff0000"}
            await agent("draw", layer="arm", strokes=[{"points": [[100, 100], [100, 50]]}], brush=brush)
            await agent("draw", layer="hand", strokes=[{"points": [[300, 100], [300, 50]]}], brush=brush, frame=0)
            first = (await agent("strokes", layer="arm"))["strokes"]
            for _ in range(2):                                              # again replaces what it made
                done = await agent("animate", parts=[{"name": "arm", "layers": ["arm"], "pivot": [100, 100]}], poses=[{"part": "arm", "at": 2, "turn": 90, "take": 4}])
                assert done["frames"][0] >= 2 and done["frames"][-1] == 6
            assert (await agent("strokes", layer="arm"))["strokes"] == first
            assert (await agent.view(frames=[0])).getpixel((100, 75))[1] < 60
            last = await agent.view(frames=[6])
            assert last.getpixel((125, 100))[1] < 60 and last.getpixel((100, 75)) == (255, 255, 255)
            await agent("draw", layer="hand", strokes=[{"points": [[350, 100], [350, 50]]}], frame=12)
            assert (await agent.view(frames=[12])).getpixel((350, 75))[1] < 60 and (await agent.view(frames=[0])).getpixel((350, 75)) == (255, 255, 255)
            assert (await agent("strokes", layer="hand", frame=12))["in_sync"]
            await agent("undo", layer="hand")
            assert (await agent.view(frames=[12])).getpixel((300, 75))[1] < 60
        with_agent(test, 400, 150)

    def test_changes_leaves_out_what_the_agent_drew(self):
        async def test(agent):
            await agent.view()
            await agent("draw", layer="a/b", strokes=[line(0)], brush={"name": PLAIN, "size": 7})
            assert (await agent("view", changes=True))["changed"] == []
            paint(str(DRAWINGS / agent.doc), "Background", [600, 300, 10, 10], "0000ffff")
            await agent("draw", layer="a/b", strokes=[line(1)])
            found = await agent("view", changes=True)
            assert found["changed"] == ["Background"] and found["area"] == [580, 280, 50, 50]
        with_agent(test)

    def test_an_agent_designs_a_brush_in_two_versions(self):
        """Its own tip and texture, a look at the test sheet, one setting changed, and then it paints."""
        (DRAWINGS / "images").mkdir(exist_ok=True)
        tip = Image.new("L", (80, 80), 255)
        for x, y in ((10, 12), (30, 50), (52, 20), (60, 60)):
            tip.paste(0, (x, y, x + 9, y + 14))
        tip.save(DRAWINGS / "images/marks.png")
        Image.effect_noise((128, 128), 90).save(DRAWINGS / "images/grain.png")

        async def test(agent):
            async def make(**how):
                answer = await agent.client.call_tool("make_brush", how)
                assert not answer.is_error, answer.content[0].text
                sheet = [c for c in answer.content if c.type == "image"][0]
                return json.loads(answer.content[0].text), Image.open(io.BytesIO(base64.b64decode(sheet.data))).convert("L")
            first, sheet = await make(name="dry rake", base=PIXEL, tip="images/marks.png", tip_is="ink", texture="images/grain.png",
                                      settings={"size": 40, "spacing": 0.1, "opacity_by_pressure": "0,0.1; 1,1"})
            second, changed = await make(name="dry rake", base="dry rake", settings={"spacing": 1.5})
            assert (first["name"], second["name"]) == (f"dry rake@{first['version']}", f"dry rake@{first['version'] + 1}")
            assert second["changed"]["spacing"] == [0.1, 1.5]
            paint_on = lambda image: sum(1 for v in image.tobytes() if v < 200)
            assert paint_on(sheet) > 1.5 * paint_on(changed) > 1000          # single marks instead of a line
            made = await agent("draw", layer="a", strokes=[{"points": [[50, 100], [500, 100]]}, {**line(65), "brush": first["name"]}], brush={"name": "dry rake"})
            found = (await agent("strokes", layer="a"))["strokes"]
            assert made["strokes"] == [0, 1] and [s["brush"] for s in found] == [second["name"], first["name"]]
            assert len(pixels(agent, "a")[1]) > 20
        with_agent(test, 1200, 400)

    def test_a_layer_of_1100_strokes_in_three_calls(self):
        """As in SKILL.md: only the first call replaces, and undo takes back all three."""
        many = [{"points": [[10 + n % 380, 10 + n % 280], [20 + n % 380, 14 + n % 280]], "seed": n + 1} for n in range(1100)]

        async def test(agent):
            await agent("draw", layer="a", strokes=[line(0)], brush={"name": PIXEL, "size": 4})
            before = pixels(agent, "a")[0]
            assert "replace only in the first" in await agent.refused("draw", layer="a", strokes=many, replace="all")
            assert pixels(agent, "a")[0] == before
            for start, how in ((0, {"replace": "all"}), (500, {}), (1000, {})):
                await agent("draw", layer="a", strokes=many[start:start + 500], brush={"name": PIXEL, "size": 4}, **how)
            assert [s["seed"] for s in (await agent("strokes", layer="a"))["strokes"]] == [s["seed"] for s in many]
            await agent("undo", layer="a", steps=3)
            assert pixels(agent, "a")[0] == before
        with_agent(test)

    def test_the_resize_that_the_warning_of_open_gives(self):
        async def test(agent):
            await agent("draw", layer="a", strokes=[line(0)], brush={"name": PIXEL, "size": 4})
            answer = await agent.client.call_tool("open", {"doc": agent.doc, "width": 900, "height": 700})
            warning = json.loads(answer.content[0].text)["warning"]
            await agent("krita", calls=json.loads(warning[warning.index("calls=") + 6:-1]))
            again = json.loads((await agent.client.call_tool("open", {"doc": agent.doc, "width": 900, "height": 700})).content[0].text)
            assert (again["width"], again["height"]) == (900, 700) and "warning" not in again
            assert (await agent("strokes", layer="a"))["in_sync"]
            await agent("draw", layer="a", strokes=[{"points": [[700, 600], [850, 650]]}])
            assert color(agent, "a", 775, 625)[3] > 0
        with_agent(test)

    def test_a_brush_named_without_a_size_has_its_own(self):
        async def test(agent):
            answer = await agent.client.call_tool("make_brush", {"name": "own size", "base": PLAIN, "settings": {"size": 34}})
            assert "warning" not in json.loads(answer.content[0].text)
            await agent("draw", layer="a", strokes=[line(0)], brush={"name": PLAIN, "size": 7})
            await agent("draw", layer="a", strokes=[line(1), {**line(2), "size": 5}], brush={"name": "own size"})
            await agent("draw", layer="a", strokes=[line(3)], brush={"color": "#aa0000"})                    # no name: like the last stroke
            await agent("draw", layer="a", strokes=[{**line(4), "brush": "own size"}, line(5)])
            await agent("draw", layer="a", strokes=[{**line(6), "brush": "own size"}], brush={"size": 12})
            sizes = [s["size"] for s in (await agent("strokes", layer="a"))["strokes"]]
            assert sizes == [7, 34, 5, 5, 34, 5, 12]
        with_agent(test)

    def test_a_brush_that_paints_almost_nothing_has_a_warning(self):
        async def test(agent):
            async def warning(**settings):
                answer = await agent.client.call_tool("make_brush", {"name": "faint", "base": PIXEL, "settings": {"size": 20, **settings}})
                return json.loads(answer.content[0].text).get("warning", "")
            assert await warning() == ""
            blank = await warning(opacity=0.001)
            assert all(word in blank for word in ("light", "medium", "firm"))
            only_light = await warning(opacity_by_pressure="0,0; 0.4,0; 0.5,1; 1,1")
            assert "light (" in only_light and "firm (" not in only_light
        with_agent(test)

    def test_a_height_tip_from_three_pictures(self):
        """Made and used through the server. The brush is copied into the drawing, which then works without it."""
        (DRAWINGS / "images").mkdir(exist_ok=True)
        for i in range(3):                                                  # ridges along the tip, with a black margin
            ridge = Image.new("L", (256, 256), 0)
            for x in range(24, 232):
                for y in range(50, 206):
                    ridge.putpixel((x, y), max(0, min(255, int(130 + 120 * math.sin(y / (4 + i) + i) - abs(x - 128) / 3))))
            ridge.save(DRAWINGS / f"images/ridge-{i}.png")
        settings = {"angle": 90, "angle_by_direction": "0,0; 1,1", "spacing": 0.05, "relief": 0.75, "over_thick": "add", "tip_order": "random",
                    "size": 90, "distance": 900, "opacity_by_distance": "0,1; 0.6,0.8; 1,0", "bristles": 20}

        async def test(agent):
            answer = await agent.client.call_tool("make_brush", {"name": "test oil", "base": "i) Wet Paint", "tip_is": "height",
                                                                 "tip": [f"images/ridge-{i}.png" for i in range(3)], "settings": settings})
            assert not answer.is_error, answer.content[0].text
            made = json.loads(answer.content[0].text)
            assert made["name"] == f"test oil@{made['version']}" and "bristles" in made["no_effect"] and "relief" in made["changed"]
            sheet = Image.open(io.BytesIO(base64.b64decode([c for c in answer.content if c.type == "image"][0].data))).convert("L")
            assert sheet.getextrema()[0] < 90 and sum(1 for v in sheet.resize((100, 64)).tobytes() if v < 200) > 500
            again = await agent.client.call_tool("make_brush", {"name": "test oil", "base": made["name"], "settings": {"size": 60}})
            newest = json.loads(again.content[0].text)["name"]
            assert newest == f"test oil@{made['version'] + 1}"
            await agent("draw", layer="ground", strokes=[{"points": [[0, 0], [1200, 0], [1200, 400], [0, 400]], "straight": True, "fill": "#d9a437"}])
            stroke = {"points": [[100, 100], [1100, 100]], "seed": 5}
            await agent("draw", layer="paint", strokes=[stroke, {"points": [[100, 260], [600, 300]]}], brush={"name": made["name"], "size": 90, "color": "#2040a0"})
            found = (await agent("strokes", layer="paint"))["strokes"]
            assert [s["brush"] for s in found] == [made["name"]] * 2        # the version it was painted with, not the newest
            shades = {tuple(color(agent, "paint", 300, y)[:3]) for y in range(75, 125, 3)}
            assert len(shades) > 6                                          # ridges catch the light
            assert color(agent, "paint", 200, 100)[3] > 200 > 60 > color(agent, "paint", 1090, 100)[3]      # and the paint runs out
            before = pixels(agent, "paint")[0]
            await agent("draw", layer="paint", replace=[0], strokes=[{**stroke, "color": "#a02020"}])
            await agent("undo", layer="paint")
            assert pixels(agent, "paint")[0] == before
            stored = in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + "result = [k for k in doc.annotationTypes() if 'brush' in k]")
            assert stored == [f"krita-mcp/brush/{made['name']}"]
            await agent("draw", layer="new", strokes=[line(0)], brush={"name": "test oil"})
            assert (await agent("strokes", layer="new"))["strokes"][0]["brush"] == newest
            assert "test oil" in await agent.refused("draw", layer="new", strokes=[line(0)], brush={"name": "test oill"})
            found = await agent.client.call_tool("brushes", {"search": "test oil"})
            assert made["name"] in found.content[0].text
        with_agent(test, 1200, 400)

    def test_a_drawing_on_a_computer_that_does_not_have_its_brush(self):
        """The test Krita forgets the brush: its files and its list of resources are deleted. The drawing still has it."""
        async def first(agent):
            await agent.client.call_tool("make_brush", {"name": "local ink", "base": PLAIN, "settings": {"size": 30, "spacing": 0.4}})
            await agent("draw", layer="a", strokes=[{**line(n), "seed": n + 1} for n in range(3)], brush={"name": "local ink", "size": 30})
            await agent("save", path="travels.kra")
            first.pixels, first.brush = pixels(agent, "a")[0], (await agent("strokes", layer="a"))["strokes"][0]["brush"]
        with_agent(first, 400, 200)
        shell("stop")
        resources = HOME / "Library/Application Support/krita"
        for file in [*resources.glob("paintoppresets/local_ink*"), *resources.glob("resourcecache.sqlite*")]:
            file.unlink()
        shell("start")
        brush_is_there = f"result = {first.brush!r} in Krita.instance().resources('preset')"
        assert not in_krita(brush_is_there)
        assert in_krita("result = [n in Krita.instance().resources('preset') for n in ('w) Watercolour', 'o) Oil')]") == [True, True]     # ours come back

        async def second(agent):
            started_with, agent.doc = agent.doc, "travels.kra"
            await agent("open")
            strokes = (await agent("strokes", layer="a"))["strokes"]
            assert strokes[1]["brush"] == first.brush
            await agent("draw", layer="a", replace=[1], strokes=[{k: strokes[1][k] for k in ("points", "seed", "brush", "size", "color")}])
            assert pixels(agent, "a")[0] == first.pixels and in_krita(brush_is_there)
            close(str(DRAWINGS / started_with))
        with_agent(second, 400, 200)
