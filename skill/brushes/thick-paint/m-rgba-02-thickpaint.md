# m) RGBA 02 Thickpaint

A solid, flat ribbon with small scratches and square ends.

![The same sunflower, painted with this brush only](m-rgba-02-thickpaint-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="background", brush={"name": "m) RGBA 02 Thickpaint", "size": 60, "color": "#3f7f8f"},
     strokes=[{"color": "#418795", "size": 62, "points": [[-58.7, 69.4, 0.8], [-28.1, 41.9, 0.87], [-1.7, 11.4, 0.9], [18.4, -23.6, 0.87]]}, ...])
draw(doc, layer="flower", brush={"name": "m) RGBA 02 Thickpaint", "size": 36, "color": "#f2b72a"},
     strokes=[{"color": "#4f8033", "size": 24, "points": [[412.0, 350.0, 0.9], [429.3, 421.5, 0.9], [440.5, 493.6, 0.9], [443.3, 566.5, 0.9]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Nothing at pressure 0.2; from 0.5 on it is strong, and pressure also widens it. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](m-rgba-02-thickpaint-settings.webp)

**Mixing** at size 107. Covers completely: yellow over blue stays yellow. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](m-rgba-02-thickpaint-mixing.webp)
