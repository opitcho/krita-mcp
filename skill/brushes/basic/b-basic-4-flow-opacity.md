# b) Basic-4 Flow Opacity

An even line that goes from very pale to dark with pressure.

![Two cherries, with this brush](b-basic-4-flow-opacity-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="cherries", brush={"name": "b) Basic-4 Flow Opacity", "size": 30},
     strokes=[{"points": [[146.2, 475.9, 1], [176.2, 464.9, 1], [206.3, 454.0, 1], [236.4, 443.0, 1], [266.5, 432.1, 1]], "color": "#b3202c"}, ...])
draw(doc, layer="cherries", brush={"name": "b) Basic-4 Flow Opacity", "size": 26},
     strokes=[{"points": [[317.7, 488.5, 0.35], [312.0, 504.3, 0.52], [302.2, 517.2, 0.67], [288.0, 528.3, 0.77], [271.9, 536.1, 0.8]], "color": "#6d0f22", "opacity": 0.55}, ...])
draw(doc, layer="stem", brush={"name": "b) Basic-4 Flow Opacity", "size": 9, "color": "#5d6b2c"},
     strokes=[{"points": [[473.6, 407.9, 0.61], [461.4, 300.5, 0.95], [431.8, 199.3, 0.95], [392.2, 117.4, 0.61]]}, ...])
```

**Settings** at size 40, shown at 38 %, pressure 0.6 unless the picture says otherwise. Pressure changes strength over the widest range of the basic brushes: barely visible at 0.2, dark at 0.9. The width stays the same. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](b-basic-4-flow-opacity-settings.webp)

**Mixing** at size 107, shown at 38 %. Covers partly at pressure 0.6. Layers get darker, five are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](b-basic-4-flow-opacity-mixing.webp)
