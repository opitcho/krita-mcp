# SPDX-License-Identifier: GPL-3.0-or-later
# Runs inside a test Krita. Set OUT (folder) first. The oil engine by agent and by hand.
import hashlib
from PyQt5.QtCore import Qt, QEvent, QPointF
from PyQt5.QtGui import QMouseEvent, QFocusEvent
from PyQt5.QtWidgets import QWidget, QMdiArea
W,H=1200,700; NAME="Oil paint experiment"; px=lambda l: hashlib.sha1(bytes(l.pixelData(0,0,W,H))).hexdigest()[:8]
print(call(lib.core_oil_engine)); print("Krita lists the brush:", NAME in app.resources("preset"))
fall=lambda u: .8 if u<.6 else .8-.7*((u-.6)/.4)**1.3
A=stroke(wave(100,1100,200,60,250,p=fall),preset=NAME,size=120,color="#f3b70c",seed=3); B=stroke([[300+i*2,80+i*1.2,fall(i/220),0,0,i*8] for i in range(221)],preset=NAME,size=90,color="#1a2a9c",seed=4)
d,l=newdoc(W,H); t=time.time(); r=paint(d,l,[A,B]); print("by core_paint:", r, f"{(time.time()-t)/2:.2f} s per stroke"); one=px(l); d.waitForDone()
paint(d,l,[A,B],clear=True); print("the same strokes again give the same pixels:", px(l)==one)
q=call(lib.core_brush,json.dumps(dict(name="oil wet",base=NAME,settings={"Oil/mix":1.0,"Oil/load":1.4}))); print("core_brush:", {k:q.get(k) for k in ("name","changed","error")})
if "name" in q: r=paint(d,l,[dict(B,preset=q["name"],pens=[[x+350,y+300,*rest] for x,y,*rest in B["pens"]]), dict(A,preset=q["name"],pens=[[x,y+330,*rest] for x,y,*rest in A["pens"]],color="#b8452a")]); print(r)
d.waitForDone(); d.setActiveNode(l); app.action("KritaShape/KisToolBrush").trigger(); v=app.activeWindow().activeView(); v.setCurrentBrushPreset(app.resources("preset")[NAME]); v.setForeGroundColor(ManagedColor.fromQColor(QColor("#2a7a4a"),v.canvas())); v.setBrushSize(70); QApplication.processEvents()
win=app.activeWindow().qwindow().findChild(QMdiArea).activeSubWindow(); c=[w for w in win.findChildren(QWidget) if w.metaObject().className() in ("KisOpenGLCanvas2","KisQPainterCanvas") and w.isVisible()][-1]; w,h=c.width(),c.height()
def spin(s):
    t=time.time()
    while time.time()-t<s: QApplication.processEvents(); time.sleep(.002)
def ev(t,x,y,b,bs): QApplication.sendEvent(c,QMouseEvent(t,QPointF(x,y),QPointF(c.mapToGlobal(QPoint(int(x),int(y)))),b,bs,Qt.NoModifier))
QApplication.sendEvent(c,QFocusEvent(QEvent.FocusIn)); spin(.3); before=px(l); ev(QEvent.MouseMove,w*.3,h*.5,Qt.NoButton,Qt.NoButton); ev(QEvent.MouseButtonPress,w*.3,h*.5,Qt.LeftButton,Qt.LeftButton)
for i in range(60): ev(QEvent.MouseMove,w*(.3+.007*i),h*(.5+.08*math.sin(i/8)),Qt.NoButton,Qt.LeftButton); spin(.01)
ev(QEvent.MouseButtonRelease,w*.72,h*.5,Qt.LeftButton,Qt.NoButton); spin(.5); d.waitForDone(); mine=px(l); print("by hand:", mine!=before)
d.refreshProjection(); d.exportImage(OUT+"/krita-engine.png",InfoObject()); app.action("edit_undo").trigger(); spin(.3); d.waitForDone(); print("ctrl+z after painting by hand:", px(l)==before)
