# c) Pencil-1 Hard

A light grey line with soft edges. It stays pale even at full pressure.

![The same mushroom, drawn with this pencil only](c-pencil-1-hard-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 7, shading at size 7:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil-1 Hard", "size": 7, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.58], [161.2, 236.4, 0.68], [193.1, 198.7, 0.77], [223.5, 175.0, 0.85], [255.3, 156.9, 0.91]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil-1 Hard", "size": 7, "color": "#2b2b2b"},
     strokes=[{"points": [[510.0, 239.9, 0.39], [525.1, 281.2, 0.74], [512.7, 320.7, 0.39]]}, ...])
```

**Settings** at size 10, pressure 0.6 unless the picture says otherwise. Pressure changes how dark the line is, not its width. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-1-hard-settings.webp)

**Mixing** at size 27. Covers little: yellow over blue is a faint line. Five layers of one colour are clearly darker than two. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-1-hard-mixing.webp)
