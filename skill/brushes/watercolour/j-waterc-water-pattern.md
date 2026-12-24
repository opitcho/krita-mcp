# j) WaterC Water-Pattern

Adds no paint: it loosens and blurs the paint that is there, with a rough grain. In the example it goes over hills painted with `j) WaterC Basic Round-Grunge`.

![The same hills, painted with this brush only](j-waterc-water-pattern-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="hills", brush={"name": "j) WaterC Water-Pattern", "size": 150, "color": "#7fa6c0"},
     strokes=[{"points": [[130, 70, 0.9], [220, 84, 0.9]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Hardly visible at size 40; large sizes and high pressure show it. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](j-waterc-water-pattern-settings.webp)

**Mixing** at size 107. It smudges the edge between yellow and blue into a narrow, grainy olive zone. It needs paint in the same layer.

![Over another colour, in layers, dragged, and over thick paint](j-waterc-water-pattern-mixing.webp)
