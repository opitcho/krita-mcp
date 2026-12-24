# g) Dry Textured Creases

A dry band with frayed edges and irregular holes.

![The same birches, painted with this brush only](g-dry-textured-creases-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="wood", brush={"name": "g) Dry Textured Creases", "size": 100, "color": "#7f97a3"},
     strokes=[{"color": "#849ca7", "size": 74, "points": [[-26.6, -20.0, 0.72], [-14.0, 104.7, 0.81], [-6.1, 229.6, 0.85], [-4.8, 354.7, 0.81]]}, ...])
draw(doc, layer="trunks", brush={"name": "g) Dry Textured Creases", "size": 50, "color": "#f6f1e6"},
     strokes=[{"color": "#f5f0e7", "size": 36.0, "points": [[158.9, 548.0, 0.96], [166.6, 403.6, 0.99], [172.5, 259.1, 1], [175.7, 114.6, 0.99]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. At pressure 0.2 nothing is painted, at 0.5 it is broken into patches, at 0.9 it is solid. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](g-dry-textured-creases-settings.webp)

**Mixing** at size 107. Yellow over blue is yellow with irregular blue patches. Five layers of one colour are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](g-dry-textured-creases-mixing.webp)
