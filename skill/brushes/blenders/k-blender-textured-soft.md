# k) Blender Textured Soft

Soft smears made of fine streaks.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-textured-soft-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Textured Soft", "size": 50, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.71], [451.8, 353.9, 0.78], [445.5, 360.9, 0.83], [437.8, 366.8, 0.85]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure decides how far: hardly visible at 0.5, long and faint at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-textured-soft-settings.webp)

**Mixing** at size 107. Yellow and blue become olive in a narrow zone, never green. The transition is streaky, not even.

![Over another colour, in layers, dragged, and over thick paint](k-blender-textured-soft-mixing.webp)
