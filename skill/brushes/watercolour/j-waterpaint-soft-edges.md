# j) Waterpaint Soft Edges

Only the rim of a stroke: two soft lines with an empty middle.

![The same hills, painted with this brush only](j-waterpaint-soft-edges-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sky", brush={"name": "j) Waterpaint Soft Edges", "size": 144, "color": "#7fa6c0"},
     strokes=[{"color": "#85a9bb", "size": 132.0, "points": [[-40.0, 20.0, 0.67], [106.9, 25.5, 0.79], [253.7, 28.6, 0.87], [400.4, 27.6, 0.9]]}, ...])
draw(doc, layer="far hills", brush={"name": "j) Waterpaint Soft Edges", "size": 108, "color": "#8fa6b8"},
     strokes=[{"color": "#8ba4bc", "size": 108.0, "points": [[-40, 322.0, 0.78], [52, 262.5, 0.82], [144, 260.1, 0.85], [236, 290.8, 0.88]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure sets how far apart the lines are and how dark. With larger sizes the lines bleed inwards. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](j-waterpaint-soft-edges-settings.webp)

**Mixing** at size 107. The middle stays open, so blue stays blue between two yellow lines. Five layers of one colour do not fill it. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](j-waterpaint-soft-edges-mixing.webp)
