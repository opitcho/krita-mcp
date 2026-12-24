# b) Basic-5 Size

A solid line that swells with pressure. The edge is hard.

![Two cherries, with this brush](b-basic-5-size-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="cherries", brush={"name": "b) Basic-5 Size", "size": 34},
     strokes=[{"points": [[147.6, 479.8, 0.9], [177.7, 468.9, 0.9], [207.8, 457.9, 0.9], [237.8, 447.0, 0.9], [267.9, 436.0, 0.9]], "color": "#b3202c"}, ...])
draw(doc, layer="stem", brush={"name": "b) Basic-5 Size", "size": 15, "color": "#5d6b2c"},
     strokes=[{"points": [[473.6, 407.9, 0.49], [461.4, 300.5, 0.76], [431.8, 199.3, 0.76], [392.2, 117.4, 0.49]]}, ...])
draw(doc, layer="leaf", brush={"name": "b) Basic-5 Size", "size": 27.200000000000003, "color": "#4f8a3c"},
     strokes=[{"points": [[397.8, 121.9, 0.49], [450.3, 104.6, 0.78], [520.3, 103.6, 0.9], [590.1, 115.2, 0.78], [636.3, 136.0, 0.49]]}, ...])
```

**Settings** at size 40, shown at 38 %, pressure 0.6 unless the picture says otherwise. Pressure changes only the width: a hairline at 0.2, nearly the full size at 0.9. At 0.6 it has less than half of the full width. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](b-basic-5-size-settings.webp)

**Mixing** at size 107, shown at 38 %. Covers completely, also thick paint. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](b-basic-5-size-mixing.webp)
