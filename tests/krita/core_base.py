# SPDX-License-Identifier: GPL-3.0-or-later
# Helpers for core tests. REPO is set by run.py. Runs inside a test Krita.
import ctypes, json, math, time
from krita import *
from PyQt5.QtGui import QColor
from PyQt5.QtCore import QPoint
from PyQt5.QtWidgets import QApplication
lib = ctypes.CDLL(REPO + "/build/lib/libkrita_core.dylib")
for f in ("core_paint","core_place","core_cancel","core_info","core_frame","core_snapshot","core_engines","core_look","core_store_paint","core_brush","core_presets"): getattr(lib,f).restype = ctypes.c_void_p
lib.core_free.argtypes=[ctypes.c_void_p]
def call(fn,*a):
    p = fn(*[x.encode() if isinstance(x,str) else x for x in a]); t = ctypes.string_at(p).decode(); lib.core_free(p); return json.loads(t)
app = Krita.instance(); app.setBatchmode(True)
def newdoc(w=1200,h=800):
    d = app.createDocument(w,h,"t","RGBA","U8","",120.0); d.setBatchmode(True); app.activeWindow().addView(d)
    bg = d.createNode("bg","paintlayer"); d.rootNode().addChildNode(bg,None); bg.setPixelData(bytes([240,246,250,255])*(w*h),0,0,w,h)
    l = d.createNode("edge","paintlayer"); d.rootNode().addChildNode(l,None); d.refreshProjection(); d.waitForDone(); return d,l
def stroke(pts, preset="c) Pencil-3 Large 4B", size=30, color="#2b2b2b", seed=1, opacity=1, erase=False):
    return dict(kind="stroke",preset=preset,size=size,color=color,opacity=opacity,erase=erase,seed=seed,pens=pts)
def ids(d,l): return d.rootNode().uniqueId().toString(), l.uniqueId().toString()
def job(d,l,items,frame=0,clear=False,inside=None,area=None):
    return json.dumps(dict(doc=d.rootNode().uniqueId().toString(),layer=l.uniqueId().toString(),frame=frame,clear=clear,inside=inside,area=area,items=items))
longest = 0      # the longest time one call kept the main thread busy
def finish(jobs, seconds=40):
    global longest
    end=time.time()+seconds
    while time.time()<end:
        t=time.time(); q = call(lib.core_place, json.dumps(jobs)); longest=max(longest,time.time()-t)
        if q.get("done") or "error" in q: return q
        QApplication.processEvents(); time.sleep(.003)
    return {"error":"timeout"}
def paint(d,l,items,**k):
    r = call(lib.core_paint, job(d,l,items,**k))
    return r if "error" in r else finish([r["job"]])
def wave(x0,x1,y,amp,n,p=lambda u:.15+.85*math.sin(math.pi*u),tx=lambda u:0,ty=lambda u:0):
    return [[x0+(x1-x0)*i/n, y+amp*math.sin(6.28*i/n), p(i/n), tx(i/n), ty(i/n), i*8] for i in range(n+1)]
