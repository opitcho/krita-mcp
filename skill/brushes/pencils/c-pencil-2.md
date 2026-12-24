# c) Pencil-2

A thin, clean, dark line.

![The same mushroom, drawn with this pencil only](c-pencil-2-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 6, shading at size 7:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil-2", "size": 6, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.44], [161.2, 236.4, 0.51], [193.1, 198.7, 0.57], [223.5, 175.0, 0.63], [255.3, 156.9, 0.68]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil-2", "size": 7, "color": "#2b2b2b"},
     strokes=[{"points": [[507.6, 237.6, 0.21], [523.3, 279.8, 0.41], [511.2, 321.5, 0.21]]}, ...])
```

**Settings** at size 10, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the line is, not its width. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-2-settings.webp)

**Mixing** at size 27. Covers partly. Layers of one colour get darker. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-2-mixing.webp)
