# i) Wet Circle

A smooth, round, solid band that starts pale and gets stronger.

![The same sunset, painted on one layer with this brush only](i-wet-circle-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Circle", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Nothing at pressure 0.2, half at 0.5, dark at 0.9. The width does not change with pressure. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-circle-settings.webp)

**Mixing** at size 107. Yellow over blue stays yellow. It carries a colour far: With `color_rate` 0, a version made with `make_brush` that adds no paint, it pushed clean yellow over the blue with a hard edge, without blending.

![Over another colour, in layers, dragged, and over thick paint](i-wet-circle-mixing.webp)
