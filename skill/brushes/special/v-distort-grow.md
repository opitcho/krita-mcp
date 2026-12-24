# v) Distort Grow

Pushes the paint outwards from the stroke, like a magnifying glass.

![The jellyfish with this brush](v-distort-grow-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="jellyfish", brush={"name": "v) Distort Grow", "size": 190, "color": "#d98bb0"},
     strokes=[{"points": [[330, 200, 0.9], [400, 190, 0.9], [470, 200, 0.9], [330, 200, 0.9]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. It paints nothing: it needs paint in the same layer. One stroke changes little; the example goes over the same place several times at size 190. Pressure and tilt show no clear effect.

![Pressure, size, opacity, tilt, and strokes side by side](v-distort-grow-settings.webp)

**Mixing** at size 107. Does not mix: edges bulge and stay sharp. White paper is enlarged as well.

![Over another colour, in layers, dragged, and over thick paint](v-distort-grow-mixing.webp)
