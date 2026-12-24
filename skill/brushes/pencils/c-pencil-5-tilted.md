# c) Pencil-5 Tilted

A hair-thin line when the pen is upright, a broad dark side when it is tilted.

![The same mushroom, drawn with this pencil only](c-pencil-5-tilted-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 30, shading at size 60:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil-5 Tilted", "size": 30, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.58, 15, 0], [161.2, 236.4, 0.68, 15, 0], [193.1, 198.7, 0.77, 15, 0], [223.5, 175.0, 0.85, 15, 0], [255.3, 156.9, 0.91, 15, 0]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil-5 Tilted", "size": 60, "color": "#2b2b2b"},
     strokes=[{"points": [[510.4, 240.2, 0.46, 55, 0], [524.8, 280.3, 0.89, 55, 0], [510.1, 320.5, 0.46, 55, 0]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Tilt is the main control: give `tilt_x` in the points. At tilt 0, size 40 still gives a line of about one pixel. At 55 degrees and size 60 it lays broad, dark, grainy tone.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-5-tilted-settings.webp)

**Mixing** at size 107. At tilt 0 it is too thin to cover anything. The sheet was painted without tilt. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-5-tilted-mixing.webp)
