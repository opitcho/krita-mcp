# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_undo_repaint.py
import hashlib
px = lambda l,w=1200,h=800: hashlib.sha1(bytes(l.pixelData(0,0,w,h))).hexdigest()[:10]
undo = lambda: (app.action("edit_undo").trigger(), QApplication.processEvents(), d.waitForDone())
redo = lambda: (app.action("edit_redo").trigger(), QApplication.processEvents(), d.waitForDone())
many = lambda n,s0=0: [stroke(wave(60,1140,60+i*(700/n),20,120),size=12,seed=100+s0+i) for i in range(n)]
# 1.3 one step for undo
d,l = newdoc(); a=px(l); paint(d,l,many(10)); b=px(l); undo(); c=px(l); redo(); e=px(l)
print("1.3 one undo step:", a==c, "| redo:", b==e, "| painted:", a!=b)
paint(d,l,many(3,50)); b2=px(l); undo(); print("    second call undone alone:", px(l)==b, "| then first:", (undo(), px(l)==a)[1])
# 1.5 identical repaint
r=[]
for k in range(3):
    paint(d,l,many(50),clear=True); r.append(px(l))
print("1.5 same 50 strokes identical:", len(set(r))==1, r); paint(d,l,many(50,7),clear=True); print("    other seeds differ:", px(l)!=r[0])
