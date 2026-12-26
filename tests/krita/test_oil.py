# SPDX-License-Identifier: MIT
"""Oil paint through the real MCP server: paint that survives calls, undo, files, corrections and another light."""
import json
import math
import os
import random

from conftest import DRAWINGS, FIND, in_krita
from test_painting import pixels, with_agent

OIL = "o) Oil"


def strokes(count, seed=1, colors=("#d8b04a", "#4d6b38", "#b0492f", "#5f7fae")):
    r, out = random.Random(seed), []
    for i in range(count):
        x, y, a, length = r.uniform(80, 1120), r.uniform(80, 720), r.uniform(0, 6.3), r.uniform(120, 260)
        out.append({"points": [[round(x + length * (k / 6 - .5) * math.cos(a), 1), round(y + length * (k / 6 - .5) * math.sin(a), 1), [.8, .8, .8, .8, .7, .5, .2][k]] for k in range(7)],
                    "size": round(r.uniform(24, 60), 1), "color": r.choice(colors), "seed": i + 1})
    return out


def same(agent, layer):
    return pixels(agent, layer)[0]


async def tool(agent, which, **args):
    """A tool without a drawing."""
    answer = await agent.client.call_tool(which, args)
    return answer.content[0].text if answer.is_error else json.loads(answer.content[0].text)


def lightest(agent, layer):
    """The highest number in the opaque pixels of a layer."""
    return in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + f"""
b = bytes(nodes.find(doc, {layer!r}).pixelData(0, 0, doc.width(), doc.height()))
result = max(max(b[i:i + 3]) for i in range(0, len(b), 28) if b[i + 3] > 250)""")


def test_many_calls_are_one_painting_and_every_way_back_works():
    lot = strokes(40)

    async def test(agent):
        brush = {"name": OIL}
        await agent("draw", layer="one", brush=brush, strokes=lot)
        for i in range(0, 40, 9):
            await agent("draw", layer="many", brush=brush, strokes=lot[i:i + 9])
        whole = same(agent, "one")
        assert same(agent, "many") == whole
        # undo by the tool, and painting on
        await agent("undo", layer="many", steps=2)
        assert same(agent, "many") != whole
        await agent("draw", layer="many", brush=brush, strokes=lot[27:])
        assert same(agent, "many") == whole
        # one stroke is replaced: the same as painting everything with the other stroke
        other = {**lot[12], "color": "#fffbe2"}
        got = await agent("draw", layer="many", brush=brush, replace=[12], strokes=[other])
        await agent("draw", layer="one", brush=brush, replace="all", strokes=[*lot[:12], other, *lot[13:]])
        assert got["strokes"] == [53] and same(agent, "many") == same(agent, "one") != whole
        # and back again
        await agent("undo", layer="many")
        assert same(agent, "many") == whole and (await agent("strokes", layer="many"))["in_sync"]
        assert same(agent, "many") == whole
    with_agent(test)


def wide(agent, layer, x):
    """How many pixels of this column have paint."""
    return in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + f"""
b = bytes(nodes.find(doc, {layer!r}).pixelData({x}, 0, 1, doc.height()))
result = sum(v > 128 for v in b[3::4])""")


def color_at(agent, layer, x, y):
    return in_krita(FIND.format(path=str(DRAWINGS / agent.doc)) + f"result = list(bytes(nodes.find(doc, {layer!r}).pixelData({x}, {y}, 1, 1)))")


def test_every_stroke_can_change_the_brush():
    line = {"points": [[100, 300, .1], [500, 300, 1], [900, 300, .1]], "seed": 4}
    level = {"points": [[100, 300, .8], [900, 300, .8]], "seed": 4}

    async def test(agent):
        brush = {"name": OIL, "size": 60, "color": "#e9dcc0", "length": 60}
        await agent("draw", layer="taper", brush={**brush, "taper": 1, "round": 1}, strokes=[line])
        middle, ends = wide(agent, "taper", 500), [wide(agent, "taper", x) for x in (160, 850)]
        assert middle > 45 and max(ends) < .5 * middle
        await agent("draw", layer="square", brush=brush, strokes=[level])
        await agent("draw", layer="round", brush=brush, strokes=[{**level, "round": 1}])
        assert wide(agent, "round", 106) < .75 * wide(agent, "square", 106) and wide(agent, "round", 500) > 45
        # a thin film covers a part, and shows what is below it
        await agent("draw", layer="film", brush={**brush, "opacity": .4}, strokes=[level])
        assert 60 < color_at(agent, "film", 500, 300)[3] < 150
        await agent("draw", layer="over", brush={**brush, "color": "#101010"}, strokes=[level])
        await agent("draw", layer="over", strokes=[{**level, "color": "#ffffff", "opacity": .5}])
        assert 60 < color_at(agent, "over", 500, 300)[1] < 200
        # the canvas leaves gaps
        await agent("draw", layer="grain", brush={**brush, "grain": 1}, strokes=[{**level, "points": [[100, 300, .5], [900, 300, .5]]}])
        assert sum(wide(agent, "grain", x) for x in range(300, 700, 20)) < .8 * sum(wide(agent, "square", x) for x in range(300, 700, 20))
        # several colours, and settings that come back with the strokes and survive a correction
        await agent("draw", layer="colors", brush={**brush, "color": "#ff0000"}, strokes=[{**level, "colors": ["#0000ff"]}, {**level, "points": [[100, 500, .8], [900, 500, .8]]}])
        seen = [color_at(agent, "colors", 500, y) for y in range(275, 326, 3)]
        assert any(p[0] > 2 * p[2] for p in seen) and any(p[2] > 2 * p[0] for p in seen)
        stored = (await agent("strokes", layer="colors"))["strokes"]
        assert stored[0]["colors"] == ["#0000ff"] and "colors" not in stored[1] and stored[0]["length"] == 60
        before = same(agent, "colors")
        await agent("draw", layer="colors", replace=[1], strokes=[{k: v for k, v in stored[1].items() if k != "n"}])
        assert same(agent, "colors") == before
        pencil = "c) Pencil-3 Large 4B"
        assert "only for an oil brush" in await agent.refused("draw", layer="x", brush={"name": pencil, "taper": 1}, strokes=[line])
        await agent("draw", layer="x", strokes=[{"copy": "colors", "strokes": [0], "brush": pencil}])
        made = await tool(agent, "make_brush", name="filbert", base=OIL, settings={"taper": .8, "round": 1, "grain": .2, "opacity": .9})
        assert set(made["changed"]) == {"taper", "round", "grain", "opacity"}
    with_agent(test)


def test_a_painting_goes_on_after_it_was_closed():
    lot = strokes(30, 2)

    async def test(agent):
        brush = {"name": OIL}
        await agent("draw", layer="whole", brush=brush, strokes=lot)
        await agent("draw", layer="part", brush=brush, strokes=lot[:18])
        await agent("save", close=True)
        await agent("open")
        await agent("draw", layer="part", brush=brush, strokes=lot[18:])
        assert same(agent, "part") == same(agent, "whole")
        assert (await agent("strokes", layer="part"))["in_sync"]
    os.unlink(with_agent(test))          # the next run starts with an empty file


def test_dark_stays_dark_and_the_light_is_a_choice():
    async def test(agent):
        for i in range(0, 60, 10):
            await agent("draw", layer="night", brush={"name": OIL}, strokes=strokes(60, 3, ("#0d1128", "#141a33", "#1a1410"))[i:i + 10])
        before = same(agent, "night")
        assert lightest(agent, "night") < 0x33 + 25
        light = {"on": "doc", "do": "paintLight", "args": [1, 1, 126, "#ffffff"]}
        assert (await agent("krita", calls=[light]))["results"] == [["night"]]
        assert same(agent, "night") != before and lightest(agent, "night") > 0x33 + 40 and (await agent("strokes", layer="night"))["in_sync"]
        await agent("krita", calls=[{**light, "args": [1, 0]}])
        assert same(agent, "night") == before
        await agent("undo", layer="night")
        assert same(agent, "night") != before
        assert "relief must be a number" in await agent.refused("krita", calls=[{**light, "args": ["much"]}])
    with_agent(test)


def test_a_brush_of_its_own_masks_and_erasing():
    async def test(agent):
        made = await tool(agent, "make_brush", name="stiff hog", base=OIL, settings={"bristles": 14, "load": 1.5, "length": 12, "mix": .05, "relief": 1.4, "scatter": 1})
        assert made["name"].startswith("stiff hog@") and set(made["changed"]) == {"bristles", "load", "length", "mix", "relief"} and "scatter" in made["no_effect"]
        await agent("draw", layer="a", brush={"name": "stiff hog", "size": 60, "color": "#24508c"}, inside=[[100, 100], [700, 100], [700, 500], [100, 500]],
                    strokes=[{"points": [[50, y, .8], [600, y, .8], [1100, y, .8]]} for y in range(80, 560, 45)])
        cells = pixels(agent, "a")[1]
        at = [tuple(map(int, c.split(","))) for c in cells]
        assert len([1 for x, y in at if 120 <= x < 680 and 120 <= y < 480]) > 400 and not [1 for x, y in at if x > 720 or y > 520]
        await agent("draw", layer="a", brush={"name": OIL, "size": 80, "erase": True}, strokes=[{"points": [[150, 300, 1], [400, 300, 1], [900, 300, 1]]}])
        assert len(pixels(agent, "a")[1]) <= len(cells)
        refused = await tool(agent, "make_brush", name="x", base=OIL, settings={"load": 9})
        assert "load" in refused
    with_agent(test)
