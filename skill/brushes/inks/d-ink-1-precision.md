# d) Ink-1 Precision

A thin, even line.

![A snail, with this brush](d-ink-1-precision-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink-1 Precision", "size": 3, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.26], [280.3, 215.8, 0.26]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink-1 Precision", "size": 3, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.23], [250.3, 425.5, 0.36], [259.4, 405.3, 0.23]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink-1 Precision", "size": 3, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.33], [275.5, 485.7, 0.64], [440.4, 483.5, 0.33]]}, ...])
```

**Settings** at size 3, shown at 500 %, pressure 0.6 unless the picture says otherwise. Pressure does nothing. At a third of its size, about one pixel, the line breaks up into dots. Large sizes have blurred edges. A setting makes fast strokes thinner; the sheet does not test it. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-1-precision-settings.webp)

**Mixing** at size 8, shown at 500 %. Covers completely. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-1-precision-mixing.webp)
