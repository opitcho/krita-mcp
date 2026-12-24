# y) Texture Wood Fiber

A band of fine, wavy lines along the stroke.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-wood-fiber-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Wood Fiber", "size": 80, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[237.7, 444.5, 0.52], [265.1, 425.6, 0.52], [291.0, 404.2, 0.52], [312.2, 382.0, 0.52], [341.2, 365.1, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Wood Fiber", "size": 80, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[167.0, 221.9, 0.56], [190.2, 198.9, 0.56], [216.9, 181.4, 0.56], [241.9, 159.4, 0.56], [267.6, 141.8, 0.56]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Wood Fiber", "size": 80, "color": "#2c2f45"},
     strokes=[{"points": [[69.9, 610.7, 0.46], [190.5, 588.1, 0.73], [309.3, 611.5, 0.84], [429.7, 632.5, 0.73], [530.7, 603.2, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the lines are: pale at 0.2, dark at 0.9. The band turns with the stroke. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-wood-fiber-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers partly: gaps between the lines stay open. Five layers are dark, with thin gaps. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-wood-fiber-mixing.webp)
