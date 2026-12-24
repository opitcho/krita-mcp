# Wet paint

Ten brushes that pick up paint from the layer and drag it along. The same sunset, painted on one layer with each of them:

![Wet paint compared](wet-paint.webp)

| Brush | What it leaves | Works for | Limits |
|---|---|---|---|
| [i) Wet Bristles](wet-paint/i-wet-bristles.md) | Strong paint with fine hair lines, pale at the start of the stroke. | hair, clouds, streaks of colour | needs pressure above 0.5 |
| [i) Wet Bristles Rough](wet-paint/i-wet-bristles-rough.md) | Light, scratchy streaks that stay half transparent. | rough transitions, fur, foam | does not cover |
| [i) Wet Circle](wet-paint/i-wet-circle.md) | A smooth, round, solid band that starts pale and gets stronger. | moving shapes of colour, smooth bands | blends less than the others at pressure 0.6 |
| [i) Wet Knife](wet-paint/i-wet-knife.md) | A flat blade with crisp edges. The direction of the tilt turns the blade. | flat planes with sharp edges | needs `tilt_y` for broad sideways strokes |
| [i) Wet Knife Plus (mypaint)](wet-paint/i-wet-knife-plus-mypaint.md) | A flat, even band with square ends, like a palette knife. | blending two areas while adding paint | `opacity` below 1 removes most of the stroke |
| [i) Wet Paint](wet-paint/i-wet-paint.md) | A soft, round, half-transparent band. | soft transitions, skies, skin | no visible bristles |
| [i) Wet Paint Details](wet-paint/i-wet-paint-details.md) | A small, firm, round line that takes on a little of the colour below. | small shapes and accents in wet paint | shows the single strokes in larger areas |
| [i) Wet Paint Plus (mypaint)](wet-paint/i-wet-paint-plus-mypaint.md) | A very soft, pale, round band. | very soft transitions | colours turn grey quickly |
| [i) Wet Smear](wet-paint/i-wet-smear.md) | A smooth band, lighter in the middle and darker at the edges, like a trail through wet paint. | trails, reflections, strokes with a rim | changes a lot between pressure 0.6 and 0.9 |
| [i) Wet Textured Soft](wet-paint/i-wet-textured-soft.md) | A half-transparent band of soft streaks. | soft transitions with some texture | overlapping strokes leave stripes |

All of them mix only with paint on the same layer. Yellow and blue become olive or grey, never green. On empty paper most strokes start pale. A single dot with `i) Wet Paint` paints nothing. The MyPaint brushes count pressure and opacity more strongly: at opacity 0.3 they leave nothing visible. The sizes and pressures in the pictures were chosen for each brush. The exact numbers are in the cards.
