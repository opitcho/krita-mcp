# y) Screentone Moire

Short bundles of parallel lines that change direction along the stroke.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-screentone-moire-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Screentone Moire", "size": 110, "color": "#2c2f45", "opacity": 1},
     strokes=[{"points": [[265.6, 457.6, 0.6], [291.0, 435.2, 0.6], [318.7, 416.7, 0.6], [342.9, 395.2, 0.6], [369.9, 375.0, 0.6]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Screentone Moire", "size": 110, "color": "#f7ecd2", "opacity": 1},
     strokes=[{"points": [[167.1, 225.2, 0.64], [192.8, 202.4, 0.64], [221.2, 185.1, 0.64], [243.2, 163.8, 0.64], [267.4, 144.6, 0.64]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Screentone Moire", "size": 110, "color": "#2c2f45"},
     strokes=[{"points": [[69.3, 610.7, 0.53], [190.0, 588.1, 0.84], [310.5, 612.6, 0.96], [430.1, 632.1, 0.84], [530.6, 603.8, 0.53]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the lines are: pale at 0.2, clear at 0.9. The distance between the lines stays the same at every size, so a third of the size shows only dashes. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-screentone-moire-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers little: thin lines, open gaps. More layers cross into a denser net. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-screentone-moire-mixing.webp)
