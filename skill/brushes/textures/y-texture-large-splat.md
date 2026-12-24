# y) Texture Large Splat

Specks and crumbs, dense in the middle and scattered at the edge.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-large-splat-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Large Splat", "size": 170, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[209.6, 437.0, 0.45], [235.0, 414.8, 0.45], [261.2, 394.5, 0.45], [285.7, 373.7, 0.45], [311.4, 358.7, 0.45]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Large Splat", "size": 170, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[174.9, 229.5, 0.48], [196.1, 207.5, 0.48], [219.6, 188.0, 0.48], [249.9, 170.9, 0.48], [274.8, 150.6, 0.48]]}], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Large Splat", "size": 110, "color": "#2c2f45"},
     strokes=[{"points": [[69.9, 610.0, 0.4], [190.3, 587.6, 0.63], [310.7, 612.0, 0.72], [430.6, 632.3, 0.63], [530.7, 604.3, 0.4]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the specks are. Large sizes scatter coarser specks. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-large-splat-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers well in the middle, with a loose edge. Five layers are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-large-splat-mixing.webp)
