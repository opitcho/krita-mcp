# k) Blender Knife Edge

Thin, sharp slivers of colour pulled out of one area into the next.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-knife-edge-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Knife Edge", "size": 46, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.67], [451.8, 353.9, 0.73], [445.5, 360.9, 0.78], [437.8, 366.8, 0.8]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. At 0.2 almost nothing, from 0.5 on full strength. Large sizes split into two lines. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-knife-edge-settings.webp)

**Mixing** at size 107. Does not mix: it moves clean yellow far into the blue, and blue into the yellow, with hard edges. It scrapes clean gaps into blue lines.

![Over another colour, in layers, dragged, and over thick paint](k-blender-knife-edge-mixing.webp)
