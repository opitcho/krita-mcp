# h) Chalk Details

A dark line with a dry, streaky edge that swells with pressure.

![A pumpkin on brown paper, with this brush](h-chalk-details-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shading", brush={"name": "h) Chalk Details", "size": 40, "color": "#3a2a26"},
     strokes=[{"points": [[339.1, 250.9, 0.1], [326.3, 274.5, 0.17], [316.0, 305.5, 0.23], [309.6, 339.6, 0.26], [309.8, 380.6, 0.28]]}, ...])
draw(doc, layer="light", brush={"name": "h) Chalk Details", "size": 28.0, "color": "#fbeed8"},
     strokes=[{"points": [[311.8, 246.8, 0.25], [300.2, 258.1, 0.45], [285.1, 269.9, 0.6], [276.4, 287.7, 0.69], [266.0, 307.1, 0.69]]}, ...])
draw(doc, layer="lines", brush={"name": "h) Chalk Details", "size": 16, "color": "#2c2020"},
     strokes=[{"points": [[363.0, 237.1, 0.32], [374.9, 243.8, 0.45], [384.4, 257.6, 0.57], [393.4, 277.9, 0.66], [400.6, 303.7, 0.74]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes width and strength: nothing visible at 0.2, dark at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](h-chalk-details-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers well at pressure 0.6. Two layers are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](h-chalk-details-mixing.webp)
