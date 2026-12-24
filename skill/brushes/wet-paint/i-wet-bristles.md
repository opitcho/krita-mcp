# i) Wet Bristles

Strong paint with fine hair lines, pale at the start of the stroke.

![The same sunset, painted on one layer with this brush only](i-wet-bristles-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Bristles", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. At pressure 0.5 and below nothing was painted on empty paper; at 0.9 it is black and solid. The flat tip is thinner when it moves sideways. A tilt to the side changes nothing here.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-bristles-settings.webp)

**Mixing** at size 107. Yellow over blue is olive at first and turns yellow along the stroke. With `color_rate` 0, a version made with `make_brush` that adds no paint, it drags the yellow into the blue in streaks.

![Over another colour, in layers, dragged, and over thick paint](i-wet-bristles-mixing.webp)
