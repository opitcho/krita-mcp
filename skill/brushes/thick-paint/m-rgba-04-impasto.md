# m) RGBA 04 Impasto

Loose, separate dabs with a canvas grain. Their colour varies: yellow comes out between yellow and red.

![The same sunflower, painted with this brush only](m-rgba-04-impasto-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="background", brush={"name": "m) RGBA 04 Impasto", "size": 156, "color": "#3f7f8f"},
     strokes=[{"color": "#418795", "size": 161.2, "points": [[-58.7, 69.4, 0.88], [-28.1, 41.9, 0.97], [-1.7, 11.4, 1], [18.4, -23.6, 0.97]]}, ...])
draw(doc, layer="flower", brush={"name": "m) RGBA 04 Impasto", "size": 94, "color": "#f2b72a"},
     strokes=[{"color": "#4f8033", "size": 62.4, "points": [[412.0, 350.0, 1], [429.3, 421.5, 1], [440.5, 493.6, 1], [443.3, 566.5, 1]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Nothing at pressure 0.2, faint at 0.6, opaque ridged dabs at 1; the example uses 1. At size 40 the dabs are only a few pixels wide. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](m-rgba-04-impasto-settings.webp)

**Mixing** at size 107. Half transparent: yellow over blue is almost lost at pressure 0.6. Five layers of one colour are still loose. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](m-rgba-04-impasto-mixing.webp)
