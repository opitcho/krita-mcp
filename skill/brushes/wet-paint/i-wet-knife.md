# i) Wet Knife

A flat blade with crisp edges. The direction of the tilt turns the blade.

![The same sunset, painted on one layer with this brush only](i-wet-knife-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Knife", "size": 70, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1, 0, 45], [106.6, 8.1, 1, 0, 45], [253.3, 3.5, 1, 0, 45], [399.9, 1.4, 1, 0, 45]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Without tilt the blade lies level: sideways strokes are a thin line, strokes up and down are broad. With `tilt_y` 45 sideways strokes are broad as well; the example uses that. The sheet tilts in x only, which changes nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-knife-settings.webp)

**Mixing** at size 107. Yellow over thick blue is yellow with a trace of the blue. With `color_rate` 0, a version made with `make_brush` that adds no paint, it leaves olive bars where it crosses the edge between two colours.

![Over another colour, in layers, dragged, and over thick paint](i-wet-knife-mixing.webp)
