# k) Blender Pixelize

Square blocks, each in one colour.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-pixelize-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Pixelize", "size": 16, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.67], [451.8, 353.9, 0.73], [445.5, 360.9, 0.78], [437.8, 366.8, 0.8]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. The size sets the blocks. Pressure and tilt change nothing; opacity 0.3 makes the blocks see-through.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-pixelize-settings.webp)

**Mixing** at size 107. Does not mix: every block takes one colour that is already there, so edges turn into steps.

![Over another colour, in layers, dragged, and over thick paint](k-blender-pixelize-mixing.webp)
