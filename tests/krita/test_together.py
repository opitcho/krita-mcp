# SPDX-License-Identifier: MIT
"""The user and an agent at the same time: a stroke, a dialog, a closed drawing, and how long Krita is held up."""
import time

from conftest import FIND, Link, in_krita, paint

MOUSE = """
from PyQt5.QtCore import QEvent, QPointF, Qt
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtWidgets import QApplication, QWidget
window = Krita.instance().activeWindow().qwindow()
canvas = [w for w in window.findChildren(QWidget)
          if w.metaObject().className() in ("KisOpenGLCanvas2", "KisQPainterCanvas") and w.isVisible()][-1]
def mouse(kind, x, y, button, buttons):
    point = QPointF(canvas.width() * x, canvas.height() * y)
    QApplication.sendEvent(canvas, QMouseEvent(kind, point, QPointF(canvas.mapToGlobal(point.toPoint())), button, buttons, Qt.NoModifier))
"""


def press_mouse(path):
    in_krita(FIND.format(path=path) + "doc.setActiveNode(nodes.find(doc, 'left/edge')); doc.waitForDone()")
    in_krita("Krita.instance().action('KritaShape/KisToolBrush').trigger()")
    time.sleep(0.3)
    return in_krita(FIND.format(path=path) + MOUSE + """
mouse(QEvent.MouseMove, .4, .5, Qt.NoButton, Qt.NoButton)
mouse(QEvent.MouseButtonPress, .4, .5, Qt.LeftButton, Qt.LeftButton)
for i in range(10): mouse(QEvent.MouseMove, .4 + .01 * i, .5, Qt.NoButton, Qt.LeftButton)
result = not doc.tryBarrierLock()
if not result: doc.unlock()
""")


def release_mouse():
    in_krita(MOUSE + "mouse(QEvent.MouseButtonRelease, .5, .5, Qt.LeftButton, Qt.NoButton)")


def test_a_request_waits_until_the_users_stroke_ends(link, doc):
    assert press_mouse(doc), "the simulated stroke did not start"
    call = link.send("krita", doc=doc, calls=[{"on": "layer:left/shade", "do": "setOpacity", "args": [7]}])
    time.sleep(0.5)
    opacity = FIND.format(path=doc) + "result = nodes.find(doc, 'left/shade').opacity()"
    assert in_krita(opacity) == 255
    release_mouse()
    assert link.read() == {"id": call, "ok": {"results": [None]}} and in_krita(opacity) == 7


def test_a_dialog_is_named(link, doc):
    in_krita("""
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QDialog
from krita_core import jobs
jobs.ANSWER_WITHIN = 2
def show():
    dialog = QDialog(); dialog.setWindowTitle('Test question')
    QTimer.singleShot(4000, dialog.reject)
    dialog.exec()
QTimer.singleShot(0, show)""")
    time.sleep(0.3)
    try:
        assert "Test question" in link.error("render", doc=doc)["error"]
        time.sleep(3.5)
        assert link.ok("render", doc=doc)
    finally:
        in_krita("from krita_core import jobs\njobs.ANSWER_WITHIN = 45")


def test_the_user_closes_the_drawing_while_the_agent_waits(link):
    path = link.ok("open", path="closing.kra", width=50, height=50)["doc"]
    link.send("wait", doc=path, seconds=20)
    time.sleep(0.4)
    in_krita(FIND.format(path=path) + "doc.setModified(False); doc.close()")
    assert "closed" in link.read()["error"]


def test_krita_is_held_up_only_shortly(link):
    """The longest slice for a drawing of 2400 x 1600 with 11 layers."""
    path = link.ok("open", path="large.kra", width=2400, height=1600)["doc"]
    link.ok("krita", doc=path, calls=[c for n in range(10) for c in (
        {"on": "doc", "do": "createNode", "args": [f"part {n}", "paintlayer"]},
        {"on": "layer:/", "do": "addChildNode", "args": [f"${2 * n}", None]})])
    for n in range(10):
        paint(path, f"part {n}", [0, 0, 2400, 1600], "%02x4080ff" % (n * 20))
    in_krita("""
import time
from krita_core import panel
jobs = panel.core.jobs
slices = []
def timed(real=type(jobs).step):
    begin = time.perf_counter(); real(jobs); slices.append(time.perf_counter() - begin)
jobs.step = timed""")
    longest = {}
    for name, tool, args in (("render", "render", {}), ("small", "render", {"max_side": 800}), ("layers", "render", {"layers": ["part 3"]}),
                             ("changes", "changes", {}), ("strokes", "strokes", {"layer": "part 3"}), ("save", "save", {})):
        begin = time.time()
        link.ok(tool, doc=path, **args)
        longest[name] = (round(in_krita("result = max(slices); slices.clear()") * 1000), round((time.time() - begin) * 1000))
    in_krita("del jobs.step")
    in_krita(FIND.format(path=path) + "doc.waitForDone(); doc.setModified(False)")
    time.sleep(0.4)
    in_krita(FIND.format(path=path) + "doc.close()")
    print("longest slice and whole call in ms:", longest)
    assert longest["changes"][0] < 300


def test_an_agent_that_leaves_before_its_answer_does_not_end_krita(link, doc):
    """Writing to a closed socket raises SIGPIPE, which would end the whole program."""
    assert "BrokenPipe" in in_krita("""
import socket
from krita_core import listen
ours, theirs = socket.socketpair(socket.AF_UNIX)
one = listen.Session(ours)
theirs.close()
try: one.conn.sendall(b'x'); result = 'sent'
except OSError as err: result = repr(err)""")
    for _ in range(30):
        gone = Link()
        for _ in range(3):
            gone.send("documents")
        gone.close()
    time.sleep(0.5)
    assert link.ok("hello")
