# y) Texture Reptile

Rounded scales with thin gaps.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-reptile-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Reptile", "size": 100, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[227.5, 442.5, 0.52], [248.2, 420.0, 0.52], [273.8, 402.4, 0.52], [299.0, 379.0, 0.52], [325.1, 363.6, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Reptile", "size": 100, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[157.7, 211.1, 0.56], [184.6, 189.7, 0.56], [207.0, 172.2, 0.56], [234.7, 152.8, 0.56], [260.7, 134.7, 0.56]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Reptile", "size": 100, "color": "#2c2f45"},
     strokes=[{"points": [[69.8, 609.5, 0.46], [190.7, 588.4, 0.73], [310.1, 612.5, 0.84], [429.6, 632.1, 0.73], [530.7, 603.4, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes size and strength of the scales: small pale spots at 0.2, dark touching scales at 0.9. The pattern keeps its place on the canvas, so strokes fit together. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-reptile-settings.webp)

**Mixing** at size 160, shown at 25 %. Scales cover well, the gaps stay open, also after five layers. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-reptile-mixing.webp)
