# b) Basic-3 Flow

A dark line with slightly soft ends. Overlaps build up quickly.

![Two cherries, with this brush](b-basic-3-flow-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="cherries", brush={"name": "b) Basic-3 Flow", "size": 30},
     strokes=[{"points": [[146.2, 475.9, 1], [176.2, 464.9, 1], [206.3, 454.0, 1], [236.4, 443.0, 1], [266.5, 432.1, 1]], "color": "#b3202c"}, ...])
draw(doc, layer="cherries", brush={"name": "b) Basic-3 Flow", "size": 26},
     strokes=[{"points": [[317.7, 488.5, 0.3], [312.0, 504.3, 0.46], [302.2, 517.2, 0.59], [288.0, 528.3, 0.67], [271.9, 536.1, 0.7]], "color": "#6d0f22", "opacity": 0.55}, ...])
draw(doc, layer="stem", brush={"name": "b) Basic-3 Flow", "size": 8, "color": "#5d6b2c"},
     strokes=[{"points": [[473.6, 407.9, 0.61], [461.4, 300.5, 0.95], [431.8, 199.3, 0.95], [392.2, 117.4, 0.61]]}, ...])
```

**Settings** at size 40, shown at 38 %, pressure 0.6 unless the picture says otherwise. Pressure changes how fast the paint builds up. From 0.5 the line is nearly solid. The width stays the same. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](b-basic-3-flow-settings.webp)

**Mixing** at size 107, shown at 38 %. Covers well: yellow over blue stays yellow, with softer edges. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](b-basic-3-flow-mixing.webp)
