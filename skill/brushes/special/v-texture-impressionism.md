# v) Texture Impressionism

A cloud of short dashes along the stroke, in changing hues.

![The jellyfish with this brush](v-texture-impressionism-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="jellyfish", brush={"name": "v) Texture Impressionism", "size": 24, "color": "#d98bb0"},
     strokes=[{"color": "#d98bb0", "size": 31.2, "points": [[232.4, 225.2, 0.4], [240.5, 191.0, 0.44], [258.6, 159.4, 0.48], [285.4, 132.6, 0.51]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure sets how far the dashes scatter: a thin line at 0.2, a wide cloud at 0.9. They follow the direction of the stroke. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](v-texture-impressionism-settings.webp)

**Mixing** at size 107. Covers in dashes with gaps. The colour varies: yellow ranges from orange to green yellow, blue towards violet. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](v-texture-impressionism-mixing.webp)
