# f) Dry Roller

A broad band with fine canvas grain in it.

![The same boat, painted with this brush only](f-dry-roller-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sky", brush={"name": "f) Dry Roller", "size": 70, "color": "#8fb4c8"},
     strokes=[{"color": "#85a8bd", "size": 74, "points": [[-40.0, 10.8, 0.8], [88.6, 17.5, 0.87], [217.2, 20.5, 0.9], [345.8, 18.1, 0.87]]}, ...])
draw(doc, layer="sea", brush={"name": "f) Dry Roller", "size": 48, "color": "#8fb4c8"},
     strokes=[{"color": "#679ca4", "size": 48, "points": [[-132.0, 358.0, 0.77], [-44.3, 351.0, 0.88], [43.4, 363.0, 0.88], [160.3, 355.0, 0.77]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes opacity, and width a little. The grain shows at every size. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](f-dry-roller-settings.webp)

**Mixing** at size 107. At pressure 0.6 yellow over blue is olive, with blue in the grain. Five layers of one colour are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](f-dry-roller-mixing.webp)
