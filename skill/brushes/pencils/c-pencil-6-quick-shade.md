# c) Pencil-6 Quick Shade

A soft, grey, broad line for shading.

![The same mushroom, drawn with this pencil only](c-pencil-6-quick-shade-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 11, shading at size 60:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil-6 Quick Shade", "size": 11, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.5], [161.2, 236.4, 0.58], [193.1, 198.7, 0.65], [223.5, 175.0, 0.72], [255.3, 156.9, 0.77]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil-6 Quick Shade", "size": 60, "color": "#2b2b2b"},
     strokes=[{"points": [[498.1, 226.6, 0.25], [513.1, 274.0, 0.47], [496.2, 322.8, 0.25]]}, ...])
```

**Settings** at size 60, pressure 0.6 unless the picture says otherwise. Pressure changes how dark it is. Large sizes overlap into smooth tone. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-6-quick-shade-settings.webp)

**Mixing** at size 160. Covers partly. Layers of one colour get darker. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-6-quick-shade-mixing.webp)
