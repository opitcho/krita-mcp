# a) Eraser Circle

A round, hard-edged hole. Removes everything it touches.

![Moonlight taken out of a dark layer, with this brush](a-eraser-circle-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="night", brush={"name": "a) Eraser Circle", "size": 30},
     strokes=[{"points": [[374.7, 170.7, 0.9], [406.7, 170.7, 0.9], [438.7, 170.7, 0.9], [470.7, 170.7, 0.9], [478.7, 170.7, 0.9]]}, ...])
draw(doc, layer="night", brush={"name": "a) Eraser Circle", "size": 22, "opacity": 0.7},
     strokes=[{"points": [[471.3, 319.2, 0.3], [531.2, 300.8, 0.56], [589.2, 313.7, 0.56], [670.9, 319.4, 0.3]]}, ...])
draw(doc, layer="night", brush={"name": "a) Eraser Circle", "size": 9},
     strokes=[{"points": [[362.0, 531.6, 0.33], [397.2, 532.5, 0.48], [432.3, 531.0, 0.33]]}, ...])
```

**Settings** at size 50, shown at 30 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width, not how much is removed. `opacity` below 1 leaves a part of the paint. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](a-eraser-circle-settings.webp)

**Mixing** at size 133, shown at 30 %. It removes every colour in the same way, thick paint too, down to the empty layer.

![Over another colour, in layers, dragged, and over thick paint](a-eraser-circle-mixing.webp)
