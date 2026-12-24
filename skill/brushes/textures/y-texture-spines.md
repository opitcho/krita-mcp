# y) Texture Spines

A net of thin, pointed branches.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-spines-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Spines", "size": 130, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[195.1, 424.9, 0.52], [220.2, 408.8, 0.52], [244.2, 391.0, 0.52], [271.9, 369.8, 0.52], [296.3, 349.7, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Spines", "size": 130, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[151.2, 191.1, 0.56], [176.4, 168.2, 0.56], [199.5, 150.6, 0.56], [227.7, 128.7, 0.56], [255.2, 109.9, 0.56]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Spines", "size": 110, "color": "#2c2f45"},
     strokes=[{"points": [[70.7, 609.8, 0.46], [189.9, 587.8, 0.73], [310.3, 612.4, 0.84], [429.6, 632.0, 0.73], [530.4, 604.0, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the branches are: nearly nothing at 0.2, clear at 0.9. Strength also varies at random along the stroke. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-spines-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers little. Layers make the net denser. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-spines-mixing.webp)
