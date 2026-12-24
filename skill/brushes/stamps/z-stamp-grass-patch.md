# z) Stamp Grass Patch

Low, soft mounds of grass that fade out below.

![Two rows, painted with this brush only](z-stamp-grass-patch-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="behind", brush={"name": "z) Stamp Grass Patch", "size": 180, "color": "#a9c08a"},
     strokes=[{"points": [[-20.0, 200.0, 0.9], [85.0, 213.5, 0.9], [190.0, 207.2, 0.9], [295.0, 190.4, 0.9]]}, ...])
draw(doc, layer="in front", brush={"name": "z) Stamp Grass Patch", "size": 360, "color": "#4d7a3a"},
     strokes=[{"points": [[-20.0, 420.0, 1], [85.0, 439.3, 1], [190.0, 430.3, 1], [295.0, 406.2, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes size and strength. Small sizes look like dashes.

![Pressure, size, opacity, tilt, and strokes side by side](z-stamp-grass-patch-settings.webp)

**Mixing** at size 107. Half transparent. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](z-stamp-grass-patch-mixing.webp)
