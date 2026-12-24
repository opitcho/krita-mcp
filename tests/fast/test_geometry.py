# SPDX-License-Identifier: MIT
"""Geometry against values worked out in another way: by hand, or with a different formula."""
import math
import subprocess
import sys
import time

import pytest
from common import geometry as g

near = lambda v, tol=1e-6: pytest.approx(v, abs=tol)


def barry_goldman(p0, p1, p2, p3, u):
    """The textbook definition of the centripetal Catmull-Rom curve, which the code does not use."""
    t = [0.0]
    for a, b in ((p0, p1), (p1, p2), (p2, p3)):
        t.append(t[-1] + math.dist(a, b) ** 0.5)
    x = t[1] + (t[2] - t[1]) * u
    mix = lambda a, b, i, j: tuple((t[j] - x) / (t[j] - t[i]) * m + (x - t[i]) / (t[j] - t[i]) * n for m, n in zip(a, b))
    a1, a2, a3 = mix(p0, p1, 0, 1), mix(p1, p2, 1, 2), mix(p2, p3, 2, 3)
    return mix(mix(a1, a2, 0, 2), mix(a2, a3, 1, 3), 1, 2)


def casteljau(p, t):
    while len(p) > 1:
        p = [tuple(a + (b - a) * t for a, b in zip(q, r)) for q, r in zip(p, p[1:])]
    return p[0]


def test_curve_is_centripetal_catmull_rom():
    q = [(0, 0), (10, 40), (200, 60), (210, 0), (50, -30)]
    path = g.through(q)
    assert [s[0] for s in path] == ["M", "C", "C", "C", "C"]
    for i in (1, 2):
        piece = list(g.curves(path))[i]
        for u in (0, .1, .35, .5, .8, 1):
            assert casteljau(list(piece), u) == near(barry_goldman(*q[i - 1:i + 3], u))
    mirrored = (2 * q[0][0] - q[1][0], 2 * q[0][1] - q[1][1])         # the first piece has no neighbour before it
    assert casteljau(list(next(g.curves(path))), .3) == near(barry_goldman(mirrored, *q[:3], .3))


def test_doubled_points_are_corners_and_straight_is_straight():
    corner = g.through([(0, 0), (100, 0), (100, 0), (100, 100)])
    assert corner == [["M", 0, 0], ["L", 100, 0], ["L", 100, 100]]
    assert g.through([(0, 0), (50, 9), (100, 0)], straight=True) == [["M", 0, 0], ["L", 50, 9], ["L", 100, 0]]
    line = g.Line(g.through([(0, 0), (50, 20), (100, 0), (100, 0), (50, -20), (0, 0)]))
    assert len(line.corners) == 1 and line.point(line.corners[0]) == near((100, 0))


def test_closed_curve_is_the_same_from_any_start():
    q = [(0, 0), (100, 10), (120, 90), (10, 80)]
    a, b = g.through(q, closed=True), g.through(q[2:] + q[:2], closed=True)
    pieces = lambda p: sorted(tuple(round(v, 6) for pt in c for v in pt) for c in g.curves(p))
    assert pieces(a) == pieces(b) and a[-1] == ["Z"]
    assert pieces(g.through(q + [q[0]], closed=True)) == pieces(a)       # closing it by hand changes nothing


def test_svg_commands_by_hand():
    assert g.svg_path("m10,20l5-5h10v-3H1V2z") == [["M", 10, 20], ["L", 15, 15], ["L", 25, 15], ["L", 25, 12], ["L", 1, 12], ["L", 1, 2], ["Z"]]
    assert g.svg_path("M0 0 10 10 20 0") == [["M", 0, 0], ["L", 10, 10], ["L", 20, 0]]
    assert g.svg_path("m1 1 2 2 3-1") == [["M", 1, 1], ["L", 3, 3], ["L", 6, 2]]
    assert g.svg_path("M0 0C0 10 10 10 10 0S20-10 20 0")[2] == ["C", 10, -10, 20, -10, 20, 0]
    q = g.svg_path("M0 0Q30 60 60 0T120 0")
    assert q[1][1:] == near([20, 40, 40, 40, 60, 0])
    assert q[2][1:] == near([80, -40, 100, -40, 120, 0])
    assert g.svg_path("M.5.5.1-1e1")[1] == ["L", .1, -10]
    assert g.svg_path("M1 1S5 5 9 1")[1] == ["C", 1, 1, 5, 5, 9, 1]       # S without a C before it


def test_parts():
    two = "M0 0H10ZM20 0H30"
    with pytest.raises(ValueError, match="2 parts"):
        g.svg_path(two)
    assert len(g.split(g.svg_path(two, several=True))) == 2
    after_z = g.svg_path("M5 5h10v10zl-3-3", several=True)
    assert after_z[-2:] == [["M", 5, 5], ["L", 2, 2]]
    assert g.svg_path("M0 0M5 5L6 6") == [["M", 5, 5], ["L", 6, 6]]


@pytest.mark.parametrize("text", ["", "L1 1", "M1", "M1 1 L", "M1 1", "M1 1 Lx", "M0 0A5 5 0 2 1 9 9", "M0 0L1e999 0", "5 5", "M0 0L nan 1", "M0 0Z5 5"])
def test_bad_paths_are_refused(text):
    with pytest.raises(ValueError):
        g.svg_path(text)


@pytest.mark.parametrize("large,sweep,center,share", [(0, 1, (0, 100), .25), (0, 0, (100, 0), .25), (1, 1, (100, 0), .75), (1, 0, (0, 100), .75)])
def test_arcs_lie_on_the_right_circle(large, sweep, center, share):
    # from (0,0) to (100,100) with radius 100 there are two centres; sweep 1 goes clockwise on screen
    path = g.svg_path(f"M0 0A100 100 0 {large} {sweep} 100 100")
    line = g.Line(path)
    assert all(math.dist(p, center) == near(100, .03) for p in line.points)
    assert line.length == near(2 * math.pi * 100 * share, .2)
    assert path[-1][5:] == [100, 100]


def test_turned_ellipse_and_small_radius():
    # half an ellipse with radii 50 and 20, turned by 30 degrees: x'²/50² + y'²/20² = 1 around its centre
    c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
    path = g.svg_path(f"M0 0a50 20 30 0 1 {100 * c} {100 * s}")
    for x, y in g.Line(path).points:
        dx, dy = x - 50 * c, y - 50 * s
        assert ((c * dx + s * dy) / 50) ** 2 + ((-s * dx + c * dy) / 20) ** 2 == near(1, 2e-3)
    small = g.Line(g.svg_path("M0 0A1 1 0 0 1 10 0"))                    # too small: becomes a half circle of radius 5
    assert small.length == near(math.pi * 5, .01) and g.bounds(g.svg_path("M0 0A1 1 0 0 1 10 0"))[1] == near(-5, .01)
    assert g.svg_path("M0 0a5 5 0 01 10 0") == g.svg_path("M0 0a5 5 0 0 1 10 0")
    assert g.svg_path("M0 0A0 5 0 0 1 10 0") == [["M", 0, 0], ["L", 10, 0]]


def test_bounds():
    assert g.bounds(g.svg_path("M0 0C0 100 100 100 100 0")) == near([0, 0, 100, 75])
    assert g.bounds(g.svg_path("M10 10L-5 20")) == [-5, 10, 15, 10]
    assert g.join([[0, 0, 5, 5], [10, -2, 1, 1]]) == [0, -2, 11, 7]


def test_changes():
    at = lambda m, x, y: g.apply(m, x, y)
    assert at(g.change((10, 10), turn=90), 20, 10) == near((10, 20))      # clockwise: right goes to down
    assert at(g.change((10, 10), scale=2, move=[5, 0]), 20, 10) == near((35, 10))
    assert at(g.change((10, 10), mirror="x"), 12, 7) == near((8, 7))
    assert at(g.change((10, 10), mirror="y"), 12, 7) == near((12, 13))
    assert at(g.change((0, 0), turn=90, mirror="x"), 1, 0) == near((0, 1))  # turned first, mirrored after
    assert at(g.change((0, 0), turn=90, mirror="x"), 0, 1) == near((1, 0))
    assert g.size_of(g.change((3, 4), scale=.5, turn=33, mirror="y")) == near(.5)


def test_four_corners():
    quad = [(0, 0), (100, 20), (80, 90), (-10, 60)]
    place = g.quad([10, 10, 200, 100], quad)
    assert [place(*p) for p in ((10, 10), (210, 10), (210, 110), (10, 110))] == [near(q) for q in quad]
    # in perspective the middle lands where the diagonals cross: solve (0,0)+t(80,90) = (100,20)+s(-110,40)
    t = (100 * 40 + 20 * 110) / (80 * 40 + 90 * 110)
    assert place(110, 60) == near((80 * t, 90 * t))
    assert g.quad([0, 0, 10, 10], [(0, 0), (20, 0), (20, 30), (0, 30)])(5, 5) == near((10, 15))
    for bad in ([(0, 0), (100, 0), (0, 100), (100, 100)], [(0, 0), (100, 0), (20, 20), (0, 100)], [(0, 0)] * 4):
        with pytest.raises(ValueError):
            g.quad([0, 0, 10, 10], bad)


def test_cut_keeps_the_curve():
    path = g.svg_path("M0 0C0 100 100 100 100 0L200 0Z")
    short = g.cut(path, 8)
    assert g.Line(short).length == near(g.Line(path).length, .02)
    whole = list(g.curves(path))[0]
    n = math.ceil(300 / 8)
    assert tuple(short[1 + n // 2 - 1][5:]) == near(casteljau(list(whole), (n // 2) / n))
    assert all(math.dist(c[0], c[-1]) <= 8.01 for c in g.curves(short))


def test_even_spacing():
    line = g.Line(g.svg_path("M0 0H100V51"))
    d = line.even(2)
    assert d[0] == 0 and d[-1] == 151 and 100 in d and max(b - a for a, b in zip(d, d[1:])) <= 2
    assert g.Line(g.svg_path("M0 0L0 0")).even(2) == [0.0]


def test_blend():
    assert [g.blend([[0, 0], [1, 10], [1, 20], [2, 30]], p) for p in (-1, .5, 1, 1.5, 9)] == [0, 5, 20, 25, 30]
    assert g.blend([[0, [0, 0]], [1, [10, -4]]], .5) == [5, -2]


SVG = """<?xml version="1.0"?><!DOCTYPE svg PUBLIC "x" "http://www.w3.org/dtd">
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 200 100" width="400mm">
 <defs><path id="p" d="M0 0L10 0"/></defs>
 <g transform="translate(10 20) rotate(90)" stroke="red"><line x1="0" y1="0" x2="5" y2="0"/></g>
 <g style="fill:#00ff00; stroke:none"><rect x="50%" y="10" width="20" height="10"/><circle cx="50" cy="50" r="10"/></g>
 <use xlink:href="#p" x="7" y="3"/><polygon points="0,0 10,0 10,10"/><polyline points="0 0 5 5"/>
 <rect x="1" y="1" width="10" height="6" rx="2"/><ellipse cx="0" cy="0" rx="4" ry="2" transform="matrix(1 0 0 1 5 5) scale(2)"/>
 <text>hi</text><path d="M0 0L1 1" display="none"/>
</svg>"""


def test_svg_file():
    f = g.svg_file(SVG.encode())
    assert f["box"] == [0, 0, 200, 100] and f["left_out"] == ["text"] and len(f["shapes"]) == 8
    line, rect, circle, use, polygon, polyline, rounded, ellipse = [s["path"] for s in f["shapes"]]
    assert line[0][1:] == near([10, 20]) and line[1][1:] == near([10, 25])     # turned to point down, then moved
    assert f["shapes"][0]["stroke"] == "red" and f["shapes"][1]["fill"] == "#00ff00" and f["shapes"][1]["stroke"] == "none"
    assert g.bounds(rect) == [100, 10, 20, 10] and g.bounds(circle) == near([40, 40, 20, 20])
    assert g.Line(circle).length == near(2 * math.pi * 10, .03)
    assert use == [["M", 7, 3], ["L", 17, 3]] and polygon[-1] == ["Z"] and len(polyline) == 2
    assert g.bounds(rounded) == near([1, 1, 10, 6]) and g.Line(rounded).length == near(2 * 6 + 2 * 2 + 4 * math.pi, .02)
    assert g.bounds(ellipse) == near([-3, 1, 16, 8])


@pytest.mark.parametrize("inside", [
    '<image href="http://x/y.png"/>', '<use href="other.svg#a"/>', '<path d="M0 0L1 1" style="fill:url(http://x)"/>',
    '<style>@import "x.css";</style>', '<style>a{fill:url( "file:///etc/passwd")}</style>', '<path d="M0 0"/>', '<text>no lines</text>'])
def test_unsafe_or_empty_svg_is_refused(inside):
    with pytest.raises(ValueError):
        g.svg_file(f'<svg xmlns="http://www.w3.org/2000/svg">{inside}</svg>')


def test_svg_tricks_are_refused():
    bomb = '<!DOCTYPE svg [<!ENTITY a "aaaa">]><svg><path d="M0 0L1 1"/></svg>'
    many = "<svg>" + '<g id="a0"><path d="M0 0L1 1"/></g>' + "".join(
        f'<g id="a{i}">' + f'<use href="#a{i-1}"/>' * 10 + "</g>" for i in range(1, 8)) + "</svg>"
    loop = '<svg><g id="a"><use href="#a"/></g></svg>'
    for text in (bomb, bomb.lower(), many, loop, "<html/>", "not xml", "<svg>"):
        with pytest.raises(ValueError):
            g.svg_file(text)
    with pytest.raises(ValueError):
        g.svg_file(bomb.encode("utf-16"))
    deep = "<svg>" + "<g>" * 3000 + '<path d="M0 0L1 1"/>' + "</g>" * 3000 + "</svg>"
    assert len(g.svg_file(deep)["shapes"]) == 1


def test_no_heavy_imports():
    """Krita's Python has no NumPy or Pillow."""
    code = ("import sys; sys.modules['numpy'] = sys.modules['PIL'] = None; "
            "import common.geometry, common.strokes, common.movement, common.formats")
    subprocess.run([sys.executable, "-c", code], check=True)


@pytest.mark.parametrize("text", [
    "<svg>" + "<!DOCTYPE " * 200_000, '<svg style="url(' + " " * 500_000 + '"/>', f'<svg><g transform="{"a" * 500_000}"/></svg>',
    f'<svg><g transform="{"scale(" * 100_000}"/></svg>', f'<svg width="{"1" * 500_000}!"><path d="M0 0L1 1"/></svg>', f'<svg><path d="M{"1 " * 300_001}"/></svg>'])
def test_hostile_svg_is_refused_quickly(text):
    start = time.process_time()
    with pytest.raises(ValueError):
        g.svg_file(text)
    assert time.process_time() - start < 2
