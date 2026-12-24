# b) Basic-5 Size Opacity

A line that gets wider and darker with pressure.

![Two cherries, with this brush](b-basic-5-size-opacity-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="cherries", brush={"name": "b) Basic-5 Size Opacity", "size": 36},
     strokes=[{"points": [[145.3, 473.5, 0.95], [175.4, 462.6, 0.95], [205.5, 451.6, 0.95], [235.5, 440.7, 0.95], [265.6, 429.7, 0.95]], "color": "#b3202c"}, ...])
draw(doc, layer="stem", brush={"name": "b) Basic-5 Size Opacity", "size": 15, "color": "#5d6b2c"},
     strokes=[{"points": [[473.6, 407.9, 0.55], [461.4, 300.5, 0.86], [431.8, 199.3, 0.86], [392.2, 117.4, 0.55]]}, ...])
draw(doc, layer="leaf", brush={"name": "b) Basic-5 Size Opacity", "size": 28.8, "color": "#4f8a3c"},
     strokes=[{"points": [[397.8, 121.9, 0.51], [450.3, 104.6, 0.83], [520.3, 103.6, 0.95], [590.1, 115.2, 0.83], [636.3, 136.0, 0.51]]}, ...])
```

**Settings** at size 40, shown at 38 %, pressure 0.6 unless the picture says otherwise. Pressure changes width and strength together: a thin pale line at 0.2, a wide solid one at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](b-basic-5-size-opacity-settings.webp)

**Mixing** at size 107, shown at 38 %. Covers partly at pressure 0.6, fully at high pressure. Layers get darker. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](b-basic-5-size-opacity-mixing.webp)
