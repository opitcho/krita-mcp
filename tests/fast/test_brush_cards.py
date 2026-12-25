# SPDX-License-Identifier: MIT
import pathlib, re
import pytest
from common import formats as f
from tools import brush_cards as cards

INDEX = (pathlib.Path(__file__).parents[2] / "skill/brushes/index.md").read_text()
NAMES = re.findall(r"^- `(.+?)`", INDEX, re.M)
PENCIL = "c) Pencil-3 Large 4B"


def check_brush(b):
    assert set(b) <= {"name", "size", "color", "opacity"} and b["name"] in NAMES
    assert 0 < b["size"] <= 1000 and f.COLOR.match(b["color"]) and 0 <= b.get("opacity", 1) <= 1


def check_draw(args, width, height):
    """The rules for `draw` in docs/plan.md, and the limits in docs/execution.md."""
    assert {"doc", "layer", "strokes"} <= set(args) <= {"doc", "layer", "strokes", "brush", "replace", "inside", "frame"}
    assert not args["doc"].startswith(("/", "~")) and ".." not in args["doc"]
    assert 0 < len(args["strokes"]) <= 500
    check_brush(args["brush"])
    for n, s in enumerate(args["strokes"]):
        assert set(s) <= {"points", "straight", "fill", "size", "opacity", "brush"}
        assert (3 if "fill" in s else 2) <= len(s["points"]) <= 2000
        for p in s["points"]:
            assert 2 <= len(p) <= 6 and all(map(f.number, p)) and 0 <= p[0] <= width and 0 <= p[1] <= height
            assert 0 <= (p + [1])[2] <= 1 and all(abs(t) <= 60 for t in p[3:5])
        if "fill" in s:
            assert f.COLOR.match(s["fill"])
        if "brush" in s:
            check_brush(s["brush"])
        b = args["brush"] | s.get("brush", {})
        f.check_stroke({"n": n, "order": n, "frame": 0, "painter": "krita", "opacity": s.get("opacity", 1), "seed": n, "erase": False,
                        "curve": 1, "brush": b["name"] + "@1", "size": s.get("size", b["size"]), "color": b["color"], "points": s["points"]})


def test_the_index_lists_every_brush():
    counts = [int(n) for n in re.findall(r"^\| \[.+?\| [a-z] \| (\d+) \|", INDEX, re.M)]
    assert len(counts) == 22 and sum(counts) == 148
    assert len(NAMES) == len(set(NAMES)) == 146 and INDEX.count("listed twice") == 2


@pytest.mark.parametrize("size", [3, 15, 100])
def test_every_call_for_every_brush_is_valid(size):
    for name in NAMES:
        sheets = {}
        for i, c in enumerate(cards.calls(name, size, unpainted="k) Blender Basic")):
            f.check_request({"id": str(i), "tool": c["tool"], "args": c["args"]})
            if c["tool"] == "open":
                assert all(isinstance(c["args"][k], int) and 0 < c["args"][k] <= 8192 for k in ("width", "height"))
                sheets[c["args"]["doc"]] = c["args"]
            else:
                o = sheets[c["args"]["doc"]]        # opened before it is painted
                check_draw(c["args"], o["width"], o["height"])
        assert len(sheets) == 2


def draws(*a, **k):
    return {c["args"]["layer"]: c["args"] for c in cards.calls(*a, **k) if c["tool"] == "draw"}


def test_the_sheets_show_what_the_plan_asks_for():
    d = draws(PENCIL)
    assert [s["points"][0][2] for s in d["pressure"]["strokes"]] == [0.2, 0.5, 0.9]
    assert [s["size"] for s in d["size"]["strokes"]] == [5, 15, 40]
    assert [s["opacity"] for s in d["opacity"]["strokes"]] == [0.3, 1]
    assert [s["points"][0][3] for s in d["tilt"]["strokes"]] == [0, 30, 60]
    tops = [s["points"][0] for s in d["layers"]["strokes"]]
    assert sorted(tops.count(t) for t in map(list, {tuple(t) for t in tops})) == [2, 5]
    assert {s["brush"]["name"] for s in d["thick"]["strokes"] if "brush" in s} == {cards.THICK}
    assert {"pressure", "size", "opacity", "tilt", "patch", "over", "layers", "drag", "thick"} == set(d)


def test_edge_is_only_painted_without_new_paint():
    assert draws(PENCIL, unpainted="k) Blender Basic")["edge"]["brush"]["name"] == "k) Blender Basic"
    assert draws("k) Blender Smear")["edge"]["brush"]["name"] == "k) Blender Smear"


def test_brushes_that_need_paint_get_it():
    assert "fill" in draws("a) Eraser Soft")["pressure"]["strokes"][0]
    assert "fill" not in draws(PENCIL)["pressure"]["strokes"][0]


def test_oil_is_not_painted_see_through():
    assert "opacity" not in draws("o) Oil") and "opacity" in draws(PENCIL)


def test_docs_have_different_names():
    docs = [c["args"]["doc"] for n in NAMES for c in cards.calls(n) if c["tool"] == "open"]
    assert len(docs) == len(set(docs)) == 292


def test_a_brush_that_is_too_large_is_refused():
    with pytest.raises(ValueError):
        cards.calls(PENCIL, 600)
