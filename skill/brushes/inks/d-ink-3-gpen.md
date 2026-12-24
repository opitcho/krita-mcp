# d) Ink-3 Gpen

A smooth line that swells strongly with pressure.

![A snail, with this brush](d-ink-3-gpen-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink-3 Gpen", "size": 8, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.31], [280.3, 215.8, 0.31]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink-3 Gpen", "size": 8, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.27], [250.3, 425.5, 0.43], [259.4, 405.3, 0.27]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink-3 Gpen", "size": 8, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.39], [275.5, 485.7, 0.76], [440.4, 483.5, 0.39]]}, ...])
```

**Settings** at size 5, shown at 300 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width: a hairline at 0.2, the full width at 0.9. The line stays black. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-3-gpen-settings.webp)

**Mixing** at size 13, shown at 300 %. Covers completely, also thick paint. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-3-gpen-mixing.webp)
