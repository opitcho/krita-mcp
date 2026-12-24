# x) Filter Sharpen

Makes edges under the stroke harder: the light side gets lighter, the dark side darker. It adds no paint.

![A flower in a meadow, with this brush](x-filter-sharpen-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="meadow", brush={"name": "x) Filter Sharpen", "size": 60},
     strokes=[{"points": [[213.4, 211.4, 0.8], [245.4, 211.4, 0.8], [277.4, 211.4, 0.8], [309.4, 211.4, 0.8], [341.4, 211.4, 0.8]]}, ...])
```

**Settings** at size 15, pressure 0.6 unless the picture says otherwise. Pressure and `opacity` change how strongly it works. The effect is a pixel or two wide at every size, so on the sheet it shows only as thin lines along the edges.

![Pressure, size, opacity, tilt, and strokes side by side](x-filter-sharpen-settings.webp)

**Mixing** at size 40. Mixes nothing. On flat colour nothing changes.

![Over another colour, in layers, dragged, and over thick paint](x-filter-sharpen-mixing.webp)
