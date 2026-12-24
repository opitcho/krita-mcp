# y) Texture Starfield

Tiny dots, scattered far from the stroke.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-starfield-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Starfield", "size": 160, "color": "#9fb4ff", "opacity": 1},
     strokes=[{"points": [[222.4, 438.2, 0.75], [250.1, 418.2, 0.75], [275.1, 397.2, 0.75], [298.0, 379.1, 0.75], [326.4, 358.7, 0.75]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Starfield", "size": 160, "color": "#fff0c8", "opacity": 1},
     strokes=[{"points": [[149.3, 203.7, 0.8], [176.6, 184.5, 0.8], [199.6, 161.3, 0.8], [227.3, 145.9, 0.8], [255.1, 124.9, 0.8]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Starfield", "size": 120, "color": "#9fb4ff"},
     strokes=[{"points": [[69.3, 609.7, 0.62], [189.6, 588.5, 0.89], [310.1, 612.2, 1], [429.6, 631.8, 0.89], [529.4, 603.7, 0.62]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes little: a few more dots at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-starfield-settings.webp)

**Mixing** at size 160, shown at 25 %. The dots add light to what lies below, so bright dots show on dark paint, and nearly nothing shows on light paint. Five layers are still loose.

![Over another colour, in layers, dragged, and over thick paint](y-texture-starfield-mixing.webp)
