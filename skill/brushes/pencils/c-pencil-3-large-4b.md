# c) Pencil-3 Large 4B

A dark, grainy line. The paper grain stays visible in every stroke.

![The same mushroom, drawn with this pencil only](c-pencil-3-large-4b-example.webp)

**The calls behind the picture**, shortened to one stroke each. Lines at size 8, shading at size 16:

```python
draw(doc, layer="lines", brush={"name": "c) Pencil-3 Large 4B", "size": 8, "color": "#2b2b2b"},
     strokes=[{"points": [[129.6, 318.1, 0.36], [161.2, 236.4, 0.42], [193.1, 198.7, 0.48], [223.5, 175.0, 0.52], [255.3, 156.9, 0.56]]}, ...])
draw(doc, layer="shading", brush={"name": "c) Pencil-3 Large 4B", "size": 16, "color": "#2b2b2b"},
     strokes=[{"points": [[514.8, 245.1, 0.19], [529.2, 282.5, 0.36], [521.5, 320.4, 0.19]]}, ...])
```

**Settings** at size 10, pressure 0.6 unless the picture says otherwise. Light pressure leaves only scattered grain. From pressure 0.5 the line is dark, and more pressure changes little. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](c-pencil-3-large-4b-settings.webp)

**Mixing** at size 27. Covers well: yellow over blue stays yellow, with blue in the grain. Two layers of one colour are nearly solid, five are solid. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](c-pencil-3-large-4b-mixing.webp)
