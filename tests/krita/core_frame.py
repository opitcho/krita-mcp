# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_frame.py
import hashlib
px = lambda l,t,w=1200,h=800: hashlib.sha1(bytes(l.pixelDataAtTime(0,0,w,h,t))).hexdigest()[:8]
undo = lambda: (app.action("edit_undo").trigger(), QApplication.processEvents(), d.waitForDone())
d,l = newdoc(); ids=(d.rootNode().uniqueId().toString(), l.uniqueId().toString())
paint(d,l,[stroke(wave(100,1100,200,40,200))]); d.setCurrentTime(0)
print(call(lib.core_frame,*ids,12,"blank"), call(lib.core_frame,*ids,24,"copy")); d.waitForDone()
A=[px(l,t) for t in (0,5,12,20,24)]; d.setCurrentTime(0); d.waitForDone()
r=paint(d,l,[stroke(wave(100,1100,600,40,200),color="#b03020",seed=4)],frame=12); d.waitForDone()
B=[px(l,t) for t in (0,5,12,20,24)]
print("1.6 looking at frame", d.currentTime(), "| only frame 12 changed:", [a!=b for a,b in zip(A,B)]==[False,False,True,False,False], [a!=b for a,b in zip(A,B)], r)
undo(); C=[px(l,t) for t in (0,5,12,20,24)]; print("    undo while looking at frame 0:", C==A)
