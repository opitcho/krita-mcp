# b) Airbrush Soft

A soft, blurred line without any hard edge.

![Two cherries, with this brush](b-airbrush-soft-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="cherries", brush={"name": "b) Airbrush Soft", "size": 70},
     strokes=[{"points": [[164.1, 478.3, 1], [194.2, 467.4, 1], [224.2, 456.4, 1], [254.3, 445.5, 1], [284.4, 434.5, 1]], "color": "#b3202c"}, ...])
draw(doc, layer="stem", brush={"name": "b) Airbrush Soft", "size": 18, "color": "#5d6b2c"},
     strokes=[{"points": [[473.6, 407.9, 0.61], [461.4, 300.5, 0.95], [431.8, 199.3, 0.95], [392.2, 117.4, 0.61]]}, ...])
draw(doc, layer="leaf", brush={"name": "b) Airbrush Soft", "size": 56.0, "color": "#4f8a3c"},
     strokes=[{"points": [[397.8, 121.9, 0.54], [450.3, 104.6, 0.87], [520.3, 103.6, 1], [590.1, 115.2, 0.87], [636.3, 136.0, 0.54]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the paint is: pale at 0.2, nearly solid at 0.9. The visible line is much thinner than `size`, because the edge fades out over most of the tip. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](b-airbrush-soft-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers little: yellow over blue is a mist. Layers of one colour get darker, five are nearly solid in the middle. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](b-airbrush-soft-mixing.webp)
