# k) Blender Rake

Many fine parallel lines pulled out of one colour into the next.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-rake-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Rake", "size": 70, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.67], [451.8, 353.9, 0.73], [445.5, 360.9, 0.78], [437.8, 366.8, 0.8]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. At 0.2 nothing, at 0.9 lines about one brush width long. A long straight stroke carries the lines much further. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-rake-settings.webp)

**Mixing** at size 107. Mixes in stripes: yellow lines over blue, with little olive between them.

![Over another colour, in layers, dragged, and over thick paint](k-blender-rake-mixing.webp)
