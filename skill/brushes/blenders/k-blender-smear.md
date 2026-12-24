# k) Blender Smear

Smears with a clear front edge, as with a finger.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-smear-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Smear", "size": 46, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.67], [451.8, 353.9, 0.73], [445.5, 360.9, 0.78], [437.8, 366.8, 0.8]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure decides how far: a round dent at 0.5, a drawn-out smear at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-smear-settings.webp)

**Mixing** at size 107. Moves paint more than it mixes it: yellow stays yellow where it enters the blue. Blue lines are bent in the direction of the stroke.

![Over another colour, in layers, dragged, and over thick paint](k-blender-smear-mixing.webp)
