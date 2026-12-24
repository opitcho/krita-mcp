# a) Eraser Small

A square, hard-edged hole. Corners stay visible: the moon in the picture is not quite round.

![Moonlight taken out of a dark layer, with this brush](a-eraser-small-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="night", brush={"name": "a) Eraser Small", "size": 25},
     strokes=[{"points": [[374.7, 172.7, 1], [406.7, 172.7, 1], [438.7, 172.7, 1], [470.7, 172.7, 1], [486.7, 172.7, 1]]}, ...])
draw(doc, layer="night", brush={"name": "a) Eraser Small", "size": 20, "opacity": 0.7},
     strokes=[{"points": [[471.3, 319.2, 0.35], [531.2, 300.8, 0.66], [589.2, 313.7, 0.66], [670.9, 319.4, 0.35]]}, ...])
draw(doc, layer="night", brush={"name": "a) Eraser Small", "size": 8},
     strokes=[{"points": [[362.0, 531.6, 0.35], [397.2, 532.5, 0.52], [432.3, 531.0, 0.35]]}, ...])
```

**Settings** at size 25, shown at 60 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width, not how much is removed. `opacity` below 1 leaves a part of the paint. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](a-eraser-small-settings.webp)

**Mixing** at size 67, shown at 60 %. It removes every colour in the same way, thick paint too, down to the empty layer.

![Over another colour, in layers, dragged, and over thick paint](a-eraser-small-mixing.webp)
