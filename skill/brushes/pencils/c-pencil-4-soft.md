# c) Pencil-4 Soft

A medium grey line with a fibrous texture.

![The same mushroom, drawn with this pencil only](c-pencil-4-soft-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 10, shading at size 20:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil-4 Soft", "size": 10, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.55], [161.2, 236.4, 0.64], [193.1, 198.7, 0.73], [223.5, 175.0, 0.8], [255.3, 156.9, 0.87]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil-4 Soft", "size": 20, "color": "#2b2b2b"},
     strokes=[{"points": [[506.5, 237.1, 0.31], [521.7, 278.6, 0.59], [512.6, 321.8, 0.31]]}, ...])
```

**Settings** at size 16, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the line is, over a wide range. Large sizes show long fibres. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-4-soft-settings.webp)

**Mixing** at size 43. Covers partly. Layers of one colour get darker. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-4-soft-mixing.webp)
