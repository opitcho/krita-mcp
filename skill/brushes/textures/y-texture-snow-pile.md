# y) Texture Snow Pile

Soft, overlapping lumps with a clear edge.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-snow-pile-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Snow Pile", "size": 110, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[265.6, 457.6, 0.52], [291.0, 435.2, 0.52], [318.7, 416.7, 0.52], [342.9, 395.2, 0.52], [369.9, 375.0, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Snow Pile", "size": 110, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[167.1, 225.2, 0.56], [192.8, 202.4, 0.56], [221.2, 185.1, 0.56], [243.2, 163.8, 0.56], [267.4, 144.6, 0.56]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Snow Pile", "size": 90, "color": "#2c2f45"},
     strokes=[{"points": [[69.3, 610.7, 0.46], [190.0, 588.1, 0.73], [310.5, 612.6, 0.84], [430.1, 632.1, 0.73], [530.6, 603.8, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure does nothing: every stroke is dark. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-snow-pile-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers well, with small open spots. Five layers are solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-snow-pile-mixing.webp)
