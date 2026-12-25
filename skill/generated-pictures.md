# Using an image generator

This page is for agents that can also make pictures, with a tool of their own or another server. The krita-mcp server makes no pictures itself. It takes a file, whoever made it, and turns it into a part of the drawing or into a brush.

**The way it goes:** make the picture → save it in `images/` in the drawing folder → use the file name in a tool. Files outside the drawing folder are refused. `open()` returns the drawing, and `save` returns in `file` where the folder is on this computer.

| You want | You make | You use it with |
|---|---|---|
| [One thing in the scene](#a-thing-in-the-scene) | the thing alone, on one flat colour | `draw` with `image` and `clear` |
| [Something to look at](#a-reference) | a picture in the style or pose you need | `view(beside=...)` |
| [Clean lines you can change](#lines) | an SVG file | `draw` with `svg` |
| [A brush](#a-brush) | one mark, or several versions of it | `make_brush` with `tip` |
| [Paper, grain, a surface](#paper-and-surfaces) | an even texture | `make_brush` with `texture`, or `draw` with `blend` |
| [A better version of a part](#out-and-back) | an edit of a part that you exported | `save` with `area`, then `draw` at the same place |
| [Something that moves](#movement) | the parts separately, or one drawing for each pose | `animate`, or `draw` with `frame` |

## A thing in the scene

Ask the generator for: *the thing alone, whole, not cut off, on a flat pure green background (#00ff00), no shadow on the background, light from the same side as in the drawing.* Use a background colour that is nowhere in the thing itself. A picture that is transparent already needs no `clear`.

```python
draw(doc, layer="table/pot", strokes=[{"image": "images/pot.png", "clear": "#00ff00",
     "at": [420, 480], "width": 420, "turn": -4, "adjust": {"saturation": -0.25, "brightness": 0.05}}])
```

- `crop` takes a part of the picture, `mask` a second picture where dark is kept, `corners` puts it into perspective.
- It is a stroke like any other: `draw(replace=[0], ...)` changes it, `edit` moves it, `strokes` returns it. The original file is kept inside the drawing.

**Making it belong.** A placed picture has other colours, other edges and no brush marks. These tools act on that:

| What gives it away | What changes it |
|---|---|
| Colours that do not fit | `view(colors=[[x, y], ...])` returns the exact colours around it; `adjust` and `edit(adjust=...)` change the picture |
| No shading from this scene | strokes with `inside="table/pot"`: they stay inside its outline |
| Clean, cut-out edges | strokes of the drawing's own brush over the outline, on a section above it |
| It does not stand on anything | a soft fill below it: `{"points": [...], "fill": "#4a3f52", "soften": 18}` |
| It looks like a photo in a painting | paint it again: the picture as a guide on its own section, your strokes above it, then hide or remove the guide |

```python
draw(doc, layer="table/pot shade", inside="table/pot",
     brush={"name": "c) Pencil-3 Large 4B", "size": 26, "color": "#2d1c14", "opacity": 0.7}, strokes=[...])
edit(doc, what=["table/pot", "table/pot shade"], scale=0.85, move=[40, 30])     # shading and outline stay together
```

## A reference

A picture that is only looked at. It never enters the drawing, so every mark is still drawn.

```python
view(doc, beside="images/reference.png", grid=100)      # same place, same scale, same grid
```

A generator can draw a hand in the pose you need, the same face from the side, or the scene in another light.

## Lines

An SVG file becomes strokes: every line is painted with the brush you choose, with pressure if you give it, and stays changeable. You can write such a file yourself, or make one from a picture with a tool that traces.

```python
draw(doc, layer="sky/birds", brush={"name": "c) Pencil-3 Large 4B", "size": 5, "color": "#333333"},
     strokes=[{"svg": "images/bird.svg", "at": [300, 140], "width": 120}])
```

## A brush

The picture shows **one mark**, not a stroke: what the brush leaves when it touches the paper once.

| Kind | Ask the generator for | `tip_is` |
|---|---|---|
| Ordinary | *one dark mark, centred on pure white, empty space on all sides, seen from above, no shadow, greyscale* | `"ink"`: dark paints |
| Thick paint | *a height map of one mark: black is no paint, white is the highest ridge, no light or shadow* | `"height"` |

Three to six versions of the same mark, clearly different, keep a long stroke from repeating. All are cropped to the same box.

```python
make_brush(name="leaf clusters", base="c) Pencil-3 Large 4B", tip=["images/leaf-1.png", "images/leaf-2.png"], tip_is="ink",
           settings={"size": 90, "spacing": 0.6, "scatter": 0.5, "angle_by_random": "0,0; 1,1", "tip_order": "random"})
```

The answer is a test sheet painted with the new brush. The same name again makes the next version. [make-a-brush.md](make-a-brush.md) says what a tip can and cannot do: lumps, folds and swirls do not come from a tip.

## Paper and surfaces

Ask for: *an even surface, seen straight from above, no light from one side, no object, no border.*

```python
make_brush(name="grainy pencil", base="c) Pencil-3 Large 4B", texture="images/grain.png", settings={"texture_scale": 0.6})
draw(doc, layer="paper/grain", strokes=[{"image": "images/paper.png", "at": [700, 450], "width": 1400, "blend": "multiply", "opacity": 0.4}])
```

As a brush texture, the grain shows only where the brush paints. As a layer, it lies over everything below it. The server makes the edges of a brush texture fit together.

## Out and back

A part of the drawing goes to the generator, and the result comes back to the same place:

```python
save(doc, path="out/part.png", area=[200, 220, 460, 560])                        # x, y, width, height
save(doc, path="out/part-mask.png", layers=["table/pot"], area=[200, 220, 460, 560])     # only the pot, the rest see-through
# ... the generator works on out/part.png and writes images/part-new.png ...
draw(doc, layer="table/pot new", strokes=[{"image": "images/part-new.png", "at": [430, 500], "width": 460}])
```

`at` is the centre of the area: 200 + 460 / 2 and 220 + 560 / 2. Generators often change the size or move things a little. `view(area=...)` shows whether the borders meet. `inside` or `mask` keeps only the part that was meant. If it does not fit, `undo` on that section takes it away, and the old one below was never touched.

## Movement

- `animate` moves sections, and placed pictures move with them. An arm, a wing or a wheel is made as its own picture and placed on its own section.
- `swaps` in `animate` shows one section in place of another: a mouth open and closed, eyes open and shut.
- With one drawing for each pose, `draw(frame=12, ...)` puts each one on its frame. Generators rarely draw the same character twice in the same way. `view(frames=[0, 12, 24])` shows the poses side by side.
- Pictures can also be guides: place one on each frame, draw your own lines above it, and remove the guide section at the end.

## What was measured

- A pot on flat green was cut out, recoloured, shaded inside its outline, then moved and made smaller together with the shading. The outline and the shading still matched.
- Oil paint made by a generator was tried as a tip. It became an even band, because a tip is stamped again and again. The same picture placed as an image kept its lumps and folds.
- **To be written from experience:** a finished picture that mixes generated parts and strokes, with each step.
