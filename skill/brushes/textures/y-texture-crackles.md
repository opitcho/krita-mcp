# y) Texture Crackles

A net of fine cracks.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-crackles-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Crackles", "size": 200, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[292.9, 461.2, 0.6], [313.6, 438.7, 0.6], [339.2, 421.1, 0.6], [364.4, 397.7, 0.6], [390.5, 382.3, 0.6]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Crackles", "size": 200, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[152.3, 147.9, 0.64], [175.8, 127.8, 0.64], [198.6, 108.1, 0.64], [221.5, 96.7, 0.64]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Crackles", "size": 130, "color": "#2c2f45"},
     strokes=[{"points": [[69.9, 610.0, 0.53], [190.3, 587.6, 0.84], [310.7, 612.0, 0.96], [430.6, 632.3, 0.84], [530.7, 604.3, 0.53]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the cracks are and, a little, their size. The cracks are thin, so they look pale even at 0.9. Below size 60 the net cannot be recognised. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-crackles-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers little: the colour below stays visible between the cracks. Layers make the net denser. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-crackles-mixing.webp)
