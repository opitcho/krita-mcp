# t) Shapes Rounded

Scatters solid, bent shapes with round corners.

![Three rows of silhouettes in mist, with this brush](t-shapes-rounded-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="far", brush={"name": "t) Shapes Rounded", "size": 120, "color": "#a9b9c6"},
     strokes=[{"points": [[40, 262.1, 1], [100, 271.1, 1], [160, 264.1, 1], [220, 271.7, 1], [280, 255.8, 1]]}, ...])
draw(doc, layer="middle", brush={"name": "t) Shapes Rounded", "size": 170, "color": "#6f8799"},
     strokes=[{"points": [[40, 324.9, 1], [100, 339.7, 1], [160, 322.6, 1], [220, 341.9, 1], [280, 341.7, 1]]}, ...])
draw(doc, layer="near", brush={"name": "t) Shapes Rounded", "size": 230, "color": "#2f4256"},
     strokes=[{"points": [[40, 402.1, 1], [100, 413.7, 1], [160, 425.5, 1], [220, 411.5, 1], [280, 410.9, 1]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes size and strength: pale and small at 0.2, black at 0.9. Shapes and directions are random. The example uses sizes 120 to 230. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](t-shapes-rounded-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers only where a shape lies. Five layers are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](t-shapes-rounded-mixing.webp)
