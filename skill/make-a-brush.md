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
| `tip_is` | What the tip picture means. Needed with every `tip`. `"ink"`: dark parts paint, white does not. `"height"`: black does not paint, white is the highest ridge |
| `texture` | The paper or grain that shows through the stroke |
| `settings` | Everything else. See [brush-settings.md](brush-settings.md) |

**Pictures.** The server turns them to greyscale. In a texture, dark means paint. It blends the opposite edges of a texture so that it repeats without a seam. A picture can be generated, or cropped from a scan or photo. [generated-pictures.md](generated-pictures.md#a-brush) has the words to ask a generator for a tip.

**Several tips.** With one tip, the same mark repeats along the stroke. With a list, Krita chooses the next one by `tip_order`: `random`, `in turn`, by `pressure` or by `direction`.

**What was measured with several tips:**

- Krita scales tips by their width. Tips of different widths jump in size within one stroke, so all pictures are cropped to the same box.
- With `tip_order: "pressure"`, the change from one tip to the next shows as a step across the stroke. Pressure that falls steadily gives one step for each tip. Pressure that goes up and down gives a woven pattern.
- The tip's left-to-right axis follows the stroke with `angle_by_direction: "0,0; 1,1"`.
- A tip is stamped again and again. Its details along the stroke are smeared into lines, and only the differences across it stay visible. Lumps, folds and swirls cannot come from a tip.

## What comes back

- **A test sheet** painted with the new brush: light, medium and firm strokes, tilt, hatching, and one long even stroke, where a repeating pattern is easiest to see.
- **The settings that differ** from the base brush.
- **A warning** when the light, medium or firm test stroke left almost nothing. For a brush that only blends or erases, this is normal.
- **The settings with no effect,** because this engine does not have them or their option is off.
- An unknown setting is refused, with the closest name.

## Light strokes that vanish

In `c) Pencil-3 Large 4B` the strength of the texture follows the pressure, and less strength also takes paint away. A copy keeps this. With a tip and a texture of its own, one such copy painted almost nothing below pressure 0.3, whatever `opacity_by_pressure` said. This curve keeps the strength the same at every pressure:

```python
settings={"texture_strength_by_pressure": "0,1; 1,1", "opacity_by_pressure": "0,0.35; 1,1"}
```

Then `opacity_by_pressure` and `size_by_pressure` alone decide how pale and thin a light stroke is. A curve such as `"0,0.7; 1,1"` lies in between.

## Size

`draw` uses the size the brush was made with when it names a brush without a size. A `size` in `draw` always wins. Without a brush name, the last brush and size of the layer are used again.

## Versions

A drawing keeps the version it was painted with. A new version does not change old strokes.

## Four starting points

| Kind | Base | Settings that belong to it |
|---|---|---|
| Thick paint | a brush of the family [Thick paint](brushes/index.md#thick-paint), or a smudge brush such as `i) Wet Paint` | `relief`, `over_thick`, `relief_by_pressure` |
| Separate hairs | `d) Ink-8 Sumi-e` | `bristles`, `paint_load`, `soak` |
| Oil paint with thickness that stays wet | `o) Oil` | `load`, `length`, `mix`, `bristles`, `relief` |
| Paint that runs out | any brush whose engine has opacity | `opacity_by_distance` |

```python
make_brush(name="loaded oil", base="i) Wet Paint",
           tip=["images/ridge-1.png", "images/ridge-2.png", "images/ridge-3.png"], tip_is="height",
           settings={"relief": 0.8, "over_thick": "add", "relief_by_pressure": "0,0.2; 1,1",
                     "opacity_by_distance": "0,1; 0.7,0.8; 1,0", "angle_by_direction": "0,0; 1,1"})
```

A brush like this one was painted: it shows ridges, and the paint runs out along the stroke. Small strokes look like corduroy, and strokes cover each other instead of mixing wet.

**Limits of Krita's engines:** MyPaint brushes take only `size`, `opacity` and raw MyPaint settings. Smudge brushes leave nothing when the stroke is a single dot. No engine turned yellow and blue into green.

## To be written from experience

- A pencil made from two pictures, step by step, with the test sheet after each change.
- What a tip picture and a texture picture need, so that the brush looks right.
- Which settings were changed most often to reach a wanted look.
- Many light strokes compared with one line that wobbles at random.
