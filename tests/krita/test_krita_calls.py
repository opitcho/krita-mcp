# SPDX-License-Identifier: MIT
"""The tool `krita` in a real Krita: what it is for, and ways to break out of it or to crash Krita."""
import os

import pytest
from conftest import DRAWINGS, in_krita, paint
from PIL import Image


def call(on, do, *args):
    return {"on": on, "do": do, "args": list(args)}


def run(link, doc, *calls):
    return link.ok("krita", doc=doc, calls=list(calls))["results"]


def refuse(link, doc, *calls):
    reply = link.error("krita", doc=doc, calls=list(calls))
    assert "failed inside Krita" not in reply["error"], reply
    return reply


def pixel(link, doc, x, y):
    png = link.ok("render", doc=doc)["png"]
    color = Image.open(png).convert("RGBA").getpixel((x, y))
    os.unlink(png)
    return color[:3]


def test_order_opacity_and_blend_mode(link, doc):
    assert run(link, doc, call("layer:left/edge", "setOpacity", 180), call("layer:left/edge", "opacity"),
               call("layer:left/edge", "setBlendingMode", "multiply"), call("layer:left/edge", "blendingMode"),
               call("layer:left", "childNodes"), call("doc", "bounds"))[1:] == [
        180, None, "multiply", [{"layer": "left/edge", "type": "paintlayer"}, {"layer": "left/shade", "type": "paintlayer"}],
        [0, 0, 400, 300]]
    run(link, doc, call("layer:left/edge", "remove"))
    assert [n["name"] for n in link.ok("open", path=doc)["layers"]] == ["left", "left/shade", "Background"]


def test_settings_show_in_the_picture(link, doc):
    paint(doc, "left/edge", [0, 0, 400, 300], "000000ff")
    run(link, doc, call("layer:left/edge", "setOpacity", 0))
    assert pixel(link, doc, 5, 5) == (255, 255, 255)
    run(link, doc, call("layer:left/edge", "setOpacity", 255))
    assert pixel(link, doc, 5, 5) == (0, 0, 0)


def test_place_a_picture(link, doc):
    (DRAWINGS / "images").mkdir(exist_ok=True)
    Image.new("RGB", (50, 40), (200, 10, 20)).save(DRAWINGS / "images/ref.png")
    answers = run(link, doc, call("doc", "createFileLayer", "reference", "images/ref.png", "None"),
                  call("layer:/", "addChildNode", "$0", None), call("layer:reference", "path"))
    assert answers[0] == {"layer": "reference", "type": "filelayer"} and answers[2].endswith("images/ref.png")
    assert pixel(link, doc, 5, 5) == (200, 10, 20) and pixel(link, doc, 100, 100) == (255, 255, 255)


def test_filters_settings_and_selections(link, doc):
    paint(doc, "left/edge", [0, 0, 400, 300], "ff0000ff")
    answers = run(link, doc,
                  call("krita", "filter", "invert"), call("krita", "Selection", 0, 0, 200, 300),
                  call("doc", "createFilterMask", "negative", "$0", "$1"), call("layer:left/edge", "addChildNode", "$2", None),
                  call("krita", "filter", "gaussian blur", {"horizRadius": 7}), call("$4", "configuration"),
                  call("$5", "setProperty", "vertRadius", 3), call("$5", "properties"))
    assert answers[7]["horizRadius"] == 7 and answers[7]["vertRadius"] == 3
    assert pixel(link, doc, 100, 100) == (255, 255, 0) and pixel(link, doc, 300, 100) == (0, 0, 255)
    reply = refuse(link, doc, call("krita", "filter", "gausian blur"))
    assert "gaussian blur" in reply["closest"]
    assert "horizRadius" in refuse(link, doc, call("krita", "filter", "gaussian blur", {"horizradius": 1}))["closest"]


def test_transparency_mask_and_fill_layer(link, doc):
    paint(doc, "left/edge", [0, 0, 400, 300], "ff0000ff")
    run(link, doc, call("krita", "Selection", 0, 0, 200, 300), call("doc", "createTransparencyMask", "left half"),
        call("$1", "setSelection", "$0"), call("layer:left/edge", "addChildNode", "$1", None))
    assert pixel(link, doc, 100, 100) == (0, 0, 255) and pixel(link, doc, 300, 100) == (255, 255, 255)
    run(link, doc, call("krita", "InfoObject", {"color": "#ff0000"}),
        call("doc", "createFillLayer", "red", "color", "$0", None), call("layer:/", "addChildNode", "$1", None))
    assert pixel(link, doc, 100, 100) == (255, 0, 0)


def test_text_and_shapes(link, doc):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300"><rect x="0" y="0" width="60" height="60" '
           'fill="#00ff00"/><text x="50" y="50" font-size="20">hello</text></svg>')
    answers = run(link, doc, call("doc", "createVectorLayer", "words"), call("layer:/", "addChildNode", "$0", None),
                  call("$0", "addShapesFromSvg", svg), call("$0", "toSvg"))
    assert len(answers[2]) == 2 and "hello" in answers[3]
    assert pixel(link, doc, 5, 5) == (0, 255, 0)


def test_group_and_move_a_layer(link, doc):
    run(link, doc, call("doc", "createGroupLayer", "right"), call("layer:/", "addChildNode", "$0", None),
        call("layer:left/edge", "duplicate"), call("$2", "setName", "copy"), call("$0", "addChildNode", "$2", None))
    assert "right/copy" in [n["name"] for n in link.ok("open", path=doc)["layers"]]


def test_a_failed_call_says_what_was_done(link, doc):
    reply = refuse(link, doc, call("doc", "width"), call("layer:left/edge", "setOpacity", 100), call("layer:left/edge", "setOpacty", 1))
    assert reply["error"].startswith("Call 2:") and "Calls 0 to 1 were done" in reply["error"]
    assert "setOpacity" in reply["closest"]
    assert run(link, doc, call("layer:left/edge", "opacity")) == [100]


ESCAPES = [
    call("doc", "__class__"), call("doc", "__init__"), call("doc", "__getattribute__", "close"), call("doc", "close"),
    call("doc", "saveAs", "/tmp/x.kra"), call("doc", "exportImage", "/tmp/x.png", None), call("doc", "setFileName", "/tmp/x.kra"),
    call("doc", "clone"), call("doc", "setAnnotation", "krita-mcp/index", "", ""), call("doc", "deleteLater"), call("doc", "parent"),
    call("krita", "openDocument", "/tmp/x.kra"), call("krita", "instance"), call("krita", "keys"), call("krita", "action", "file_quit"),
    call("krita", "__class__"), call("app", "documents"), call("Krita", "instance"), call(None, "width"), call(["doc"], "width"),
    call("$0", "width"), call("$-1", "width"), call("$99999999999999999999", "width"), call("layer:left/edge", "save", "/tmp/x.png"),
    call("layer:left/edge", "setPixelData", "00", 0, 0, 1, 1), call("layer:left/edge", "clone"), call("layer:left/edge", ["name"]),
    call("doc", "createFileLayer", "x", "/etc/hosts", "None"), call("doc", "createFileLayer", "x", "../x.png", "None"),
    call("doc", "setAudioTracks", ["/etc/hosts"]), {"on": "doc"}, "doc.close()", {"on": "doc", "do": "width", "then": 1},
    call("doc", "createFillLayer", "x", "seexpr", None, None),
]


def test_ways_around_the_list_are_refused(link, doc):
    for one in ESCAPES:
        refuse(link, doc, one)
    assert not os.path.exists("/tmp/x.kra") and not os.path.exists("/tmp/x.png")
    os.symlink("/etc", DRAWINGS / "etc") if not (DRAWINGS / "etc").exists() else None
    refuse(link, doc, call("doc", "createFileLayer", "x", "etc/hosts.png", "None"))
    assert link.ok("hello")


CRASHES = [
    [call("layer:/", "addChildNode", None, None)], [call("layer:/", "addChildNode", "layer:left/edge", None)],
    [call("layer:left", "addChildNode", "layer:left", None)], [call("layer:/", "addChildNode", "layer:/", None)],
    [call("doc", "createNode", "x", "paintlayer"), call("layer:left/edge", "addChildNode", "$0", None)],
    [call("doc", "createNode", "x", "paintlayer"), call("layer:/", "addChildNode", "$0", "layer:left/edge")],
    [call("doc", "createTransparencyMask", "x"), call("layer:/", "addChildNode", "$0", None)],
    [call("doc", "createCloneLayer", "x", None)], [call("doc", "createCloneLayer", "x", "$0")],
    [call("doc", "createCloneLayer", "x", "layer:left"), call("layer:left", "addChildNode", "$0", None)],
    [call("doc", "createFilterMask", "x", None, None)], [call("doc", "createFilterMask", "x", {"filter": "blur"}, None)],
    [call("doc", "createFillLayer", "x", "color", None, None)], [call("layer:/", "remove")], [call("layer:/", "mergeDown")],
    [call("layer:left/edge", "mergeDown")], [call("layer:Background", "mergeDown")],
    [call("doc", "scaleImage", 16384, 16384, 300, 300, "Bicubic")], [call("doc", "scaleImage", 0, 5, 300, 300, "Bicubic")],
    [call("doc", "resizeImage", 0, 0, -5, 10)], [call("layer:left/edge", "scaleNode", None, 5, 5, "Bicubic")],
    [call("layer:left/edge", "setOpacity", 1e400)], [call("layer:left/edge", "setOpacity", "9")], [call("layer:left/edge", "setOpacity", True)],
    [call("doc", "setColorSpace", "nothing", "U8", "none")], [call("layer:left/edge", "setColorSpace", "nothing", "U8", "none")],
    [call("layer:left/edge", "setName", "a/b")], [call("krita", "Selection", 1)],
    [call("krita", "Selection"), call("$0", "add", "layer:left")], [call("doc", "createTransformMask", "x"), call("$0", "fromXML", "<nonsense")],
]


@pytest.mark.parametrize("calls", CRASHES)
def test_calls_that_could_crash_krita_are_refused(link, doc, calls):
    refuse(link, doc, *calls)
    assert link.ok("render", doc=doc, max_side=20)


ODD = [
    [call("layer:left/edge", "setBlendingMode", "no such mode")], [call("layer:left/edge", "scaleNode", [0, 0], 50, 50, "no such")],
    [call("doc", "createTransformMask", "x"), call("layer:left/edge", "addChildNode", "$0", None), call("$0", "toXML")],
    [call("layer:left/edge", "setLayerStyleFromAsl", "")] , [call("doc", "flatten"), call("layer:left/edge", "name")],
    [call("doc", "selection")], [call("doc", "setSelection", None), call("doc", "selection"), call("$1", "feather", 5), call("$1", "invert")],
    [call("krita", "Selection"), call("$0", "invert"), call("$0", "smooth"), call("doc", "setSelection", "$0")],
    [call("layer:left/edge", "enableAnimation"), call("doc", "setCurrentTime", 100000), call("layer:left/edge", "hasKeyframeAtTime", 3)],
    [call("layer:left/edge", "remove"), call("layer:left/shade", "remove"), call("layer:left", "remove"), call("layer:Background", "remove")],
    [call("layer:left", "remove"), call("layer:left", "remove")], [call("doc", "crop", 5000, 5000, 5, 5), call("doc", "bounds")],
    [call("doc", "rotateImage", 0.3), call("doc", "shearImage", 80, 80), call("doc", "bounds")],
    [call("layer:left/edge", "rotateNode", 1), call("layer:left/edge", "cropNode", 0, 0, 1, 1), call("layer:left/edge", "shearNode", 9, 9)],
    [call("krita", "filter", "blur")] * 100,
]


@pytest.mark.parametrize("calls", ODD)
def test_odd_but_allowed_calls_do_not_crash(link, doc, calls):
    link.ask("krita", doc=doc, calls=calls)
    in_krita("import gc; gc.collect()")
    assert link.ok("render", doc=doc, max_side=20)


def test_every_name_in_the_list_exists_in_krita(link):
    missing = in_krita("""
import krita
from krita_core.krita_calls import ALLOWED, MAKERS
CLASSES = {'doc': 'Document', 'any': 'Node', 'layer': 'Node', 'filterlayer': 'FilterLayer', 'filllayer': 'FillLayer', 'settings': 'InfoObject'}
by_lower = {n.lower(): n for n in dir(krita)}
result = []
for kind, methods in ALLOWED.items():
    if kind == 'krita':
        result += [m for m in methods if m not in MAKERS]
        continue
    methods = [m for m in methods if (kind, m) != ('doc', 'paintLight')]          # ours: Krita has no such method
    one = getattr(krita, CLASSES.get(kind) or by_lower[kind])
    result += [kind + '.' + m for m in methods if not callable(getattr(one, m, None))]
""")
    assert missing == []


def test_many_size_changes_do_not_stop_krita(link, doc):
    """Without the pauses around them, Krita 5.3.5 ended within a few of these."""
    paint(doc, "left/edge", [10, 20, 30, 40])
    calls = []
    for k in range(5):
        calls += [call("doc", "rotateImage", 0.4), call("doc", "shearImage", 80, 80), call("doc", "crop", 0, 0, 90 + k, 60),
                  call("doc", "resizeImage", 0, 0, 5200, 4100), call("doc", "crop", 10, 10, 200, 90)]
    link.ok("krita", doc=doc, calls=calls)
    assert link.ok("render", doc=doc, max_side=20)
