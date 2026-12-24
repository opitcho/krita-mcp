# z) Stamp Bokeh

See-through discs with a brighter rim, in different sizes.

![Two rows, painted with this brush only](z-stamp-bokeh-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="behind", brush={"name": "z) Stamp Bokeh", "size": 120, "color": "#e9c46a"},
     strokes=[{"points": [[-20.0, 200.0, 0.9], [85.0, 213.5, 0.9], [190.0, 207.2, 0.9], [295.0, 190.4, 0.9]]}, ...])
draw(doc, layer="in front", brush={"name": "z) Stamp Bokeh", "size": 260, "color": "#e76f51"},
     strokes=[{"points": [[-20.0, 420.0, 1], [85.0, 439.3, 1], [190.0, 430.3, 1], [295.0, 406.2, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes size, strength and scatter; at 0.2 nothing is visible.

![Pressure, size, opacity, tilt, and strokes side by side](z-stamp-bokeh-settings.webp)

**Mixing** at size 107. Very see-through: yellow over blue is hardly visible. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](z-stamp-bokeh-mixing.webp)
