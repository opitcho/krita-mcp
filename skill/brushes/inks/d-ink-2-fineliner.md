# d) Ink-2 Fineliner

An even line with round ends, like a felt pen.

![A snail, with this brush](d-ink-2-fineliner-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shell", brush={"name": "d) Ink-2 Fineliner", "size": 5, "color": "#1d1b22"},
     strokes=[{"points": [[276.5, 192.8, 0.26], [280.3, 215.8, 0.26]]}, ...])
draw(doc, layer="body", brush={"name": "d) Ink-2 Fineliner", "size": 5, "color": "#1d1b22"},
     strokes=[{"points": [[243.1, 437.2, 0.23], [250.3, 425.5, 0.36], [259.4, 405.3, 0.23]]}, ...])
draw(doc, layer="ground", brush={"name": "d) Ink-2 Fineliner", "size": 5, "color": "#1d1b22"},
     strokes=[{"points": [[110.3, 483.9, 0.33], [275.5, 485.7, 0.64], [440.4, 483.5, 0.33]]}, ...])
```

**Settings** at size 5, shown at 300 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width only a little. A setting makes fast strokes thinner; the sheet does not test it. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](d-ink-2-fineliner-settings.webp)

**Mixing** at size 13, shown at 300 %. Covers completely, also thick paint. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](d-ink-2-fineliner-mixing.webp)
