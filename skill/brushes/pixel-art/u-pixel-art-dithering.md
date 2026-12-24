# u) Pixel Art Dithering

A chessboard pattern: every second pixel is painted, the others stay as they are.

![A potion bottle of 48 by 48 pixels, shown 14 times larger, with this brush](u-pixel-art-dithering-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="pattern", brush={"name": "u) Pixel Art Dithering", "size": 8},
     strokes=[{"points": [[28, 27, 1], [28, 40, 1]], "color": "#5a2b80", "size": 5}, ...], inside=[...])
```

**Settings** at size 12, shown at 125 %, pressure 0.6 unless the picture says otherwise. Pressure changes the width, not the pattern. The pattern keeps its place on the canvas, so strokes fit together. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](u-pixel-art-dithering-settings.webp)

**Mixing** at size 32, shown at 125 %. Two colours mix only for the eye. More layers change nothing, because they hit the same pixels. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](u-pixel-art-dithering-mixing.webp)
