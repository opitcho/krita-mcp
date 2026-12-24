# i) Wet Bristles Rough

Light, scratchy streaks that stay half transparent.

![The same sunset, painted on one layer with this brush only](i-wet-bristles-rough-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Bristles Rough", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. At pressure 0.5 and below nothing was painted; 0.6 is light grey, 0.9 is dark. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-bristles-rough-settings.webp)

**Mixing** at size 107. Yellow over blue is a grey yellow full of blue streaks. Five layers of one colour are still not solid. With `color_rate` 0, a version made with `make_brush` that adds no paint, it frays the edge between two colours into fine lines on both sides.

![Over another colour, in layers, dragged, and over thick paint](i-wet-bristles-rough-mixing.webp)
