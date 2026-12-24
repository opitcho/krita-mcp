# u) Pixel Art Fill

A hard, round tip without soft edges.

![A potion bottle of 48 by 48 pixels, shown 14 times larger, with this brush](u-pixel-art-fill-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="bottle", brush={"name": "u) Pixel Art Fill", "size": 5},
     strokes=[{"points": [[12.5, 27.5, 1], [35.5, 27.5, 1]], "straight": true, "color": "#7a3fa0"}, ...])
```

**Settings** at size 12, shown at 125 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width: two pixels at 0.2, nearly the full size at 0.9. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](u-pixel-art-fill-settings.webp)

**Mixing** at size 32, shown at 125 %. Covers completely. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](u-pixel-art-fill-mixing.webp)
