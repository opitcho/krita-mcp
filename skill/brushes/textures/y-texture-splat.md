# y) Texture Splat

Single round drops, scattered widely.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-splat-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Splat", "size": 120, "color": "#2c2f45", "opacity": 1},
     strokes=[{"points": [[222.4, 438.2, 0.75], [250.1, 418.2, 0.75], [275.1, 397.2, 0.75], [298.0, 379.1, 0.75], [326.4, 358.7, 0.75]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Splat", "size": 120, "color": "#f7ecd2", "opacity": 1},
     strokes=[{"points": [[149.3, 203.7, 0.8], [176.6, 184.5, 0.8], [199.6, 161.3, 0.8], [227.3, 145.9, 0.8], [255.1, 124.9, 0.8]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Splat", "size": 110, "color": "#2c2f45"},
     strokes=[{"points": [[69.3, 609.7, 0.62], [189.6, 588.5, 0.89], [310.1, 612.2, 1], [429.6, 631.8, 0.89], [529.4, 603.7, 0.62]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the drops are: nothing visible at 0.2, clear at 0.9. The size of each drop is random. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-splat-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers only where a drop falls. Five layers are still loose. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-splat-mixing.webp)
