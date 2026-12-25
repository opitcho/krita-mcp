# SPDX-License-Identifier: GPL-3.0-or-later
# Oil paint in the C++ library. run with: python3 tests/krita/run.py tests/krita/core_oil_paint.py <name>
import hashlib, os, random, tempfile
from PyQt5.QtGui import QImage, QPainter, QColor
call(lib.core_engines); OIL="o) Oil"; tmp=tempfile.mkdtemp(); W,H=900,600
def raw(l): return bytes(l.pixelData(0,0,W,H))
def px(l): return hashlib.sha1(raw(l)).hexdigest()[:10]
def check(what,ok,extra=""): print("ok  " if ok else "FAIL", what, extra)
def act(name): d.waitForDone(); app.action(name).trigger(); QApplication.processEvents(); d.waitForDone()
def dab(x,y,L,a,size,color,seed,load=1): n=max(4,int(L/2)); return stroke([[x+L*(i/n-.5)*math.cos(a),y+L*(i/n-.5)*math.sin(a),.8 if i<.65*n else .8*(1.6-i/n),0,0,i*8] for i in range(n+1)],preset=OIL,size=size,color=color,seed=seed)
def scene(n,colors,seed=1):
    r=random.Random(seed); return [dab(r.uniform(60,840),r.uniform(60,540),r.uniform(80,240),r.uniform(0,6.3),r.uniform(18,60),r.choice(colors),i+1) for i in range(n)]
BRIGHT=["#d8b04a","#4d6b38","#b0492f","#5f7fae","#e9dcc0"]; DARK=["#0d1128","#141a33","#1a1410","#0c2018","#241a30"]
s=scene(60,BRIGHT)
d,l=newdoc(W,H); t=time.time(); r=paint(d,l,s); d.waitForDone(); one=raw(l); print("60 strokes %.2f s"%(time.time()-t), r.get("error",""))
d.refreshProjection(); d.exportImage("/tmp/oil-test.png",InfoObject()) if 0 else None
paint(d,l,s,clear=True); d.waitForDone(); check("the same strokes again give the same pixels", raw(l)==one)
d2,l2=newdoc(W,H)
for i in range(0,60,7): paint(d2,l2,s[i:i+7]); d2.waitForDone()
a,b=raw(l2),one; check("nine calls give the same pixels as one call", a==b, "" if a==b else "%d bytes differ, at most %d"%(sum(x!=y for x,y in zip(a,b)),max(abs(x-y) for x,y in zip(a,b))))
check("busy at most", longest<.05, "%.0f ms"%(longest*1000))
# undo and redo, then going on
d,l=newdoc(W,H); states=[px(l)]
for i in range(0,60,20): paint(d,l,s[i:i+20]); d.waitForDone(); states.append(px(l))
act("edit_undo"); check("ctrl+z", px(l)==states[2]); paint(d,l,s[40:]); d.waitForDone(); check("painting on after ctrl+z gives the same picture", px(l)==states[3])
act("edit_undo"); act("edit_undo"); act("edit_redo"); check("redo", px(l)==states[2]); paint(d,l,s[40:]); d.waitForDone(); check("painting on after redo", px(l)==states[3])
r=paint(d,l,s[:3]); d.waitForDone(); call(lib.core_snapshot,*ids(d,l),0,"restore",r["snapshots"][0]); d.waitForDone(); check("tool undo", px(l)==states[3])
