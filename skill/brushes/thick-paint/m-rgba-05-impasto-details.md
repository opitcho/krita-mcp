# m) RGBA 05 Impasto-details

Short, solid dabs with ridges, thrown slightly off the line.

![The same sunflower, painted with this brush only](m-rgba-05-impasto-details-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="background", brush={"name": "m) RGBA 05 Impasto-details", "size": 180, "color": "#3f7f8f"},
     strokes=[{"color": "#418795", "size": 186, "points": [[-58.7, 69.4, 0.66], [-28.1, 41.9, 0.73], [-1.7, 11.4, 0.75], [18.4, -23.6, 0.73]]}, ...])
draw(doc, layer="flower", brush={"name": "m) RGBA 05 Impasto-details", "size": 108, "color": "#f2b72a"},
     strokes=[{"color": "#4f8033", "size": 72, "points": [[412.0, 350.0, 0.75], [429.3, 421.5, 0.75], [440.5, 493.6, 0.75], [443.3, 566.5, 0.75]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes the size of the dabs and how far they scatter, not how opaque they are. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](m-rgba-05-impasto-details-settings.webp)

**Mixing** at size 107. Covers completely: yellow over blue stays yellow, with gaps between the dabs. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](m-rgba-05-impasto-details-mixing.webp)
