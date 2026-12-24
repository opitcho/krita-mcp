# e) Marker Chisel Smooth

A flat, wide nib. Tilted to the side it gives broad strokes downwards and thin ones sideways. With an upright pen it gives a thin line.

![A mug, with this brush](e-marker-chisel-smooth-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shadow", brush={"name": "e) Marker Chisel Smooth", "size": 60, "color": "#c9c4d6", "opacity": 1},
     strokes=[{"points": [[356, 544, 0.8, 60, 0], [360, 562, 0.8, 60, 0], [356, 580, 0.8, 60, 0]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Chisel Smooth", "size": 60, "color": "#3fa7a0", "opacity": 1},
     strokes=[{"points": [[367.6, 222.1, 0.8, 60, 0], [366.5, 257.0, 0.8, 60, 0], [366.8, 286.5, 0.8, 60, 0], [366.4, 319.6, 0.8, 60, 0], [366.3, 352.2, 0.8, 60, 0]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Chisel Smooth", "size": 24.0, "color": "#6b3f2a", "opacity": 1},
     strokes=[{"points": [[357.6, 160.4, 0.8, 60, 0], [357.6, 184.4, 0.8, 60, 0]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Tilt is the main control. At tilt 0 the line is about a tenth of `size`; at `tilt_x` 60 the nib is as wide as it gets, and the direction of the stroke decides how much of it shows. Pressure changes how dark the paint is, not the width.

![Pressure, size, opacity, tilt, and strokes side by side](e-marker-chisel-smooth-settings.webp)

**Mixing** at size 160, shown at 25 %. At tilt 0, as on this sheet, it leaves thin yellow lines that cover blue well. Layers get darker. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](e-marker-chisel-smooth-mixing.webp)
