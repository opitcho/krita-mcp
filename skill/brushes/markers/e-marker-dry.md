# e) Marker Dry

A flat, see-through band with straight ends. Overlaps stay visible as darker stripes.

![A mug, with this brush](e-marker-dry-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shadow", brush={"name": "e) Marker Dry", "size": 50, "color": "#c9c4d6", "opacity": 1},
     strokes=[{"points": [[200, 556.0, 0.81, 60, 0], [420, 560.0, 0.81, 60, 0], [620, 552.0, 0.81, 60, 0]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Dry", "size": 50, "color": "#3fa7a0", "opacity": 1},
     strokes=[{"points": [[366.1, 222.3, 0.9, 60, 0], [365.0, 256.0, 0.9, 60, 0], [366.4, 288.5, 0.9, 60, 0], [364.4, 318.9, 0.9, 60, 0], [366.7, 350.5, 0.9, 60, 0]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Dry", "size": 20.0, "color": "#6b3f2a", "opacity": 1},
     strokes=[{"points": [[206.4, 163.9, 0.9, 60, 0], [238.4, 163.9, 0.9, 60, 0], [270.4, 163.9, 0.9, 60, 0], [302.4, 163.9, 0.9, 60, 0], [334.4, 163.9, 0.9, 60, 0]]}, ...])
```

**Settings** at size 35, shown at 43 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the paint is: nothing at 0.2, pale at 0.5, dark at 0.9. The width stays the same. On the sheet, tilt changes almost nothing.

![Pressure, size, opacity, tilt, and strokes side by side](e-marker-dry-settings.webp)

**Mixing** at size 93, shown at 43 %. Covers little at pressure 0.6: the colour below shines through. Five layers of one colour are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](e-marker-dry-mixing.webp)
