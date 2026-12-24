# d) Ink-7 Brush Rough

A black brush line that swells strongly. In a long stroke the paint runs dry and paper grain appears.

![A snail, with this brush](d-ink-7-brush-rough-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink-7 Brush Rough", "size": 17, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.3], [280.3, 215.8, 0.3]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink-7 Brush Rough", "size": 17, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.27], [250.3, 425.5, 0.34], [259.4, 405.3, 0.27]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink-7 Brush Rough", "size": 17, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.31], [275.5, 485.7, 0.6], [440.4, 483.5, 0.31]]}, ...])
```

**Settings** at size 25, shown at 60 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width: nearly nothing at 0.2, the full width at 0.9. The patch in the picture is one long stroke: its first quarter is solid, the rest is grainy. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-7-brush-rough-settings.webp)

**Mixing** at size 67, shown at 60 %. Covers completely as long as the stroke is short. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-7-brush-rough-mixing.webp)
