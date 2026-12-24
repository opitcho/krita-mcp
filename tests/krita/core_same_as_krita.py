# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_same_as_krita.py
# 1. The hidden copy against Krita's own Node.paintLine on the real layer. 2. Dense against sparse points.
import os
W,H=1200,800
def raw(l): return bytes(l.pixelData(0,0,W,H))
def diff(a,b):      # share of touched pixels, and mean difference where either has paint
    n=s=0
    for i in range(3,len(a),4*7):
        if a[i] or b[i]: n+=1; s+=abs(a[i]-b[i])
    return n, (s/n if n else 0)
import tempfile; OUT=tempfile.mkdtemp()
view=app.activeWindow().activeView
NAMES=("b) Basic-5 Size","c) Pencil-3 Large 4B","m) RGBA 02 Thickpaint","m) RGBA 04 Impasto","i) Wet Paint","k) Blender Basic")
dd,_=newdoc(); all_names=app.resources("preset")
for name in NAMES:
    if name not in all_names: print("not installed:",name); continue
    res=[]
    for way in ("core","krita"):
        d,l=newdoc(); under=[stroke(wave(100,1100,300,0,100,p=lambda u:1),preset="b) Basic-5 Size",size=160,color="#e0b020")]
        paint(d,l,under); d.waitForDone()
        if way=="core": paint(d,l,[stroke([[200,150,1,0,0,0],[1000,600,1,0,0,800]],preset=name,size=60,color="#2040a0")])
        else:
            d.setActiveNode(l); v=view(); v.setCurrentBrushPreset(all_names[name]); v.setBrushSize(60)
            v.setForeGroundColor(ManagedColor.fromQColor(QColor("#2040a0"),v.canvas())); QApplication.processEvents()
            l.paintLine(QPoint(200,150),QPoint(1000,600),1.0,1.0); 
        d.waitForDone(); res.append(raw(l)); d.refreshProjection(); d.exportImage(f"{OUT}/same-{NAMES.index(name)}-{way}.png",InfoObject()); d.setModified(False); d.close()
    n,m=diff(*res); print(f"{name}: identical {res[0]==res[1]}, mean alpha difference {m:.1f} of 255 over {n} samples")
for name in NAMES[:4]:
    res=[]
    for step in (1,2,4,12,40):
        d,l=newdoc(); pts=[[100+x,400+150*math.sin(x/160),.5+.5*math.sin(x/90),0,0,x] for x in range(0,1001,step)]
        paint(d,l,[stroke(pts,preset=name,size=40,color="#202020")]); d.waitForDone(); res.append(raw(l)); d.setModified(False); d.close()
    print(f"{name}: points every 1 px against every 2, 4, 12, 40 px:", [round(diff(res[0],r)[1],1) for r in res[1:]])
