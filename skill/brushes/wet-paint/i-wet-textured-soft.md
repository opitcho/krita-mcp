# i) Wet Textured Soft

A half-transparent band of soft streaks.

![The same sunset, painted on one layer with this brush only](i-wet-textured-soft-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Textured Soft", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes opacity and width; 0.2 is hardly visible. Large sizes show separate streaks. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-textured-soft-settings.webp)

**Mixing** at size 107. Yellow over blue is a dull yellow with olive streaks. Five layers of one colour are solid. With `color_rate` 0, a version made with `make_brush` that adds no paint, it blends two colours into soft olive streaks.

![Over another colour, in layers, dragged, and over thick paint](i-wet-textured-soft-mixing.webp)
