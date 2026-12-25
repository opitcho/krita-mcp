# Plan: let several agents draw in Krita through one MCP server

We build an MCP server that lets agents draw, look, make brushes and animate in Krita. A small plugin inside Krita paints with Krita's own brush engines, through the same code that handles a pen tablet. Several agents can work at once because every call says which file and which section of the drawing it is for.

A tool is an action an agent can call, such as `draw` or `view`. A brush is not a tool. It is one argument of `draw`, so your 146 active brushes add nothing to the tool list.

## The three parts

**The server** (Python, MIT) is what your agent program starts. It works with any program that supports MCP, and uses only what MCP defines, nothing special for one program. It exposes the 11 tools below, checks arguments, prepares pictures (grid lines, brush images), and passes the work to Krita. It opens Krita if it is closed. It only reads and writes files in `/Users/oscar/programming/drawing`.

**The core** (GPL) is the plugin inside Krita, and the only part that changes a drawing. It has two pieces:
- A Python plugin receives requests, stores the strokes, and calls Krita's Python API. It listens on a socket file that only your macOS user can open, so there is no open port. It keeps requests in its own list and handles one at a time, in order of arrival, so agents need no locks between them. It never makes Krita wait: you can keep drawing while an agent's call is being painted.
- A C++ library does the few things Python cannot do well. The Python plugin loads it with `ctypes`, so nothing inside `/Applications/krita.app` changes.

```cpp
extern "C" {  // JSON text in and out, always called on Krita's main thread, and always returns at once
  char* core_paint(const char* job);                                        // start painting strokes on a hidden copy of a layer
  char* core_place(int job_id);                                             // is it done? then put the result in the drawing
  char* core_snapshot(const char* layer_id, int frame, const char* action, int id);  // keep or restore pixels, for undo
  char* core_frame(const char* layer_id, int frame, const char* action);    // add, copy, blank or remove an animation frame
  char* core_brush(const char* base, const char* changes);                  // make a brush from another and add it to Krita
  void  core_free(char* reply);                                             // give the memory of a reply back
}
```

**Every call is painted on a hidden copy, then placed.** This is the most important rule of the core:

1. The C++ library copies the layer, at the chosen frame, into a hidden image that has no window. Krita shares unchanged pixels between copies, so this is cheap.
2. Krita's own brush engines paint the strokes there, in the background. Your window stays free.
3. The plugin checks with a timer whether the painting is done. It never blocks Krita to wait.
4. When it is done and you are not in the middle of a stroke, the result goes onto the real layer in one step.

This one rule gives four things. An agent's call cannot freeze Krita while your pen is down. A call that fails leaves the drawing untouched, because nothing was placed. A whole call is one step in Krita's own undo. And strokes can go to any frame, not only the one you are looking at. If the real layer changed while the copy was being painted, the core paints the call again on the new pixels.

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

**A card for every brush.** Each card has one or two sentences (what it looks like, what it suits, what to avoid) and three pictures, all painted with our tools. The previews that come with Krita are not used. The first picture shows the brush in use: a small subject that suits it, such as a pear for thick paint, fur for a dry brush or a wet street for a wash, with the calls that painted it. The second shows the same brush under different settings, always in the same layout: light, medium and firm pressure, three sizes, low and full opacity, tilt, and a filled patch. The third shows how the brush mixes, always with the same yellow and blue, because real paint gives green and most digital brushes give grey: painted over another color, painted over itself two and five times, dragged from one color into another, used without new paint to blend an edge, and painted over thick paint. The text says what happens: whether it covers, tints, builds up, smears or picks up color, and whether it mixes only with its own layer. An agent paints the example. A script paints the other two through `draw`. Another agent looks at all three and writes the text.

```
c) Pencil-3 Large 4B      pencil, paper texture on
Wide, dark, grainy line. Good for shading and firm outlines. Too heavy for fine detail.
[example: a wool sleeve, 24 strokes, with the calls]
[picture: pressure 0.2 / 0.5 / 0.9 · size 5 / 15 / 40 · opacity 0.3 / 1 · tilt · patch]
[mixing: over blue · 2 and 5 layers · yellow into blue · blending an edge · over thick paint]
Builds up slowly, blue shows through. Does not smear or pick up color.
```

**Brushes are described at three levels of detail:** the list of families, a page per family, and a full card per brush. Each level says what the next one contains and gives its path. The agent decides what to open, and how much. `brushes(search=...)` returns the matching lines, and `brushes(name=...)` returns a full card. A brush made with `make_brush` is added to its family in the same way.

**The whole skill follows this rule.** A page states what exists, what it does and where to find more. It does not tell the agent how many pages to read or which choice to make.

The skill is a plain folder in the open Agent Skills format (`SKILL.md` and linked pages), so any program that supports skills can use it. The server also offers the same pages as MCP resources, for programs that do not. The tool descriptions alone are enough to draw; the skill teaches how to draw well.

## One example from start to end

```python
open(doc="study.kra", width=2400, height=1600)

# 1. Put a reference picture on a layer, and look at it with numbered lines every 100 pixels.
krita(doc="study.kra", calls=[
    {"on": "doc", "do": "createFileLayer", "args": ["reference", "images/sketch.png", "None"]},
    {"on": "layer:/", "do": "addChildNode", "args": ["$0", null]}])
view(doc="study.kra", layers=["reference"], area=[400, 200, 800, 600], grid=100)

# 2. Make a brush. The answer is a test sheet: light, medium and firm strokes, tilt, hatching.
make_brush(name="soft graphite", base="c) Pencil-3 Large 4B", texture="images/grain.png",
           settings={"texture_scale": 0.4})

# 3. Paint. "left/edge" is the name of this group of strokes.
draw(doc="study.kra", layer="left/edge", brush={"name": "soft graphite", "size": 7},
     strokes=[{"points": [[512, 340, 0.2], [548, 322.5, 0.6], [597, 331, 0.3]]},
              {"points": [[514, 343, 0.1], [560, 325, 0.4]]}])

# 4. Look again. The second stroke (number 1) is too short, so replace only that one.
view(doc="study.kra", area=[480, 280, 160, 120])
draw(doc="study.kra", layer="left/edge", replace=[1], brush={"name": "soft graphite", "size": 7},
     strokes=[{"points": [[514, 343, 0.1], [556, 325, 0.35], [596, 334, 0.15]]}])
```

**Names.** A section is a named group of strokes. In the first version, each section has its own Krita layer, and `layer` is its name. `left/edge` is the layer `edge` in the folder `left`; `draw` creates both if they are missing. Every later call that replaces, copies, edits, undoes, hides or animates the group uses that name. A folder name means everything inside it. You see the same names in Krita's layer list, so we need no second naming system.

**Every section of a drawing has a name, and the names are how agents work together.** `draw` always needs one. A name says what the section is, such as `left/edge`, not who drew it or in what order. The parent hands out work by name ("draw `left`"), a correction points to a name ("make `left/edge` darker"), and an agent that continues later finds its way by reading the names. `open` lists them all, with the area each one covers.

**Images.** Any picture can be an input: one made by an image generator, a photo, or a scan. The server does not generate images. The agent does that with whatever it has, and saves the file. Images are saved in `images/`, in the drawing folder, and the tools take the file name, such as `"images/leaf.png"`. The image itself never passes through the call, which keeps calls short. This lets an agent mix generated images and its own strokes freely:

```
draw         {"image": "images/leaf.png", ...}     put it in a section, among the strokes
draw         inside="images/mask.png"              paint only where the mask is dark
view         beside="images/reference.png"         compare the drawing with it
make_brush   tip="images/tip.png", texture=...     turn it into a brush
open         doc="images/photo.png"                start a drawing from it
```

**The grid.** It is an option of `view`, off by default. The lines are drawn on the returned picture only, never in the file. The numbers are document pixels, so an agent can use them directly in `points`.

**What happens inside step 3:**
1. The server checks the points and sends one request over the socket.
2. The core copies `left/edge` into a hidden image. It leaves the brush selected in your Krita window alone.
3. It loads the brush and sets the size, color and opacity of each stroke, using Krita's own code.
4. It passes a smooth curve through every point, with pressure and tilt blended along it. It uses a centripetal Catmull-Rom curve, which does not swing out when points are unevenly spaced. A stroke given as an SVG path skips this step: its curve is used exactly.
5. Krita paints each curve on the hidden copy as one pen stroke (`FreehandStrokeStrategy`). Each stroke has a stored random number, so painting it again gives the same grain.
6. The core keeps the old pixels for `undo` and places the result on the real layer. It stores the strokes inside the `.kra` file, in the form shown below, and returns the stroke numbers and the changed area.

**What is stored.** Two choices keep later improvements possible:

- **A section and its layer are stored separately.** Each section has a name and the hidden id of the Krita layer it is painted on. In the first version, that is one layer per section. Later, `sky` and `hill` can share a layer so their paint blends, and still keep their own names. The id also means that renaming a layer in Krita does not lose its strokes.
- **Strokes are stored in a neutral form.** A stroke holds its curve, pressure, tilt, time, color, size and opacity in plain units, the name of its brush, and the program that painted it, for now always `krita`. Settings that only Krita understands are kept apart, with the brush. Another paint program can then use the same strokes.

```json
{"sections": {"left/edge": {"layer": "{8f2c...}", "strokes": [
    {"n": 0, "order": 41, "frame": 0, "painter": "krita", "brush": "soft graphite@1",
     "seed": 90211, "size": 7, "color": "#2b2b2b", "curve": 1,
     "points": [[512, 340, 0.2], [548, 322.5, 0.6], [597, 331, 0.3]]}]}},
 "layers": {"{8f2c...}": {"pixels": "checksum after our last call"}},
 "brushes": {"soft graphite@1": {"krita": "every Krita setting of this version"}}}
```
`order` counts strokes across the whole file, so a layer shared by two sections can be repainted in the right order.

`seed` is the stroke's random number. `curve` is the version of the curve rule, so a later change to that rule does not alter old drawings. Each brush version is stored once, on its own, because one can take about 370 KB. Every call marks the drawing as changed, so Krita's own autosave includes the strokes.

**Corrections.** To replace stroke 1, the core paints the stored list again on an empty hidden copy, with the new stroke in place. The other strokes come out the same, because their random numbers are stored. If step 1 shows that repainting a full layer is slow, the core repaints only the strokes that touch the changed area.

**If you change a layer yourself** by painting, filtering or pressing Ctrl+Z, its pixels may no longer match the stored strokes. The core compares them before each call. After Ctrl+Z, it looks for the earlier stroke list that matches and uses that one. Otherwise `strokes` returns `"in_sync": false`, and replacing single strokes is refused, so your work is not lost. New strokes can still be added on top. `replace="all"` starts the section again, and `undo` can take that back.

**If you rename a layer,** the section takes the new name. If you delete it, its strokes go with it. If two layers have the same name, the core refuses and lists both.

## The tools

- **Files:** `open`, `save`. Open or create a drawing, save it, or export a PNG, GIF or video.
- **Draw:** `draw`, `edit`, `strokes`, `undo`. Paint strokes and place images, move or change what is already there, read back strokes, take back changes.
- **See:** `view`. Get a picture of the drawing, with a grid or a reference beside it if wanted.
- **Brushes:** `brushes`, `make_brush`. Find a brush, or make a new one.
- **Animate:** `animate`. Turn a drawing into frames.
- **Organise:** `krita`. Call one of Krita's own functions, such as layer order or opacity.

**The rule:** a tool exists only when the `krita` tool cannot already do the job. `krita` calls functions Krita offers to plugins: layer order and opacity, masks, selections, filters, text, shapes, placing a picture. The other ten add what is missing there: real pen strokes, stored strokes, moving and resizing without losing them, undo per layer, pictures with a grid or reference, brush making, movement, and safe opening and saving.

### Files

```python
open(doc=None, width=None, height=None, fps=24)
open(doc="study.kra")
```
Opens a file, or creates it if you give a size. Without `doc`, it lists the open files. Returns the size, frame rate, and every layer with its name, the area it covers and its stroke count.

```python
save(doc, path=None, frames=None, layers=None, area=None, close=False)
save(doc="study.kra", path="out/study.mp4", frames=[0, 48])
```
Saves the `.kra`, or exports to the type in `path`: PNG, GIF or MP4. `layers` and `area` export only a part of the drawing. For video, it exports each frame and joins them with the `ffmpeg` that ships in Krita. When it overwrites a file, it keeps the previous version beside it. Returns the path.

### Draw

```python
draw(doc, layer, strokes, brush=None, replace=None, inside=None, frame=0)
draw(doc="study.kra", layer="right/edge", strokes=[
    {"copy": "left/edge", "strokes": [0, 1], "move": [600, 0], "turn": 12},
    {"points": [[1100, 400], [1180, 380], [1190, 460]], "fill": "#d8d2c4", "soften": 12}])
```
Paints strokes in order. A point is `[x, y, pressure, tilt_x, tilt_y, milliseconds]`; only `x` and `y` are required. A stroke can have its own `brush`, `color`, `size`, `opacity` or `erase`, so one layer can mix brushes. `fill` paints a closed shape, and `soften` blurs its edge by that many pixels. For a watercolour wash, use a watercolour brush and wide strokes instead of `fill`. `copy` reuses strokes, moved, turned, scaled, mirrored or with another brush. `replace` takes stroke numbers or `"all"`; without it, strokes are added. Returns stroke numbers and the changed area.

- **Color and size:** `brush` sets them for the whole call, as in `{"name": "soft graphite", "size": 7, "color": "#2b2b2b", "opacity": 0.8}`. A stroke can override them. Without `brush`, the last brush used on that layer is used again.
- **Watercolour:** with `w) Watercolour`, paint stays wet between strokes and calls. `wet` and `pigment` belong to a stroke; `{"wait": 100}`, `{"dry": true}` and `{"tilt": [0, 8]}` are entries of their own.
- **Removing strokes:** `replace=[3]` with an empty `strokes` list removes stroke 3. Numbers are never used twice, so a number always means the same stroke.
- **An exact curve:** points leave the shape between them to the core. To decide it exactly, give an SVG path instead: `{"path": "M 512 340 C 530 310, 570 310, 597 331", "pressure": [0.2, 0.6, 0.3]}`. It uses document pixels. The pressure values are spread evenly along its length. To place one exactly, give pairs of position and pressure, as in `[[0, 0.2], [0.3, 0.6], [1, 0.3]]`, where 0 is the start and 1 is the end. `tilt` and `time` work the same way. The server first turns every path into plain lines and curves, so copying, turning and mirroring are exact. For a bend in animation, it cuts the curve into short pieces, so paths and points bend together. A line is one continuous path. Only a `fill` can have several parts, and it follows SVG's normal fill rule.
- **An image among the strokes:** `{"image": "images/leaf.png", "at": [900, 420], "width": 300}` puts a picture in the section, with its centre at `at`. It has a number like any stroke, so it can be copied, replaced or removed, and the agent can paint over it, smudge it or erase parts of it. "Working with images" below lists everything that can be done to it.
- **Corners:** the line curves smoothly through its points. Give the same point twice to make a sharp corner, or set `"straight": true` for straight lines.
- **Staying inside a shape:** `inside` takes a list of points, the name of another layer, or a black and white image, where dark means paint. Paint outside it is dropped. The shape is given to Krita as a selection, so smudging and erasing work inside it too.
- **Smearing paint:** smudge brushes normally pick up paint only from their own layer. Krita's overlay setting (`"mix_with": "all"` in a brush) lets them pick up paint from every visible layer, so `sky` can blend into `hill` while each keeps its layer. It does not work with thick paint. Step 3 tests it.

```python
edit(doc, what, group=None, move=None, scale=None, turn=None, mirror=None, corners=None,
     crop=None, mask=None, adjust=None, opacity=None, blend=None)
edit(doc="study.kra", what=["plant/leaf", "stem", "pot"], group="plant", scale=0.6, turn=8, move=[120, 0])
```
Changes anything already on the canvas: a section, a folder, or several at once, whether they hold strokes, images or both. They change together, around their common centre, as if they were one object. `group` also puts them in one folder with that name, so `"plant"` is enough next time. Returns the new area of each section.

- **Strokes** are moved, scaled or turned point by point and painted again, so they stay sharp and editable. Their brush size scales with them.
- **Images** are made again from their original, so they do not get blurry.
- **Layers without stored strokes,** such as those you painted by hand, are changed as pixels, which can soften them slightly.
- **`crop`, `mask` and `adjust`** are added as Krita masks on the section or folder. The paint underneath stays, and you can change or remove the mask in Krita.
- One call is one step for `undo`, which also accepts the name of a folder, and for Ctrl+Z.

```python
strokes(doc, layer, frame=0)
strokes(doc="study.kra", layer="left/edge")
```
Returns the stored strokes of a layer, with their numbers, brushes, and points or path, so an agent can edit or continue work it did not make. For a path, it also lists the points on the line. `in_sync` says whether the pixels still match.

```python
undo(doc, layer, steps=1)
undo(doc="study.kra", layer="left/edge")
```
Takes back the last calls that changed the pixels of this layer. It restores the snapshot, so other layers are not touched. If two agents drew on the same layer, it takes back the latest call, whoever made it. We keep the last 20 calls per layer until Krita closes. In Krita itself, each agent call and each `undo` is one step for Ctrl+Z, however many strokes it has, so agents do not fill up your undo history.

### See

```python
view(doc, area=None, layers=None, frames=None, grid=None, beside=None, colors=None, changes=False, wait=False)
view(doc="study.kra", layers=["left", "reference"], grid=50)
```
Returns a picture. `area` zooms in on `[x, y, width, height]`. `layers` shows only those layers or folders. `frames` takes a list such as `[0, 12, 18]` and returns those frames side by side. `grid` adds numbered lines at that spacing. `beside` puts a reference picture next to the drawing at the same scale. `colors` takes a list of points and returns the exact colour at each one. It also returns the area shown and the scale. The numbered lines are drawn after the picture is scaled, so they stay readable. `changes` shows what you drew since the agent last looked, before and after. `wait` answers when you press **Send to agent**.

### Brushes

```python
brushes(search=None, name=None)
brushes(name="c) Pencil-3 Large 4B")
```
With `search`, returns matching brush names with their engine. With `name`, returns its card (text and picture), and every setting with its current value. Common settings have plain names, such as `size`, `spacing`, `opacity`, `scatter`, `blend` and `size_by_pressure`. All others keep Krita's own names.

```python
make_brush(name, base, tip=None, texture=None, settings=None)
make_brush(name="tree bark", base="soft graphite",
           tip=["images/bark-1.png", "images/bark-2.png", "images/bark-3.png"],
           settings={"spacing": 0.3, "size_by_pressure": "0,0.3; 1,1", "tip_order": "random"})
```
Makes a new brush, or a new version of one that agents made. An agent can do this in the middle of a drawing. `tip` takes one picture or a list. Installed brushes cannot be overwritten. Returns the test sheet, the settings that differ from `base`, and any setting that has no effect because its option is off in this brush.

### Animate

```python
animate(doc, parts, poses, swaps=[])
animate(doc="study.kra",
        parts=[{"name": "arm", "layers": ["left"], "pivot": [520, 600], "bend": [[520, 600], [560, 380]]},
               {"name": "hand", "layers": ["hand"], "pivot": [560, 380], "parent": "arm"}],
        poses=[{"part": "arm", "at": 12, "turn": 15, "take": 6}, {"part": "arm", "at": 30, "turn": 0, "take": 8}],
        swaps=[{"show": "mouth/open", "instead_of": "mouth/closed", "at": 20, "for": 4}])
```
Turns a drawing into frames. A part is a set of layers that move together. A pose says where it ends up, with `turn` in degrees (positive is clockwise), `move` in pixels and `scale`, starting at frame `at` and taking `take` frames. The movement starts and ends gently. `bend` makes the movement grow from the first point to the second, so the part bends instead of turning as a stiff piece. A part with a `parent` follows it: when the arm turns, the hand and its pivot move along. A swap shows one layer in place of another for some frames. It does this with blank frames, because Krita cannot hide a layer for part of an animation. Returns a strip of the new frames.

### Organise

```python
krita(doc, calls)
krita(doc="study.kra", calls=[
    {"on": "layer:left/shade", "do": "setBlendingMode", "args": ["multiply"]},
    {"on": "layer:left/shade", "do": "setOpacity", "args": [180]}])
```
Calls functions from Krita's Python API by name: layer order, opacity, blend mode, masks, selections, filters, vector shapes, text, sound, and placing pictures. `krita-methods.md` in the skill lists them, with short examples such as placing a reference or making white transparent. A later call can use an earlier result as `"$0"`, or an existing layer as `"layer:left/shade"`. File names start from the drawing folder. The core accepts only methods listed in `krita-methods.md`, so this is not a way to run code. It refuses window and application methods and paths outside the drawing folder. When it refuses a method, it returns the closest allowed names. Returns each result.

## Working with images and generated drawings

A generated picture or drawing comes in as one entry of `strokes`. It can be prepared in the same call:

```python
draw(doc="study.kra", layer="plant/leaf", strokes=[{
    "image": "images/leaf.png",
    "crop": [40, 60, 800, 600],                    # x, y, width, height in the image; or a list of points to cut out a shape
    "clear": "#ffffff",                            # make this colour transparent, such as a white background
    "mask": "images/leaf-mask.png",                # keep only what is dark in the mask
    "at": [900, 420], "width": 300,                # position and size; give height too to stretch it
    "turn": 10, "mirror": "x",                     # rotate and flip
    "corners": [[760, 300], [1050, 320], [1040, 540], [770, 560]],   # or fit it to four corners, for perspective
    "adjust": {"brightness": 0.1, "contrast": 0.2, "saturation": -0.3, "hue": 15, "blur": 2, "sharpen": 0},
    "opacity": 0.9, "blend": "multiply"            # how it mixes with the paint below it
}])
```
Only `image` is required. The edits are done in this order, from top to bottom.

- **The original is never changed.** The `.kra` keeps a copy of it. To crop or clear it differently, the agent replaces the entry. To move, resize or turn it, alone or with other things, it uses `edit`. Both start again from the original.
- **Mixing it with what is there:** the image can sit in the same section as strokes, or in its own section and be grouped with others by `edit(what=[...], group=...)`. From then on they move, resize and animate as one.
- **A drawing made of lines** can also come in as an SVG file: `{"svg": "images/leaf.svg", "at": [900, 420], "width": 300}`. Each line becomes a stroke, painted with the chosen brush, and can be edited like any other.
- **Bringing an image in** means saving it in `images/`. The tools accept PNG, JPEG and WebP, and refuse files outside the drawing folder.
- **Saving a result as a new image:** `save(path="images/part.png", layers=["plant/leaf"], area=[...])` exports a part of the drawing. An image generator can then change it, and the agent brings it back in.
- **Other changes:** any Krita filter can be used on the whole layer with `krita`, and the smudge and eraser brushes work on an image as on paint.

The server does the cropping, clearing, masking and color changes. The core then places, resizes and turns the image on the hidden copy of the layer.

## How each tool is implemented

Three pieces do the work. The **server** checks arguments and paths and prepares pictures. The **plugin** (Python, inside Krita) keeps the stored strokes, and calls Krita's Python functions. The **C++ library** is called only where Python is not enough.

**Files**
- `open`: the server checks the path. The plugin calls `createDocument` or `openDocument`, shows the file in a Krita window, and loads the strokes stored in it. No C++.
- `save`: the server copies the previous version. The plugin waits until painting is done, then calls `saveAs` or `exportImage` with dialogs turned off. For video, it exports one PNG per frame and the server runs `ffmpeg`. No C++.

**Draw**
- `draw`: the plugin does this:
  1. It finds or creates the layer, and turns the points into a smooth curve.
  2. `core_paint(job)` starts painting on a hidden copy of the layer and returns at once.
  3. A timer calls `core_place(job_id)` until the paint is done and you are not drawing. `core_snapshot` keeps the old pixels for `undo`, and the result is placed as one undoable step.
  4. The plugin adds the strokes to the list stored in the `.kra`.
  A `fill` needs no pen, so the core paints it as a plain shape on the same hidden copy. An image is placed there too. `inside` becomes a Krita selection on that copy.
- `edit`: the plugin moves the stored points and image positions of every section named. `core_paint` paints all of them on hidden copies, and `core_place` places them together in one step. Masks and folders are made with Krita's Python functions.
- `strokes`: the plugin returns the stored list. No C++.
- `undo`: `core_snapshot(layer, frame, "restore", id)` puts the pixels back as one undoable step, and the plugin removes those strokes from the list.

**See**
- `view`: the plugin reads the finished pixels from Krita. For a choice of layers, it uses a temporary copy of the file, so nothing changes on screen. The server adds the grid or the reference and reads the colours. No C++.

**Brushes**
- `brushes`: the plugin lists Krita's brushes and reads their settings with `Preset.toXML`. The server adds the card from the skill. No C++.
- `make_brush`: the server prepares the pictures. `core_brush(base, changes)` copies the base brush, sets the tip, texture, size and spacing with Krita's own code, and adds the result to Krita as a new version. `core_paint` then paints the test sheet in a hidden image.

**Animate**
- `animate`: the server reads the stored strokes from the plugin and moves their points for each pose. For every frame that changes, `core_paint` paints the moved strokes on a hidden copy, and `core_place` puts them in that frame. `core_frame` makes the blank frames for swaps.

**Organise**
- `krita`: the plugin looks each function up in the allowed list and calls it. If a call changes pixels, `core_snapshot` is taken first, so `undo` works here too.

**So the C++ library has five functions, each used by few tools** (and `core_free`, which only returns memory):
- `core_paint` and `core_place`: `draw`, `edit`, `make_brush`, `animate`
- `core_snapshot`: `draw`, `edit`, `undo`, `animate`, `krita`
- `core_frame`: `animate`, and `draw` when it is given a frame
- `core_brush`: `make_brush`

`open`, `save`, `strokes`, `view` and `brushes` need no C++, so they can be built without waiting for it.

## Making your own brush

An agent can start from three things: any existing brush (`base`), pictures (`tip` and `texture`), and any Krita setting (`settings`). `tip` is the shape stamped along the stroke. It can be one picture or several versions of the same mark. With one picture, the eye soon notices that the same mark repeats. With three to five, it looks natural. `tip_order` says how Krita chooses the next one: `random`, `in turn`, by `pressure` or by `direction`. `texture` is the paper or grain that shows through it. Both can be generated images or crops from a scan.

1. The server turns the pictures to greyscale. Dark means paint. It blends opposite edges of the texture so that it repeats without a seam.
2. The core copies the base brush, puts in the pictures, and changes the settings. It does this with Krita's own code, because changing only the texture's file name, for example, leaves the old texture in place. A curve such as `"0,0.3; 1,1"` says how a setting follows pressure, and turns that option on. An unknown setting name is refused with the closest match.
3. The C++ library adds the brush to Krita. It also appears in your brush list, and you can use it by hand.
4. The core paints the test sheet with the new brush and returns it.

The test sheet also shows one long, even stroke, where a repeating pattern is easiest to see. The agent compares the sheet with its reference, changes one or two settings, and calls `make_brush` again with the same name. Drawings keep the exact version they were painted with, so a new version does not change old strokes.

**Thick paint, bristles, and paint that runs out.** The installed Krita has these built in, and `make_brush` gives them plain names:

- **Thickness.** With `"relief": 0.8`, the tip picture is read as a height map: its light parts become ridges that catch the light, and its dark parts become furrows. Six thick-paint brushes, such as `m)_RGBA_04_Impasto`, are already installed and make a good `base`. With a base that also smears paint, such as `i)_Wet_Paint`, the new stroke reacts to the paint that is there: `"over_thick": "add"` builds on the old ridges, and `"replace"` flattens them first.
- **Amount of paint.** Any setting can follow something along the stroke. The name says which: `size_by_pressure`, `opacity_by_distance`, `relief_by_speed`, `angle_by_direction`, `size_by_random`, and so on. The value is a curve. `"opacity_by_distance": "0,1; 0.7,0.8; 1,0"` makes the paint run out at the end of a stroke, and `relief_by_pressure` makes a firm stroke leave more paint.
- **Bristles.** A brush based on Krita's bristle engine paints with many separate hairs. `"paint_load"` says how much paint they hold, `"bristles"` how dense they are, and `"soak"` lets them pick up color that is already there.

```python
make_brush(name="loaded oil", base="i)_Wet_Paint",
           tip=["images/ridge-1.png", "images/ridge-2.png", "images/ridge-3.png"],
           settings={"relief": 0.8, "over_thick": "add", "relief_by_pressure": "0,0.2; 1,1",
                     "opacity_by_distance": "0,1; 0.7,0.8; 1,0", "angle_by_direction": "0,0; 1,1"})
```

A brush uses one of Krita's engines, and not every engine has every setting. Bristles and relief, for example, belong to different engines. `make_brush` says which settings have no effect. The relief is painted light and dark, not real height, so the light always falls the way it does in the tip picture.

**Colors that mix like paint.** Krita's normal brushes mix colors as light, so yellow and blue tend towards grey. The MyPaint engine inside Krita has a pigment mode that mixes them like paint. Step 3 tests whether Krita uses it. If not, the agent chooses mixed colors itself, as a painter does on a palette.

We add no automatic hand wobble. In the pencil prototype, many light strokes placed on purpose looked better than one line with random wobble. `make-a-brush.md` shows this as an example.

## Several agents at once

A parent draws one file with two subagents:

1. The parent gives each subagent its layers in its instructions: "draw only in the folder `left`", "draw only in the folder `right`".
2. Both call `draw` at the same time. The core finishes one call, then starts the other. If you are drawing, it waits until you lift the pen before it places the result. Every call names its own layer, brush and colour, so they cannot change each other's settings.
3. Either can `view` the whole drawing at any time, including the other's work.
4. `undo` works on one layer, so it leaves the other folder alone.
5. If a subagent stops, the parent reads its layers with `strokes` and continues, or gives them to another agent.

**Each call that changes a layer is atomic.** All its strokes appear, or none do: they are painted on a hidden copy, so if something fails partway, nothing is placed and the agent gets the error. Two calls never mix, even on the same layer, and `view` never shows a half-painted call. One call is also one `undo` step. There are no locks, and an agent never has to reserve a layer. The one exception is `animate`: each frame is atomic, not the whole call, so a long animation does not hold up the other agents. If it fails, it says which frames are done.

**The server does not check who draws where.** It cannot tell subagents apart, because they share one connection. Agents are trusted to keep to the layers they were given, and the skill says so. If one draws on the wrong layer, `undo` on that layer takes it back. Actions on the whole file, such as resizing it, are left to the parent.

Agents on different files work the same way.

## You and the agent draw together

You draw as usual. Nothing is sent while you draw. When you want the agent to continue, you press **Send to agent** in a small panel in Krita, or its shortcut.

```
┌ Agent ──────────────────────────┐
│ ● agent · waiting for you       │   waiting for you · painting left/shade · no agent
│ [ make the shadow softer      ] │   an optional note
│ [ Send to agent ]   [ Pause ]   │
└─────────────────────────────────┘
```

1. You draw a few strokes, on any layer, and press the button. The note is optional.
2. The plugin compares the drawing with what the agent last saw. It sends the note, the names of the changed layers, the changed area, and a small picture of that area before and after.
3. The agent gets the message, looks, and continues. Its strokes appear in your window as they are placed. The panel shows which section it is working on.
4. **Pause** stops the agent from placing anything until you press it again. What it is painting waits.

**How the message reaches the agent.** It works the same way for every agent, with an ordinary MCP tool call. When the agent has finished its part, it calls `view(doc, wait=True)`. The call stays open while you draw and answers when you press the button, with your note and the pictures. Programs limit how long a call may take, often to 60 seconds, so after 45 seconds the server answers "nothing yet" and the agent calls again. After ten minutes without the button, it answers "the user is still drawing, you can stop".

**If the agent has stopped,** MCP has no way to start it again. Nothing is lost: the plugin keeps your message, the panel says "no agent", and the agent gets the message with its first call after you tell it to continue. The server also sends MCP's standard notification that the drawing has changed (`notifications/resources/updated`). A program that reacts to it can wake its agent by itself.

**Your strokes stay yours.** They are pixels on your layer, not stored strokes, so the agent can paint over or around them but does not repaint them. If you draw on an agent's section, the agent is told, and it adds to it instead of replacing single strokes. `view(changes=True)` shows what you changed since the agent last looked, at any time.

If several agents work on the drawing, the message goes to the one that worked on it last. You can choose another in the panel.

## How animation works inside

Krita keeps separate drawings of a layer at chosen frames and holds each one until the next. There are two ways to fill them. For frame-by-frame work, `draw(frame=12)` paints a new drawing at frame 12. For movement, the server takes the strokes as they were first drawn, moves their points for each pose, and sends them to the core as a new drawing. The line is repainted at each step, so it stays sharp and is not a stretched picture. The strokes as first drawn are always kept, so calling `animate` again never starts from an already moved drawing. Stored random numbers keep the grain still from frame to frame.

Only frames where something changes are painted. Each frame is a separate request, so other agents can draw in between. Calling `animate` again replaces the frames it made before and keeps those drawn by hand. An image can move, turn and scale with its part, but it cannot bend. For a sequence of generated images, `draw(frame=12)` puts each one at its own frame.

## Build steps

`execution.md` splits these steps into pieces of work, with the code layout, tests, limits and open questions.

1. **Prove the core.** Install CMake and Ninja, fetch Krita's source, build only our library, and load it in a separate test Krita, not in yours. Five tests must pass before anything else is built:
   - One curved stroke with changing pressure and tilt.
   - An agent's stroke arrives while you hold the pen down. Krita must not freeze, and Ctrl+Z must take back the right thing.
   - The same 50 pencil strokes painted twice are identical, pixel for pixel.
   - A stroke lands on frame 12 while you look at frame 0.
   - 300 strokes on a 2400 x 1600 layer are timed. If this takes more than about a second, corrections repaint only the changed area.

   *You see:* our stroke next to the same one from Python's `paintLine`, and the result of each test.
2. **Draw and look.** Build the socket, `open`, `save`, `draw`, `edit`, `strokes`, `undo`, `view` and `krita`. *You see:* an agent paints a named group, looks at it, and changes one stroke. Then it crops and resizes a generated image, puts it in a section, paints over it, and moves and resizes it together with other sections.
3. **Make brushes and test the art early.** Build `brushes` and `make_brush`. Then fresh agents reproduce fourteen pictures in different styles, seven generated and seven by real artists, and does two ordinary drawing tasks. Three of the pictures are made twice: once with the installed brushes only, and once with brushes that the agent makes while it draws. `evaluation.md` has the full list and the scores. *You see:* each result next to the original, the two versions side by side, and the brushes the agent made. You score them. What looks wrong decides what we fix before we go on.
4. **Brush cards.** Paint and describe a picture card for each of the 146 active brushes, and for the best brushes made in step 3. *You see:* the cards, and the two weakest pictures of step 3 painted again.
5. **Several agents.** Test the tools with agents working at the same time. *You see:* two agents painting one file, a third painting another, and the parent finishing a layer that a subagent left.
6. **Animation.** Build `animate` and video export. *You see:* one clip made with poses, where a hand follows its arm, and one drawn frame by frame. You score them too.
7. **Skill and final check.** Write the skill from what worked in steps 2 to 6. Then you choose a target picture and a target clip. A fresh agent gets only the server and the skill. *You see:* target and result side by side, with the full list of calls. If it falls short, we fix the tool or skill responsible and run it again with another fresh agent.

## Later, not in the first version

These are possible later without changing the tools, because sections are stored apart from layers and strokes are stored in a neutral form:

- **Blending thick paint between sections:** two sections share a layer. Other brushes may already blend across layers with the overlay setting.
- **Real watercolour:** another program that simulates water paints the wash, and the result comes back as a layer. Krita only imitates it.
- **Pushing a drawing around, like Krita's liquify tool:** move the stored points and paint them again, so the strokes stay editable.
- **Moving the light over thick paint:** the core stores real height beside the color, and lights it again.
- **An optional hand wobble** for each stroke.
- **Reacting in the middle of a stroke:** a stroke that continues over several calls.

## What can go wrong

**A bug in the C++ library crashes the whole Krita it runs in.** We build and test in a separate Krita. After a crash, the library stays off at the next start until someone turns it on again.

**The C++ library may not build or load.** Nothing has been compiled yet, and it uses internal Krita code that can change with each version. We checked that the installed 5.3.5 contains the functions we need, but not that we can call them. That is why it is step 1. If our library was built with slightly different settings than Krita, it could damage memory without any error, so step 1 first compares the sizes of the shared data types. The library refuses to load in any other Krita version. If it fails, we build our own copy of Krita 5.3 from the same source, with the library included. That is a longer build, and agents would draw in that copy. If that fails too, Python can still paint, but without tilt, speed or positions finer than one pixel. I would stop and ask you before accepting that.

**Repainted strokes may differ slightly.** Many pencils place their paper texture at random for each stroke. Krita takes that random number from one shared generator, which we set just before each stroke starts. Step 1 tests whether this gives identical strokes. If not, we use our own version of Krita's stroke class. If that fails too, animation needs brushes with their random settings turned off, and `make_brush` can make those.

**The hidden copy may not behave exactly like the real layer.** Brushes that read the layers below, and layers with masks, need a test in step 2. If a hidden image cannot be used at all, we paint on the real layer and wait for you to lift the pen.

**The drawings may still look mechanical.** The tools can be right and the art wrong. That is why step 3 comes before the rest.
