# m) RGBA 03 Rake

A few separate thin lines side by side.

![The same sunflower, painted with this brush only](m-rgba-03-rake-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="background", brush={"name": "m) RGBA 03 Rake", "size": 132, "color": "#3f7f8f"},
     strokes=[{"color": "#418795", "size": 136.4, "points": [[-58.7, 69.4, 0.84], [-28.1, 41.9, 0.92], [-1.7, 11.4, 0.95], [18.4, -23.6, 0.92]]}, ...])
draw(doc, layer="flower", brush={"name": "m) RGBA 03 Rake", "size": 79, "color": "#f2b72a"},
     strokes=[{"color": "#4f8033", "size": 52.8, "points": [[412.0, 350.0, 0.95], [429.3, 421.5, 0.95], [440.5, 493.6, 0.95], [443.3, 566.5, 0.95]]}, ...])
```

**Settings** at size 40, pressure 0.6 unless the picture says otherwise. Below pressure 0.6 it is one thin line; at 0.9 it splits into three or more. Strokes side by side look like corrugated metal. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](m-rgba-03-rake-settings.webp)

**Mixing** at size 107. Each line covers: yellow over blue is a dull yellow. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](m-rgba-03-rake-mixing.webp)
