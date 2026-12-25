# Brushes by family

Krita 5.3.5 comes with 146 active brushes. The letter before each name is Krita's own grouping, and the families follow it. Two names, `a) Eraser Circle` and `b) Basic-5 Size`, exist twice, so there are 144 different names. This list was read from Krita's resource database. The krita-mcp plugin adds two more, `o) Oil` and `w) Watercolour`.

| Family | Letter | Brushes | What they are |
|---|---|---|---|
| [Erasers](erasers.md) | a | 4 | round tips that remove paint |
| [Basic](basic.md) | b | 9 | plain tips. The names name what changes along the stroke: size, opacity or flow |
| [Pencils](pencils.md) | c | 8 | small tips for pencil lines and shading |
| [Inks](inks.md) | d | 7 | pens, rough pens and brushes for ink, and Sumi-e, the one brush made of separate hairs |
| [Markers](markers.md) | e | 5 | round and chisel marker tips |
| [Bristles](#bristles) | f | 7 | tips with the marks of a bristle brush, plus a charcoal block and a dry roller |
| [Dry bristles](#dry-bristles) | g | 4 | broken, dry marks |
| [Chalk and charcoal](chalk-charcoal.md) | h | 6 | chalks, and charcoal pencils in three sizes |
| [Wet paint](#wet-paint) | i | 10 | brushes and knives that pick up paint from the layer and drag it along |
| [Watercolour](#watercolour) | j | 18 | washes, fringed edges, grain, spreads and splashes. They imitate watercolour; no water is simulated |
| [Blenders](#blenders) | k | 7 | brushes that move, blur or pixelate the paint that is there |
| [Adjust](#adjust) | l | 5 | very large soft tips (600 pixels) that change the colours below with a blend mode: color, dodge, lighten, multiply, overlay |
| [Thick paint](#thick-paint) | m | 6 | tips whose light and dark parts stay visible in the stroke, as ridges and furrows (`relief` in the settings) |
| [Shapes](shapes.md) | t | 5 | filled shapes, and tips with hard geometric edges |
| [Pixel art](pixel-art.md) | u | 3 | hard tips for single pixels, fills and dithering |
| [Special](#special) | v | 10 | brushes that do something other than leave a plain stroke: clone, distort, connect lines, scatter dots |
| [Normal map](normal-map.md) | w | 1 | paints directions as colours, for 3D programs |
| [Filters](filters.md) | x | 2 | a filter painted with a brush: blur and sharpen |
| [Textures](textures.md) | y | 16 | screentones, and surfaces such as hair, wood, noise and spray |
| [Stamps](#stamps) | z | 13 | one motif repeated along the stroke: leaves, grass, bokeh, water |
| [Oil](oil.md) | o | 1 | not from Krita. Thick wet paint with an engine of its own |
| [Water](water.md) | w | 1 | not from Krita. Watercolour that runs and dries, with an engine of its own |

**Next level:** a page for each family, `brushes/<family>.md`, with one line for each brush and a picture that compares them. Then a card for each brush, `brushes/<family>/<brush>.md`, with an example, its settings and how it mixes. `brushes(name=...)` returns the card with its pictures.

**Engines.** A brush uses one of Krita's engines, and the engine decides which settings exist. [brush-settings.md](../brush-settings.md) lists the engines. A brush below uses the pixel engine unless a word in brackets says otherwise. "Textured" means that a paper or grain texture is on. "Two tips" means that the brush combines its tip with a second one (Krita calls this a masked brush).

**Names** are written exactly as below, with the letter, the bracket and the spaces.

## Erasers

Page: [erasers.md](erasers.md), with a card for each brush

- `a) Eraser Circle` (listed twice)
- `a) Eraser Small`
- `a) Eraser Soft`

## Basic

Page: [basic.md](basic.md), with a card for each brush

- `b) Airbrush Soft`
- `b) Basic-1` (quick)
- `b) Basic-2 Opacity`
- `b) Basic-3 Flow`
- `b) Basic-4 Flow Opacity`
- `b) Basic-5 Size` (listed twice)
- `b) Basic-5 Size Opacity`
- `b) Basic-6 Details`

## Pencils

Page: [pencils.md](pencils.md), with a card for each

- `c) Pencil 1 Sketch (mypaint)` (MyPaint)
- `c) Pencil 2b (mypaint)` (MyPaint)
- `c) Pencil-1 Hard`
- `c) Pencil-2`
- `c) Pencil-3 Large 4B` (textured)
- `c) Pencil-4 Soft`
- `c) Pencil-5 Tilted` (textured)
- `c) Pencil-6 Quick Shade`

## Inks

Page: [inks.md](inks.md), with a card for each brush

- `d) Ink pen (mypaint)` (MyPaint)
- `d) Ink-1 Precision`
- `d) Ink-2 Fineliner`
- `d) Ink-3 Gpen`
- `d) Ink-4 Pen Rough`
- `d) Ink-7 Brush Rough` (textured)
- `d) Ink-8 Sumi-e` (bristle)

## Markers

Page: [markers.md](markers.md), with a card for each brush

- `e) Marker Chisel Smooth`
- `e) Marker Details`
- `e) Marker Dry`
- `e) Marker Medium (mypaint)` (MyPaint)
- `e) Marker Plain (mypaint)` (MyPaint)

## Bristles

Page: [bristles.md](bristles.md), with a card for each

- `f) Bristles-1 Details`
- `f) Bristles-2 Flat Rough`
- `f) Bristles-3 Large Smooth`
- `f) Bristles-4 Glaze`
- `f) Bristles-5 Flat`
- `f) Charcoal Rock Soft`
- `f) Dry Roller` (textured)

## Dry bristles

Page: [dry-bristles.md](dry-bristles.md), with a card for each

- `g) Dry Bristles`
- `g) Dry Bristles Eroded` (two tips)
- `g) Dry Brushing` (textured)
- `g) Dry Textured Creases` (textured)

## Chalk and charcoal

Page: [chalk-charcoal.md](chalk-charcoal.md), with a card for each brush

- `h) Chalk Details` (textured)
- `h) Chalk Grainy`
- `h) Chalk Soft` (textured)
- `h) Charcoal Pencil Medium` (textured, two tips)
- `h) Charcoal Pencil Thin` (textured, two tips)
- `h) Charcoal pencil large` (textured, two tips)

## Wet paint

Page: [wet-paint.md](wet-paint.md), with a card for each

- `i) Wet Bristles` (smudge)
- `i) Wet Bristles Rough` (smudge)
- `i) Wet Circle` (smudge)
- `i) Wet Knife` (smudge)
- `i) Wet Knife Plus (mypaint)` (MyPaint)
- `i) Wet Paint` (smudge, textured)
- `i) Wet Paint Details` (smudge, textured)
- `i) Wet Paint Plus (mypaint)` (MyPaint)
- `i) Wet Smear` (smudge)
- `i) Wet Textured Soft` (smudge, textured)

## Watercolour

Page: [watercolour.md](watercolour.md), with a card for each

- `j) WaterC Basic Lines-Dry` (textured, two tips)
- `j) WaterC Basic Lines-Wet` (textured, two tips)
- `j) WaterC Basic Lines-Wet-Pattern` (textured, two tips)
- `j) WaterC Basic Round-Fringe 02` (two tips)
- `j) WaterC Basic Round-Grain` (two tips)
- `j) WaterC Basic Round-Grunge` (two tips)
- `j) WaterC Flat Big-Grain Tilt` (textured, two tips)
- `j) WaterC Flat Decay Tilt` (two tips)
- `j) WaterC Special Blobs`
- `j) WaterC Special Splats`
- `j) WaterC Spread` (two tips)
- `j) WaterC Spread WideArea` (two tips)
- `j) WaterC Spread-Pattern` (textured, two tips)
- `j) WaterC Water-Pattern` (smudge, textured)
- `j) Watercolor Fringe` (smudge)
- `j) Watercolor Texture`
- `j) Waterpaint Hard Edges` (two tips)
- `j) Waterpaint Soft Edges` (two tips)

## Blenders

Page: [blenders.md](blenders.md), with a card for each

- `k) Blender Basic` (smudge, textured)
- `k) Blender Blur` (smudge)
- `k) Blender Knife Edge` (smudge)
- `k) Blender Pixelize` (grid)
- `k) Blender Rake` (smudge)
- `k) Blender Smear` (smudge)
- `k) Blender Textured Soft` (smudge, textured)

## Adjust

Page: [adjust.md](adjust.md), with a card for each

- `l) Adjust Color`
- `l) Adjust Dodge`
- `l) Adjust Lighten`
- `l) Adjust Multiply`
- `l) Adjust Overlay Burn`

## Thick paint

Page: [thick-paint.md](thick-paint.md), with a card for each

- `m) RGBA 01 Thick-dry` (textured)
- `m) RGBA 02 Thickpaint` (textured)
- `m) RGBA 03 Rake` (two tips)
- `m) RGBA 04 Impasto` (textured, two tips)
- `m) RGBA 05 Impasto-details` (two tips)
- `m) RGBA 06 Rock` (textured)

## Shapes

Page: [shapes.md](shapes.md), with a card for each brush

- `t) Shapes Fill` (shape)
- `t) Shapes Mecha`
- `t) Shapes Rounded`
- `t) Shapes Spikes`
- `t) Shapes Square`

## Pixel art

Page: [pixel-art.md](pixel-art.md), with a card for each brush

- `u) Pixel Art`
- `u) Pixel Art Dithering` (textured)
- `u) Pixel Art Fill`

## Special

Page: [special.md](special.md), with a card for each

- `v) Clone Tool` (clone)
- `v) Distort Grow` (deform)
- `v) Distort Move` (deform)
- `v) Distort Shrink` (deform)
- `v) Experimental Webs` (particle)
- `v) Sketching-1 Chrome Thin` (sketch)
- `v) Sketching-2 Chrome Large` (sketch)
- `v) Sketching-3 Leaky` (curve)
- `v) Texture Impressionism`
- `v) Texture Pointillism` (spray)

## Normal map

Page: [normal-map.md](normal-map.md), with a card for each brush

- `w) Texture Normal Map` (tangent normal)

## Filters

Page: [filters.md](filters.md), with a card for each brush

- `x) Filter Blur` (filter)
- `x) Filter Sharpen` (filter)

## Textures

Page: [textures.md](textures.md), with a card for each brush

- `y) Screentone Moire` (hatching)
- `y) Screentone Pressure` (textured)
- `y) Screentones Regular` (textured)
- `y) Texture Big`
- `y) Texture Crackles`
- `y) Texture Hair`
- `y) Texture Large Splat`
- `y) Texture Noise`
- `y) Texture Random Particles`
- `y) Texture Reptile` (textured)
- `y) Texture Snow Pile`
- `y) Texture Spines`
- `y) Texture Splat`
- `y) Texture Spray`
- `y) Texture Starfield` (spray)
- `y) Texture Wood Fiber` (textured)

## Stamps

Page: [stamps.md](stamps.md), with a card for each

- `z) Stamp Bokeh`
- `z) Stamp Floor`
- `z) Stamp Grass`
- `z) Stamp Grass Patch`
- `z) Stamp Hearts` (spray)
- `z) Stamp Herbals`
- `z) Stamp Leaves`
- `z) Stamp Mountains Distant`
- `z) Stamp Shoujo Bubbles` (spray)
- `z) Stamp Sparkles`
- `z) Stamp Stylised Tree`
- `z) Stamp Vegetal`
- `z) Stamp Water`

## Oil

Page: [oil.md](oil.md), with a card for the brush. Its engine is part of the krita-mcp plugin. A computer without the plugin shows the finished painting, but cannot paint with this brush.

- `o) Oil` (oil)

## Water

Page: [water.md](water.md), with a card and the names of the paints

- `w) Watercolour` (watercolour)
