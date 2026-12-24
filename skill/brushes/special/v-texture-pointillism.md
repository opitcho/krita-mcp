# v) Texture Pointillism

Round dots of different sizes, thrown around the stroke.

![The jellyfish with this brush](v-texture-pointillism-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="jellyfish", brush={"name": "v) Texture Pointillism", "size": 22, "color": "#d98bb0"},
     strokes=[{"color": "#d98bb0", "size": 28.6, "points": [[232.4, 225.2, 0.58], [240.5, 191.0, 0.64], [258.6, 159.4, 0.69], [285.4, 132.6, 0.74]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. The size sets how far the dots scatter: at a small size they join into a line, at a large size they lie far apart. Pressure and tilt show no clear effect.

![Pressure, size, opacity, tilt, and strokes side by side](v-texture-pointillism-settings.webp)

**Mixing** at size 107. Every dot covers. The dots differ slightly in lightness. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](v-texture-pointillism-mixing.webp)
