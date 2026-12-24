# i) Wet Paint

A soft, round, half-transparent band.

![The same sunset, painted on one layer with this brush only](i-wet-paint-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Paint", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes opacity and, a little, width; 0.2 is hardly visible. Opacity 0.3 leaves almost nothing. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-paint-settings.webp)

**Mixing** at size 107. Yellow over blue is a dull yellow, olive in the middle. Five layers of one colour are solid. With `color_rate` 0, a version made with `make_brush` that adds no paint, it blends two colours into a soft olive zone.

![Over another colour, in layers, dragged, and over thick paint](i-wet-paint-mixing.webp)
