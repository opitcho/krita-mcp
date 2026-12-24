# SPDX-License-Identifier: MIT
"""render, changes, wait, the panel, and several sessions at once."""
import json
import os
import threading
import time

import pytest
from conftest import FIND, Link, in_krita, paint, store_strokes
from PIL import Image

BLUE, GREEN, RED = "ff0000ff", "00ff00ff", "0000ffff"       # blue, green, red, alpha


def picture(link, doc, **args):
    reply = link.ok("render", doc=doc, **args)
    image = Image.open(reply["png"]).convert("RGBA")
    os.unlink(reply["png"])
    return reply, image


@pytest.fixture
def painted(doc):
    paint(doc, "left/edge", [0, 0, 100, 100], BLUE)
    paint(doc, "left/shade", [50, 50, 100, 100], GREEN)
    return doc


def test_render_whole_area_and_scale(link, painted):
    reply, image = picture(link, painted)
    assert reply["area"] == [0, 0, 400, 300] and reply["scale"] == 1 and image.size == (400, 300)
    assert image.getpixel((10, 10))[:3] == (0, 0, 255) and image.getpixel((60, 60))[:3] == (0, 255, 0)
    reply, image = picture(link, painted, area=[40, 40, 200, 100], max_side=100)
    assert image.size == (100, 50) and reply["scale"] == 0.5 and reply["area"] == [40, 40, 200, 100]


def test_render_chosen_layers_changes_nothing_on_screen(link, painted):
    states = FIND.format(path=painted) + "result = [(n, x.visible()) for n, x in nodes.walk(doc.rootNode())], doc.modified()"
    before = in_krita(states)
    _, image = picture(link, painted, layers=["left/edge"])
    assert image.getpixel((60, 60)) == (0, 0, 255, 255) and image.getpixel((300, 200))[3] == 0
    _, image = picture(link, painted, layers=["left"])
    assert image.getpixel((60, 60)) == (0, 255, 0, 255) and image.getpixel((300, 200))[3] == 0
    assert in_krita(states) == before
    link.ok("krita", doc=painted, calls=[{"on": "layer:left/edge", "do": "setVisible", "args": [False]}])
    _, image = picture(link, painted, layers=["left/edge"])                 # hidden, but asked for
    assert image.getpixel((60, 60)) == (0, 0, 255, 255)
    assert len(in_krita("result = [d.fileName() for d in Krita.instance().documents()]")) == 1


def test_render_a_filter_mask_belongs_to_its_layer(link, painted):
    link.ok("krita", doc=painted, calls=[
        {"on": "krita", "do": "filter", "args": ["invert"]},
        {"on": "doc", "do": "createFilterMask", "args": ["negative", "$0", None]},
        {"on": "layer:left/edge", "do": "addChildNode", "args": ["$1", None]}])
    _, whole = picture(link, painted)
    _, alone = picture(link, painted, layers=["left/edge"])
    assert whole.getpixel((10, 10))[:3] == alone.getpixel((10, 10))[:3] == (255, 255, 0)


def test_render_another_frame(link, painted):
    in_krita(FIND.format(path=painted) + """
node = nodes.find(doc, 'left/edge')
node.enableAnimation()
doc.setCurrentTime(5); doc.waitForDone()
Krita.instance().activeDocument().setActiveNode(node)
Krita.instance().action('add_blank_frame').trigger(); doc.waitForDone()
doc.setCurrentTime(0); doc.waitForDone()""")
    _, now = picture(link, painted, layers=["left/edge"], frame=0)
    _, later = picture(link, painted, layers=["left/edge"], frame=5)
    assert now.getpixel((10, 10)) == (0, 0, 255, 255) and later.getpixel((10, 10))[3] == 0
    assert in_krita(FIND.format(path=painted) + "result = doc.currentTime()") == 0


def test_render_mistakes(link, painted):
    assert "left/edge" in link.error("render", doc=painted, layers=["left/egde"])["closest"]
    assert "outside the drawing" in link.error("render", doc=painted, area=[900, 0, 10, 10])["error"]
    assert "outside the drawing folder" in link.error("render", doc=painted, out="../x.png")["error"]


def test_changes_shows_only_the_users_work(link, painted):
    picture(link, painted)
    assert link.ok("changes", doc=painted) == {"changed": [], "area": None, "before": None, "after": None}
    paint(painted, "left/edge", [200, 200, 10, 10], RED)
    link.ok("krita", doc=painted, calls=[{"on": "layer:left/shade", "do": "move", "args": [5, 0]}])     # the agent
    found = link.ok("changes", doc=painted)
    assert found["changed"] == ["left/edge"] and found["area"] == [180, 180, 50, 50]
    before, after = Image.open(found["before"]), Image.open(found["after"])
    assert before.size == after.size == (50, 50)
    assert before.getpixel((25, 25))[:3] == (255, 255, 255) and after.getpixel((25, 25))[:3] == (255, 0, 0)
    assert link.ok("changes", doc=painted)["changed"] == []


def test_changes_mistake(link):
    assert "not open" in link.error("changes", doc="nothing.kra")["error"]


def press(note=""):
    return in_krita(f"from krita_core import panel\nresult = panel.send({note!r})")


def test_wait_gets_the_note_and_does_not_hold_up_others(link, painted):
    picture(link, painted)
    waiting = link.send("wait", doc=painted, seconds=30)
    other = Link()
    started = time.time()
    assert other.ok("documents")["docs"] and time.time() - started < 2
    assert "waiting" in in_krita("from krita_core import panel\nresult = panel.core.status()")
    paint(painted, "left/edge", [200, 200, 10, 10], RED)
    assert press("make it softer") == "Sent."
    reply = link.read()
    assert reply["id"] == waiting
    assert reply["ok"]["event"] == "sent" and reply["ok"]["note"] == "make it softer"
    assert reply["ok"]["changed"] == ["left/edge"] and os.path.exists(reply["ok"]["after"])
    other.close()


def test_wait_without_the_button(link, painted):
    assert link.ok("wait", doc=painted, seconds=0.2) == {"event": "nothing yet"}
    in_krita("from krita_core import changes\nfor k in changes.first_wait: changes.first_wait[k] = (changes.first_wait[k][0] - 700, changes.first_wait[k][1])")
    assert link.ok("wait", doc=painted, seconds=0.2) == {"event": "still drawing"}
    assert "number" in link.error("wait", doc=painted, seconds="long")["error"]


def test_a_message_waits_for_an_agent(link, painted):
    assert "No agent" in press("later")
    assert link.ok("wait", doc=painted, seconds=5)["note"] == "later"


def test_pause_button_and_panel(link, painted):
    toggle = """
from krita_core import panel
from PyQt5.QtWidgets import QPushButton
panels = [p for p in panel.panels]
assert panels, 'the docker does not exist'
panels[0].pause.click()
result = panel.core.jobs.paused"""
    assert in_krita(toggle) is True
    call = link.send("krita", doc=painted, calls=[{"on": "layer:left/edge", "do": "setOpacity", "args": [9]}])
    other = Link()
    assert other.ok("documents")
    time.sleep(0.3)
    assert in_krita(FIND.format(path=painted) + "result = nodes.find(doc, 'left/edge').opacity()") == 255
    assert in_krita(toggle) is False
    assert link.read() == {"id": call, "ok": {"results": [None]}}
    other.close()


def test_the_shortcut_exists(link):
    assert in_krita("""
from PyQt5.QtWidgets import QAction
action = Krita.instance().action('krita_core_send')
result = action.shortcut().toString()""") == "Ctrl+Alt+Return"


def test_many_sessions_and_rough_messages(link, painted):
    replies = []

    def work(n):
        one = Link()
        for _ in range(5):
            replies.append(one.ask("render", doc=painted, layers=["left"], max_side=50))
        one.close()
    threads = [threading.Thread(target=work, args=(n,)) for n in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(replies) == 20 and all("ok" in r for r in replies)
    for line in (b"\xff\xfe\n", b"{\n", b"[" * 100000 + b"\n", b'"x"\n', b'{"id": "1", "tool": "render", "args": {"doc": NaN}}\n'):
        link.sock.sendall(line)
        assert "error" in link.read()
    gone = Link()
    gone.sock.sendall(b'{"id": "half')
    gone.close()
    gone = Link()
    gone.send("render", doc=painted)
    gone.close()                                                            # leaves before the answer
    assert link.ok("hello")


def test_repeated_id_does_the_work_once(link, painted):
    calls = [{"on": "layer:left/edge", "do": "duplicate"}, {"on": "layer:left", "do": "addChildNode", "args": ["$0", None]}]
    link.send("krita", id="same-" + painted, doc=painted, calls=calls)
    link.send("krita", id="same-" + painted, doc=painted, calls=calls)
    assert link.read() == link.read()
    assert len(link.ok("open", path=painted)["layers"]) == 5


def test_after_a_crash_painting_is_off_until_the_user_turns_it_on(link, painted):
    line = {"doc": painted, "layer": "left/edge", "strokes": [{"points": [[1, 1], [50, 50]]}], "brush": {"name": "b) Basic-1"}}
    in_krita("""
from krita_core import loader
loader.library = loader.reason = None
with open(loader.guard_file(), 'w') as f: f.write('999999')""")
    assert "Turn painting on" in link.error("draw", **line)["error"] and "crashed" in link.ok("hello")["core"]
    assert link.ok("render", doc=painted)                                   # everything else still works
    assert in_krita("""
from krita_core import panel
panel.panels[0].refresh()
seen = not panel.panels[0].turn_on.isHidden()
panel.panels[0].turn_on.click()
panel.panels[0].refresh()
result = [seen, panel.panels[0].turn_on.isHidden()]""") == [True, True]
    assert link.ok("draw", **line)["strokes"] == [0]
