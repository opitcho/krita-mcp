# e) Marker Plain (mypaint)

A see-through band with straight ends and fine stripes across it.

![A mug, with this brush](e-marker-plain-mypaint-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shadow", brush={"name": "e) Marker Plain (mypaint)", "size": 44, "color": "#c9c4d6", "opacity": 1},
     strokes=[{"points": [[200, 556.0, 0.72], [420, 560.0, 0.72], [620, 552.0, 0.72]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Plain (mypaint)", "size": 44, "color": "#3fa7a0", "opacity": 1},
     strokes=[{"points": [[392.8, 214.1, 0.8], [391.8, 246.2, 0.8], [391.0, 280.6, 0.8], [392.8, 311.8, 0.8], [391.6, 342.9, 0.8]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Plain (mypaint)", "size": 17.6, "color": "#6b3f2a", "opacity": 1},
     strokes=[{"points": [[198.4, 167.0, 0.8], [230.4, 167.0, 0.8], [262.4, 167.0, 0.8], [294.4, 167.0, 0.8], [326.4, 167.0, 0.8]]}, ...])
```

**Settings** at size 36, shown at 42 %, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the paint is: pale at 0.2, dark at 0.9. The width stays the same. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](e-marker-plain-mypaint-settings.webp)

**Mixing** at size 96, shown at 42 %. Covers about half at pressure 0.6. Layers get darker, five are nearly solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](e-marker-plain-mypaint-mixing.webp)
