# e) Marker Medium (mypaint)

A pale, see-through band with soft edges. It takes up colour from what lies below.

![A mug, with this brush](e-marker-medium-mypaint-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="shadow", brush={"name": "e) Marker Medium (mypaint)", "size": 44, "color": "#c9c4d6", "opacity": 1},
     strokes=[{"points": [[200, 556.0, 0.9], [420, 560.0, 0.9], [620, 552.0, 0.9]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Medium (mypaint)", "size": 44, "color": "#3fa7a0", "opacity": 1},
     strokes=[{"points": [[462, 250, 1], [530, 236, 1], [566, 290, 1], [548, 364, 1], [448, 410, 1]]}, ...])
draw(doc, layer="color", brush={"name": "e) Marker Medium (mypaint)", "size": 17.6, "color": "#6b3f2a", "opacity": 1},
     strokes=[{"points": [[294.4, 149.8, 1], [326.4, 149.8, 1], [342.4, 149.8, 1]]}, ...])
```

**Settings** at size 20, shown at 75 %, pressure 0.6 unless the picture says otherwise. Pressure changes nearly nothing. The paint stays pale even at `opacity` 1; the example paints every stroke three times. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](e-marker-medium-mypaint-settings.webp)

**Mixing** at size 53, shown at 75 %. Mixes: yellow over blue turns grey-green, and it carries blue a little way out of the blue area. Even five layers stay pale.

![Over another colour, in layers, dragged, and over thick paint](e-marker-medium-mypaint-mixing.webp)
