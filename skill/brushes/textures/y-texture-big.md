# y) Texture Big

A cloudy, blotchy band without a clear edge.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-big-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Big", "size": 260, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[277.0, 451.7, 0.52], [302.0, 435.6, 0.52], [326.1, 417.8, 0.52], [353.7, 396.6, 0.52], [378.2, 376.5, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Big", "size": 260, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[153.1, 187.8, 0.56], [178.8, 172.0, 0.56], [200.0, 152.6, 0.56], [225.7, 128.8, 0.56], [252.4, 110.6, 0.56]]}], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Big", "size": 140, "color": "#2c2f45"},
     strokes=[{"points": [[70.5, 610.0, 0.46], [190.2, 587.9, 0.73], [310.2, 611.8, 0.84], [429.9, 632.0, 0.73], [530.3, 603.6, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark it is: pale at 0.2, nearly solid at 0.9. Large sizes show more clouds. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-big-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers well, with open spots at the edges. Five layers are solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-big-mixing.webp)
