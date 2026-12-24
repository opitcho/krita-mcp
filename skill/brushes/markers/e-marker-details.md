# e) Marker Details

A smooth, solid line with a round, slightly soft edge.

![A mug, with this brush](e-marker-details-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shadow", brush={"name": "e) Marker Details", "size": 50, "color": "#c9c4d6", "opacity": 1},
     strokes=[{"points": [[200, 556.0, 0.72], [420, 560.0, 0.72], [620, 552.0, 0.72]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Details", "size": 50, "color": "#3fa7a0", "opacity": 1},
     strokes=[{"points": [[367.6, 222.1, 0.8], [366.5, 257.0, 0.8], [366.8, 286.5, 0.8], [366.4, 319.6, 0.8], [366.3, 352.2, 0.8]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Details", "size": 20.0, "color": "#6b3f2a", "opacity": 1},
     strokes=[{"points": [[206.4, 164.8, 0.8], [238.4, 164.8, 0.8], [270.4, 164.8, 0.8], [302.4, 164.8, 0.8], [334.4, 164.8, 0.8]]}, ...])
```

**Settings** at size 20, shown at 75 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the paint is and, a little, the width: pale at 0.2, solid at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](e-marker-details-settings.webp)

**Mixing** at size 53, shown at 75 %. Covers well at pressure 0.6. Two layers are solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](e-marker-details-mixing.webp)
