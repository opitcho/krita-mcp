# SPDX-License-Identifier: GPL-3.0-or-later
# Oil paint by hand, with simulated mouse events. run with: python3 tests/krita/run.py tests/krita/core_oil_hand.py <name>
import hashlib
from PyQt5.QtCore import Qt, QEvent, QPointF
from PyQt5.QtGui import QMouseEvent, QFocusEvent
from PyQt5.QtWidgets import QWidget, QMdiArea
call(lib.core_engines); W,H=1200,800
def raw(l): return bytes(l.pixelData(0,0,W,H))
def px(l): return hashlib.sha1(raw(l)).hexdigest()[:10]
def check(what,ok,extra=""): print("ok  " if ok else "FAIL", what, extra)
def act(name): d.waitForDone(); app.action(name).trigger(); QApplication.processEvents(); d.waitForDone()
def spin(s):
    t=last=time.time(); g=0
    while time.time()-t<s: QApplication.processEvents(); time.sleep(.002); g=max(g,time.time()-last); last=time.time()
    return g
d,l=newdoc(W,H); d.setActiveNode(l); QApplication.processEvents(); d.waitForDone()
app.action("KritaShape/KisToolBrush").trigger(); v=app.activeWindow().activeView()
v.setCurrentBrushPreset(app.resources("preset")["o) Oil"]); v.setBrushSize(60); v.setForeGroundColor(ManagedColor.fromQColor(QColor("#24508c"),v.canvas())); QApplication.processEvents()
win=app.activeWindow().qwindow().findChild(QMdiArea).activeSubWindow(); canvas=[w for w in win.findChildren(QWidget) if w.metaObject().className() in ("KisOpenGLCanvas2","KisQPainterCanvas") and w.isVisible()][-1]; cw,ch=canvas.width(),canvas.height()
def ev(t,x,y,b,bs): e=QMouseEvent(t,QPointF(x,y),QPointF(canvas.mapToGlobal(QPoint(int(x),int(y)))),b,bs,Qt.NoModifier); QApplication.sendEvent(canvas,e)
QApplication.sendEvent(canvas,QFocusEvent(QEvent.FocusIn)); spin(.3)
def hand(y,color,x0=.2,x1=.8,n=150,wave=.08):
    global shown
    v.setForeGroundColor(ManagedColor.fromQColor(QColor(color),v.canvas())); QApplication.processEvents(); shown=[]; slow=0
    ev(QEvent.MouseMove,cw*x0,ch*y,Qt.NoButton,Qt.NoButton); ev(QEvent.MouseButtonPress,cw*x0,ch*y,Qt.LeftButton,Qt.LeftButton)
    for i in range(1,n+1):
        ev(QEvent.MouseMove,cw*(x0+(x1-x0)*i/n),ch*(y+wave*math.sin(i*.06)),Qt.NoButton,Qt.LeftButton); slow=max(slow,spin(.008))
        if i%50==0: shown.append(px(l))
    ev(QEvent.MouseButtonRelease,cw*x1,ch*y,Qt.LeftButton,Qt.NoButton); spin(.3); d.waitForDone(); return slow
empty=px(l); slow=hand(.4,"#24508c"); a=px(l); check("a stroke by hand", a!=empty, "longest pause %.0f ms"%(slow*1000)); check("it follows the pen", len(set(shown))==3 and a not in shown[:2])
hand(.5,"#d8b04a",wave=-.1); b=px(l); check("a second stroke on wet paint", b!=a)
act("edit_undo"); check("ctrl+z takes back the stroke", px(l)==a); act("edit_redo"); check("redo", px(l)==b)
one=stroke([[600+i*3,120,.8,0,0,i] for i in range(100)],preset="o) Oil",size=50,color="#b0492f"); keep=bytes(l.pixelData(200,250,800,350)); paint(d,l,[one]); d.waitForDone()
check("an agent paints on the same layer", px(l)!=b and bytes(l.pixelData(200,250,800,350))==keep)
now=raw(l); r=call(lib.core_look,ids(d,l)[0],json.dumps(dict(relief=0))); d.waitForDone(); flat=raw(l)
n=sum(now[i]!=flat[i] for i in range((400*W)*4,(500*W)*4,4)); check("the paint by hand has thickness", n>2000, "%d pixels change without relief"%n)
act("edit_undo"); check("ctrl+z after changing the light", raw(l)==now)
d.refreshProjection(); d.exportImage("/tmp/krita-core-hand.png",InfoObject()); print("fine")
