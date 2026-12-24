# f) Bristles-5 Flat

A flat tip with soft edges that never turns: thin when the stroke goes sideways, broad when it goes up or down.

![The same boat, painted with this brush only](f-bristles-5-flat-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sky", brush={"name": "f) Bristles-5 Flat", "size": 87.5, "color": "#8fb4c8"},
     strokes=[{"color": "#85a8bd", "size": 92.5, "points": [[-40.0, 10.8, 0.8], [88.6, 17.5, 0.87], [217.2, 20.5, 0.9], [345.8, 18.1, 0.87]]}, ...])
draw(doc, layer="sea", brush={"name": "f) Bristles-5 Flat", "size": 60.0, "color": "#8fb4c8"},
     strokes=[{"color": "#5d8fa8", "size": 60.0, "points": [[-60.3, 358.0, 0.77], [20.0, 351.0, 0.88], [100.2, 363.0, 0.88], [207.2, 355.0, 0.77]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes only the opacity, and from 0.5 it is nearly opaque. At size 40 a sideways line is about 10 pixels thin, so strokes one half size apart leave gaps. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](f-bristles-5-flat-settings.webp)

**Mixing** at size 107. Covers well: yellow over blue stays yellow. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](f-bristles-5-flat-mixing.webp)
