# t) Shapes Mecha

Scatters outlines of machine parts: rings, plates, pipes.

![Three rows of silhouettes in mist, with this brush](t-shapes-mecha-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="far", brush={"name": "t) Shapes Mecha", "size": 120, "color": "#a9b9c6"},
     strokes=[{"points": [[40, 262.1, 1], [100, 271.1, 1], [160, 264.1, 1], [220, 271.7, 1], [280, 255.8, 1]]}, ...])
draw(doc, layer="middle", brush={"name": "t) Shapes Mecha", "size": 170, "color": "#6f8799"},
     strokes=[{"points": [[40, 324.9, 1], [100, 339.7, 1], [160, 322.6, 1], [220, 341.9, 1], [280, 341.7, 1]]}, ...])
draw(doc, layer="near", brush={"name": "t) Shapes Mecha", "size": 230, "color": "#2f4256"},
     strokes=[{"points": [[40, 402.1, 1], [100, 413.7, 1], [160, 425.5, 1], [220, 411.5, 1], [280, 410.9, 1]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes size and strength: pale and small at 0.2, black at 0.9. The parts and their directions are random. Below size 60 single parts cannot be recognised; the example uses 120 to 230. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](t-shapes-mecha-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers only where a part lies. Five layers grow together into a nearly solid band. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](t-shapes-mecha-mixing.webp)
