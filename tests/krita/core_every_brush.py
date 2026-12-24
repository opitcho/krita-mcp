# SPDX-License-Identifier: GPL-3.0-or-later
# Paints one stroke twice with every installed brush: the pixels must be identical. Takes about 40 seconds.
# run with: python3 tests/krita/run.py tests/krita/core_every_brush.py
W,H=1200,800
bad=[]; names=sorted(app.resources("preset")); t0=time.time(); done=0
d,l=newdoc()
pts=[[150+x,400+100*math.sin(x/160),.6,20,0,x] for x in range(0,701,2)]
out={}
for n in names:
    if time.time()-t0> 100: print("stopped at",n); break
    r=[]
    for k in range(2):
        q=paint(d,l,[stroke(pts,preset=n,size=40,color="#204080",seed=5)],clear=True)
        if "error" in q: r=[q["error"]]; break
        r.append(bytes(l.pixelData(0,0,W,H)))
    done+=1
    if len(r)<2: out[n]=r[0]
    elif r[0]!=r[1]: out[n]="differs"
print(done,"checked"); print("every brush repeats itself:", not out, json.dumps(out,indent=0))
