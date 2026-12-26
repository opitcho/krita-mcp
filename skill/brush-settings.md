# Brush settings

`brushes(name="...")` returns every setting of a brush with its value. `make_brush(settings={...})` changes them. Common settings have plain names. All others keep Krita's own names.

## Plain names

| Name | What it changes | Krita's name | Engines |
|---|---|---|---|
| `size` | the width of the tip, in pixels | in `brush_definition` | most |
| `spacing` | the distance between two stamps, as a share of the tip size | in `brush_definition` | most |
| `opacity` | how much the whole stroke covers | `OpacityValue` | most |
| `flow` | how much each stamp covers | `FlowValue` | pixel |
| `scatter` | how far stamps land beside the line | `ScatterValue` | pixel, smudge |
| `blend` | the blend mode with the paint below | `CompositeOp` | all |
| `texture_scale` | the size of the paper texture | `Texture/Pattern/Scale` | pixel, smudge |
| `texture_strength` | how much the texture counts, 0 to 1. In pencils such as `c) Pencil-3 Large 4B`, less strength also takes paint away: see [Light strokes that vanish](make-a-brush.md#light-strokes-that-vanish) | `Texture/Strength/Value` | pixel, smudge |
| `tip_order` | how the next of several tips is chosen | in the tip file | pixel, smudge |
| `relief` | how strongly the light and dark parts of the tip show as ridges and furrows | pixel: lightness strength; smudge: `PaintThickness` | pixel, smudge |
| `over_thick` | what thick paint does to ridges that are there: `add` or `replace` | `PaintThicknessThicknessMode` | smudge |
| `mix_with` | `all`: picks up paint from every visible layer, not only its own. Does not work with thick paint | `MergedPaint` | smudge |
| `smudge` | how much the paint that is there is dragged along | `SmudgeRateValue` | smudge |
| `color_rate` | how much new paint is added | `ColorRateValue` | smudge |
| `bristles` | how dense the hairs are | `HairyBristle/density` | bristle |
| `paint_load` | how much paint the hairs hold | `HairyInk/inkAmount` | bristle |
| `soak` | the hairs pick up colour that is there | `HairyInk/soak` | bristle |
| `water` | how much water is in the brush, 0 to 5. In a stroke it is called `wet` | `Water/water` | watercolour |
| `pigment` | how much paint is in the water, 0 to 4 | `Water/pigment` | watercolour |
| `dryness` | how much of the paper's hollows a stroke skips, 0 to 1 | `Water/dryness` | watercolour |
| `paint` | the name of a [paint](brushes/water/paints.md), instead of the colour of the stroke | `Water/paint` | watercolour |
| `load` | how much paint is on the brush: 1 is normal, 0.3 is a dry brush | `Oil/load` | oil |
| `length` | after how many brush widths the paint runs out | `Oil/length` | oil |
| `mix` | how much wet paint is dragged along: 0 none, 1 most | `Oil/mix` | oil |
| `taper` | how much the width follows the pressure: 0 not at all, 1 fully | `Oil/taper` | oil |
| `round` | the shape of the start and end: 0 a straight edge, 1 half a circle | `Oil/round` | oil |
| `grain` | the paint catches on the threads of the canvas, also over other paint. More pressure and more `load` fill it | `Oil/grain` | oil |

For `o) Oil`, `bristles` is the number of tufts across the brush (4 to 400, normal is 40). `relief` is how thick the paint gets (0 to 2). `opacity` below 1 makes a thin film. The oil engine has no other settings and no `_by_` curves. All of these can also be given to a single stroke in `draw`, and `colors` only there.

**To be checked:** the final list of plain names is fixed when `make_brush` is built. A small picture for each setting is still missing.

## Settings that follow something

Most settings can follow something along the stroke. The name says what: `size_by_pressure`, `opacity_by_distance`, `relief_by_speed`, `angle_by_direction`, `size_by_random`.

The value is a curve: pairs of input and output, both from 0 to 1. `"0,0.3; 1,1"` means 30 percent at the lightest pressure and 100 percent at the firmest. Setting a curve turns the option on.

Krita can follow these:

| Krita's name | What it follows |
|---|---|
| `pressure` | pen pressure |
| `pressurein` | pressure that only rises during a stroke |
| `tangentialpressure` | the side wheel of an airbrush pen |
| `xtilt`, `ytilt` | tilt to the side, tilt up and down |
| `ascension`, `declination` | the direction of the tilt, and how far the pen leans |
| `rotation` | the turning of the pen |
| `speed` | the speed of the pen |
| `drawingangle` | the direction of the stroke |
| `distance` | the distance since the stroke started |
| `time` | the time since the stroke started |
| `fade` | the number of stamps since the stroke started |
| `fuzzy`, `fuzzystroke` | a random number for each stamp, or for each stroke |
| `perspective` | a perspective grid in the drawing |

## Engines

The engine comes from the `base` brush and cannot be changed by a setting. The counts are the 146 active brushes.

| Engine | Krita's name | Brushes | What is special |
|---|---|---|---|
| pixel | `paintbrush` | 103 | stamps a tip along the line; texture, scatter, a second tip, relief |
| smudge | `colorsmudge` | 16 | picks up paint and drags it along; thick paint |
| MyPaint | `mypaintbrush` | 7 | brushes in the format of the program MyPaint, with settings of their own |
| spray | `spraybrush` | 4 | scatters dots or small shapes in an area |
| deform | `deformbrush` | 3 | moves, grows or shrinks what is there |
| sketch | `sketchbrush` | 2 | connects the line with nearby parts of it |
| filter | `filter` | 2 | applies a filter where you paint |
| bristle | `hairybrush` | 1 | many separate hairs |
| quick | `roundmarker` | 1 | a plain round line with few settings |
| hatching | `hatchingbrush` | 1 | fills the tip with parallel lines |
| grid | `gridbrush` | 1 | paints in the cells of a grid |
| shape | `experimentbrush` | 1 | fills the shape that the stroke encloses |
| clone | `duplicate` | 1 | copies from another place |
| curve | `curvebrush` | 1 | draws curves between points of the stroke |
| particle | `particlebrush` | 1 | lines pulled by particles that follow the pen |
| tangent normal | `tangentnormal` | 1 | turns tilt into the colours of a normal map |
| watercolour | `watercolour` | added by krita-mcp | water and pigment that run and dry; see [its card](brushes/water/w-watercolour.md) |
| oil | `oilpaint` | 1, from the plugin | wet paint with thickness, see [SKILL.md](SKILL.md#oil-paint) |

A setting that an engine does not have changes nothing, and `make_brush` says so.

## To be written from experience

What each setting looks like at a low, middle and high value, with one picture each.
