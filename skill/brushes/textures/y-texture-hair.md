# y) Texture Hair

Five or six parallel strands, each solid with a tapered end.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-hair-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Hair", "size": 70, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[222.6, 439.3, 0.52], [248.2, 420.1, 0.52], [276.2, 399.2, 0.52], [298.7, 380.7, 0.52], [324.8, 363.0, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Hair", "size": 70, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[154.3, 204.2, 0.56], [175.0, 182.0, 0.56], [202.9, 165.1, 0.56], [226.1, 144.5, 0.56], [255.3, 126.8, 0.56]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Hair", "size": 70, "color": "#2c2f45"},
     strokes=[{"points": [[69.9, 610.3, 0.46], [190.4, 588.5, 0.73], [309.7, 611.7, 0.84], [430.4, 631.3, 0.73], [530.6, 603.7, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes strength and, a little, the width: pale at 0.2, black from 0.5. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-hair-settings.webp)

**Mixing** at size 160, shown at 25 %. Each strand covers completely; the gaps stay open, also after five layers. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-hair-mixing.webp)
