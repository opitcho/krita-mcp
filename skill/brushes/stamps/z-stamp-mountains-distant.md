# z) Stamp Mountains Distant

Mountains with snow and shaded slopes, fading out below.

![Two rows, painted with this brush only](z-stamp-mountains-distant-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="behind", brush={"name": "z) Stamp Mountains Distant", "size": 230, "color": "#b4c0cf"},
     strokes=[{"points": [[20.0, 200.0, 0.9]]}, ...])
draw(doc, layer="in front", brush={"name": "z) Stamp Mountains Distant", "size": 420, "color": "#4f6580"},
     strokes=[{"points": [[20.0, 420.0, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes size and strength.

![Pressure, size, opacity, tilt, and strokes side by side](z-stamp-mountains-distant-settings.webp)

**Mixing** at size 107. Half transparent, so a background shows through. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](z-stamp-mountains-distant-mixing.webp)
