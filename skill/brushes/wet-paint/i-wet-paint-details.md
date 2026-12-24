# i) Wet Paint Details

A small, firm, round line that takes on a little of the colour below.

![The same sunset, painted on one layer with this brush only](i-wet-paint-details-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Paint Details", "size": 38.5, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 15, pressure 0.6 unless the picture says otherwise. Pressure changes width and darkness: thin and grey at 0.2, thick and dark at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-paint-details-settings.webp)

**Mixing** at size 40. Covers well: yellow over blue stays yellow. With `color_rate` 0, a version made with `make_brush` that adds no paint, it blends two colours into olive bars.

![Over another colour, in layers, dragged, and over thick paint](i-wet-paint-details-mixing.webp)
