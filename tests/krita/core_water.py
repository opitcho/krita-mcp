# SPDX-License-Identifier: GPL-3.0-or-later
# run with: python3 tests/krita/run.py tests/krita/core_water.py <name>
import hashlib
lib.core_water_engine.restype = lib.core_water_dry.restype = ctypes.c_void_p
W, H = 700, 500; B = "w) Watercolour"
print(call(lib.core_water_engine))
def px(l): return hashlib.sha1(bytes(l.pixelData(0, 0, W, H))).hexdigest()[:8]
def check(what, ok, extra=""): print("ok  " if ok else "FAIL", what, extra)
undo = lambda: (d.waitForDone(), app.action("edit_undo").trigger(), QApplication.processEvents(), d.waitForDone())
redo = lambda: (d.waitForDone(), app.action("edit_redo").trigger(), QApplication.processEvents(), d.waitForDone())
def s(x0, y0, x1, y1, size=60, color="#2f5fa8", **k): return dict(stroke([[x0 + (x1 - x0) * i / 100, y0 + (y1 - y0) * i / 100, 1, 0, 0, i * 8] for i in range(101)], preset=B, size=size, color=color, seed=k.pop("seed", 3)), **k)
wash = dict(kind="fill", preset=B, contours=[[[60, 60], [640, 60], [640, 440], [60, 440]]], color="#d9a27c", opacity=1, seed=1, pigment=1)
A = [wash, s(100, 150, 600, 200), dict(kind="wait", steps=90), s(200, 300, 210, 304, 60, "#ffffff", wet=3, pigment=0), s(100, 380, 600, 360, 40, "#c0392b", paint="cadmium red")]
def many(items, clear=True):
    for i, one in enumerate(items):
        q = paint(d, l, [one], clear=clear and i == 0)
        if "error" in q: return q
d, l = newdoc(W, H); t = time.time(); q = paint(d, l, A, clear=True); t = time.time() - t; d.waitForDone(); one = px(l); print(q, "%.2f s, main thread busy at most %.0f ms" % (t, longest * 1000))
paint(d, l, A, clear=True); d.waitForDone(); check("the same again", px(l) == one)
many(A); d.waitForDone(); check("five calls equal one call", px(l) == one)
c = bytes(l.pixelData(80, 90, 40, 30)); m = [sum(c[i + k] * c[i + 3] / 255 + 255 - c[i + 3] for i in range(0, len(c), 4)) / 1200 for k in (2, 1, 0)]; check("the colour is as asked", all(abs(a - b) < 9 for a, b in zip(m, (217, 162, 124))), [round(v) for v in m])
states = []
paint(d, l, A[:1], clear=True); d.waitForDone(); states.append(px(l)); paint(d, l, A[1:3]); d.waitForDone(); states.append(px(l))
undo(); check("ctrl+z", px(l) == states[0]); redo(); check("redo", px(l) == states[1]); paint(d, l, A[3:]); d.waitForDone(); check("after ctrl+z and redo the paint is still wet as before", px(l) == one)
paint(d, l, A[:2] + [dict(kind="dry")] + A[4:], clear=True); d.waitForDone(); dry1 = px(l); check("dry matters", dry1 != one)
paint(d, l, A[:2], clear=True); d.waitForDone(); a = px(l); print("   ", call(lib.core_water_dry, *ids(d, l))); check("drying does not change the picture", px(l) == a); paint(d, l, A[4:]); d.waitForDone(); check("the panel's dry equals the item dry", px(l) == dry1)
paint(d, l, [dict(kind="tilt", x=0, y=15), wash], clear=True); d.waitForDone(); t1 = px(l); paint(d, l, [wash], clear=True); d.waitForDone(); check("tilt matters", px(l) != t1)
e = dict(s(200, 250, 500, 250, 60), erase=True); paint(d, l, [dict(kind="dry"), e]); d.waitForDone(); b = bytes(l.pixelData(350, 250, 1, 1)); check("a clean brush lifts paint", b[3] < 100, b[3])
b = bytes(l.pixelData(20, 20, 1, 1)); check("bare paper is see-through", b[3] == 0)
from PyQt5.QtGui import QImage
import tempfile, os
mask = QImage(W, H, QImage.Format_Grayscale8); mask.fill(255); [mask.setPixel(x, y, 0xff000000) for x in range(0, 350) for y in range(H)]; f = os.path.join(tempfile.mkdtemp(), "m.png"); mask.save(f)
paint(d, l, A, clear=True, inside=f); d.waitForDone(); check("a mask keeps the water in", not any(bytes(l.pixelData(352, 0, W - 352, H))[3::4]) and any(bytes(l.pixelData(300, 100, 40, 40))[3::4]))
d.setModified(False)
