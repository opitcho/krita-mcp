# SPDX-License-Identifier: GPL-3.0-or-later
# Oil paint in the C++ library. run with: python3 tests/krita/run.py tests/krita/core_oil_mixed.py <name>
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
# masks, erase, opacity, other things on the same layer
m=QImage(W,H,QImage.Format_Grayscale8); m.fill(255); p=QPainter(m); p.fillRect(0,0,450,H,QColor(0,0,0)); p.end(); mask=tmp+"/m.png"; m.save(mask)
d,l=newdoc(W,H); paint(d,l,s,inside=mask); d.waitForDone(); b=raw(l); check("inside keeps paint in the shape", all(b[(y*W+x)*4+3]<130 for y in range(0,H,7) for x in (452,455,460)) and not any(b[(y*W+x)*4+3] for y in range(0,H,7) for x in range(480,W,9)))
d,l=newdoc(W,H); paint(d,l,s); d.waitForDone(); full=raw(l); paint(d,l,[dict(dab(450,300,500,0,60,"#000000",5),erase=True)]); d.waitForDone(); b=raw(l); check("erase", b[(300*W+400)*4+3]<30 and full[(300*W+400)*4+3]>200, (full[(300*W+400)*4+3],b[(300*W+400)*4+3]))
before=raw(l); r=paint(d,l,[dict(s[0],opacity=.5)]); d.waitForDone(); check("a thin film", r.get("done") and raw(l)!=before)
fill=dict(kind="fill",contours=[[[300,200],[600,200],[600,400],[300,400]]],color="#8a2be2",opacity=1,soften=0)
d,l=newdoc(W,H); r=paint(d,l,s[:30]+[fill]+s[30:]); d.waitForDone(); one=raw(l); d,l=newdoc(W,H); paint(d,l,s[:30]); d.waitForDone(); paint(d,l,[fill]); d.waitForDone(); paint(d,l,s[30:]); d.waitForDone()
a,b=raw(l),one; check("a fill between strokes, in one call or three", a==b, "" if a==b else "%d bytes differ, at most %d"%(sum(x!=y for x,y in zip(a,b)),max(abs(x-y) for x,y in zip(a,b))))
# memory
before=call(lib.core_store_paint,ids(d,l)[0])["megabytes"]
d,l=newdoc(W,H)
for i in range(30): paint(d,l,s[i:i+1]); d.waitForDone()
check("memory", True, "%.0f MB before, %.0f MB after 30 more calls"%(before,call(lib.core_store_paint,ids(d,l)[0])["megabytes"]))
