# i) Wet Smear

A smooth band, lighter in the middle and darker at the edges, like a trail through wet paint.

![The same sunset, painted on one layer with this brush only](i-wet-smear-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Smear", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Nothing at pressure 0.2, light at 0.5, black and solid at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-smear-settings.webp)

**Mixing** at size 107. Yellow over blue has a yellow rim and an olive middle. At pressure 0.6, with `color_rate` 0, a version made with `make_brush` that adds no paint, it only roughens the edge between two colours.

![Over another colour, in layers, dragged, and over thick paint](i-wet-smear-mixing.webp)
