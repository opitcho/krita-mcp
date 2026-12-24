# l) Adjust Color

Gives the paint below the hue of the brush and keeps its light and dark.

![Before](before.webp)

![The same strokes over the street, with this brush only](l-adjust-color-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="street", brush={"name": "l) Adjust Color", "size": 330, "color": "#ffb347"},
     strokes=[{"color": "#ffb347", "size": 330, "points": [[419, 140, 0.7], [419, 200, 0.7]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes the strength: hardly visible at 0.2, strong at 0.9. Dark grey takes the colour out of the paint. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](l-adjust-color-settings.webp)

**Mixing** at size 107. Yellow over blue becomes dark grey brown: it takes the hue of the yellow and stays as dark as the blue.

![Over another colour, in layers, dragged, and over thick paint](l-adjust-color-mixing.webp)
