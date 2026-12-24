# y) Texture Spray

A cloud of drops, much wider than `size`.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-spray-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Spray", "size": 100, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[227.5, 442.5, 0.45], [248.2, 420.0, 0.45], [273.8, 402.4, 0.45], [299.0, 379.0, 0.45], [325.1, 363.6, 0.45]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Spray", "size": 100, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[157.7, 211.1, 0.48], [184.6, 189.7, 0.48], [207.0, 172.2, 0.48], [234.7, 152.8, 0.48], [260.7, 134.7, 0.48]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Spray", "size": 40, "color": "#2c2f45"},
     strokes=[{"points": [[69.8, 609.5, 0.4], [190.7, 588.4, 0.63], [310.1, 612.5, 0.72], [429.6, 632.1, 0.63], [530.7, 603.4, 0.4]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark and dense the cloud is. At size 60 the drops spread over about 150 pixels. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-spray-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers partly, with a loose edge. Five layers are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-spray-mixing.webp)
