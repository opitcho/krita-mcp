# x) Filter Blur

Blurs what lies under the stroke. It adds no paint.

![A flower in a meadow, with this brush](x-filter-blur-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="meadow", brush={"name": "x) Filter Blur", "size": 60},
     strokes=[{"points": [[-138.6, 241.4, 1], [-106.6, 241.4, 1], [-74.6, 241.4, 1], [-42.6, 241.4, 1], [-10.6, 241.4, 1]]}, ...])
```

**Settings** at size 15, pressure 0.6 unless the picture says otherwise. Pressure and `opacity` change how strongly the blurred picture replaces the sharp one. The blur itself is a few pixels wide at every size, so on the sheet it shows only as thin mixed lines where yellow meets blue. Several strokes over the same place blur more; the example has three.

![Pressure, size, opacity, tilt, and strokes side by side](x-filter-blur-settings.webp)

**Mixing** at size 40. Mixes two colours only in a narrow strip along their edge. On flat colour nothing changes.

![Over another colour, in layers, dragged, and over thick paint](x-filter-blur-mixing.webp)
