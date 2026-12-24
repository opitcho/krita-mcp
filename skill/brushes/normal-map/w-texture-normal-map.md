# w) Texture Normal Map

A colour that stands for a direction. The colour of the brush does not matter.

![A round button for a 3D program, with this brush](w-texture-normal-map-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="button", brush={"name": "w) Texture Normal Map", "size": 52},
     strokes=[{"points": [[219.3, 469.2, 1, -25.4, 28.2], [209.2, 461.8, 1, -25.4, 28.2], [199.6, 453.8, 1, -25.4, 28.2], [190.5, 445.0, 1, -25.4, 28.2], [182.1, 435.7, 1, -25.4, 28.2]]}, ...])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. The tilt decides the colour: blue-violet for an upright pen, towards red when it leans right, turquoise left, green up, purple-red down. More tilt gives a stronger colour. Pressure changes width and strength; at 1 the paint is solid.

![Pressure, size, opacity, tilt, and strokes side by side](w-texture-normal-map-settings.webp)

**Mixing** at size 160, shown at 25 %. It lays its own colour over the one below, half see-through at pressure 0.6. In a normal map only full pressure keeps the directions exact.

![Over another colour, in layers, dragged, and over thick paint](w-texture-normal-map-mixing.webp)
