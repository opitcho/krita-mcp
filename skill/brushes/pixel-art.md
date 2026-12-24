# Pixel art

Three brushes that leave whole pixels without soft edges: single pixels, a hard round tip, and a pattern. The same bottle, 48 pixels high, with each of them. Points in the middle of a pixel, such as 10.5, hit exactly that pixel:

![Pixel art compared](pixel-art.webp)

| Brush | What it leaves | Works for | Limits |
|---|---|---|---|
| [u) Pixel Art](pixel-art/u-pixel-art.md) | Whole pixels of one colour, without soft edges. | outlines, single pixels, fills row by row | large round areas have stepped edges |
| [u) Pixel Art Fill](pixel-art/u-pixel-art-fill.md) | A hard, round tip without soft edges. | filling areas quickly | corners get round: a size of 5 leaves them out |
| [u) Pixel Art Dithering](pixel-art/u-pixel-art-dithering.md) | A chessboard pattern: every second pixel is painted, the others stay as they are. | steps between two colours in pixel art | shows as flat grey when the picture is not enlarged |

Sizes, pressures and colours of each example are in the cards.
