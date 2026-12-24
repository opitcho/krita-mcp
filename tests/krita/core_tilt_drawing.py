# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_tilt_drawing.py
import hashlib
from PyQt5.QtCore import Qt, QEvent, QPointF, QTimer
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtWidgets import QWidget, QOpenGLWidget
px = lambda l,w=1200,h=800: hashlib.sha1(bytes(l.pixelData(0,0,w,h))).hexdigest()[:8]
undo = lambda: (app.action("edit_undo").trigger(), QApplication.processEvents(), d.waitForDone())
names=[n for n in app.resources("preset") if "ilt" in n]; print("tilt brushes:", names[:6])
d,l=newdoc(); P=names[0] if names else "c) Pencil-3 Large 4B"; out=[]
for tx,ty in ((0,0),(60,0),(0,60)):
    paint(d,l,[stroke(wave(100,1100,400,40,200,tx=lambda u:tx,ty=lambda u:ty),preset=P,size=60)],clear=True); out.append(px(l))
print("1.2 tilt changes the mark:", len(set(out))==3, out)
# 1.4 someone is drawing
d,l=newdoc(); d.setActiveNode(l); QApplication.processEvents(); d.waitForDone()
app.action("KritaShape/KisToolBrush").trigger(); QApplication.processEvents()
from PyQt5.QtWidgets import QMdiArea
v=app.activeWindow().activeView(); v.setCurrentBrushPreset(app.resources("preset")["b) Basic-5 Size"]); v.setBrushSize(30); QApplication.processEvents()
win=app.activeWindow().qwindow().findChild(QMdiArea).activeSubWindow(); c=[w for w in win.findChildren(QWidget) if w.metaObject().className() in ("KisOpenGLCanvas2","KisQPainterCanvas") and w.isVisible()]
print("canvas:", [(w.metaObject().className(), w.width(), w.height()) for w in c][:3])
canvas=[w for w in c][-1]; W,H=canvas.width(),canvas.height()
def ev(t,x,y,b,bs): e=QMouseEvent(t,QPointF(x,y),QPointF(canvas.mapToGlobal(QPoint(int(x),int(y)))),b,bs,Qt.NoModifier); QApplication.sendEvent(canvas,e)
def spin(s):
    t=time.time(); g=0; last=t
    while time.time()-t<s: QApplication.processEvents(); time.sleep(.002); g=max(g,time.time()-last); last=time.time()
    return g
# Krita ignores the mouse in a window that never had focus, and a test Krita starts in the background.
from PyQt5.QtGui import QFocusEvent
QApplication.sendEvent(canvas,QFocusEvent(QEvent.FocusIn)); spin(.3)
start=px(l); ev(QEvent.MouseMove,W*.3,H*.5,Qt.NoButton,Qt.NoButton); ev(QEvent.MouseButtonPress,W*.3,H*.5,Qt.LeftButton,Qt.LeftButton)
for i in range(20): ev(QEvent.MouseMove,W*(.3+.01*i),H*.5,Qt.NoButton,Qt.LeftButton); spin(.01)
busy = not d.tryBarrierLock()
if not busy: d.unlock()
print("1.4 the user's stroke is open:", busy)
r=call(lib.core_paint, job(d,l,[stroke(wave(100,1100,150,30,200),color="#b03020")])); seen=[]
t=time.time(); g=0
while time.time()-t<2: seen.append(json.dumps(call(lib.core_place,json.dumps([r["job"]])))); g=max(g,spin(.03))
print("    while the button is down, agent's answers:", sorted(set(seen)), "| longest pause %.0f ms"%(g*1000))
for i in range(20): ev(QEvent.MouseMove,W*(.5+.01*i),H*.5,Qt.NoButton,Qt.LeftButton); spin(.005)
ev(QEvent.MouseButtonRelease,W*.7,H*.5,Qt.LeftButton,Qt.NoButton); spin(.5); d.waitForDone(); mine=px(l)
seen=[]; t=time.time()
while time.time()-t<8:
    q=call(lib.core_place,json.dumps([r["job"]])); seen.append(json.dumps(q)); spin(.02)
    if q.get("done") or "error" in q: break
d.waitForDone(); both=px(l); print("    after release:", list(dict.fromkeys(seen)), "| user painted:", mine!=start, "| agent placed:", both!=mine)
undo(); print("    undo 1 removes the agent's stroke:", px(l)==mine); undo(); print("    undo 2 removes the user's stroke:", px(l)==start)
