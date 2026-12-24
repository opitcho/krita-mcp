# y) Screentones Regular

A grid of equal dots.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-screentones-regular-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Screentones Regular", "size": 60, "color": "#2c2f45", "opacity": 1},
     strokes=[{"points": [[240.3, 443.2, 0.6], [263.6, 425.1, 0.6], [285.2, 402.4, 0.6], [316.1, 381.3, 0.6], [338.8, 363.4, 0.6]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Screentones Regular", "size": 60, "color": "#f7ecd2", "opacity": 1},
     strokes=[{"points": [[147.5, 178.1, 0.64], [168.3, 158.7, 0.64], [193.3, 139.3, 0.64], [217.7, 120.2, 0.64], [245.3, 100.1, 0.64]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Screentones Regular", "size": 60, "color": "#2c2f45"},
     strokes=[{"points": [[70.1, 610.3, 0.53], [189.5, 587.6, 0.84], [310.7, 611.5, 0.96], [430.0, 631.9, 0.84], [530.4, 604.6, 0.53]]}])
```

**Settings** at size 40, shown at 38 %, pressure 0.6 unless the picture says otherwise. Pressure changes only the width of the stroke: nothing visible at 0.2, broad at 0.9. The dots stay the same, and the grid keeps its place on the canvas. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-screentones-regular-settings.webp)

**Mixing** at size 107, shown at 38 %. Two colours mix only for the eye. More layers change nothing. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-screentones-regular-mixing.webp)
