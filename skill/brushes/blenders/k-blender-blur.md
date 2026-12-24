# k) Blender Blur

An even blur without a direction.

![Before](before.webp)

![The same strokes over the apple, with this brush only](k-blender-blur-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="apple", brush={"name": "k) Blender Blur", "size": 54, "color": "#c23a2b"},
     strokes=[{"points": [[456.4, 346.2, 0.75], [451.8, 353.9, 0.83], [445.5, 360.9, 0.88], [437.8, 366.8, 0.9]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes the strength only a little; the size decides how wide the blur is. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](k-blender-blur-settings.webp)

**Mixing** at size 107. Yellow and blue become olive in a narrow zone, never green. It does not carry colour along, it only softens the edge that the stroke crosses.

![Over another colour, in layers, dragged, and over thick paint](k-blender-blur-mixing.webp)
