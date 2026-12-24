# l) Adjust Multiply

Darkens the paint below, like a coloured glass on top.

![Before](before.webp)

![The same strokes over the street, with this brush only](l-adjust-multiply-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="street", brush={"name": "l) Adjust Multiply", "size": 330, "color": "#ffb347"},
     strokes=[{"color": "#ffb347", "size": 330, "points": [[419, 140, 0.56], [419, 200, 0.56]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes the strength: a light shade at 0.2, almost black at 0.9 with dark grey. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](l-adjust-multiply-settings.webp)

**Mixing** at size 107. Yellow over blue becomes a dark blue green. Blue over itself gets darker with every layer.

![Over another colour, in layers, dragged, and over thick paint](l-adjust-multiply-mixing.webp)
