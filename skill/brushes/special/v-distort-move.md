# v) Distort Move

Pushes the paint along with the stroke.

![The jellyfish with this brush](v-distort-move-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="jellyfish", brush={"name": "v) Distort Move", "size": 110, "color": "#d98bb0"},
     strokes=[{"points": [[270, 330, 0.9], [330, 340, 0.9], [380, 330, 0.9]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. It paints nothing: it needs paint in the same layer. The size sets how far it reaches. Pressure and tilt show no clear effect.

![Pressure, size, opacity, tilt, and strokes side by side](v-distort-move-settings.webp)

**Mixing** at size 107. Does not mix: the edge between yellow and blue gets dents and stays sharp. Lines bend and stay whole.

![Over another colour, in layers, dragged, and over thick paint](v-distort-move-mixing.webp)
