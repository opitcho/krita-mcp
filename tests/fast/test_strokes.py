# SPDX-License-Identifier: MIT
import json
import math
import pathlib

import pytest
from common import formats, geometry as g, strokes as st

near = lambda v, tol=1e-6: pytest.approx(v, abs=tol)
STORED = json.loads((pathlib.Path(__file__).parent.parent / "formats" / "stored.json").read_text())


def test_read_what_was_written():
    assert st.read(st.pack(STORED["section"])) == STORED["section"]
    assert st.read_index(st.pack_index(STORED["index"])) == STORED["index"]
    formats.check_stored(st.new_index(), {"strokes": []})
    with pytest.raises(ValueError, match="newer"):
        st.read_index(b'{"version": 2}')
    with pytest.raises(ValueError, match="damaged"):
        st.read(b"nonsense")


@pytest.mark.parametrize("change", [
    {"points": [[1]]}, {"points": []}, {"points": [[1, float("nan")]]}, {"points": None, "path": [["L", 1, 1]]},
    {"points": None, "path": [["M", 1, 1], ["Q", 1, 1, 2, 2]]}, {"points": None, "path": [["M", 0, 0], ["L", 1, 1], ["M", 2, 2], ["L", 3, 3]]},
    {"points": None, "path": [["M", 0, 0], ["L", 1, 1]], "pressure": [[1, .1], [0, .2]]}])
def test_bad_strokes_are_refused(change):
    s = {k: v for k, v in {**STORED["section"]["strokes"][0], **change}.items() if v is not None}
    with pytest.raises((ValueError, TypeError)):
        st.check(s)


def test_pens_follow_points():
    pens = st.pens({"points": [[0, 0, .2, 10, 0], [100, 0, .6, 30, -20], [100, 0, .6], [100, 50, 0]]})
    assert pens[0] == [0, 0, .2, 10, 0, 0] and pens[-1][:3] == near([100, 50, 0])
    assert len(pens) == 76 and all(math.dist(p[:2], q[:2]) == near(2) for p, q in zip(pens, pens[1:]))
    middle = pens[25]                                   # 50 pixels along: halfway between .2 and .6, 10 and 30, 0 and -20
    assert middle == near([50, 0, .4, 20, -10, 200])
    formats.check_job({"doc": "", "layer": "", "frame": 0, "clear": False, "inside": None, "items": [
        {"kind": "stroke", "preset": "x", "size": 3, "color": "#000000", "opacity": 1, "erase": False, "seed": 1, "pens": pens}]})


def test_pens_follow_a_path():
    path = [["M", 0, 0], ["L", 100, 0]]
    at = lambda key, value: st.pens({"path": path, key: value})
    assert [at("pressure", [[0, .2], [.3, .6], [1, .3]])[i][2] for i in (0, 15, 50)] == near([.2, .6, .3])
    assert at("time", [[0, 0], [1, 1000]])[25][5] == near(500) and at("tilt", [[0, [0, 0]], [1, [40, 20]]])[25][3:5] == near([20, 10])
    assert at("pressure", [])[0][2] == 1
    assert at("time", [[0, 100], [1, 0]])[-1][5] == 100                 # time never runs back


def test_times_in_points_and_dots():
    assert st.pens({"points": [[0, 0, 1, 0, 0, 0], [10, 0, 1, 0, 0, 700]]})[-1][5] == 700
    assert st.pens({"points": [[5, 6, .5]]}) == [[5, 6, .5, 0, 0, 0]]
    assert st.pens({"points": [[5, 6, .5], [5, 6, .7]]})[0][:2] == [5, 6]


def test_fill_contours():
    ring = {"fill": "#000000", "path": g.svg_path("M0 0H100V100H0ZM20 20V80H80V20Z", several=True)}
    outer, inner = st.contours(ring)
    area = lambda c: sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1])) / 2
    assert area(outer) == near(10000) and area(inner) == near(-3600)     # opposite directions, so non-zero leaves a hole
    round_ = st.contours({"fill": "#000000", "points": [[0, 0], [100, 0], [100, 100], [0, 100]]})[0]
    assert area(round_) > 10500                         # a smooth closed curve through the points bulges out
    assert area(st.contours({"fill": "#000000", "straight": True, "points": [[0, 0], [100, 0], [100, 100]]})[0]) == near(5000)


def test_moved():
    s = {"points": [[10, 0, .5, 30, 0, 9]], "size": 4, "brush": "b"}
    m = st.moved(s, g.change((0, 0), turn=90, scale=2))
    assert m["points"][0] == near([0, 20, .5, 0, 30, 9]) and m["size"] == near(8) and s["size"] == 4
    assert st.moved(s, g.change((0, 0), mirror="x"))["points"][0][:4] == near([-10, 0, .5, -30])
    p = st.moved({"path": g.svg_path("M0 0C0 10 10 10 10 0"), "tilt": [[0, [10, 0]]], "size": 1}, g.change((0, 0), turn=90))
    assert p["path"][1][1:] == near([-10, 0, -10, 10, 0, 10]) and p["tilt"] == [[0, near([0, 10])]]
    image = {"image": "x", "matrix": [.5, 0, 0, .5, 100, 100], "pixels": [40, 20]}
    assert st.bounds(st.moved(image, g.change((100, 100), turn=90))) == near([90, 100, 10, 20])


def test_bounds_with_brush():
    s = {"points": [[0, 0], [10, 0]], "size": 6}
    assert st.bounds(s) == near([0, 0, 10, 0]) and st.bounds(s, brush=True) == near([-3, -3, 16, 6])


def test_points_and_paths_bend_together():
    pts = [[0, 0, .1], [40, 30, .9], [100, 0, .3]]
    path = {"path": g.through(pts), "size": 5}
    place = lambda x, y: (x, y + x * x / 100)
    a, b = st.warped({"points": pts, "size": 5, "straight": False}, place), st.warped(path, place)
    assert a["path"] == b["path"] and "points" not in a and "straight" not in a
    st.check({**a, "n": 0, "order": 0, "frame": 0, "painter": "krita", "opacity": 1, "brush": "b", "color": "#000000", "seed": 1, "erase": False, "curve": 1})
    ends = [seg[-2:] for seg in a["path"]]
    assert ends[-1] == near(place(100, 0)) and any(e == near(place(40, 30), .6) for e in ends)
    # the strongest pressure is still where the middle point went
    pens = st.pens(a)
    assert max(pens, key=lambda p: p[2])[:2] == near(place(40, 30), 1.5)


def test_fitted_scales_the_brush():
    s = {"points": [[0, 0], [10, 10]], "size": 3}
    f = st.fitted(s, [0, 0, 10, 10], [(0, 0), (20, 0), (20, 20), (0, 20)])
    assert f["size"] == near(6) and st.bounds(f) == near([0, 0, 20, 20])
