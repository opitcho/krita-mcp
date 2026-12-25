# w) Watercolour

Water and pigment that move on paper. The paint stays wet after a stroke, and the next stroke meets it, also in the next call.

![A lake, painted with this brush only](w-watercolour-example.webp)

**How a call looks**, shortened:

```python
draw(doc, layer="lake", brush={"name": "w) Watercolour", "size": 60}, strokes=[
    {"points": [[60, 80], [1340, 80], [1340, 420], [60, 420]], "fill": "cerulean", "pigment": 0.4},   # a wash
    {"wait": 90},                                                                                     # the water runs
    {"points": [[300, 200], [520, 190]], "color": "#c0392b", "size": 90},                             # lands in wet paint: soft
    {"dry": True},
    {"points": [[60, 600, 0.3], [700, 560, 1], [1340, 610, 0.4]], "color": "ultramarine"}])           # lands on dry paint: hard edge
```

| Entry in `strokes` | What it does |
|---|---|
| a line, with `points` or `path` | paint from the brush. Pressure sets the width |
| the same with `fill` | a wash over the whole shape, all at once |
| `"wet"` | water in the brush: 0.1 leaves broken, dry marks, 1.2 is usual, 3 is a puddle |
| `"pigment"` | paint in the water: 0 is clear water, 0.8 is usual, more is darker |
| `"color"` | `"#rrggbb"`, or one of the [paints](paints.md) |
| `"erase": true` | lifts dry paint off the paper. Some paints leave a stain |
| `{"wait": 100}` | the water runs for 100 steps. A wash of the usual wetness is about half dry after 150 |
| `{"dry": true}` | everything on this layer dries now |
| `{"tilt": [0, 8]}` | leans the paper, in degrees to the right and down. It stays so until the next `tilt` |

![Water, pigment, size, wet into wet, water drops and tilt](w-watercolour-settings.webp)

**What was measured**

- A wash at pigment 1 has the colour that was asked for, within a few steps of 255 on average. The grain and the edges differ from it.
- The same strokes give the same pixels, in one call or in many.
- `view` always shows the paint as it looks when dry, so `wait` and `dry` alone do not change the picture. They change what the next stroke meets.
- The deeper the water, the further paint spreads. Broad strokes on freshly wetted paper lose their shape and join. A thin stroke almost dissolves there; after a `wait` it keeps more of its shape. On dry paper the edge is crisp.
- New layers get the blend mode multiply, so the layers below shine through. There is no white paint; white is paper that was left open.
- A big wash of 2400 x 1600 pixels takes about 7 seconds. A painting of 1400 x 1000 with 280 strokes took 20 seconds in five calls.

**What it does not do**

- Water dropped into a half dry wash makes a ring with a lobed or ragged edge. It does not grow fine feathers like cauliflower blooms.
- Paint on different layers does not mix wet. Oil and watercolour cannot share a section.
- New water does not dissolve paint that is dry. Only `erase` lifts it.
- At most 5 different named paints can be wet in the same place of a layer; more are shown in the right colour but behave alike.
- On other animation frames than 0, the paint is dry after each call.
- By hand, the stroke is shown as it will look when dry. The next stroke lands in wet paint. **Dry the paint** in the Agent panel dries the layer.

`make_brush` takes `size`, `water`, `pigment`, `dryness` (0 to 1: how much of the paper's hollows a stroke skips) and `paint`, the name of a paint, which then replaces the brush's colour. The paper cannot be changed.
