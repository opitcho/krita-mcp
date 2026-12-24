# Make a brush

`make_brush` copies an existing brush and changes the copy. The new brush can be used at once, also by hand in Krita.

```python
make_brush(name="soft graphite", base="c) Pencil-3 Large 4B", texture="images/grain.png",
           settings={"texture_scale": 0.4})
```

## What goes in

| Argument | What it is |
|---|---|
| `name` | The name of the new brush. The same name again makes a new version. Installed brushes cannot be overwritten |
| `base` | Any existing brush. It decides the engine, and so which settings exist. See [brushes/index.md](brushes/index.md) |
| `tip` | The shape that is stamped along the stroke: one picture, or a list of versions of the same mark |
| `texture` | The paper or grain that shows through the stroke |
| `settings` | Everything else. See [brush-settings.md](brush-settings.md) |

**Pictures.** The server turns them to greyscale. Dark means paint. It blends the opposite edges of a texture so that it repeats without a seam. A picture can be generated, or cropped from a scan or photo.

**Several tips.** With one tip, the same mark repeats along the stroke. With a list, Krita chooses the next one by `tip_order`: `random`, `in turn`, by `pressure` or by `direction`.

## What comes back

- **A test sheet** painted with the new brush: light, medium and firm strokes, tilt, hatching, and one long even stroke, where a repeating pattern is easiest to see.
- **The settings that differ** from the base brush.
- **The settings with no effect,** because this engine does not have them or their option is off.
- An unknown setting is refused, with the closest name.

## Versions

A drawing keeps the version it was painted with. A new version does not change old strokes.

## Three starting points

| Kind | Base | Settings that belong to it |
|---|---|---|
| Thick paint | a brush of the family [Thick paint](brushes/index.md#thick-paint), or a smudge brush such as `i) Wet Paint` | `relief`, `over_thick`, `relief_by_pressure` |
| Separate hairs | `d) Ink-8 Sumi-e` | `bristles`, `paint_load`, `soak` |
| Paint that runs out | any brush whose engine has opacity | `opacity_by_distance` |

```python
make_brush(name="loaded oil", base="i) Wet Paint",
           tip=["images/ridge-1.png", "images/ridge-2.png", "images/ridge-3.png"],
           settings={"relief": 0.8, "over_thick": "add", "relief_by_pressure": "0,0.2; 1,1",
                     "opacity_by_distance": "0,1; 0.7,0.8; 1,0", "angle_by_direction": "0,0; 1,1"})
```

This example comes from the plan. It has not been painted yet.

## To be written from experience

- A pencil made from two pictures, step by step, with the test sheet after each change.
- What a tip picture and a texture picture need, so that the brush looks right.
- Which settings were changed most often to reach a wanted look.
- Many light strokes compared with one line that wobbles at random.
