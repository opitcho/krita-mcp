# j) WaterC Spread WideArea

Soft, cloudy patches with uneven edges, like a wet wash.

![The same hills, painted with this brush only](j-waterc-spread-widearea-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="sky", brush={"name": "j) WaterC Spread WideArea", "size": 156, "color": "#7fa6c0"},
     strokes=[{"color": "#85a9bb", "size": 143.0, "points": [[-40.0, 20.0, 0.64], [106.9, 25.5, 0.75], [253.7, 28.6, 0.82], [400.4, 27.6, 0.85]]}, ...])
draw(doc, layer="far hills", brush={"name": "j) WaterC Spread WideArea", "size": 117, "color": "#8fa6b8"},
     strokes=[{"color": "#94aaba", "size": 117.0, "points": [[-40, 325.8, 0.74], [52, 266.2, 0.77], [144, 263.9, 0.8], [236, 294.6, 0.83]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Strongest near pressure 0.5; at 0.9 it spreads wider and is almost gone. Strokes side by side melt into a cloudy area. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](j-waterc-spread-widearea-settings.webp)

**Mixing** at size 107. Yellow over blue is a see-through grey olive. Two layers are a pale blue, five are strong. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](j-waterc-spread-widearea-mixing.webp)
