# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_items.py
import hashlib, os, tempfile
from PyQt5.QtGui import QImage, QColor, QPainter, QLinearGradient
tmp=tempfile.mkdtemp(); W,H=1200,800
def raw(l,x=0,y=0,w=W,h=H): return bytes(l.pixelData(x,y,w,h))
def px(l): return hashlib.sha1(raw(l)).hexdigest()[:8]
def at(l,x,y): b=raw(l,x,y,1,1); return (b[2],b[1],b[0],b[3])
def check(what,ok,extra=""): print("ok  " if ok else "FAIL", what, extra)
# Krita ignores ctrl+z while it still refreshes the picture, so wait first.
undo=lambda: (d.waitForDone(), app.action("edit_undo").trigger(), QApplication.processEvents(), d.waitForDone())
square=[[[300,200],[900,200],[900,600],[300,600]]]
fill=lambda **k: dict(dict(kind="fill",contours=square,color="#d06030",opacity=1,soften=0),**k)
d,l=newdoc()
r=paint(d,l,[fill()]); check("fill", at(l,600,400)==(208,96,48,255) and at(l,200,400)[3]==0, (at(l,600,400), r))
paint(d,l,[fill(soften=20)],clear=True); check("soft edge", 90<at(l,300,400)[3]<165 and at(l,600,400)[3]==255 and 0<at(l,290,400)[3]<40 and at(l,270,400)[3]==0, at(l,300,400))
line=stroke([[100+i*2,400,1,0,0,i] for i in range(500)],preset="b) Basic-5 Size",size=40,color="#0000ff")
paint(d,l,[line,fill(),dict(line,color="#00ff00")],clear=True); check("order of items is kept", at(l,600,400)[:3]==(0,255,0) and at(l,600,300)[:3]==(208,96,48))
g=QImage(1000,1000,QImage.Format_ARGB32); g.fill(QColor("#204080")); q=QPainter(g); q.fillRect(0,0,500,1000,QColor("#ffcc00")); q.end(); pic=tmp+"/pic.png"; g.save(pic)
paint(d,l,[dict(kind="image",png=pic,matrix=[.2,0,0,.2,100,100],opacity=1,blend="normal")],clear=True)
check("small picture", at(l,150,200)==(255,204,0,255) and at(l,250,200)==(32,64,128,255) and at(l,310,200)[3]==0, (at(l,150,200),at(l,250,200)))
m=QImage(W,H,QImage.Format_Grayscale8); m.fill(255); q=QPainter(m); q.fillRect(0,0,600,H,QColor(0,0,0)); q.end(); mask=tmp+"/mask.png"; m.save(mask)
paint(d,l,[fill(),line,dict(kind="image",png=pic,matrix=[1,0,0,1,500,-300],opacity=1,blend="normal")],clear=True,inside=mask)
check("mask cuts everything exactly", at(l,599,300)[3]==255 and not any(raw(l,600,0,600,H)))
paint(d,l,[fill()],clear=True); paint(d,l,[dict(line,erase=True)]); check("eraser", at(l,600,400)[3]==0 and at(l,600,300)[3]==255, at(l,600,400))
# only one region
many=[stroke(wave(60,1140,40+i*14,20,300),size=12,seed=i) for i in range(50)]
paint(d,l,many,clear=True); full=raw(l); r2=dict(many[25],color="#c02020"); box=[40,340,1120,110]
new=many[:25]+[r2]+many[26:]; paint(d,l,new,clear=True); want=raw(l); paint(d,l,many,clear=True)
near=[s for s in new if any(box[1]-12<p[1]<box[1]+box[3]+12 for p in s["pens"])]
t=time.time(); paint(d,l,near,clear=True,area=box); t=time.time()-t
check("repainting one region equals repainting all", raw(l)==want and want!=full, f"{len(near)} of 50 strokes, {t:.2f} s")
# snapshots
before=px(l); r=paint(d,l,[fill()]); after=px(l); q=call(lib.core_snapshot,*[*ids(d,l),0,"restore",r["snapshots"][0]]); d.waitForDone()
check("restore a snapshot", px(l)==before!=after, q); undo(); check("ctrl+z after restore", px(l)==after); call(lib.core_snapshot,*ids(d,l),0,"drop",r["snapshots"][0])
check("a dropped snapshot is refused", "error" in call(lib.core_snapshot,*ids(d,l),0,"restore",r["snapshots"][0]))
# two layers together
l2=d.createNode("face","paintlayer"); d.rootNode().addChildNode(l2,None); d.waitForDone(); a,b=px(l),px(l2)
j=[call(lib.core_paint,job(d,x,[fill(color=c)],clear=True))["job"] for x,c in ((l,"#112233"),(l2,"#445566"))]; r=finish(j)
check("two layers in one call", at(l,600,400)[:3]==(17,34,51) and at(l2,600,400)[:3]==(68,85,102)); undo(); check("one ctrl+z for both", (px(l),px(l2))==(a,b))
# failures leave the drawing alone
a=px(l)
for n,bad in (("unknown brush",[fill(),stroke([[1,1,1,0,0,0]],preset="nope")]),("missing picture",[line,dict(kind="image",png="/nope.png",matrix=[1,0,0,1,0,0])]),("no points",[line,stroke([])]),("unknown kind",[dict(kind="cat")])):
    r=paint(d,l,bad); d.waitForDone(); check("refused: "+n, "error" in r and px(l)==a, r)
check("not json", "error" in call(lib.core_paint,"{") and "error" in call(lib.core_place,"[999]"))
# frames keep what is on them
d,l=newdoc(); call(lib.core_frame,*ids(d,l),0,"blank"); call(lib.core_frame,*ids(d,l),12,"blank"); d.setCurrentTime(0); d.waitForDone()
paint(d,l,[fill()],frame=12); paint(d,l,[line],frame=12); f=lambda x,y,t: bytes(l.pixelDataAtTime(x,y,1,1,t))
check("painting twice on a hidden frame", f(600,300,12)[3]==255 and f(150,400,12)[3]==255 and f(600,300,0)[3]==0)
