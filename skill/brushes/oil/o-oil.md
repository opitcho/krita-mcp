# o) Oil

A thick stroke with bristle marks, raised edges and a ragged end. Its paint runs out along the stroke.

![Two lemons on a blue cloth, with this brush](o-oil-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="wall", brush={"name": "o) Oil", "size": 60, "color": "#8d8a6a"},
     strokes=[{"points": [[747.7, 329.2, 0.68], [762.8, 293.8, 0.85], [778.0, 237.8, 0.9], [793.1, 211.0, 0.82], [808.2, 150.9, 0.64]], "size": 76.2, "color": "#7d8468"}, ...])
draw(doc, layer="cloth", brush={"name": "o) Oil", "size": 60, "color": "#8d8a6a"},
     strokes=[{"points": [[164.0, 674.3, 0.68], [228.2, 673.0, 0.85], [292.3, 663.9, 0.9], [356.4, 657.8, 0.82], [420.6, 658.5, 0.64]], "size": 53.4, "color": "#4a70a8"}, ...])
draw(doc, layer="lemons", brush={"name": "o) Oil", "size": 60, "color": "#8d8a6a"},
     strokes=[{"points": [[283.9, 364.2, 0.64], [299.2, 358.6, 0.78], [314.8, 354.0, 0.87], [330.6, 350.2, 0.9], [346.6, 347.3, 0.86]], "size": 21.4, "color": "#e8bb25"}, ...])
```

**Settings** at size 30, shown at 50 %, pressure 0.6 unless the picture says otherwise. Pressure decides how many bristles touch: a light stroke splits into lines earlier. The width follows `size` only, unless the stroke has `taper`. At a size of 10 pixels the stroke is a plain line that gets thinner. Tilt does nothing. `opacity` below 1 makes a thin film without ridges. `taper`, `round`, `grain` and `colors` are explained in [SKILL.md](../../SKILL.md#oil-paint).

![Pressure, size, opacity, tilt, and strokes side by side](o-oil-settings.webp)

**Mixing** at size 80, shown at 50 %. Paint that is still wet is dragged along in streaks, and the two colours stay side by side. More layers of one colour get thicker, not darker. Paint that other brushes left counts as dry.

![Over another colour, in layers, dragged, and over thick paint](o-oil-mixing.webp)
