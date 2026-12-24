# k) Blender Basic

Soft smears that fade out along the stroke.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-basic-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Basic", "size": 50, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.71], [451.8, 353.9, 0.78], [445.5, 360.9, 0.83], [437.8, 366.8, 0.85]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure decides how far paint is pulled: a dent at 0.5, several brush widths at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-basic-settings.webp)

**Mixing** at size 107. Yellow and blue become olive in a narrow zone, never green. A stroke at pressure 0.6 pulls colour for less than one brush width. Over blue lines it leaves a pale, blurred band.

![Over another colour, in layers, dragged, and over thick paint](k-blender-basic-mixing.webp)
