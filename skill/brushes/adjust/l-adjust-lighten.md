# l) Adjust Lighten

Lightens only what is darker than the brush colour.

![Before](before.webp)

![The same strokes over the street, with this brush only](l-adjust-lighten-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="street", brush={"name": "l) Adjust Lighten", "size": 330, "color": "#ffb347"},
     strokes=[{"color": "#ffb347", "size": 330, "points": [[419, 140, 0.56], [419, 200, 0.56]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Dark grey changes almost nothing on yellow and blue, at any pressure. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](l-adjust-lighten-settings.webp)

**Mixing** at size 107. Yellow over blue becomes grey mauve. Yellow over the same yellow changes nothing.

![Over another colour, in layers, dragged, and over thick paint](l-adjust-lighten-mixing.webp)
