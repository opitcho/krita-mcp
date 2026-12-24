# l) Adjust Dodge

Makes the paint below brighter and stronger.

![Before](before.webp)

![The same strokes over the street, with this brush only](l-adjust-dodge-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="street", brush={"name": "l) Adjust Dodge", "size": 330, "color": "#ffb347"},
     strokes=[{"color": "#ffb347", "size": 330, "points": [[419, 140, 0.39], [419, 200, 0.39]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes strength and width. Even dark grey brightens the paint. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](l-adjust-dodge-settings.webp)

**Mixing** at size 107. Yellow over blue becomes light grey blue. Blue over itself gets brighter with every layer, not darker.

![Over another colour, in layers, dragged, and over thick paint](l-adjust-dodge-mixing.webp)
