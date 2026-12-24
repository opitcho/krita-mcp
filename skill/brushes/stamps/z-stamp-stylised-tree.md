# z) Stamp Stylised Tree

A tree crown made of separate dots, open at the bottom.

![Two rows, painted with this brush only](z-stamp-stylised-tree-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="behind", brush={"name": "z) Stamp Stylised Tree", "size": 110, "color": "#a9c2b0"},
     strokes=[{"points": [[20.0, 200.0, 0.9]]}, ...])
draw(doc, layer="in front", brush={"name": "z) Stamp Stylised Tree", "size": 250, "color": "#3c6b52"},
     strokes=[{"points": [[20.0, 420.0, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes size and strength. In a stroke the crowns merge into a hedge.

![Pressure, size, opacity, tilt, and strokes side by side](z-stamp-stylised-tree-settings.webp)

**Mixing** at size 107. Covers partly; blue shows between the dots of the lower edge. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](z-stamp-stylised-tree-mixing.webp)
