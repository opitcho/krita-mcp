# d) Ink pen (mypaint)

An even black line that starts with a small blot.

![A snail, with this brush](d-ink-pen-mypaint-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink pen (mypaint)", "size": 5, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.23], [280.3, 215.8, 0.23]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink pen (mypaint)", "size": 5, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.2], [250.3, 425.5, 0.32], [259.4, 405.3, 0.2]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink pen (mypaint)", "size": 5, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.29], [275.5, 485.7, 0.56], [440.4, 483.5, 0.29]]}, ...])
```

**Settings** at size 5, shown at 300 %, pressure 0.6 unless the picture says otherwise. Pressure does nothing on the sheet. The blot at the start grows with the size. `opacity` makes the line paler. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-pen-mypaint-settings.webp)

**Mixing** at size 13, shown at 300 %. Covers completely, also thick paint. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-pen-mypaint-mixing.webp)
