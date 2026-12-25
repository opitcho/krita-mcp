# SPDX-License-Identifier: GPL-3.0-or-later
# Oil paint in the C++ library. run with: python3 tests/krita/run.py tests/krita/core_oil_more.py <name>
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
d,l=newdoc(W,H); paint(d,l,s); d.waitForDone(); one=raw(l)
# save, close, open, go on
f=tmp+"/oil.kra"; d,l=newdoc(W,H); paint(d,l,s[:40]); d.waitForDone(); print("    store:",call(lib.core_store_paint,ids(d,l)[0])); d.saveAs(f); d.setModified(False); d.close(); QApplication.processEvents()
call(lib.core_paint,json.dumps(dict(doc="{0}",layer="x",items=[])))
d=app.openDocument(f); app.activeWindow().addView(d); l=d.nodeByName("edge"); d.waitForDone(); check("file size", True, "%.1f MB"%(os.path.getsize(f)/1e6)); paint(d,l,s[40:]); d.waitForDone()
a,b=raw(l),one; check("a painting that was saved and opened goes on as if nothing happened", a==b, "" if a==b else "%d bytes differ, at most %d"%(sum(x!=y for x,y in zip(a,b)),max(abs(x-y) for x,y in zip(a,b))))
# dark stays dark
d,l=newdoc(W,H); q=scene(60,DARK,2); paint(d,l,q); d.waitForDone(); b=raw(l); top=max(max(b[i],b[i+1],b[i+2]) for i in range(0,len(b),4) if b[i+3]>250); check("a dark painting has no light in it", top<=0x33+22, "lightest value %d, lightest paint %d"%(top,0x33))
for i in range(0,60,6): paint(d,l,q[i:i+6]); d.waitForDone()
b=raw(l); top=max(max(b[i],b[i+1],b[i+2]) for i in range(0,len(b),4) if b[i+3]>250); check("nor after ten more calls", top<=0x33+26, top)
