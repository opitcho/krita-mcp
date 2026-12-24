# c) Pencil 1 Sketch (mypaint)

A small dark line that spreads into soft blots when it is larger.

![The same mushroom, drawn with this pencil only](c-pencil-1-sketch-mypaint-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 2.5, shading at size 3.5:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil 1 Sketch (mypaint)", "size": 2.5, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.41], [161.2, 236.4, 0.47], [193.1, 198.7, 0.54], [223.5, 175.0, 0.59], [255.3, 156.9, 0.64]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil 1 Sketch (mypaint)", "size": 3.5, "color": "#2b2b2b"},
     strokes=[{"points": [[507.6, 237.6, 0.2], [523.3, 279.8, 0.39], [511.2, 321.5, 0.2]]}, ...])
```

**Settings** at size 3, pressure 0.6 unless the picture says otherwise. Pressure makes the line much darker and wider. A size of 3 gives a line of several pixels: MyPaint brushes count size differently. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-1-sketch-mypaint-settings.webp)

**Mixing** at size 8. Covers well at high pressure. Layers of one colour get darker quickly. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-1-sketch-mypaint-mixing.webp)
