# t) Shapes Square

Scatters see-through rectangles that follow the stroke.

![Three rows of silhouettes in mist, with this brush](t-shapes-square-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="far", brush={"name": "t) Shapes Square", "size": 50, "color": "#a9b9c6"},
     strokes=[{"points": [[40, 260.6, 1], [100, 269.7, 1], [160, 262.7, 1], [220, 270.3, 1], [280, 254.4, 1]]}, ...])
draw(doc, layer="middle", brush={"name": "t) Shapes Square", "size": 60, "color": "#6f8799"},
     strokes=[{"points": [[40, 330.7, 1], [100, 345.5, 1], [160, 328.4, 1], [220, 347.6, 1], [280, 347.4, 1]]}, ...])
draw(doc, layer="near", brush={"name": "t) Shapes Square", "size": 75, "color": "#2f4256"},
     strokes=[{"points": [[40, 414.4, 1], [100, 425.9, 1], [160, 437.8, 1], [220, 423.8, 1], [280, 423.1, 1]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how far they scatter and how dark they are: a tidy pale band at 0.2, loose dark blocks at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](t-shapes-square-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers partly. Layers get darker, five are nearly solid with loose edges. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](t-shapes-square-mixing.webp)
