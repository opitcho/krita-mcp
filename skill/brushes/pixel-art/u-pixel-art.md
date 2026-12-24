# u) Pixel Art

Whole pixels of one colour, without soft edges.

![A potion bottle of 48 by 48 pixels, shown 14 times larger, with this brush](u-pixel-art-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="bottle", brush={"name": "u) Pixel Art", "size": 1},
     strokes=[{"points": [[30.5, 31.5, 1], [37.5, 31.5, 1]], "straight": true, "color": "#5a2b80"}, ...])
```

**Settings** at size 4, shown at 375 %, pressure 0.6 unless the picture says otherwise. Pressure and tilt do nothing. At size 1 a stroke is one pixel wide. At larger sizes the tip is round, with stepped edges. `opacity` works.

![Pressure, size, opacity, tilt, and strokes side by side](u-pixel-art-settings.webp)

**Mixing** at size 11, shown at 375 %. Covers completely. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](u-pixel-art-mixing.webp)
