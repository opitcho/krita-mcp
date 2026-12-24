# i) Wet Knife Plus (mypaint)

A flat, even band with square ends, like a palette knife.

![The same sunset, painted on one layer with this brush only](i-wet-knife-plus-mypaint-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sunset", brush={"name": "i) Wet Knife Plus (mypaint)", "size": 49.0, "color": "#f2a03c"},
     strokes=[{"color": "#32476c", "size": 62, "points": [[-40.0, 14.0, 1], [106.6, 8.1, 1], [253.3, 3.5, 1], [399.9, 1.4, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Nothing at pressure 0.2, grey at 0.5, dark at 0.9. At opacity 0.3 nothing is visible. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](i-wet-knife-plus-mypaint-settings.webp)

**Mixing** at size 107. Mixes strongly: yellow over blue is olive within one brush width, and yellow pulled over the border turns olive too. Over thick blue it leaves alternating olive and yellow.

![Over another colour, in layers, dragged, and over thick paint](i-wet-knife-plus-mypaint-mixing.webp)
