# a) Eraser Soft

A round hole with a blurred edge. Light pressure removes only a part of the paint.

![Moonlight taken out of a dark layer, with this brush](a-eraser-soft-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="night", brush={"name": "a) Eraser Soft", "size": 50},
     strokes=[{"points": [[382.7, 182.7, 1], [414.7, 182.7, 1], [446.7, 182.7, 1], [478.7, 182.7, 1]]}, ...])
draw(doc, layer="night", brush={"name": "a) Eraser Soft", "size": 46, "opacity": 0.7},
     strokes=[{"points": [[471.3, 319.2, 0.35], [531.2, 300.8, 0.66], [589.2, 313.7, 0.66], [670.9, 319.4, 0.35]]}, ...])
draw(doc, layer="night", brush={"name": "a) Eraser Soft", "size": 14},
     strokes=[{"points": [[362.0, 531.6, 0.37], [397.2, 532.5, 0.55], [432.3, 531.0, 0.37]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes how much is removed, and the width a little. At pressure 0.6 about a third of the paint is left. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](a-eraser-soft-settings.webp)

**Mixing** at size 160, shown at 25 %. It thins every colour in the same way. One stroke at pressure 0.6 does not go down to the empty layer.

![Over another colour, in layers, dragged, and over thick paint](a-eraser-soft-mixing.webp)
