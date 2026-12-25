# SPDX-License-Identifier: MIT
"""Watercolour through the real MCP server, in the test Krita."""
import json
import re

import pytest
from conftest import DRAWINGS, FIND, ROOT, in_krita
from test_painting import pixels, press_undo, with_agent

from common.paints import PAINTS

W = {"name": "w) Watercolour", "size": 60}
SKY = {"points": [[60, 60], [740, 60], [740, 440], [60, 440]], "straight": True, "fill": "#86abcf", "pigment": 1, "seed": 5}
BLUE = {"points": [[100, 150, .8], [400, 120], [700, 160, .7]], "color": "ultramarine", "seed": 6}
RED = {"points": [[150, 330], [600, 350]], "color": "#c0392b", "wet": .3, "seed": 7}
DROP = {"points": [[300, 260], [304, 262]], "pigment": 0, "wet": 3, "seed": 8}


def look(agent, layer):
    return pixels(agent, layer)[0]


def test_the_paints_are_the_same_in_both_languages():
    source = (ROOT / "plugin/lib/water.cpp").read_text()
    assert dict(re.findall(r'make\("([a-z ]+)", "(#[0-9a-f]{6})"', source)) == PAINTS


@pytest.mark.usefixtures("krita")
def test_calls_undo_replace_and_drying():
    async def test(a):
        whole = [SKY, BLUE, {"wait": 60}, DROP, RED]
        got = await a("draw", layer="wash", brush=W, strokes=whole)
        assert got["strokes"] == [0, 1, 2, 3, 4]
        one = look(a, "wash")
        assert in_krita(FIND.format(path=str(DRAWINGS / a.doc)) + "result = nodes.find(doc, 'wash').blendingMode()") == "multiply"
        await a("draw", layer="wash", brush=W, strokes=whole, replace="all")
        assert look(a, "wash") == one                                       # the same strokes, the same pixels
        await a("draw", layer="steps", brush=W, strokes=[SKY])
        first = look(a, "steps")
        for stroke in whole[1:]:
            await a("draw", layer="steps", strokes=[stroke])
        assert look(a, "steps") == one                                      # many calls equal one call
        undone = await a("undo", layer="steps", steps=4)
        assert undone["strokes"] == [0] and look(a, "steps") == first
        await a("draw", layer="steps", strokes=whole[1:])                   # still wet, as it was
        assert look(a, "steps") == one
        press_undo(a)
        assert look(a, "steps") == first
        await a("draw", layer="steps", strokes=whole[1:])
        assert look(a, "steps") == one
        # one stroke in the middle is replaced: everything after it is painted again
        stored = (await a("strokes", layer="wash"))
        assert stored["in_sync"] and stored["strokes"][2]["wait"] == 60 and stored["strokes"][1]["paint"] == "ultramarine" and stored["strokes"][1]["rules"] == 1
        other = {**BLUE, "color": "#3f7a4a"}
        n = (await a("draw", layer="wash", brush=W, replace=[6], strokes=[other]))["strokes"]
        assert n == [10] and look(a, "wash") != one
        await a("draw", layer="fresh", brush=W, strokes=[SKY, other, *whole[2:]])
        assert look(a, "fresh") == look(a, "wash")
        # drying changes what comes next, not what is there
        before = look(a, "fresh")
        await a("draw", layer="fresh", strokes=[{"dry": True}])
        assert look(a, "fresh") == before
        await a("draw", layer="fresh", brush=W, strokes=[BLUE])
        await a("draw", layer="wash", brush=W, strokes=[BLUE])
        assert look(a, "fresh") != look(a, "wash")
        assert "wet and pigment work only" in await a.refused("draw", layer="x", brush={"name": "c) Pencil-2", "wet": 1}, strokes=[BLUE])
        assert "both oil and watercolour" in await a.refused("draw", layer="wash", brush={"name": "o) Oil", "size": 30}, strokes=[{"points": [[10, 10], [90, 90]]}])
        assert "Did you mean 'ultramarine'" in await a.refused("draw", layer="x", brush=W, strokes=[{**BLUE, "color": "ultramarin"}])
    with_agent(test, 800, 500)


@pytest.mark.usefixtures("krita")
def test_save_reopen_and_go_on():
    states = {}

    async def test(a):
        await a("draw", layer="wash", brush=W, strokes=[SKY, BLUE])
        await a("draw", layer="whole", brush=W, strokes=[SKY, BLUE, {"wait": 40}, DROP, RED])
        states["whole"], states["wash"] = look(a, "whole"), look(a, "wash")
        states["file"] = (await a("save", close=True))["file"]
        await a("open")
        assert look(a, "wash") == states["wash"]
        await a("draw", layer="wash", strokes=[{"wait": 40}, DROP, RED])     # the paint was saved wet
        assert look(a, "wash") == states["whole"]
    with_agent(test, 800, 500)


@pytest.mark.usefixtures("krita")
def test_colours_masks_and_a_brush_of_its_own():
    async def test(a):
        colours = ["#c0392b", "#f2c61d", "#2f5fa8", "#3f7a4a", "#d9a27c", "#3a3130", "#ff8800", "burnt sienna"]
        await a("draw", layer="flat", brush=W, strokes=[{"points": [[20 + i * 97, 20], [105 + i * 97, 20], [105 + i * 97, 200], [20 + i * 97, 200]], "straight": True, "fill": c, "pigment": 1}
                                                        for i, c in enumerate(colours)])
        picture = await a.view(layers=["flat"])
        for i, c in enumerate(colours):
            box = picture.crop((40 + i * 97, 45, 85 + i * 97, 175)).resize((1, 1), 4).getpixel((0, 0))
            asked = PAINTS.get(c, c)
            assert max(abs(v - int(asked[k:k + 2], 16)) for v, k in zip(box, (1, 3, 5))) < 14, (c, box)
        await a("draw", layer="kept", brush=W, strokes=[{**SKY, "points": [[60, 220], [740, 220], [740, 480], [60, 480]]}], inside=[[100, 250], [400, 250], [400, 450], [100, 450]])
        cells = [tuple(map(int, c.split(","))) for c in pixels(a, "kept")[1]]
        assert cells and all(80 <= x <= 400 and 240 <= y <= 440 for x, y in cells)
        made = json.loads((await a.client.call_tool("make_brush", dict(name="dry sienna", base="w) Watercolour", settings={"size": 30, "water": .3, "dryness": .5, "paint": "burnt sienna", "bristles": 5}))).content[0].text)
        assert made["name"].startswith("dry sienna@") and "bristles" in str(made["no_effect"]) and "paint" in str(made["changed"])
        await a("draw", layer="own", brush={"name": "dry sienna"}, strokes=[{"points": [[100, 480], [700, 470]]}])
        assert len(pixels(a, "own")[1]) > 20
    with_agent(test, 800, 500)
