# Plan: an MCP server and a C++ Krita plugin

Two parts, in a new folder: `/Users/oscar/programming/krita-mcp`. The MCP server is MIT. The Krita plugin is GPL, because it uses Krita's code. Nothing is built, installed or downloaded until you say start.

- **The MCP server** is what agents talk to. It checks requests, prepares strokes and teaches agents through a skill.
- **The Krita plugin** does the work inside Krita. Its core is C++, because Python cannot send a full pen stroke.
- They talk through a private connection that only your account can open.

## What makes the combination good
- **The agent decides, the tools execute.** Agents choose what to draw and judge the result. The tools make it precise and repeatable.
- **Expressive but small:** few tools with wide reach, and details read only when needed.
- **See, then correct:** every change can be looked at straight away, beside a reference if there is one.
- **Everything stays editable:** named strokes, separate layers and settings that can be changed later.
- **Each part does what it is best at:** the server prepares and checks, and Krita paints.

## Part 1: the MCP server (Python)
**Nine tools, always visible**
- `status`, `files`, `layers`: check Krita, open and save, create and take over layers
- `paint`, `wash`, `undo`: strokes, colour, and removing the last batch on a layer
- `look`: a picture of the page or an area, with an optional numbered grid for exact positions
- `apply`: every other operation, by name
- `help`: skill pages and a live search of every brush, for any app

**Behind `apply`, so the list stays short**
- **Brushes:** create, copy, change and test, with every setting Krita has. From pictures, from an existing brush, or from scratch.
- **Images:** masks, moving, filters, vector shapes, palettes, white to transparent, and cutting a part onto its own layer
- **Animation:** parts with a pivot, bending, poses and timing, swapped details, springs and breathing, sound, GIF and video

**How drawing works**
- The agent places the strokes, each with its own pressure and a short group name, so it can be found and changed later.
- The hand engine turns the points into a natural pen movement. It adds only small variations and can be turned off.
- `broken`, `overlapping` and `open` are starting styles that any stroke can change.
- A simple list of strokes is kept, so a drawing can be checked, replayed or animated.

**The skill, read only when needed**
- A short guide first, then one page per topic, with brush pictures and the exact call behind each one.
- Tools only do what they are told. Know-how, such as how a real pencil reacts to pressure, lives here as worked examples.
- It covers choosing between redrawing and using a generated image directly.
- Delivered through MCP, with an ordinary skill folder and `help` as fallbacks. Codex support is unchecked.

## Part 2: the Krita plugin
- **C++ core:** full strokes with exact position, pressure, tilt and speed, plus their undo and animation frames.
- **Small Python loader:** Krita loads it the normal way. It opens the C++ core and handles files, layers and export.
- **Nothing goes inside the Krita app.** If the core doesn't match your Krita version, it stays off and Krita still starts.
- **Paper grain:** Krita's own texture settings first. If they can't match a reference, the C++ core draws the grain.
- **Checked on your Mac:** Krita 5.3.5 exposes the stroke functions we need and allows unsigned plugins.
- **Main risk:** it must be built to match your exact Krita, and rebuilt after each Krita update.

## How the C++ core is made
We don't write a brush engine. We write a small bridge that feeds Krita's own engine full pen strokes.

**What it contains**
- One small library, `core.dylib`, with a few plain functions: check the version, draw a batch of strokes, put an area back, and add or remove a frame.
- The Python loader opens it with Python's standard `ctypes`, so no extra binding layer is needed.

**What happens for one stroke**
1. The loader passes the file, layer, brush, colour and list of points, on Krita's main thread.
2. The core finds that exact file and layer by id, never the selected one.
3. It saves the area for our per-layer undo, and prepares its own copy of the brush settings (`KisResourcesSnapshot`).
4. It opens a freehand stroke in Krita's queue (`KisImage::startStroke` with `FreehandStrokeStrategy`), the code path meant for pen drawing.
5. It sends every point with exact position, pressure, tilt, time and speed (`KisPaintInformation`), then closes the stroke.
6. Krita paints it. The core waits for it to finish and returns the area that changed.

**How it is compiled**
1. Install CMake and Ninja. Apple's compiler is already here.
2. Get the Krita source that matches 5.3.5, and the Qt 5.15.7 and KDE headers it was built with.
3. Configure that source once, so its generated headers exist. We don't compile Krita.
4. Compile only our library, linked to the libraries inside the installed Krita app.
5. Sign it locally and place it beside the Python loader. After each C++ change: compile, restart Krita, test.

**Proving it in small steps, stopping at the first failure**
1. An empty library loads in Krita and reports the right version.
2. It finds a chosen layer in a scratch file.
3. It draws one line, then one with changing pressure and tilt.
4. It draws on a file that isn't selected, and your selected brush stays the same.
5. Bad input is refused without crashing Krita.

**If compiling only our library fails:** build all of Krita once for matching parts. If that fails too, use the Python-only plugin.

## Several agents at once
- Creating a layer returns a key. Only that key can change the layer, and anyone can look.
- Any agent can take a layer over as a separate step, including layers you made. The paint stays.
- Every call names its file and layer and carries its own brush, so agents can share a file or use different ones.

## Safety
- Files only in folders you approve, with a backup before overwriting.
- Agents can't run code or Krita menu commands, or close and flatten files.
- Krita's dialogs stay off, requests have size limits, and timed-out calls are cancelled.
- A C++ mistake can crash Krita, so we test on copies and save before risky steps.

## Build order
1. **Can we build it?** The five small steps above. If one fails, I stop and tell you.
2. **Prove the quality, through the MCP:** `paint`, `look`, the hand engine and one natural brush. A fresh agent, with only our tools, copies a reference in several line styles and then draws something new in the same style. **You accept the result before the rest is built.**
3. **Safe core:** `status`, `files`, `layers`, keys, `undo` and the private connection.
4. **Washes, the skill and brush sheets.**
5. **Everything behind `apply`,** including a short character animation.
6. **Real test:** three agents on two files, one shared scene, a takeover, and saving while others paint. After that, retire the old bridge.

## What we know so far
- A natural pencil look and simple character movement work in script previews. Neither has been made in Krita or through the MCP yet.
- If the C++ core can't be built, the fallback is Python only: whole-pixel points, no tilt, and strokes made of short pieces.

## When you say start
- I'll install CMake and Ninja, download Krita's source and matching Qt files into the new folder, and begin step 1.
- I'll ask before restarting Krita, because other sessions may have unsaved work.
