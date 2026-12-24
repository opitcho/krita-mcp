# d) Ink-4 Pen Rough

A line that swells with pressure and has a rough edge.

![A snail, with this brush](d-ink-4-pen-rough-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink-4 Pen Rough", "size": 9, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.38], [280.3, 215.8, 0.38]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink-4 Pen Rough", "size": 9, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.34], [250.3, 425.5, 0.43], [259.4, 405.3, 0.34]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink-4 Pen Rough", "size": 9, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.39], [275.5, 485.7, 0.76], [440.4, 483.5, 0.39]]}, ...])
```

**Settings** at size 7, shown at 214 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width evenly over the whole range. The rough edge shows best at larger sizes. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-4-pen-rough-settings.webp)

**Mixing** at size 19, shown at 214 %. Covers completely. The rough edge stays visible in every layer. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-4-pen-rough-mixing.webp)
