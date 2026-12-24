# m) RGBA 06 Rock

A heavy ridge with a light and a dark side, as if modelled.

![The same sunflower, painted with this brush only](m-rgba-06-rock-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="background", brush={"name": "m) RGBA 06 Rock", "size": 78, "color": "#3f7f8f"},
     strokes=[{"color": "#418795", "size": 80.6, "points": [[-58.7, 69.4, 0.71], [-28.1, 41.9, 0.77], [-1.7, 11.4, 0.8], [18.4, -23.6, 0.77]]}, ...])
draw(doc, layer="flower", brush={"name": "m) RGBA 06 Rock", "size": 47, "color": "#f2b72a"},
     strokes=[{"color": "#4f8033", "size": 31.2, "points": [[412.0, 350.0, 0.8], [429.3, 421.5, 0.8], [440.5, 493.6, 0.8], [443.3, 566.5, 0.8]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes the width: a hairline at 0.2. It never turns with the stroke, so sideways strokes are thinner than strokes up and down. Dark colours turn black.

![Pressure, size, opacity, tilt, and strokes side by side](m-rgba-06-rock-settings.webp)

**Mixing** at size 107. Covers completely. Its own shading darkens the colour: yellow becomes ochre at the lower edge. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](m-rgba-06-rock-mixing.webp)
