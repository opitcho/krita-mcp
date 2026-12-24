# y) Screentone Pressure

A grid of dots. The dots get larger and darker with pressure.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-screentone-pressure-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Screentone Pressure", "size": 60, "color": "#2c2f45", "opacity": 1},
     strokes=[{"points": [[240.3, 443.2, 0.45], [263.6, 425.1, 0.45], [285.2, 402.4, 0.45], [316.1, 381.3, 0.45], [338.8, 363.4, 0.45]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Screentone Pressure", "size": 60, "color": "#f7ecd2", "opacity": 1},
     strokes=[{"points": [[147.5, 178.1, 0.48], [168.3, 158.7, 0.48], [193.3, 139.3, 0.48], [217.7, 120.2, 0.48], [245.3, 100.1, 0.48]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Screentone Pressure", "size": 60, "color": "#2c2f45"},
     strokes=[{"points": [[70.1, 610.3, 0.4], [189.5, 587.6, 0.63], [310.7, 611.5, 0.72], [430.0, 631.9, 0.63], [530.4, 604.6, 0.4]]}])
```

**Settings** at size 55, shown at 27 %, pressure 0.6 unless the picture says otherwise. Pressure is the main control: tiny pale dots at 0.2, large dark ones at 0.9. The grid keeps its place on the canvas, so strokes fit together. The sheet is reduced, so the dots look like flat grey. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-screentone-pressure-settings.webp)

**Mixing** at size 147, shown at 27 %. Two colours mix only for the eye. More layers change little. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-screentone-pressure-mixing.webp)
