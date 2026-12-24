# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_speed.py
import random
random.seed(1); d,l=newdoc(2400,1600)
def sketch(n,L=160,size=9,preset="c) Pencil-3 Large 4B"):
    out=[]
    for i in range(n):
        x,y,a=random.uniform(200,2200),random.uniform(200,1400),random.uniform(0,6.28); m=int(L/2)
        out.append(stroke([[x+math.cos(a)*L*k/m,y+math.sin(a)*L*k/m,.2+.7*math.sin(math.pi*k/m),0,0,k*8] for k in range(m+1)],size=size,seed=i,preset=preset))
    return out
for name,n,L,s in (("c) Pencil-3 Large 4B",300,160,9),("c) Pencil-3 Large 4B",300,400,30),("m) RGBA 02 Thickpaint",300,160,60),("i) Wet Paint",100,160,60)):
    it=sketch(n,L,s,name); t=time.time(); r=call(lib.core_paint, job(d,l,it)); t1=time.time()-t
    while not call(lib.core_place,r["job"]).get("done"): QApplication.processEvents(); time.sleep(.003)
    print(f"1.7 {n} x {name}, {L}px, size {s}: {time.time()-t:.2f} s (main thread busy {t1*1000:.0f} ms to start)")
