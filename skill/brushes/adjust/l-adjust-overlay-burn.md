# l) Adjust Overlay Burn

Makes light paint lighter or warmer and dark paint darker, in the hue of the brush.

![Before](before.webp)

![The same strokes over the street, with this brush only](l-adjust-overlay-burn-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="street", brush={"name": "l) Adjust Overlay Burn", "size": 330, "color": "#ffb347"},
     strokes=[{"color": "#ffb347", "size": 330, "points": [[419, 140, 0.7], [419, 200, 0.7]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Pressure changes the strength. Dark grey deepens the yellow to orange and the blue to navy. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](l-adjust-overlay-burn-settings.webp)

**Mixing** at size 107. Yellow over blue becomes a dull blue green; over yellow it gets brighter.

![Over another colour, in layers, dragged, and over thick paint](l-adjust-overlay-burn-mixing.webp)
