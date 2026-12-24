# j) Watercolor Fringe

A strong band with spiky, leaf-like edges.

![The same hills, painted with this brush only](j-watercolor-fringe-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sky", brush={"name": "j) Watercolor Fringe", "size": 120, "color": "#7fa6c0"},
     strokes=[{"color": "#85a9bb", "size": 110, "points": [[-40.0, 20.0, 0.6], [106.9, 25.5, 0.7], [253.7, 28.6, 0.77], [400.4, 27.6, 0.8]]}, ...])
draw(doc, layer="far hills", brush={"name": "j) Watercolor Fringe", "size": 90, "color": "#8fa6b8"},
     strokes=[{"color": "#8fa6b3", "size": 90, "points": [[-40, 314.5, 0.69], [52, 254.9, 0.73], [144, 252.5, 0.76], [236, 283.2, 0.78]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pale at pressure 0.2, solid at 0.9. The spikes point in all directions. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](j-watercolor-fringe-settings.webp)

**Mixing** at size 107. Yellow over blue stays mostly yellow and takes on a little blue. With `color_rate` 0, a version made with `make_brush` that adds no paint, it mixes two colours into a solid olive area.

![Over another colour, in layers, dragged, and over thick paint](j-watercolor-fringe-mixing.webp)
