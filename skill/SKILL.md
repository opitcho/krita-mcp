---
name: krita-drawing
description: How to draw, paint, make brushes and animate in Krita through the krita-mcp server. Use when a task asks for a drawing, painting, sketch, brush or animation in Krita, or for a change to a .kra file.
license: MIT
compatibility: Needs the krita-mcp server and Krita 5.3.5.
---

# Drawing in Krita

You draw with strokes: lists of points with pressure, painted by Krita's own brush engines, or by the two engines that the plugin adds, for oil and for watercolour. Every group of strokes has a name, is stored in the drawing, and can be changed later.

This page says what exists. The other pages say more about one part each.

| Page | Question it answers |
|---|---|
| [brushes/index.md](brushes/index.md) | Which kinds of brush are there? The families and the names of all brushes |
| `brushes/<family>.md` | Which one in that family? One line for each brush, one picture that compares them |
| `brushes/<family>/<brush>.md` | Is this the right one? The full card. |
| [generated-pictures.md](generated-pictures.md) | I can also make pictures. How do they become things in the scene, brushes, textures or guides? |
| [brushes/water/w-watercolour.md](brushes/water/w-watercolour.md) | How does wet paint work? Waiting, drying, tilting, and what it cannot do |
| [make-a-brush.md](make-a-brush.md) | None of them fits. How do I make one? |
| [brush-settings.md](brush-settings.md) | Which setting changes what? |
| [animate.md](animate.md) | How do I make it move? |
| [krita-methods.md](krita-methods.md) | The other tools cannot do this. What can `krita` call? |

## The tools

| Tool | What it does |
|---|---|
| `open` | Opens or creates a drawing and lists its layers. Without a name, lists the open drawings |
| `save` | Saves the drawing, or exports a PNG, GIF or MP4. `close=True` also closes it, and is only possible for drawings that an agent opened |
| `draw` | Paints strokes, fills and images in a section |
| `edit` | Moves, scales, turns, crops, masks or groups what is already there |
| `strokes` | Returns the stored strokes of a section |
| `undo` | Takes back the last calls on one layer |
| `view` | Returns a picture of the drawing or a part of it |
| `brushes` | Finds a brush, or returns its card and settings |
| `make_brush` | Makes a new brush from another one, with your own tip, texture and settings |
| `animate` | Turns a drawing into frames |
| `krita` | Calls Krita's own functions: layer order, opacity, masks, filters, text |

The description of each tool has all its arguments and an example.

## Sections and names

- A section is a named group of strokes, such as `left/edge`: the layer `edge` in the folder `left`. `draw` creates both if they are missing.
- Later calls use the same name to replace, copy, move, hide, undo or animate the group. A folder name means everything inside it.
- A name says what the section is, not who drew it or in what order. Another agent, or a person in Krita's layer list, finds the way by these names.

## More than 500 strokes

One `draw` call takes at most 500 strokes, and a longer call paints nothing. Split the list over several calls on the same layer. Only the first call has `replace="all"`, the others add to it:

```python
draw(doc, layer="tree/bark", brush=pencil, strokes=bark[:500], replace="all")
draw(doc, layer="tree/bark", brush=pencil, strokes=bark[500:1000])
draw(doc, layer="tree/bark", brush=pencil, strokes=bark[1000:])
```

- `replace="all"` in a later call would remove what the calls before it painted.
- Wait for each answer before the next call, so that the strokes keep their order.
- Each call is its own step: `undo(doc, layer="tree/bark", steps=3)` takes back all three.
- Sections for each part, such as `tree/bark` and `tree/twigs`, are often better than one long section: each can be changed alone.

## Looking and correcting

- `view(area=...)` zooms in. `grid` draws numbered lines on the returned picture only. The numbers are document pixels, the same numbers that `points` uses.
- `view(beside="images/reference.png")` puts a reference next to the drawing at the same scale. `colors` returns the exact colour at the points you give.
- `draw` returns the numbers of the new strokes. `draw(replace=[1], ...)` replaces stroke 1 and leaves the others as they are. A number is never used twice.
- `strokes` says `in_sync: false` when somebody changed the layer by hand. Single strokes cannot be replaced then, but new ones can be added.
- One call is one step for `undo`, however many strokes it has.

**To be written from experience:** a worked example of look, draw, look again and correct, with the pictures of each step.

## Wet paint

With the brush `w) Watercolour`, the paint of a section stays wet from one call to the next. `{"wait": 100}` and `{"dry": true}` among the strokes let time pass, and `undo`, Ctrl+Z, `replace` and reopening bring back the wetness as well as the pixels. The [card](brushes/water/w-watercolour.md) has the arguments and the limits, and the [paints](brushes/water/paints.md) have names. A long call can answer `"status": "painting"`; the same call again waits for it.

## Oil paint

`o) Oil`, and every brush made from it, paints with paint that has thickness and stays wet. Its engine is part of the plugin, not of Krita.

**What it does**

- The paint is stored with its thickness for each layer. A later call, or a person painting in Krita, continues on the same wet paint. Many calls give the same pixels as one call with the same strokes.
- `undo`, Ctrl+Z, saving and opening bring back the paint together with the pixels.
- The brush drags wet paint along in streaks. Two colours lie side by side instead of turning into their average.
- Raised paint is shown with soft shading. No white light is added, so a dark painting stays dark. `krita` has `paintLight`, which changes how strong the relief looks, and can add a lamp with a direction and a colour. It applies to the whole drawing and paints nothing again.

**One brush, many strokes**

Every stroke can have its own `load`, `length`, `mix`, `relief`, `bristles`, `taper`, `round`, `grain`, `colors` and `opacity`. In `brush` they count for the whole call. A brush for each variant is not needed.

```python
draw(doc, layer="grass", brush={"name": "o) Oil", "size": 40, "color": "#7d6f2a", "taper": 0.8, "round": 1},
     strokes=[{"points": [[100, 300, 0.2], [180, 285, 0.9], [420, 260, 0.05]], "color": "#f2e6b8", "load": 1.6, "relief": 1.6},   # a thick light, pointed at the end
              {"points": [[100, 360, 0.6], [420, 340, 0.5]], "color": "#a8b070", "grain": 1, "load": 0.7},                           # rubbed over the threads
              {"points": [[100, 420, 0.7], [420, 400, 0.7]], "color": "#5b4a63", "opacity": 0.4},                                    # a thin film
              {"points": [[100, 480, 0.8], [420, 460, 0.6]], "color": "#ead9a0", "colors": ["#7a93b5", "#b0492f"]}])                 # three colours in one pull
```

- Without `taper` and `round`, a stroke starts with a straight edge at its full width, like a flat brush pressed down.
- Paint runs out, drags and tapers only along a path. A stroke should be at least two or three brush widths long; a single point is a dab.
- Strokes with `opacity` below 1 have no ridges.

**What it does not do**

- There are no real swirls: paint does not flow by itself. Folds and lumps are placed by rule, not by a simulation of the liquid.
- Paint never dries by itself. Another layer lies on top without mixing. Paint from other brushes, images and changes made with other tools count as dry and flat.
- One section cannot have both oil and watercolour.
- Only the first frame of an animation remembers its wet paint. In other frames each call starts on dry paint.

## Working with others

- Calls on the same drawing are handled one after the other. All strokes of a call appear, or none.
- The server does not check who draws where. Each agent keeps to the sections it was given.
- `undo` works on one layer, so it does not take back what others did elsewhere.
- A person can draw in the same window. `view(changes=True)` shows what they changed. `view(wait=True)` answers when they press **Send to agent**.

**To be written from experience:** how work was split between agents so that the parts match.

## Files

Pictures are saved in `images/`, in the drawing folder, and tools take the file name, such as `"images/leaf.png"`. PNG, JPEG and WebP are accepted. Files outside the drawing folder are refused. [generated-pictures.md](generated-pictures.md) shows what a picture can become.

## Drawing well

**To be written from experience**, after the first test pictures. Nothing here yet, on purpose: this part will hold only what worked in finished drawings.
