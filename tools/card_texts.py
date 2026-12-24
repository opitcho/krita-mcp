# SPDX-License-Identifier: MIT
"""The words of the brush cards. Only what the pictures show, or what was measured."""
FAMILIES, CARDS = {}, {}


def family(key, title, intro, example, note, before=None):
    FAMILIES[key] = {"title": title, "intro": intro, "example": example, "note": note, "before": before}


def card(name, what, settings, mixing, works, limits):
    CARDS[name] = {"what": what, "settings": settings, "mixing": mixing, "works": works, "limits": limits}


NUMBERS = "The sizes and pressures in the pictures were chosen for each brush. The exact numbers are in the cards."
NO_PICKUP = "It picks up no paint from below."

# ---- bristles ----
family("bristles", "Bristles", "Seven brushes with the marks of a bristle brush, a charcoal block or a roller. The same boat, painted with each of them:",
       "The same boat, painted with this brush only",
       "None of them picks up paint: one colour over another covers it or lets it show through, but the colours never blend into each other. " + NUMBERS)
card("f) Bristles-1 Details", "Separate dark hairs with gaps between them. Opaque.",
     "Pressure changes the width, not the darkness: a hairline at 0.2, several hairs at 0.9. Tilt does nothing.",
     "Yellow over blue is pure yellow, and the blue shows only between the hairs. A second layer changes little. " + NO_PICKUP,
     "hair, ropes, grass, edges with visible hairs", "the gaps stay open, so large areas need many strokes")
card("f) Bristles-2 Flat Rough", "A flat band with a few open lines along the stroke. It turns with the stroke.",
     "Pressure changes width and opacity: 0.2 is a faint hairline, 0.9 is dark. Tilt does nothing.",
     "At pressure 0.6 it is half transparent: yellow over blue is olive. Five layers of one colour are solid. " + NO_PICKUP,
     "water, wood, long strokes with a visible direction", "the open lines repeat in every stroke")
card("f) Bristles-3 Large Smooth", "A smooth, broad band with frayed ends.",
     "Pressure changes width and opacity. Strokes side by side close into an even area. Tilt does nothing.",
     "At pressure 0.6 it is half transparent: yellow over blue is olive. Five layers of one colour are solid. " + NO_PICKUP,
     "skies and large areas", "little texture inside the stroke")
card("f) Bristles-4 Glaze", "An even, see-through band with frayed ends.",
     "Pressure changes only the opacity: about a third at 0.5, dark at 0.9. The width stays the same. Tilt does nothing.",
     "Yellow over blue at pressure 0.6 is grey olive. Two layers of one colour are clearly darker than one, five are solid. " + NO_PICKUP,
     "building up tone in layers", "overlaps show as darker bands")
card("f) Bristles-5 Flat", "A flat tip with soft edges that never turns: thin when the stroke goes sideways, broad when it goes up or down.",
     "Pressure changes only the opacity, and from 0.5 it is nearly opaque. At size 40 a sideways line is about 10 pixels thin, so strokes one half size apart leave gaps. Tilt does nothing.",
     "Covers well: yellow over blue stays yellow. " + NO_PICKUP,
     "strokes with thick and thin parts, as with a flat pen", "sideways strokes are much thinner than their size")
card("f) Charcoal Rock Soft", "An even band with rough, crumbling edges.",
     "Pressure changes width a little and opacity a lot. The inside of the stroke has no grain. Tilt does nothing.",
     "At pressure 0.6 it is half transparent: yellow over blue is olive. Five layers of one colour are solid. " + NO_PICKUP,
     "broken edges, rocks, foam", "despite its name it has no paper grain")
card("f) Dry Roller", "A broad band with fine canvas grain in it.",
     "Pressure changes opacity, and width a little. The grain shows at every size. Tilt does nothing.",
     "At pressure 0.6 yellow over blue is olive, with blue in the grain. Five layers of one colour are nearly solid. " + NO_PICKUP,
     "large areas with an even grain", "small shapes lose their edges in the grain")

# ---- dry bristles ----
family("dry-bristles", "Dry bristles", "Four brushes that leave broken, dry marks. The same birches, painted with each of them:",
       "The same birches, painted with this brush only",
       "None of them picks up paint. What lies below shows through the gaps, unchanged. " + NUMBERS)
card("g) Dry Bristles", "A broad band of fine dry hairs, darker than the other three.",
     "Pressure changes only the opacity; at 0.2 it is an even light grey. Large sizes show the hairs. Tilt does nothing.",
     "Yellow over blue stays mostly yellow, with fine blue lines. Two layers of one colour are nearly solid, five are solid. " + NO_PICKUP,
     "bark, fur, large rough areas", "little is left open at small sizes")
card("g) Dry Bristles Eroded", "A band full of small holes, like paint on rough plaster.",
     "Pressure changes how much is left open: almost nothing at 0.2, holes at 0.5, solid at 0.9. Tilt does nothing.",
     "Yellow over blue is a net of yellow with blue holes. Five layers of one colour close nearly all holes. " + NO_PICKUP,
     "plaster, stone, leaves seen from far", "above pressure 0.9 the holes disappear")
card("g) Dry Brushing", "A few thin, separate hairs with wide gaps.",
     "Below pressure 0.5 almost nothing is painted; at 0.9 the line is dark. Small sizes fade away. Tilt does nothing.",
     "Yellow over blue leaves thin yellow lines and hides little. Five layers of one colour are still open. " + NO_PICKUP,
     "scratchy lines, dry grass, wood grain", "never covers an area")
card("g) Dry Textured Creases", "A dry band with frayed edges and irregular holes.",
     "At pressure 0.2 nothing is painted, at 0.5 it is broken into patches, at 0.9 it is solid. Tilt does nothing.",
     "Yellow over blue is yellow with irregular blue patches. Five layers of one colour are nearly solid. " + NO_PICKUP,
     "worn surfaces, old wood", "small changes of pressure change a lot")

# ---- wet paint ----
family("wet-paint", "Wet paint", "Ten brushes that pick up paint from the layer and drag it along. The same sunset, painted on one layer with each of them:",
       "The same sunset, painted on one layer with this brush only",
       "All of them mix only with paint on the same layer. Yellow and blue become olive or grey, never green. On empty paper most strokes start pale. "
       "A single dot with `i) Wet Paint` paints nothing. The MyPaint brushes count pressure and opacity more strongly: at opacity 0.3 they leave nothing visible. " + NUMBERS)
FREE = "With `color_rate` 0, a version made with `make_brush` that adds no paint, "
card("i) Wet Bristles", "Strong paint with fine hair lines, pale at the start of the stroke.",
     "At pressure 0.5 and below nothing was painted on empty paper; at 0.9 it is black and solid. The flat tip is thinner when it moves sideways. A tilt to the side changes nothing here.",
     "Yellow over blue is olive at first and turns yellow along the stroke. " + FREE + "it drags the yellow into the blue in streaks.",
     "hair, clouds, streaks of colour", "needs pressure above 0.5")
card("i) Wet Bristles Rough", "Light, scratchy streaks that stay half transparent.",
     "At pressure 0.5 and below nothing was painted; 0.6 is light grey, 0.9 is dark. Tilt does nothing.",
     "Yellow over blue is a grey yellow full of blue streaks. Five layers of one colour are still not solid. " + FREE + "it frays the edge between two colours into fine lines on both sides.",
     "rough transitions, fur, foam", "does not cover")
card("i) Wet Circle", "A smooth, round, solid band that starts pale and gets stronger.",
     "Nothing at pressure 0.2, half at 0.5, dark at 0.9. The width does not change with pressure. Tilt does nothing.",
     "Yellow over blue stays yellow. It carries a colour far: " + FREE + "it pushed clean yellow over the blue with a hard edge, without blending.",
     "moving shapes of colour, smooth bands", "blends less than the others at pressure 0.6")
card("i) Wet Knife", "A flat blade with crisp edges. The direction of the tilt turns the blade.",
     "Without tilt the blade lies level: sideways strokes are a thin line, strokes up and down are broad. With `tilt_y` 45 sideways strokes are broad as well; the example uses that. The sheet tilts in x only, which changes nothing.",
     "Yellow over thick blue is yellow with a trace of the blue. " + FREE + "it leaves olive bars where it crosses the edge between two colours.",
     "flat planes with sharp edges", "needs `tilt_y` for broad sideways strokes")
card("i) Wet Knife Plus (mypaint)", "A flat, even band with square ends, like a palette knife.",
     "Nothing at pressure 0.2, grey at 0.5, dark at 0.9. At opacity 0.3 nothing is visible. Tilt does nothing.",
     "Mixes strongly: yellow over blue is olive within one brush width, and yellow pulled over the border turns olive too. Over thick blue it leaves alternating olive and yellow.",
     "blending two areas while adding paint", "`opacity` below 1 removes most of the stroke")
card("i) Wet Paint", "A soft, round, half-transparent band.",
     "Pressure changes opacity and, a little, width; 0.2 is hardly visible. Opacity 0.3 leaves almost nothing. Tilt does nothing.",
     "Yellow over blue is a dull yellow, olive in the middle. Five layers of one colour are solid. " + FREE + "it blends two colours into a soft olive zone.",
     "soft transitions, skies, skin", "no visible bristles")
card("i) Wet Paint Details", "A small, firm, round line that takes on a little of the colour below.",
     "Pressure changes width and darkness: thin and grey at 0.2, thick and dark at 0.9. Tilt does nothing.",
     "Covers well: yellow over blue stays yellow. " + FREE + "it blends two colours into olive bars.",
     "small shapes and accents in wet paint", "shows the single strokes in larger areas")
card("i) Wet Paint Plus (mypaint)", "A very soft, pale, round band.",
     "Nothing at pressure 0.2, light grey at 0.5 and 0.6, dark at 0.9. At opacity 0.3 nothing is visible. Tilt does nothing.",
     "Mixes most of all: yellow over blue is grey green, and yellow pulled over the border turns grey at once. Five layers of one colour are still pale.",
     "very soft transitions", "colours turn grey quickly")
card("i) Wet Smear", "A smooth band, lighter in the middle and darker at the edges, like a trail through wet paint.",
     "Nothing at pressure 0.2, light at 0.5, black and solid at 0.9. Tilt does nothing.",
     "Yellow over blue has a yellow rim and an olive middle. At pressure 0.6, " + FREE[0].lower() + FREE[1:] + "it only roughens the edge between two colours.",
     "trails, reflections, strokes with a rim", "changes a lot between pressure 0.6 and 0.9")
card("i) Wet Textured Soft", "A half-transparent band of soft streaks.",
     "Pressure changes opacity and width; 0.2 is hardly visible. Large sizes show separate streaks. Tilt does nothing.",
     "Yellow over blue is a dull yellow with olive streaks. Five layers of one colour are solid. " + FREE + "it blends two colours into soft olive streaks.",
     "soft transitions with some texture", "overlapping strokes leave stripes")

# ---- blenders ----
family("blenders", "Blenders", "Seven brushes that move, blur or pixelate the paint that is there. They add no paint, and `color` changes nothing. An apple in hard patches, and the same strokes over it with each of them:",
       "The same strokes over the apple, with this brush only",
       "They work only on paint in the same layer, so on an empty layer they paint nothing. In `draw`, the strokes that paint and the strokes that blend go on the same layer. "
       "At the edge of the paint they pull in the empty paper as well. " + NUMBERS, "Before")
BLEND = "Yellow and blue become olive in a narrow zone, never green. "
card("k) Blender Basic", "Soft smears that fade out along the stroke.",
     "Pressure decides how far paint is pulled: a dent at 0.5, several brush widths at 0.9. Tilt does nothing.",
     BLEND + "A stroke at pressure 0.6 pulls colour for less than one brush width. Over blue lines it leaves a pale, blurred band.",
     "soft transitions that follow the form", "light pressure changes almost nothing")
card("k) Blender Blur", "An even blur without a direction.",
     "Pressure changes the strength only a little; the size decides how wide the blur is. Tilt does nothing.",
     BLEND + "It does not carry colour along, it only softens the edge that the stroke crosses.",
     "smooth transitions without brush marks", "also blurs outlines that it touches")
card("k) Blender Knife Edge", "Thin, sharp slivers of colour pulled out of one area into the next.",
     "At 0.2 almost nothing, from 0.5 on full strength. Large sizes split into two lines. Tilt does nothing.",
     "Does not mix: it moves clean yellow far into the blue, and blue into the yellow, with hard edges. It scrapes clean gaps into blue lines.",
     "scratches, sharp highlights, blades of grass", "blends nothing")
card("k) Blender Pixelize", "Square blocks, each in one colour.",
     "The size sets the blocks. Pressure and tilt change nothing; opacity 0.3 makes the blocks see-through.",
     "Does not mix: every block takes one colour that is already there, so edges turn into steps.",
     "mosaics, censoring, pixel looks", "blocks can stick out of the painted area")
card("k) Blender Rake", "Many fine parallel lines pulled out of one colour into the next.",
     "At 0.2 nothing, at 0.9 lines about one brush width long. A long straight stroke carries the lines much further. Tilt does nothing.",
     "Mixes in stripes: yellow lines over blue, with little olive between them.",
     "hair, brushed metal, combed paint", "crossing strokes turn into a net")
card("k) Blender Smear", "Smears with a clear front edge, as with a finger.",
     "Pressure decides how far: a round dent at 0.5, a drawn-out smear at 0.9. Tilt does nothing.",
     "Moves paint more than it mixes it: yellow stays yellow where it enters the blue. Blue lines are bent in the direction of the stroke.",
     "pushing edges, swirls", "shows every stroke")
card("k) Blender Textured Soft", "Soft smears made of fine streaks.",
     "Pressure decides how far: hardly visible at 0.5, long and faint at 0.9. Tilt does nothing.",
     BLEND + "The transition is streaky, not even.",
     "transitions that still look brushed", "light pressure changes almost nothing")

# ---- thick paint ----
family("thick-paint", "Thick paint", "Six brushes whose tips have light and dark parts, which stay visible in the stroke as ridges and furrows. The same sunflower, painted with each of them:",
       "The same sunflower, painted with this brush only",
       "The ridges are light and dark paint, not real height: a new stroke covers the ridges below it. None of them picks up paint, so wet colours do not mix. "
       "The marks of Rake, Impasto, Impasto-details and Rock are much smaller than the size that is given. " + NUMBERS)
card("m) RGBA 01 Thick-dry", "A broad band of dry lines with a woven grain, frayed on one side.",
     "Pressure changes only the opacity: almost nothing at 0.2, dark at 0.9. Tilt does nothing.",
     "Yellow over blue is yellow with blue showing through many fine gaps. Five layers of one colour still show the lines. " + NO_PICKUP,
     "dry paint on canvas", "the frayed side is always the same")
card("m) RGBA 02 Thickpaint", "A solid, flat ribbon with small scratches and square ends.",
     "Nothing at pressure 0.2; from 0.5 on it is strong, and pressure also widens it. Tilt does nothing.",
     "Covers completely: yellow over blue stays yellow. " + NO_PICKUP,
     "opaque strokes with clear edges", "the same scratches repeat along a stroke")
card("m) RGBA 03 Rake", "A few separate thin lines side by side.",
     "Below pressure 0.6 it is one thin line; at 0.9 it splits into three or more. Strokes side by side look like corrugated metal. Tilt does nothing.",
     "Each line covers: yellow over blue is a dull yellow. " + NO_PICKUP,
     "hair, grass, combed lines", "does not fill areas")
card("m) RGBA 04 Impasto", "Loose, separate dabs with a canvas grain. Their colour varies: yellow comes out between yellow and red.",
     "Nothing at pressure 0.2, faint at 0.6, opaque ridged dabs at 1; the example uses 1. At size 40 the dabs are only a few pixels wide. Tilt does nothing.",
     "Half transparent: yellow over blue is almost lost at pressure 0.6. Five layers of one colour are still loose. " + NO_PICKUP,
     "flickering colour, leaves, distant texture", "needs a large size and high pressure; the colour is not exact")
card("m) RGBA 05 Impasto-details", "Short, solid dabs with ridges, thrown slightly off the line.",
     "Pressure changes the size of the dabs and how far they scatter, not how opaque they are. Tilt does nothing.",
     "Covers completely: yellow over blue stays yellow, with gaps between the dabs. " + NO_PICKUP,
     "short strokes set side by side, foliage", "lines come out broken")
card("m) RGBA 06 Rock", "A heavy ridge with a light and a dark side, as if modelled.",
     "Pressure changes the width: a hairline at 0.2. It never turns with the stroke, so sideways strokes are thinner than strokes up and down. Dark colours turn black.",
     "Covers completely. Its own shading darkens the colour: yellow becomes ochre at the lower edge. " + NO_PICKUP,
     "rocks, branches, carved shapes", "colours come out darker than given")

# ---- adjust ----
family("adjust", "Adjust", "Five large, soft brushes that change the colours below them with a blend mode. A grey street, and the same strokes over it with each of them, orange around the lamp and blue at the sides:",
       "The same strokes over the street, with this brush only",
       "They change only paint in the same layer. On an empty layer they leave the plain colour, half transparent. In `draw`, the picture and the adjusting strokes go on the same layer. "
       "The colour of the brush decides what happens. The settings sheets use dark grey, the mixing sheets yellow and blue. " + NUMBERS, "Before")
card("l) Adjust Color", "Gives the paint below the hue of the brush and keeps its light and dark.",
     "Pressure changes the strength: hardly visible at 0.2, strong at 0.9. Dark grey takes the colour out of the paint. Tilt does nothing.",
     "Yellow over blue becomes dark grey brown: it takes the hue of the yellow and stays as dark as the blue.",
     "tinting, turning parts grey", "strong pressure looks unnatural")
card("l) Adjust Dodge", "Makes the paint below brighter and stronger.",
     "Pressure changes strength and width. Even dark grey brightens the paint. Tilt does nothing.",
     "Yellow over blue becomes light grey blue. Blue over itself gets brighter with every layer, not darker.",
     "glowing light", "dark areas change little")
card("l) Adjust Lighten", "Lightens only what is darker than the brush colour.",
     "Dark grey changes almost nothing on yellow and blue, at any pressure. Tilt does nothing.",
     "Yellow over blue becomes grey mauve. Yellow over the same yellow changes nothing.",
     "haze, lighter shadows", "dark brush colours do nothing")
card("l) Adjust Multiply", "Darkens the paint below, like a coloured glass on top.",
     "Pressure changes the strength: a light shade at 0.2, almost black at 0.9 with dark grey. Tilt does nothing.",
     "Yellow over blue becomes a dark blue green. Blue over itself gets darker with every layer.",
     "shadows", "can only darken")
card("l) Adjust Overlay Burn", "Makes light paint lighter or warmer and dark paint darker, in the hue of the brush.",
     "Pressure changes the strength. Dark grey deepens the yellow to orange and the blue to navy. Tilt does nothing.",
     "Yellow over blue becomes a dull blue green; over yellow it gets brighter.",
     "stronger colour and contrast", "changes hue and lightness at the same time")

# ---- special ----
family("special", "Special", "Ten brushes that do something other than leave a plain stroke. A jellyfish: drawn with each brush, or, for the three distorting brushes, drawn with `b) Basic-5 Size` and then distorted.",
       "The jellyfish with this brush",
       "None of them blends colours. " + NUMBERS)
card("v) Clone Tool", "Copies paint from another place. `draw` cannot choose the place, so there is no example.",
     "Measured: it always copies from 75 pixels to the left and 113 pixels below the stroke, at any size. On an empty layer it paints nothing.",
     "It places half-transparent copies over the paint, so yellow and blue show as olive. The `copy` entry of `draw` repeats strokes at a chosen place.",
     "nothing through these tools", "the source cannot be chosen")
MOVES = "It paints nothing: it needs paint in the same layer. "
card("v) Distort Grow", "Pushes the paint outwards from the stroke, like a magnifying glass.",
     MOVES + "One stroke changes little; the example goes over the same place several times at size 190. Pressure and tilt show no clear effect.",
     "Does not mix: edges bulge and stay sharp. White paper is enlarged as well.",
     "making a part of a drawing larger", "one stroke is hardly visible")
card("v) Distort Move", "Pushes the paint along with the stroke.",
     MOVES + "The size sets how far it reaches. Pressure and tilt show no clear effect.",
     "Does not mix: the edge between yellow and blue gets dents and stays sharp. Lines bend and stay whole.",
     "bending lines, small corrections of a shape", "moves everything within its size")
card("v) Distort Shrink", "Pulls the paint towards the stroke.",
     MOVES + "One stroke changes little; the example goes over the same place several times at size 190. Pressure and tilt show no clear effect.",
     "Does not mix: edges are drawn in and stay sharp.",
     "making a part of a drawing smaller", "one stroke is hardly visible")
card("v) Experimental Webs", "A line that fans out in curves into a thin web.",
     "Size, pressure and tilt change nothing; only opacity and colour do. Straight parts stay hairlines, curves and turns fill in.",
     "Yellow over blue stays yellow where the web is dense. " + NO_PICKUP,
     "veils, ribbons, folds", "the width cannot be set")
card("v) Sketching-1 Chrome Thin", "A hairline that comes out almost black, whatever its colour.",
     "Pressure changes only the opacity. A larger size adds connecting lines at sharp turns and between parts of the same stroke that lie close together. Tilt does nothing.",
     "Yellow and blue both turn dark. " + NO_PICKUP,
     "nervous dark outlines", "does not keep its colour")
card("v) Sketching-2 Chrome Large", "A thin, even line in its own colour, with extra lines where a stroke comes back close to itself.",
     "Pressure changes the opacity. The size sets how far the extra lines reach, not how thick the line is. Tilt does nothing.",
     "Yellow over blue stays yellow. " + NO_PICKUP,
     "sketchy outlines, hatching", "the line itself stays thin")
card("v) Sketching-3 Leaky", "A crisp, solid line like cut paper.",
     "The size is the width. Pressure changes the opacity only a little: at 0.2 the ends fade. Tilt does nothing. The sheet is painted at size 4, so the pixels show.",
     "Covers completely. " + NO_PICKUP,
     "clean lines, flat bands", "no texture and no change of width")
card("v) Texture Impressionism", "A cloud of short dashes along the stroke, in changing hues.",
     "Pressure sets how far the dashes scatter: a thin line at 0.2, a wide cloud at 0.9. They follow the direction of the stroke. Tilt does nothing.",
     "Covers in dashes with gaps. The colour varies: yellow ranges from orange to green yellow, blue towards violet. " + NO_PICKUP,
     "grass, water, fur, shimmering areas", "much wider than its size")
card("v) Texture Pointillism", "Round dots of different sizes, thrown around the stroke.",
     "The size sets how far the dots scatter: at a small size they join into a line, at a large size they lie far apart. Pressure and tilt show no clear effect.",
     "Every dot covers. The dots differ slightly in lightness. " + NO_PICKUP,
     "dots, blossoms, gravel", "large sizes leave most of the paper open")

# ---- watercolour ----
family("watercolour", "Watercolour", "Eighteen brushes that imitate watercolour. The same misty hills, painted with each of them:",
       "The same hills, painted with this brush only",
       "No water is simulated: nothing flows, spreads or dries after the stroke. Colours lie over each other like coloured glass; two of the brushes, Water-Pattern and Watercolor Fringe, also pick up paint from their own layer. "
       "Several brushes fade in at the start of the stroke, and some get paler at high pressure. " + NUMBERS)
GLASS = "Yellow over blue is a see-through grey olive. "
card("j) WaterC Basic Lines-Dry", "Scattered specks of paint on the paper grain.",
     "The grain stays the same at every size, so small sizes leave nothing: at size 100 there are only a few specks. The example uses size 216 and pressure 1. Tilt does nothing.",
     "Too thin to change the colour below. " + NO_PICKUP,
     "very dry traces", "paints almost nothing at small sizes")
card("j) WaterC Basic Lines-Wet", "A band with a ragged, torn edge, thinner than its size.",
     "Nothing at pressure 0.2, faint at 0.6, dark at 0.9. In the example, at size 228 and high pressure, it is opaque. Tilt does nothing.",
     "Covers where it is dark, otherwise the grain lets the colour below through. " + NO_PICKUP,
     "ragged edges, hills, torn shapes", "weak at small sizes")
card("j) WaterC Basic Lines-Wet-Pattern", "A dry band with paper grain and frayed edges.",
     "Nothing at pressure 0.2, clear from 0.5 on; pressure also widens it. Tilt does nothing.",
     "Yellow over blue is yellow with blue in the grain. Layers fill the grain. " + NO_PICKUP,
     "washes on rough paper", "about a third as wide as its size at medium pressure")
card("j) WaterC Basic Round-Fringe 02", "An even, see-through band with a darker rim, like dried paint.",
     "Nothing at pressure 0.2, light at 0.6, dark at 0.9. The start of the stroke fades in. Tilt does nothing.",
     GLASS + "Five layers of one colour are still not solid, and every rim stays visible. " + NO_PICKUP,
     "clear washes with a hard edge", "strokes side by side leave rims")
card("j) WaterC Basic Round-Grain", "A soft, cloudy wash with a fine grain. It fades in at the start.",
     "Pressure changes width and darkness. The stroke starts pale and gets darker over its first part. Tilt does nothing.",
     GLASS + "Two layers are a pale blue, five are strong. " + NO_PICKUP,
     "skies, soft hills, first washes", "the start of a stroke is always paler")
card("j) WaterC Basic Round-Grunge", "A strong band full of small light spots, as if salt had been scattered.",
     "Pale at pressure 0.2, strong at 0.5; at 0.9 it is wider and has more spots. The start fades in. Tilt does nothing.",
     "Yellow over blue stays yellow with blue spots. Two layers close most of the spots. " + NO_PICKUP,
     "textured washes, foliage, stone", "too strong for pale washes at full opacity")
card("j) WaterC Flat Big-Grain Tilt", "A flat, grainy band with straight edges.",
     "Strongest near pressure 0.5; at 0.9 it is wider but much paler. Sideways strokes are broad, strokes up and down are thin. A tilt in x changes nothing.",
     "Yellow over blue stays yellow, with a little blue in the grain. " + NO_PICKUP,
     "flat washes on rough paper", "more pressure makes it paler, not darker")
card("j) WaterC Flat Decay Tilt", "A pale, flat, cloudy band with clean edges.",
     "Pale at every pressure and palest at 0.9, where it is also widest. Sideways strokes are broad, strokes up and down are thin. A tilt in x changes nothing.",
     GLASS + "Five layers of one colour are still pale. " + NO_PICKUP,
     "thin glazes, mist", "cannot get dark")
card("j) WaterC Special Blobs", "A soft core with fine drops around it.",
     "At size 40 it is only a thin line; the drops need a large size, as in the example at 288. Tilt does nothing.",
     "Yellow over blue leaves yellow specks and a faint olive line. " + NO_PICKUP,
     "spray, foliage, soft texture", "edges cannot be controlled")
card("j) WaterC Special Splats", "Many separate drops of different sizes, spread around the stroke.",
     "Nothing at pressure 0.2; more and wider drops with more pressure. Tilt does nothing.",
     "Every drop covers a little; between them the colour below stays clean. " + NO_PICKUP,
     "splashes, snow, gravel", "does not fill areas")
card("j) WaterC Spread", "A very pale, cloudy wash.",
     "Pale at every pressure. The example uses a size of 312, full pressure and strokes that overlap by more than half. Tilt does nothing.",
     "Hardly changes the colour below. Five layers of one colour are still pale. " + NO_PICKUP,
     "mist, first tint of the paper", "needs many layers")
card("j) WaterC Spread WideArea", "Soft, cloudy patches with uneven edges, like a wet wash.",
     "Strongest near pressure 0.5; at 0.9 it spreads wider and is almost gone. Strokes side by side melt into a cloudy area. Tilt does nothing.",
     GLASS + "Two layers are a pale blue, five are strong. " + NO_PICKUP,
     "large washes, clouds, mist", "no clear edges")
card("j) WaterC Spread-Pattern", "A very pale wash with paper grain.",
     "Pale at every pressure. The example uses a size of 312, full pressure and strokes that overlap by more than half. Tilt does nothing.",
     "Hardly changes the colour below. Five layers of one colour are still pale. " + NO_PICKUP,
     "a faint grainy tint", "needs many layers")
card("j) WaterC Water-Pattern", "Adds no paint: it loosens and blurs the paint that is there, with a rough grain. In the example it goes over hills painted with `j) WaterC Basic Round-Grunge`.",
     "Hardly visible at size 40; large sizes and high pressure show it. Tilt does nothing.",
     "It smudges the edge between yellow and blue into a narrow, grainy olive zone. It needs paint in the same layer.",
     "softening edges after painting", "paints nothing on an empty layer")
card("j) Watercolor Fringe", "A strong band with spiky, leaf-like edges.",
     "Pale at pressure 0.2, solid at 0.9. The spikes point in all directions. Tilt does nothing.",
     "Yellow over blue stays mostly yellow and takes on a little blue. " + FREE + "it mixes two colours into a solid olive area.",
     "conifers, bushes, feathers", "opaque, unlike watercolour")
card("j) Watercolor Texture", "Separate see-through blots with darker rims.",
     "Pressure changes size and darkness of the blots. Small sizes look like a string of beads. Tilt does nothing.",
     GLASS + "Where blots overlap they get darker. " + NO_PICKUP,
     "clouds, foliage, wet texture", "no smooth areas")
card("j) Waterpaint Hard Edges", "A see-through band with an uneven, darker rim.",
     "Pressure changes width and darkness. Strokes side by side look knitted. Tilt does nothing.",
     GLASS + "Two layers of one colour are cloudy, five are solid. " + NO_PICKUP,
     "washes with a dried edge, clear shapes", "overlaps show as darker lines")
card("j) Waterpaint Soft Edges", "Only the rim of a stroke: two soft lines with an empty middle.",
     "Pressure sets how far apart the lines are and how dark. With larger sizes the lines bleed inwards. Tilt does nothing.",
     "The middle stays open, so blue stays blue between two yellow lines. Five layers of one colour do not fill it. " + NO_PICKUP,
     "outlines of drops and petals", "does not fill")

# ---- stamps ----
family("stamps", "Stamps", "Thirteen brushes that repeat a motif. Each picture has two rows, small and pale behind, large and dark in front:",
       "Two rows, painted with this brush only",
       "A stroke repeats the motif along the line; a single point in `points` leaves one motif. The motifs do not turn with the stroke; only Leaves are turned, at random. "
       "Below a size of about 100 pixels most of them look like a rough line, as on the settings sheets. Tilt does nothing, and none of them picks up paint. " + NUMBERS)
card("z) Stamp Bokeh", "See-through discs with a brighter rim, in different sizes.",
     "Pressure changes size, strength and scatter; at 0.2 nothing is visible.",
     "Very see-through: yellow over blue is hardly visible. " + NO_PICKUP, "blurred lights, bubbles", "place and size of each disc are random")
card("z) Stamp Floor", "Rough, flat strokes and specks, like soil or bark.",
     "Pressure changes size and strength. Strokes side by side make an even rough area.",
     "Covers partly, with many gaps. " + NO_PICKUP, "ground, rock, rough texture", "looks the same everywhere")
card("z) Stamp Grass", "Tufts of long, curved blades.",
     "Pressure changes size and strength.",
     "Thin blades that cover little. " + NO_PICKUP, "meadows, edges of paths", "a few tufts repeat")
card("z) Stamp Grass Patch", "Low, soft mounds of grass that fade out below.",
     "Pressure changes size and strength. Small sizes look like dashes.",
     "Half transparent. " + NO_PICKUP, "distant meadows, tops of hills", "soft, without single blades")
card("z) Stamp Hearts", "Hearts of many kinds, in changing hues.",
     "The size sets how far they scatter. Pressure changes the strength.",
     "Covers. The colour varies strongly: yellow ranges to green, blue to violet, red to orange. " + NO_PICKUP, "decoration", "the colour is not exact")
card("z) Stamp Herbals", "Thin stems, some of them curled, that grow out of a strip of ground.",
     "Pressure changes size and strength.",
     "Fine and half transparent. " + NO_PICKUP, "undergrowth, ferns", "the strip of ground is always there")
card("z) Stamp Leaves", "Solid twigs with leaves, turned at random.",
     "Pressure changes only the strength. The size of each twig varies a little.",
     "Nearly opaque: yellow over blue stays yellow, slightly dulled. " + NO_PICKUP, "foliage, hedges, garlands", "a dense stroke closes into one shape")
card("z) Stamp Mountains Distant", "Mountains with snow and shaded slopes, fading out below.",
     "Pressure changes size and strength.",
     "Half transparent, so a background shows through. " + NO_PICKUP, "distant mountains", "a dense stroke overlaps the mountains")
card("z) Stamp Shoujo Bubbles", "Thin rings made of tiny dots.",
     "The size sets how far they scatter. Strength varies at random; pressure shows no clear effect.",
     "Hardly visible over colour. " + NO_PICKUP, "sparkling bubbles in light pictures", "very faint")
card("z) Stamp Sparkles", "Stars with four long and four short rays.",
     "Pressure changes the size. Between the stars there is about one star of space.",
     "Opaque in the middle. " + NO_PICKUP, "stars, glints", "all stars point the same way")
card("z) Stamp Stylised Tree", "A tree crown made of separate dots, open at the bottom.",
     "Pressure changes size and strength. In a stroke the crowns merge into a hedge.",
     "Covers partly; blue shows between the dots of the lower edge. " + NO_PICKUP, "simple trees, bushes", "no trunk; looks like loose dots at large sizes")
card("z) Stamp Vegetal", "One soft, leafy shape in a few flat strokes.",
     "Pressure changes only the strength. In a stroke the shapes merge into a wavy band.",
     "At pressure 0.6 half transparent: yellow over blue is olive. " + NO_PICKUP, "simple plants, water weed", "very plain when small")
card("z) Stamp Water", "Short, level strokes, like light on water.",
     "Pressure changes size and strength.",
     "Half transparent, with gaps. " + NO_PICKUP, "water surfaces, reflections", "only level strokes")
