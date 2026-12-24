# SPDX-License-Identifier: GPL-3.0-or-later
# Opacity 0.3 must give less paint than 1 with every kind of brush. run with: python3 tests/krita/run.py tests/krita/core_opacity.py
def paint_on(l): return sum(bytes(l.pixelData(0,300,1200,200))[3::4])
for n in ("c) Pencil-3 Large 4B","c) Pencil-2","b) Basic-5 Size","c) Pencil 2b (mypaint)","i) Wet Paint","j) WaterC Basic Round-Grain","m) RGBA 02 Thickpaint"):
    d,l=newdoc(); r=[]
    for o in (1,.3): paint(d,l,[stroke(wave(100,1100,400,10,200,p=lambda u:.6),preset=n,size=20,opacity=o)],clear=True); d.waitForDone(); r.append(paint_on(l))
    print("ok  " if 0<r[1]<r[0]*.6 else "FAIL", n, r)
