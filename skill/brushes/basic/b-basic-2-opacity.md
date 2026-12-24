# b) Basic-2 Opacity

An even line whose strength follows the pressure. The edge is hard.

![Two cherries, with this brush](b-basic-2-opacity-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="cherries", brush={"name": "b) Basic-2 Opacity", "size": 30},
     strokes=[{"points": [[146.2, 475.9, 0.95], [176.2, 464.9, 0.95], [206.3, 454.0, 0.95], [236.4, 443.0, 0.95], [266.5, 432.1, 0.95]], "color": "#b3202c"}, ...])
draw(doc, layer="cherries", brush={"name": "b) Basic-2 Opacity", "size": 26},
     strokes=[{"points": [[317.7, 488.5, 0.26], [312.0, 504.3, 0.39], [302.2, 517.2, 0.5], [288.0, 528.3, 0.57], [271.9, 536.1, 0.6]], "color": "#6d0f22", "opacity": 0.55}, ...])
draw(doc, layer="stem", brush={"name": "b) Basic-2 Opacity", "size": 8, "color": "#5d6b2c"},
     strokes=[{"points": [[473.6, 407.9, 0.52], [461.4, 300.5, 0.81], [431.8, 199.3, 0.81], [392.2, 117.4, 0.52]]}, ...])
```

**Settings** at size 40, shown at 38 %, pressure 0.6 unless the picture says otherwise. Pressure changes how see-through the paint is: pale at 0.2, nearly solid at 0.9. The width stays the same. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](b-basic-2-opacity-settings.webp)

**Mixing** at size 107, shown at 38 %. Covers partly at pressure 0.6: the colour below stays visible. Within one stroke the tone is even; a second stroke makes it darker, and five are solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](b-basic-2-opacity-mixing.webp)
