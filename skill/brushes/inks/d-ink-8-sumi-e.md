# d) Ink-8 Sumi-e

A line made of separate hairs. Light strokes are thin and solid, strong ones split into streaks and grain.

![A snail, with this brush](d-ink-8-sumi-e-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink-8 Sumi-e", "size": 26, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.34], [280.3, 215.8, 0.34]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink-8 Sumi-e", "size": 26, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.31], [250.3, 425.5, 0.36], [259.4, 405.3, 0.31]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink-8 Sumi-e", "size": 26, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.33], [275.5, 485.7, 0.64], [440.4, 483.5, 0.33]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure spreads the hairs: one thin line at 0.2, several loose streaks at 0.9. `size` gives a much thinner line than the number says: size 60 at pressure 0.6 is roughly 15 pixels wide. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-8-sumi-e-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers where a hair touches; gaps between the hairs stay open. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-8-sumi-e-mixing.webp)
