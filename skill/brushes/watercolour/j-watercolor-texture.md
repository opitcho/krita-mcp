# j) Watercolor Texture

Separate see-through blots with darker rims.

![The same hills, painted with this brush only](j-watercolor-texture-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sky", brush={"name": "j) Watercolor Texture", "size": 180, "color": "#7fa6c0"},
     strokes=[{"color": "#85a9bb", "size": 165.0, "points": [[-40.0, 20.0, 0.6], [106.9, 25.5, 0.7], [253.7, 28.6, 0.77], [400.4, 27.6, 0.8]]}, ...])
draw(doc, layer="far hills", brush={"name": "j) Watercolor Texture", "size": 135, "color": "#8fa6b8"},
     strokes=[{"color": "#94aaba", "size": 135.0, "points": [[-40, 333.4, 0.69], [52, 273.8, 0.73], [144, 271.4, 0.76], [236, 302.1, 0.78]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes size and darkness of the blots. Small sizes look like a string of beads. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](j-watercolor-texture-settings.webp)

**Mixing** at size 107. Yellow over blue is a see-through grey olive. Where blots overlap they get darker. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](j-watercolor-texture-mixing.webp)
