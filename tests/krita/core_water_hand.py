# SPDX-License-Identifier: GPL-3.0-or-later
# Watercolour with a simulated mouse. run with: python3 tests/krita/run.py tests/krita/core_water_hand.py <name>
import hashlib
from PyQt5.QtCore import Qt, QEvent, QPointF
from PyQt5.QtGui import QMouseEvent, QFocusEvent
from PyQt5.QtWidgets import QWidget, QMdiArea
lib.core_water_engine.restype = lib.core_water_dry.restype = ctypes.c_void_p
call(lib.core_water_engine); W, H = 1200, 800
def px(): return hashlib.sha1(bytes(l.pixelData(0, 0, W, H))).hexdigest()[:8]
def check(what, ok, extra=""): print("ok  " if ok else "FAIL", what, extra)
undo = lambda: (d.waitForDone(), app.action("edit_undo").trigger(), QApplication.processEvents(), d.waitForDone())
d, l = newdoc(W, H); d.setActiveNode(l); QApplication.processEvents(); d.waitForDone(); app.action("KritaShape/KisToolBrush").trigger(); QApplication.processEvents()
v = app.activeWindow().activeView(); v.setCurrentBrushPreset(app.resources("preset")["w) Watercolour"]); v.setBrushSize(60)
c = [w for w in app.activeWindow().qwindow().findChild(QMdiArea).activeSubWindow().findChildren(QWidget) if w.metaObject().className() in ("KisOpenGLCanvas2", "KisQPainterCanvas") and w.isVisible()][-1]; w, h = c.width(), c.height()
def ev(t, x, y, b, bs): QApplication.sendEvent(c, QMouseEvent(t, QPointF(x * w, y * h), QPointF(c.mapToGlobal(QPoint(int(x * w), int(y * h)))), b, bs, Qt.NoModifier))
def spin(s):
    t = time.time(); g = 0; last = t
    while time.time() - t < s: QApplication.processEvents(); time.sleep(.002); g = max(g, time.time() - last); last = time.time()
    return g
QApplication.sendEvent(c, QFocusEvent(QEvent.FocusIn)); spin(.3)
def drag(x0, y0, x1, y1, color):
    q = QColor(color); v.setForeGroundColor(ManagedColor.fromQColor(q, v.canvas())); spin(.05); ev(QEvent.MouseMove, x0, y0, Qt.NoButton, Qt.NoButton); ev(QEvent.MouseButtonPress, x0, y0, Qt.LeftButton, Qt.LeftButton); g = 0
    for i in range(41): ev(QEvent.MouseMove, x0 + (x1 - x0) * i / 40, y0 + (y1 - y0) * i / 40, Qt.NoButton, Qt.LeftButton); g = max(g, spin(.012))
    t = time.time(); ev(QEvent.MouseButtonRelease, x1, y1, Qt.LeftButton, Qt.NoButton); spin(.05); d.waitForDone(); return g, time.time() - t
a = px(); g, t = drag(.3, .45, .7, .5, "#2f5fa8"); b = px(); check("a stroke by hand", a != b, "longest pause %.0f ms, ready %.2f s after the pen" % (g * 1000, t))
drag(.5, .35, .5, .65, "#c0392b"); both = px(); undo(); check("ctrl+z takes back one stroke", px() == b); undo(); check("and the first one", px() == a)
drag(.3, .45, .7, .5, "#2f5fa8"); r = call(lib.core_water_dry, *ids(d, l)); check("wet after a stroke by hand", r["was_wet"], r); check("dry after drying", not call(lib.core_water_dry, *ids(d, l))["was_wet"])
q = paint(d, l, [dict(stroke([[300 + i * 3, 400, 1, 0, 0, i] for i in range(100)], preset="w) Watercolour", size=50, color="#3f7a4a"))]); check("an agent goes on", q.get("done"))
d.refreshProjection(); d.exportImage(REPO + "/build/hand.png", InfoObject()); d.setModified(False)
