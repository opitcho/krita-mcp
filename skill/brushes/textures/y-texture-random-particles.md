# y) Texture Random Particles

Small, hard crumbs with gaps between them.

![A ball, shaded with strokes that stay inside it, and one open stroke below, with this brush](y-texture-random-particles-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
draw(doc, layer="texture", brush={"name": "y) Texture Random Particles", "size": 150, "color": "#2c2f45", "opacity": 0.8},
     strokes=[{"points": [[257.1, 454.3, 0.52], [277.8, 431.8, 0.52], [303.4, 414.2, 0.52], [328.5, 390.8, 0.52], [354.7, 375.4, 0.52]]}, ...], inside=[...])
draw(doc, layer="light", brush={"name": "y) Texture Random Particles", "size": 150, "color": "#f7ecd2", "opacity": 0.8},
     strokes=[{"points": [[157.7, 213.4, 0.56], [180.9, 191.1, 0.56], [207.1, 171.5, 0.56], [234.4, 153.8, 0.56], [258.9, 133.3, 0.56]]}, ...], inside=[...])
draw(doc, layer="stroke", brush={"name": "y) Texture Random Particles", "size": 110, "color": "#2c2f45"},
     strokes=[{"points": [[69.2, 609.6, 0.46], [189.4, 588.3, 0.73], [310.2, 612.7, 0.84], [430.7, 632.4, 0.73], [530.7, 603.2, 0.46]]}])
```

**Settings** at size 60, shown at 25 %, pressure 0.6 unless the picture says otherwise. Pressure changes size and density only a little. The crumbs stay dark. Tilt does nothing.

![Pressure, size, opacity, tilt, and strokes side by side](y-texture-random-particles-settings.webp)

**Mixing** at size 160, shown at 25 %. Covers where a crumb lies. Five layers still show gaps. It picks up no paint from below.

![Over another colour, in layers, dragged, and over thick paint](y-texture-random-particles-mixing.webp)
