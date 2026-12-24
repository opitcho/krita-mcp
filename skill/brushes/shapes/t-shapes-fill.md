# t) Shapes Fill

Fills the shape that the stroke goes round, in one solid colour. It joins the last point to the first.

![Three rows of silhouettes in mist, with this brush](t-shapes-fill-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="far", brush={"name": "t) Shapes Fill", "color": "#a9b9c6"},
     strokes=[{"points": [[-20, 580, 1], [-20, 290, 1], [21.3, 247.5, 1], [67.0, 281.1, 1], [92.3, 179.2, 1]], "straight": true}])
draw(doc, layer="middle", brush={"name": "t) Shapes Fill", "color": "#6f8799"},
     strokes=[{"points": [[-20, 580, 1], [-20, 370, 1], [21.5, 287.9, 1], [77.7, 360.0, 1], [104.4, 332.5, 1]], "straight": true}])
draw(doc, layer="near", brush={"name": "t) Shapes Fill", "color": "#2f4256"},
     strokes=[{"points": [[-20, 580, 1], [-20, 470, 1], [18.7, 368.1, 1], [76.0, 481.5, 1], [113.4, 400.0, 1]], "straight": true}])
```

**Settings**, pressure 0.6 unless the picture says otherwise. Pressure, size and tilt do nothing. A straight stroke leaves nothing, because it goes round nothing. Where a stroke crosses itself, parts can stay empty.

![Pressure, size, opacity, tilt, and strokes side by side](t-shapes-fill-settings.webp)

**Mixing**. Covers completely. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](t-shapes-fill-mixing.webp)
