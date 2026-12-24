# SPDX-License-Identifier: MIT
"""documents, open, save, layers, and what is stored in the file."""
import json
import os
import shutil
import time
import zipfile

from conftest import AUTOSAVE, DRAWINGS, FIND, close, in_krita, paint, store_strokes

from common import formats


def names(reply):
    return [layer["name"] for layer in reply["layers"]]


def layer(reply, name):
    return next(one for one in reply["layers"] if one["name"] == name)


def test_hello(link):
    answer = link.ok("hello")
    assert answer["krita"].startswith("5.3") and answer["core"]


def test_open_creates_lists_and_reuses(link, doc):
    paint(doc, "left/edge", [10, 20, 30, 40])
    store_strokes(doc, "left/edge", 2)
    again = link.ok("open", path=os.path.basename(doc))
    assert (again["doc"], again["width"], again["height"], again["fps"]) == (doc, 400, 300, 24)
    assert names(again) == ["left", "left/shade", "left/edge", "Background"]
    assert layer(again, "left/edge")["area"] == [10, 20, 30, 40] and layer(again, "left/edge")["strokes"] == 2
    assert layer(again, "left/shade")["area"] == [0, 0, 0, 0]
    assert [d["doc"] for d in link.ok("documents")["docs"]].count(doc) == 1


def test_open_mistakes(link, doc):
    reply = link.error("open", path=os.path.basename(doc).replace("test", "tset"))
    assert "give width and height" in reply["error"] and os.path.basename(doc) in reply["closest"]
    assert "outside" in link.error("open", path="../x.kra", width=10, height=10)["error"]
    assert "whole numbers" in link.error("open", path="big.kra", width=100000, height=10)["error"]
    assert "too large" in link.error("open", path="big.kra", width=16000, height=16000)["error"]
    (DRAWINGS / "broken.kra").write_text("not a drawing")
    assert "cannot open" in link.error("open", path="broken.kra")["error"]
    assert not in_krita("from PyQt5.QtWidgets import QApplication\nresult = bool(QApplication.activeModalWidget())")


def test_open_a_picture_starts_a_drawing_beside_it(link, doc):
    link.ok("render", doc=doc, out="images/photo.png", max_side=100)
    opened = link.ok("open", path="images/photo.png")
    assert opened["doc"] == str(DRAWINGS / "images/photo.kra") and opened["width"] == 100
    link.ok("save", doc=opened["doc"])
    assert zipfile.is_zipfile(opened["doc"])
    close(opened["doc"])


def test_save_keeps_the_previous_version_and_the_strokes(link, doc):
    paint(doc, "left/edge", [5, 5, 10, 10])
    store_strokes(doc, "left/edge", 3)
    old = open(doc, "rb").read()
    assert in_krita(FIND.format(path=doc) + "result = doc.modified()")
    assert link.ok("save", doc=doc) == {"path": doc}
    assert not in_krita(FIND.format(path=doc) + "result = doc.modified()")
    assert open(doc.replace(".kra", ".previous.kra"), "rb").read() == old
    close(doc)
    again = link.ok("open", path=doc)
    assert layer(again, "left/edge")["strokes"] == 3
    kept = link.ok("strokes", doc=doc, layer="left/edge")
    assert kept["in_sync"] is True and [s["n"] for s in kept["strokes"]] == [0, 1, 2]
    index = in_krita(FIND.format(path=doc) + "result = store.index(doc)")
    formats.check_stored(index, kept)


def test_save_and_close(link, doc):
    paint(doc, "left/edge", [5, 5, 10, 10])
    assert "without path" in link.error("save", doc=doc, path="copy.kra", close=True)["error"]
    assert link.ok("save", doc=doc, close=True) == {"path": doc, "closed": True}
    assert doc not in [d["doc"] for d in link.ok("documents")["docs"]]
    assert layer(link.ok("open", path=doc), "left/edge")["area"] == [5, 5, 10, 10]


def test_a_drawing_of_the_user_is_not_closed(link, doc):
    link.ok("save", doc=doc, close=True)
    in_krita(f"from krita import Krita\nd = Krita.instance().openDocument({doc!r})\nKrita.instance().activeWindow().addView(d)\nresult = True")
    assert "stays open" in link.error("save", doc=doc, close=True)["error"]
    assert doc in [d["doc"] for d in link.ok("documents")["docs"]]


def test_save_a_copy_and_a_png(link, doc):
    paint(doc, "left/edge", [5, 5, 10, 10])
    store_strokes(doc, "left/edge")
    copy = link.ok("save", doc=doc, path="out/copy.kra")["path"]
    png = link.ok("save", doc=doc, path="out/copy.png")["path"]
    assert open(png, "rb").read(8) == b"\x89PNG\r\n\x1a\n"
    assert doc in [d["doc"] for d in link.ok("documents")["docs"]]          # it keeps its own name
    opened = link.ok("open", path=copy)
    assert layer(opened, "left/edge")["strokes"] == 1
    assert "another drawing" in link.error("save", doc=doc, path=copy)["error"]
    close(copy)


def test_save_mistakes(link, doc):
    assert "outside" in link.error("save", doc=doc, path="/tmp/x.kra")["error"]
    assert "must end in" in link.error("save", doc=doc, path="x.mp4")["error"]
    reply = link.error("save", doc="nothing.kra")
    assert "not open" in reply["error"]


def test_strokes_follow_a_renamed_layer_and_notice_the_user(link, doc):
    paint(doc, "left/edge", [5, 5, 10, 10])
    store_strokes(doc, "left/edge")
    in_krita(FIND.format(path=doc) + "nodes.find(doc, 'left/edge').setName('outline')")
    assert link.ok("strokes", doc=doc, layer="left/outline")["in_sync"] is True
    paint(doc, "left/outline", [100, 100, 2, 2])
    assert link.ok("strokes", doc=doc, layer="left/outline")["in_sync"] is False
    assert "left/outline" in link.error("strokes", doc=doc, layer="left/outlin")["closest"]


def test_two_layers_with_one_name_are_refused(link, doc):
    in_krita(FIND.format(path=doc) + "nodes.find(doc, 'left/edge').setName('shade')")
    assert "2 layers are named left/shade" in link.error("strokes", doc=doc, layer="left/shade")["error"]


def test_animated_layers_do_not_depend_on_the_frame_that_is_shown(link, doc):
    paint(doc, "left/edge", [5, 5, 10, 10])
    link.ok("krita", doc=doc, calls=[{"on": "layer:left/edge", "do": "enableAnimation"}])
    store_strokes(doc, "left/edge")
    link.ok("krita", doc=doc, calls=[{"on": "doc", "do": "setCurrentTime", "args": [5]}])
    assert link.ok("strokes", doc=doc, layer="left/edge")["in_sync"] is True


def test_autosave_contains_the_strokes_and_is_offered(link, doc):
    paint(doc, "left/edge", [5, 5, 10, 10])
    link.ok("save", doc=doc)
    store_strokes(doc, "left/edge", 4)                                      # only stored data changes
    autosave = DRAWINGS / f"{os.path.basename(doc)}-autosave.kra"
    end = time.time() + 3 * AUTOSAVE
    while not autosave.exists() and time.time() < end:
        time.sleep(0.2)
    time.sleep(1)
    inside = zipfile.ZipFile(autosave)
    index = [n for n in inside.namelist() if "krita-mcp" in n and n.endswith("index")]
    assert index and json.loads(inside.read(index[0]))["sections"]["left/edge"]["next_n"] == 4
    kept = shutil.copy(autosave, DRAWINGS / "kept.kra")
    close(doc)
    shutil.move(kept, autosave)                                             # as after a crash
    os.utime(autosave)
    reply = link.error("open", path=doc)
    assert "newer work" in reply["error"]
    recovered = link.ok("open", path=reply["closest"][0])
    assert layer(recovered, "left/edge")["strokes"] == 4
    link.ok("save", doc=recovered["doc"], path=os.path.basename(doc))
    close(recovered["doc"])
    assert layer(link.ok("open", path=doc), "left/edge")["strokes"] == 4
