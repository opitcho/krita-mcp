# Plan: let several agents draw in Krita through one MCP server

We build an MCP server that lets agents draw, look, make brushes and animate in Krita. A small plugin inside Krita paints with Krita's own brush engines, through the same code that handles a pen tablet. Several agents can work at once because every call says which file and which section of the drawing it is for.

A tool is an action an agent can call, such as `draw` or `view`. A brush is not a tool. It is one argument of `draw`, so 268 installed brushes add nothing to the tool list.

## The three parts

**The server** (Python, MIT) is what Claude Code or Codex starts. It exposes the 10 tools below, checks arguments, prepares pictures (grid lines, brush images), and passes the work to Krita. It opens Krita if it is closed. It only reads and writes files in `/Users/oscar/programming/drawing`.

**The core** (GPL) is the plugin inside Krita, and the only part that changes a drawing. It has two pieces:
- A Python plugin receives requests, stores the strokes, and calls Krita's Python API. It listens on a socket file that only your macOS user can open, so there is no open port. It handles one request at a time, in order of arrival, so agents need no locks between them.
- A C++ library does the four things Python cannot do well. The Python plugin loads it with `ctypes`, so nothing inside `/Applications/krita.app` changes.

```cpp
extern "C" {  // JSON text in and out, always called on Krita's main thread
  char* core_paint(const char* layer_id, const char* preset_xml, const char* strokes);  // pen strokes with pressure, tilt, time
  char* core_frame(const char* layer_id, int frame, const char* action);                // add, copy or remove an animation frame
  char* core_snapshot(const char* layer_id, const char* action, int id);                // keep or restore pixels, for undo
  char* core_import(const char* file, const char* kind);                                // add a brush, tip or texture to Krita
}
```

**The skill** is a folder of short pages that teach an agent to draw with these tools. `SKILL.md` comes first and lists the others, each with the question it answers. The agent opens whichever it wants:

```
SKILL.md                 How do I work?            look, draw, look again, correct; naming layers; splitting work
brushes/index.md         Which kind of brush?      one line per family: pencils, inks, watercolours, textures...
brushes/<family>.md      Which one in that family? one line per brush, and one small picture comparing them all
brushes/<family>/<brush>.md   Is this the right one?   the full card: text, and the picture with every setting
make-a-brush.md          None of them fits.        make a pencil from two pictures, step by step
brush-settings.md        Which setting do I change?  what each setting does, with a small picture
animate.md               How do I make it move?    timing, pauses, and when to draw new frames
krita-methods.md         The tools can't do this.  what the `krita` tool can call: masks, filters, text and so on
```

The last page exists because `krita` accepts only listed methods, so the agent needs the list. It is generated from Krita's own API file.

**A card for every brush.** Each card has one or two sentences (what it looks like, what it suits, what to avoid) and one picture. The picture shows the same brush under different settings, always in the same layout: light, medium and firm pressure, three sizes, low and full opacity, tilt, and a filled patch. A script paints every picture through `draw`, so an agent can get the same result. An agent looks at each picture and writes the text.

```
c) Pencil-3 Large 4B      pencil, paper texture on
Wide, dark, grainy line. Good for shading and firm outlines. Too heavy for fine detail.
[picture: pressure 0.2 / 0.5 / 0.9 · size 5 / 15 / 40 · opacity 0.3 / 1 · tilt · patch]
```

**Brushes are described at three levels of detail:** the list of families, a page per family, and a full card per brush. Each level says what the next one contains and gives its path. The agent decides what to open, and how much. `brushes(search=...)` returns the matching lines, and `brushes(name=...)` returns a full card. A brush made with `make_brush` is added to its family in the same way.

**The whole skill follows this rule.** A page states what exists, what it does and where to find more. It does not tell the agent how many pages to read or which choice to make.

The server serves these files to Claude Code. For Codex, we copy the same folder into its skills folder.

## One example from start to end

```python
open(doc="study.kra", width=2400, height=1600)

# 1. Put a reference picture on a layer, and look at it with numbered lines every 100 pixels.
krita(doc="study.kra", calls=[
    {"on": "doc", "do": "createFileLayer", "args": ["reference", "sketch.png", "None"]},
    {"on": "layer:/", "do": "addChildNode", "args": ["$0", null]}])
view(doc="study.kra", layers=["reference"], area=[400, 200, 800, 600], grid=100)

# 2. Make a brush. The answer is a test sheet: light, medium and firm strokes, tilt, hatching.
make_brush(name="soft graphite", base="c) Pencil-3 Large 4B", texture="grain.png",
           settings={"Texture/Pattern/Scale": 0.4})

# 3. Paint. "left/edge" is the name of this group of strokes.
draw(doc="study.kra", layer="left/edge", brush={"name": "soft graphite", "size": 7},
     strokes=[{"points": [[512, 340, 0.2], [548, 322.5, 0.6], [597, 331, 0.3]]},
              {"points": [[514, 343, 0.1], [560, 325, 0.4]]}])

# 4. Look again. The second stroke (number 1) is too short, so replace only that one.
view(doc="study.kra", area=[480, 280, 160, 120])
draw(doc="study.kra", layer="left/edge", replace=[1], brush={"name": "soft graphite", "size": 7},
     strokes=[{"points": [[514, 343, 0.1], [556, 325, 0.35], [596, 334, 0.15]]}])
```

**Names.** A section is a named group of strokes. In the first version, each section has its own Krita layer, and `layer` is its name. `left/edge` is the layer `edge` in the folder `left`; `draw` creates both if they are missing. Every later call that replaces, copies, undoes, moves, hides or animates the group uses that name. You see the same names in Krita's layer list, so we need no second naming system.

**Every section of a drawing has a name, and the names are how agents work together.** `draw` always needs one. A name says what the section is, such as `left/edge`, not who drew it or in what order. The parent hands out work by name ("draw `left`"), a correction points to a name ("make `left/edge` darker"), and an agent that continues later finds its way by reading the names. `open` lists them all, with the area each one covers.

**The grid.** It is an option of `view`, off by default. The lines are drawn on the returned picture only, never in the file. The numbers are document pixels, so an agent can use them directly in `points`.

**What happens inside step 3:**
1. The server checks the points and sends one request over the socket.
2. The core keeps a snapshot of the pixels of `left/edge`, for `undo` and in case something fails.
3. It loads the brush's settings, applies `size` to a private copy, and leaves the brush selected in your Krita window alone.
4. It passes a smooth curve through every point, with pressure and tilt blended along it. It uses a centripetal Catmull-Rom curve, which does not swing out when points are unevenly spaced. A stroke given as an SVG path skips this step: its curve is used exactly.
5. The C++ library sends each curve to Krita as one pen stroke (`FreehandStrokeStrategy`) and waits until it is painted.
6. The core stores the strokes inside the `.kra` file, in the form shown below, then returns the stroke numbers and the changed area.

**What is stored.** Two choices keep later improvements possible:

- **A section and its layer are stored separately.** Each section has a name and the hidden id of the Krita layer it is painted on. In the first version, that is one layer per section. Later, `sky` and `hill` can share a layer so their paint blends, and still keep their own names. The id also means that renaming a layer in Krita does not lose its strokes.
- **Strokes are stored in a neutral form.** A stroke holds its curve, pressure, tilt, time, color, size and opacity in plain units, the name of its brush, and the program that painted it, for now always `krita`. Settings that only Krita understands are kept apart, with the brush. Another paint program can then use the same strokes.

```json
{"sections": {"left/edge": {"layer": "{8f2c...}", "strokes": [
    {"n": 0, "order": 41, "frame": 0, "painter": "krita", "brush": "soft graphite@1",
     "size": 7, "color": "#2b2b2b", "points": [[512, 340, 0.2], [548, 322.5, 0.6], [597, 331, 0.3]]}]}},
 "brushes": {"soft graphite@1": {"krita": "every Krita setting of this version"}}}
```
`order` counts strokes across the whole file, so a layer shared by two sections can be repainted in the right order.

Step 6 makes corrections possible. To replace stroke 1, the core clears the layer and repaints its stored list with the new stroke in place. If you painted on that layer by hand, or a filter changed it, its pixels no longer match the stored list. The core then refuses to repaint, so that work is not lost.

## The tools

- **Files:** `open`, `save`. Open or create a drawing, save it, or export a PNG, GIF or video.
- **Draw:** `draw`, `strokes`, `undo`. Paint strokes, read back existing strokes, take back changes.
- **See:** `view`. Get a picture of the drawing, with a grid or a reference beside it if wanted.
- **Brushes:** `brushes`, `make_brush`. Find a brush, or make a new one.
- **Animate:** `animate`. Turn a drawing into frames.
- **Organise:** `krita`. Call one of Krita's own functions, such as layer order or opacity.

**The rule:** a tool exists only when the `krita` tool cannot already do the job. `krita` calls functions Krita offers to plugins: layer order and opacity, masks, selections, filters, text, shapes, placing a picture. The other nine add what is missing there: real pen strokes, stored strokes, undo per layer, pictures with a grid or reference, brush making, movement, and safe opening and saving.

### Files

```python
open(doc=None, width=None, height=None, fps=24)
open(doc="study.kra")
```
Opens a file, or creates it if you give a size. Without `doc`, it lists the open files. Returns the size, frame rate, and every layer with its name, the area it covers and its stroke count.

```python
save(doc, path=None, frames=None)
save(doc="study.kra", path="out/study.mp4", frames=[0, 48])
```
Saves the `.kra`, or exports to the type in `path`: PNG, GIF or MP4. For video, it exports each frame and joins them with the `ffmpeg` that ships in Krita. When it overwrites a file, it keeps the previous version beside it. Returns the path.

### Draw

```python
draw(doc, layer, strokes, brush=None, replace=None, inside=None, frame=0)
draw(doc="study.kra", layer="right/edge", strokes=[
    {"copy": "left/edge", "strokes": [0, 1], "move": [600, 0], "turn": 12},
    {"points": [[1100, 400], [1180, 380], [1190, 460]], "fill": "#d8d2c4", "soften": 12}])
```
Paints strokes in order. A point is `[x, y, pressure, tilt_x, tilt_y, milliseconds]`; only `x` and `y` are required. A stroke can have its own `brush`, `color`, `size`, `opacity` or `erase`, so one layer can mix brushes. `fill` paints a closed shape, and `soften` blurs its edge by that many pixels. For a watercolour wash, use a watercolour brush and wide strokes instead of `fill`. `copy` reuses strokes, moved, turned, scaled, mirrored or with another brush. `replace` takes stroke numbers or `"all"`; without it, strokes are added. Returns stroke numbers and the changed area.

- **An exact curve:** points leave the shape between them to the core. To decide it exactly, give an SVG path instead: `{"path": "M 512 340 C 530 310, 570 310, 597 331", "pressure": [0.2, 0.6, 0.3]}`. It uses document pixels. The pressure values are spread evenly along its length; `tilt` and `time` work the same way. It can be filled, copied, replaced and animated like any other stroke.
- **Corners:** the line curves smoothly through its points. Give the same point twice to make a sharp corner, or set `"straight": true` for straight lines.
- **Staying inside a shape:** `inside` takes a list of points or the name of another layer. Paint outside it is dropped.
- **Moving or resizing a group:** copy the layer onto itself with `replace="all"`. The strokes are painted again, so they stay sharp and can still be edited.
- **Smearing paint:** smudge brushes only pick up paint from their own layer. Put the strokes you want to blend on the same layer.

```python
strokes(doc, layer, frame=0)
strokes(doc="study.kra", layer="left/edge")
```
Returns the stored strokes of a layer, with their numbers, points and brushes, so an agent can edit or continue work it did not make.

```python
undo(doc, layer, steps=1)
undo(doc="study.kra", layer="left/edge")
```
Takes back the last calls that changed the pixels of this layer. It restores the snapshot, so other layers are not touched. If two agents drew on the same layer, it takes back the latest call, whoever made it. Krita's own undo has one history per file, which would take back whatever came last from anyone. We keep the last 20 calls per layer until Krita closes.

### See

```python
view(doc, area=None, layers=None, frames=None, grid=None, beside=None, colors=None)
view(doc="study.kra", layers=["left", "reference"], grid=50)
```
Returns a picture. `area` zooms in on `[x, y, width, height]`. `layers` shows only those layers or folders. `frames` returns several animation frames side by side. `grid` adds numbered lines at that spacing. `beside` puts a reference picture next to the drawing at the same scale. `colors` takes a list of points and returns the exact colour at each one.

### Brushes

```python
brushes(search=None, name=None)
brushes(name="c) Pencil-3 Large 4B")
```
With `search`, returns matching brush names with their engine. With `name`, returns its card (text and picture), and every setting with its current value. Krita stores a brush as a list of named settings, and we expose that list unchanged.

```python
make_brush(name, base, tip=None, texture=None, settings=None)
make_brush(name="dry ink", base="soft graphite", tip="generated-tip.png",
           settings={"SpacingValue": 0.08, "SizeSensor": "0,0.3; 1,1"})
```
Makes a new brush, or a new version of one that agents made. Installed brushes cannot be overwritten. Returns the test sheet and the settings that differ from `base`.

### Animate

```python
animate(doc, parts, poses, swaps=[])
animate(doc="study.kra",
        parts=[{"name": "arm", "layers": ["left"], "pivot": [520, 600], "bend": [[520, 600], [560, 380]]}],
        poses=[{"part": "arm", "at": 12, "turn": 15, "take": 6}, {"part": "arm", "at": 30, "turn": 0, "take": 8}],
        swaps=[{"show": "mouth/open", "instead_of": "mouth/closed", "at": 20, "for": 4}])
```
Turns a drawing into frames. A part is a set of layers that move together. A pose says where it ends up, with `turn` in degrees, `move` in pixels and `scale`, starting at frame `at` and taking `take` frames. `bend` makes the movement grow from the first point to the second, so the part bends instead of turning as a stiff piece. A swap shows one layer in place of another for some frames. Returns a strip of the new frames.

### Organise

```python
krita(doc, calls)
krita(doc="study.kra", calls=[
    {"on": "layer:left/shade", "do": "setBlendingMode", "args": ["multiply"]},
    {"on": "layer:left/shade", "do": "setOpacity", "args": [180]}])
```
Calls functions from Krita's Python API by name: layer order, opacity, blend mode, masks, selections, filters, vector shapes, text, sound, and placing pictures. `krita-methods.md` in the skill lists them, with short examples such as placing a reference or making white transparent. A later call can use an earlier result as `"$0"`. The core accepts only methods listed in `krita-methods.md`, so this is not a way to run code. It refuses window and application methods and paths outside the drawing folder. Returns each result.

## How each tool is implemented

Three pieces do the work. The **server** checks arguments and paths and prepares pictures. The **plugin** (Python, inside Krita) keeps the stored strokes, and calls Krita's Python functions. The **C++ library** is called only where Python is not enough.

**Files**
- `open`: the server checks the path. The plugin calls `createDocument` or `openDocument`, shows the file in a Krita window, and loads the strokes stored in it. No C++.
- `save`: the server copies the previous version. The plugin waits until painting is done, then calls `saveAs` or `exportImage` with dialogs turned off. For video, it exports one PNG per frame and the server runs `ffmpeg`. No C++.

**Draw**
- `draw`: the plugin does this:
  1. `core_snapshot(layer, "keep")` stores the pixels for `undo`.
  2. The plugin turns the points into a smooth curve and prepares the brush settings.
  3. `core_paint(layer, brush, strokes)` paints each curve as one pen stroke.
  4. The plugin adds the strokes to the list stored in the `.kra`.
  A `fill` needs no pen, so the plugin paints it with Python. With `inside`, strokes are painted on a temporary layer and only the part inside the shape is copied.
- `strokes`: the plugin returns the stored list. No C++.
- `undo`: `core_snapshot(layer, "restore", id)` puts the pixels back, and the plugin removes those strokes from the list.

**See**
- `view`: the plugin reads the finished pixels from Krita. For a choice of layers, it uses a temporary copy of the file, so nothing changes on screen. The server adds the grid or the reference and reads the colours. No C++.

**Brushes**
- `brushes`: the plugin lists Krita's brushes and reads their settings with `Preset.toXML`. The server adds the card from the skill. No C++.
- `make_brush`: the server prepares the pictures. The plugin copies the base brush, puts in the pictures and settings, and writes a brush file. `core_import(file, "brush")` adds it to Krita. `core_paint` then paints the test sheet in a hidden file.

**Animate**
- `animate`: the server moves the stored points for each pose. For every frame that changes, `core_frame(layer, frame, "add")` creates the frame and `core_paint` paints the moved strokes on it.

**Organise**
- `krita`: the plugin looks each function up in the allowed list and calls it. If a call changes pixels, `core_snapshot` is taken first, so `undo` works here too.

**So the C++ library has four functions, each used by few tools:**
- `core_paint`: `draw`, `make_brush`, `animate`
- `core_snapshot`: `draw`, `undo`, `animate`, `krita`
- `core_frame`: `animate`, and `draw` when it is given a frame
- `core_import`: `make_brush`

`open`, `save`, `strokes`, `view` and `brushes` need no C++, so they can be built without waiting for it.

## Making your own brush

An agent can start from three things: any existing brush (`base`), pictures (`tip` and `texture`), and any Krita setting (`settings`). `tip` is the shape stamped along the stroke. `texture` is the paper or grain that shows through it. Both can be generated images or crops from a scan.

1. The server turns the pictures to greyscale. Dark means paint. It blends opposite edges of the texture so that it repeats without a seam.
2. The core copies the base brush, puts in the pictures, and changes the settings. A curve such as `"0,0.3; 1,1"` says how the setting follows pressure. An unknown setting name is refused with the closest match, because Krita would silently ignore it.
3. The C++ library adds the brush to Krita. It also appears in your brush list, and you can use it by hand.
4. The core paints the test sheet with the new brush and returns it.

The agent compares the sheet with its reference, changes one or two settings, and calls `make_brush` again with the same name. Drawings keep the exact version they were painted with, so a new version does not change old strokes.

We add no automatic hand wobble. In the pencil prototype, many light strokes placed on purpose looked better than one line with random wobble. `make-a-brush.md` shows this as an example.

## Several agents at once

A parent draws one file with two subagents:

1. The parent gives each subagent its layers in its instructions: "draw only in the folder `left`", "draw only in the folder `right`".
2. Both call `draw` at the same time. The core finishes one call, then starts the other. Every call names its own layer, brush and colour, so they cannot change each other's settings.
3. Either can `view` the whole drawing at any time, including the other's work.
4. `undo` works on one layer, so it leaves the other folder alone.
5. If a subagent stops, the parent reads its layers with `strokes` and continues, or gives them to another agent.

**Each call that changes a layer is atomic.** All its strokes are painted, or none are: if something fails partway, the core puts the layer back as it was and returns the error. Two calls never mix, even on the same layer, and `view` never shows a half-painted call. One call is also one `undo` step. There are no locks, and an agent never has to reserve a layer. The one exception is `animate`: each frame is atomic, not the whole call, so a long animation does not hold up the other agents. If it fails, it says which frames are done.

**The server does not check who draws where.** It cannot tell subagents apart, because they share one connection. Agents are trusted to keep to the layers they were given, and the skill says so. If one draws on the wrong layer, `undo` on that layer takes it back. Actions on the whole file, such as resizing it, are left to the parent.

Agents on different files work the same way.

## How animation works inside

Krita keeps separate drawings of a layer at chosen frames and holds each one until the next. There are two ways to fill them. For frame-by-frame work, `draw(frame=12)` paints a new drawing at frame 12. For movement, the server takes the stored strokes at frame 0, moves their points for each pose, and sends them to the core as a new drawing. The line is repainted at each step, so it stays sharp and is not a stretched picture.

Only frames where something changes are painted. Each frame is a separate request, so other agents can draw in between. Calling `animate` again replaces the frames it made before and keeps those drawn by hand. Layers without stored strokes, such as imported pictures, cannot bend. The agent must redraw or swap them.

## Build steps

1. **Prove the C++ library.** Install CMake and Ninja, fetch Krita's source and matching Qt headers, build only our library, and load it in the installed Krita. *You see:* one curved stroke with changing pressure and tilt, next to the same stroke made with Python's `paintLine`, which has no tilt.
2. **Draw and look.** Build the socket, `open`, `save`, `draw`, `strokes`, `undo`, `view` and `krita`. *You see:* an agent paints a named group, looks at it, and changes one stroke.
3. **Brushes.** Build `brushes` and `make_brush`. *You see:* the full example above, a picture card for every installed brush, and a brush made from a generated picture in your own brush list.
4. **Several agents.** Test the tools with agents working at the same time. *You see:* two agents painting one file, a third painting another, and the parent finishing a layer that a subagent left.
5. **Animation.** Build `animate` and video export. *You see:* one clip made with poses and one drawn frame by frame.
6. **Skill and final check.** Write the skill from what worked in steps 2 to 5. Then you choose a target picture and a target clip. A fresh agent gets only the server and the skill. *You see:* target and result side by side, with the full list of calls. If it falls short, we fix the tool or skill responsible and run it again with another fresh agent.

## What can go wrong

**The C++ library may not build or load.** Nothing has been compiled yet, and it uses internal Krita code that can change with each version. We checked that the installed 5.3.5 contains the functions we need, but not that we can call them. That is why it is step 1. The library refuses to load in any other Krita version. If it fails, we build our own copy of Krita 5.3 from the same source, with the library included. That is a longer build, and agents would draw in that copy. If that fails too, Python can still paint, but without tilt, speed or positions finer than one pixel. I would stop and ask you before accepting that.

**Repainted strokes may differ slightly.** Some brushes use random numbers, which would make a still line flicker in animation. Step 1 also tests whether we can fix the random seed per stroke. If we cannot, animation will need brushes with their random settings turned off, and `make_brush` can make those.
