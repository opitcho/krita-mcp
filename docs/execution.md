# Execution plan

How `plan.md` gets built: what the code looks like, in which order it is written, how each piece is tested, and what is still open. Nothing here has started.

## Open questions

None at the moment.

## Decided

- **Q1, 24 December 2026.** Agents work in their own, separate Krita while we build. Once step 5 has passed, they work in the owner's Krita window, so that he and the agents can draw together.
- **Q2, 24 December 2026.** Agents may save files they created without asking. They save the owner's own files only when he asks. The previous version is always kept.
- **Q3, 24 December 2026.** After step 5, the new server simply replaces the old one, in one restart of Krita.
- **Q5, 24 December 2026.** The code is on GitHub, in the private repository `krita-mcp`. Commits are pushed there.
- **Q4, 24 December 2026.** Agents reproduce two sets of eight pictures in the same styles: a synthetic set that an image generator makes from detailed prompts, and a real set by known artists. They are scored apart, because a model may know the real works from memory. `evaluation.md` has the sets, tasks, scores, and rules against tuning to the test; `evaluation-prompts.md` has the prompts.
- **24 December 2026.** Brush-making is tested early, in step 3, and a brush can have several tips, relief, bristles and a limited amount of paint.

- **24 December 2026.** The project works with any agent program and uses only the MCP standard. It has no code for a particular program. Tests run with at least two different programs.

## What was checked on this Mac (24 December 2026)

- Krita is 5.3.5, and the source tag `v6.0.5` builds exactly that version. It uses C++17.
- Krita's own Python is 3.13 with PyQt5, but without NumPy or Pillow. So the plugin does no heavy picture work; the server does.
- CMake and Ninja are missing. `uv`, Homebrew and Apple's compiler are installed.
- Krita autosaves an unsaved drawing, every 420 seconds with the current settings. `Document.setAnnotation` does not mark a drawing as changed, so the plugin must do that itself.
- Krita decides that it is "already running" from the home folder, and `--resource-location` gives it other plugins and brushes. A second, separate Krita therefore looks possible. Not tried.
- Agent programs limit how long a tool call may take. 60 seconds is a common default, so the server always answers within 45.
- The old plugin is called `kritamcp` and is linked into Krita's plugin folder.

## The code

```
krita-mcp/
  common/            MIT   no Krita needed, used by the server and the plugin
    geometry.py            curves, SVG paths, move, turn, scale, corners, bend
    strokes.py             the stored form: read, write, check, upgrade old versions
  server/            MIT   started by the agent program, one per session
    main.py                the 11 tools and their descriptions
    link.py                the connection to Krita; opens Krita if needed
    pictures.py            grid, side by side, colours, crop, clear, mask, adjust
    video.py               frames to MP4 or GIF
  plugin/            GPL   inside Krita
    krita_core/
      listen.py            socket, one thread per session
      jobs.py              the request list and the timer
      drawing.py           draw, edit, strokes, undo
      store.py             sections and strokes inside the .kra
      panel.py             the "Send to agent" panel, and what changed since the last look
      krita_calls.py       the allowed list of Krita functions
      loader.py            checks versions, loads the C++ library
    lib/                   paint.cpp, snapshot.cpp, frame.cpp, brush.cpp, CMakeLists.txt
  skill/                   the pages and brush cards
  tests/                   fast tests without Krita, and tests in the test Krita
  install.sh               links the plugin and registers the server; --remove undoes it
```

`geometry.py` is shared so that `draw`, `edit` and `animate` move points with the same code. The plugin is called `krita_core` so that it cannot be confused with the old `kritamcp`.

## How one request travels

- **Message:** one line of JSON each way. A request has `id`, `tool` and `args`. The `id` is new for every call.
- **A request is in one of six states:** waiting, painting, ready, placed, failed, or cancelled. "Ready" means painted, but you are still drawing. Only "placed" changes the drawing.
- **The layer changed while painting:** the request goes back to painting on the new pixels, at most three times, then it fails with a clear message.
- **A long call:** after 45 seconds the server answers `{"status": "painting", "id": ...}` so that the agent's program does not give up. The next call can ask for that `id`.
- **The same call sent twice:** the plugin remembers the last 200 ids. A repeated id returns the first result and paints nothing.
- **The agent's session ends:** a waiting request is cancelled. One that is painting is finished and placed.
- **Krita shows a dialog or is busy:** the request waits up to 45 seconds, then the agent is told what Krita is waiting for.

## Limits and defaults

Proposals, to be corrected by measurements in steps 1 and 2:

- 500 strokes per call, 2,000 points per stroke, images up to 8,192 pixels per side
- pictures returned by `view`: at most 1,568 pixels on the long side
- undo: 20 calls or 500 MB per drawing, whichever comes first
- new drawings: RGB, 8 bits per channel, sRGB. Colors in calls are sRGB and are converted for other drawings. Step 3 compares one wash in 16 bits, because soft gradients can show bands in 8 bits.
- stored strokes: one compressed entry per section, so a change to one section does not rewrite the others

## Safety

- **Building happens in the test Krita only.** Your Krita gets the plugin once step 5 has passed.
- **Crash guard.** The loader writes a small file before it calls the C++ library for the first time and removes it when Krita closes normally. If the file is still there at the next start, the library stays off and the agent is told why.
- **Autosave.** Every placed call marks the drawing as changed, so Krita's own autosave covers it. There is no second recovery copy.
- **Log.** Every call is written to `logs/`, one line each, without image data. It is used for bug reports and for the "full list of calls" in step 7.

## Tests

- **Fast tests, no Krita, seconds:** geometry, stored form, argument checks, pictures. The server is tested against a stand-in for the plugin.
- **Tests in the test Krita, about a minute each:** each tool, once for success and once for its most likely mistake. They compare pixels.
- **By hand:** drawing while an agent paints, and judging the art.

A piece is done when its tests pass, a second agent has tried to break it, and it is committed.

## Work in order

**Step 0. Workshop**
- 0.1 Test Krita with its own home folder, plugins and brushes. *Done when* it runs beside yours and none of your settings files change.
- 0.2 Install CMake and Ninja. Get the Krita source, and the Boost and KI18n headers.
- 0.3 Folders, test runner, and an empty plugin that answers "hello" in the test Krita.
- 0.4 Agree on the three formats that the parts share: the messages between server and plugin, the job given to the C++ library, and the stored strokes. *Done when* each has an example file and a test. After this, the lanes below can work without waiting for each other.

**Step 1. Prove the core** (needs 0)
- 1.1 Hand-written headers and an empty library that loads. *Done when* the sizes of the shared data types match Krita's.
- 1.2 One stroke with pressure and tilt on a hidden copy.
- 1.3 Place it as one step for Ctrl+Z.
- 1.4 A stroke arrives while a pen or mouse button is down. *Done when* Krita stays responsive and Ctrl+Z is right.
- 1.5 The same 50 pencil strokes twice. *Done when* the pixels are identical.
- 1.6 A stroke on frame 12 while frame 0 is shown.
- 1.7 Time 300 strokes on 2400 x 1600 pixels.
- **Gate 1:** all pass, or we stop and talk before going on.

**Step 2. Draw and look** (needs gate 1; the first three can be written at the same time)
- 2.1 `geometry.py` and `strokes.py`
- 2.2 Server with all tool descriptions, against the stand-in
- 2.3 `pictures.py`: grid, side by side, colours, image edits
- 2.4 Socket, request list, states and repeated calls
- 2.5 `open` and `save`, then autosave with our strokes in it
- 2.6 `draw`, `strokes`, `undo`
- 2.7 `view`
- 2.8 `edit`, images, groups and SVG files
- 2.9 `krita` and its allowed list
- 2.10 Compare the hidden copy with the real layer for smudge brushes, masks and brushes that read other layers
- 2.11 The panel in Krita, `view(changes=True)`, and `view(wait=True)`. *Done when* you draw three strokes, press the button, and the agent continues from them. It works in two different agent programs.
- *You see:* the demo of step 2 in `plan.md`.

**Step 3. Make brushes and test the art early** (needs 2, uses `evaluation.md`)
- 3.1 `core_brush` with one tip, several tips, a texture, relief, and settings that follow pressure, distance, speed or direction. *Done when* five very different brushes are copied and changed correctly: a pencil, a thick-paint brush, a bristle brush, a watercolour brush and a stamp.
- 3.2 `brushes` and `make_brush`. *Done when* an agent designs a brush of its own through the MCP server, sees the test sheet, improves the brush, and paints with it. We ship no brushes of our own and set no target look: agents define the brushes they need.
- 3.3 Two mixing tests: does the overlay setting blend two sections on separate layers, and does the pigment mode turn yellow and blue into green?
- 3.4 An image generator makes the eight pictures from `evaluation-prompts.md`, and each is checked. A separate agent writes the prompts for the four hidden ones.
- 3.5 Fresh agents reproduce the synthetic set (A1 to A7) and the real set (R1 to R7), and do tasks B1 and B2.
- 3.6 A1, A4 and A5 twice: once with the installed brushes only, once with brushes the agent makes itself.
- 3.7 At most three rounds of fixes. Each fix must help more than one picture, and everything is run again.
- **Gate 2:** the owner scores the results. Five of seven in each set get 3 or more for "made by hand".

**Step 4. Brush cards** (needs gate 2)
- 4.1 Cards for the 146 active brushes: an agent paints a small example with each brush, a script paints the settings sheet and the mixing sheet, another agent writes the text and checks that the example shows the brush well
- 4.2 Cards for the best brushes made in step 3
- 4.3 The two weakest pictures painted again

**Step 5. Several agents** (needs 2)
- 5.1 Two agents in one drawing, a third in another
- 5.2 Two different agent programs in the same drawing
- 5.3 A subagent is stopped halfway and the parent continues
- 5.4 Evaluation tasks B4, B5 and B6. B6 is you and the agent taking turns with the button.
- 5.5 One hour of mixed calls without a crash, a lost stroke or growing memory
- **Gate 3:** swap the old server for the new one in your own Krita.

**Step 6. Animation** (needs 2, can run beside 4 and 5)
- 6.1 Poses, bend and parent, first as numbers in fast tests
- 6.2 Painting frames, swaps, and frame-by-frame drawing
- 6.3 Export to MP4 and GIF
- 6.4 Evaluation pictures A8 and R8, and one clip made with poses, judged by you

**Step 7. Skill and final check** (needs 3 to 6)
- 7.1 The skill pages, from notes taken since step 3
- 7.2 `install.sh`, tried on a clean test Krita
- 7.3 The four hidden pictures and task B3, by a fresh agent
- 7.4 Your own target picture and clip

## Results so far

**Step 1, 24 December 2026, in the test Krita:**

| Test | Result |
|---|---|
| 1.1 library compiles against the installed Krita and loads | yes, without building Krita |
| 1.2 stroke with pressure and tilt on a hidden copy | yes |
| 1.3 one call is one step for undo and redo | yes |
| 1.4 a stroke arrives while the user draws | nothing freezes (longest pause 28 ms). It is placed after the button is released, and undo takes back the agent's stroke first, then the user's. Tested with simulated mouse events; still to be tried with a real pen |
| 1.5 the same 50 strokes, three times | identical pixels |
| 1.6 a stroke on frame 12 while frame 0 is shown | only frame 12 changes, and undo works |
| 1.7 300 strokes on 2400 x 1600 | 1.9 seconds with a pencil, 3.2 seconds with thick paint. The window is never busy for more than 14 ms at a time, because strokes are handed over in portions |
| 1.5 again, with every installed brush (144) | identical pixels. 7 brushes failed at first: Krita renders marks on several threads, which mixed up the random numbers. The hidden copy now uses one thread, and the seed is set again when a stroke begins |
| 2.10 our hidden copy against Krita's own painting on the real layer | Basic, Wet Paint and Blender: identical pixels. Pencil and Thickpaint: the same apart from random grain. Brushes that pick up colour from the layers below: the same as Krita. Layers above are left out on purpose |
| Long curves with dense and sparse points | no seams: points every 1 or 2 pixels give the same line. Beyond 12 pixels the shape itself gets coarser. Impasto places its marks at random, so another density gives another, equally valid, stroke |
| Fills, pictures, masks, eraser, undo snapshots, two layers in one step, refused calls | all pass. Repainting only the region around one corrected stroke gives exactly the same pixels as repainting everything |

What was different from the plan: Qt refuses to seed its shared random generator, so the library writes its state directly. A stroke needs Krita's update job before it ends, otherwise nothing is painted. If the size check of 1.1 is not possible from outside, the version check and these tests take its place.

**Step 2, draw and look:** works through the real MCP server: 300 strokes in one section, one stroke replaced, exact undo, pictures, masks, moving sections together, save and reopen. 103 tests in a real Krita and 223 fast tests pass. A first still life was drawn and corrected with the tools only. Different from the plan: `undo` does not cover `krita` calls, and an `edit` with masks, groups or opacity takes several Ctrl+Z.

**Step 3.1, making brushes:** five very different brushes are copied and changed, and the originals stay intact. New versions repeat their pixels after a restart. A test brush made from three height maps shows that ridges, a black margin and paint that runs out all work. It is only a test of the tool, not a brush to ship or copy. MyPaint's pigment mode did not turn yellow and blue into green in our test, so agents must choose mixed colours themselves. A single dot with a smudge brush paints nothing.

Two things to know. Krita drops Ctrl+Z if it is pressed while the picture is still being refreshed; that is also true for the user's own strokes. And one early run of the item test passed 17 of 18 checks; which one failed was not recorded, and the 20 runs with recorded results after it all passed.

**Watercolour, 25 December 2026:** an engine of our own in Krita, by hand and through the MCP server.

| Test | Result |
|---|---|
| the same strokes again; five calls instead of one; 1, 3 or 4 threads | identical pixels |
| undo, Ctrl+Z, redo, close and reopen, then go on painting wet | identical to never having stopped |
| `replace` one stroke | the whole section is painted again, identical to painting it that way at first |
| wash of 2400 x 1600 | 7 seconds with 4 threads |
| 700 x 500 with a wash and strokes | 1.2 seconds; Krita's window is never busy for more than 1 ms at a time |
| painting by hand, simulated mouse | longest pause 9 ms. Still to be tried with a real pen |

Fine, branching blooms did not work after two tries; they stay lobed. When Krita makes its list of brushes anew, it leaves out brushes of engines it does not know yet. Our library adds them again when it is loaded.

**From the brush handoff written after the Paris drawings:**

- Those three pictures used 13,308 strokes in 61 calls. One picture is about 4,400 strokes, so a section must stay small enough to repaint, and one of these stroke plans becomes a speed test.
- A tip picture can mean two things: in ordinary tips dark is paint, in height maps black is no paint and white is the highest ridge. `make_brush` must be told which one it gets, and never guess.
- Long curves with dense and sparse points are compared for seams and repeated starts.

## What can be done at the same time

Four lanes, each with its own agent, its own folders in the repository, and its own test Krita if it needs one. One more agent puts the finished pieces together and runs all tests.

| Lane | Folders |
|---|---|
| Core | `plugin/lib/` |
| Plugin | `plugin/krita_core/` |
| Server | `server/`, `common/` |
| Art and skill | `skill/`, `tests/evaluation/`, `references/` |

**Before gate 1.** Only the core lane depends on the risky part. The others can start right after 0.4:

- **Core:** 1.1, then 1.2. After that, 1.3, 1.5, 1.6 and 1.7 at the same time. 1.4 follows 1.3.
- **Plugin:** 2.4 (socket and request list), 2.5 (`open`, `save`), 2.7 (`view`), 2.9 (`krita`), 2.11 (the panel)
- **Server:** 2.1 and 2.3 at the same time, 2.2, 6.1 (movement as numbers), 6.3 (video export)
- **Art and skill:** 3.4 (test pictures and hidden prompts), the program that measures the scores, the frame of the skill

If gate 1 fails, almost all of this is still useful, because every fallback needs the same server, plugin and pictures.

**After gate 1:**

- **Core and plugin together:** 2.6 (`draw`, `strokes`, `undo`). Almost everything after it needs it, so it comes first.
- Then at the same time: 2.8 (`edit`, images), 2.10 (comparing the hidden copy), 3.1 and 3.2 (brushes), 3.3 (mixing tests), 6.2 (animation frames)
- **3.5 and 3.6 (reproducing pictures):** one agent per picture, all at the same time, in several test Kritas. One Krita paints one call at a time, so more agents in the same Krita would only wait.
- 5.1 to 5.3 (several agents), while the pictures are being made

**After gate 2:**

- **4.1 (brush cards):** the 146 brushes in batches, one agent per batch. This is the work that gains most from running in parallel.
- 6.4 (clips), 5.5 (one hour of mixed calls) and 7.1 (skill pages) beside it

**What cannot be done in parallel:** the three gates, 1.1 before 1.2, 2.6 before everything that paints, rounds of fixes in 3.7 (everything is run again after each), and the final check in step 7.

**The longest chain,** which decides how long the whole project takes: 0.1, 0.3, 0.4, 1.1, 1.2, 1.3, 1.4, gate 1, 2.6, 3.1, 3.2, 3.5, 3.7, gate 2, 4.1, 7.1, 7.3.

Several test Kritas at once depend on 0.1. If only one can run, the painting steps go one after another, and everything else stays parallel.

## What is needed from the owner

- To start: the word "start". It covers step 0 and step 1, including installing CMake and Ninja and downloading the Krita source.
- At 1.4: a minute of drawing while an agent paints.
- At gate 2 and 6.4: judging the pictures and clips.
- Before gate 3: closing and opening your Krita once.
- At 5.4: drawing together with an agent for task B6. At 7.4: one target picture and one target clip.

## When to stop and ask

- A gate fails.
- A fix would change a tool, or what is stored in the drawing.
- Something would touch your own Krita, your drawings or the old server.
- The same problem is not solved after three tries.
