# y) Texture Noise

A pale, smoky band of small strokes in all directions.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-noise-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Noise", "size": 120, "color": "#2c2f45", "opacity": 1},
     strokes=[{"points": [[240.6, 446.3, 0.64], [261.3, 423.7, 0.64], [286.9, 406.1, 0.64], [312.1, 382.7, 0.64], [338.2, 367.4, 0.64]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Noise", "size": 120, "color": "#f7ecd2", "opacity": 1},
     strokes=[{"points": [[145.0, 180.3, 0.68], [167.8, 160.8, 0.68], [194.0, 142.6, 0.68], [218.7, 123.8, 0.68], [243.8, 100.4, 0.68]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Noise", "size": 100, "color": "#2c2f45"},
     strokes=[{"points": [[69.7, 609.5, 0.56], [189.4, 588.5, 0.88], [309.8, 612.0, 1], [430.2, 632.7, 0.88], [529.4, 603.6, 0.56]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark it is: pale at 0.2, medium grey at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-noise-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers partly. Layers get darker, five are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-noise-mixing.webp)
