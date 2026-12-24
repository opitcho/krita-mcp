# z) Stamp Vegetal

One soft, leafy shape in a few flat strokes.

![Two rows, painted with this brush only](z-stamp-vegetal-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="behind", brush={"name": "z) Stamp Vegetal", "size": 80, "color": "#a9c08a"},
     strokes=[{"points": [[20.0, 200.0, 0.9]]}, ...])
draw(doc, layer="in front", brush={"name": "z) Stamp Vegetal", "size": 180, "color": "#51783c"},
     strokes=[{"points": [[20.0, 420.0, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes only the strength. In a stroke the shapes merge into a wavy band.

![Pressure, size, opacity, tilt, and strokes side by side](z-stamp-vegetal-settings.webp)

**Mixing** at size 107. At pressure 0.6 half transparent: yellow over blue is olive. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](z-stamp-vegetal-mixing.webp)
