# Shared formats

The three formats that the parts share. Each has example files in `tests/formats/`, and `tests/fast/test_formats.py` checks them. Change a format here first, then the examples, then the code.

## 1. Messages between server and plugin

One line of JSON each way, UTF-8, over the Unix socket `KRITA_CORE_SOCKET` (default `~/Library/Application Support/krita-core/krita.sock`).

- **Request:** `{"id": "<new uuid>", "tool": "<name>", "args": {...}}`
- **Reply:** exactly one of
  - `{"id": ..., "ok": {...}}`
  - `{"id": ..., "error": "<sentence for the agent>", "closest": ["..."]}` (`closest` is optional)
  - `{"id": ..., "state": "waiting" | "painting" | "ready"}` when the work is not finished 45 seconds after the request arrived
- **Asking later:** tool `result` with `{"of": "<id>"}` answers in the same way.
- **The same id again** returns the first reply. Nothing is painted twice. The plugin remembers the last 200 ids.
- **Pictures** travel as files, never as text: the plugin writes a PNG into `args.out` if given, otherwise into a private temporary folder, and replies with `"png": "<path>"`. The server deletes temporary files after reading them.

These are the plugin's tools. They are smaller than the MCP tools: the server checks arguments, turns SVG into curves, prepares pictures, and may call several of them for one MCP call.

| Tool | Arguments | Reply |
|---|---|---|
| `hello` | | `krita`, `home`, `core` (true if the C++ library is loaded, else a reason) |
| `documents` | | `docs`: list of `doc`, `path`, `width`, `height`, `fps` |
| `open` | `path`, `width`, `height`, `fps` | `doc`, `path`, `width`, `height`, `fps`, `layers` |
| `save` | `doc`, `path`, `close` | `path`, `closed` |
| `render` | `doc`, `area`, `layers`, `frame`, `max_side` | `png`, `area`, `scale` |
| `draw` | `doc`, `layer`, `strokes`, `brush`, `replace`, `inside`, `frame` | `strokes`, `area` |
| `edit` | `doc`, `what`, `group`, `matrix`, `corners`, `mask`, `adjust`, `opacity`, `blend` | `areas` |
| `strokes` | `doc`, `layer`, `frame` | `strokes`, `in_sync` |
| `undo` | `doc`, `layer`, `steps` | `undone`, `strokes`, `area` |
| `brushes` | `search`, `name` | `brushes` or `brush` |
| `make_brush` | `name`, `base`, `tip`, `texture`, `settings` | `name`, `version`, `changed`, `no_effect`, `png`, and `warning` when a test stroke left almost nothing |
| `frame` | `doc`, `layer`, `frame`, `action`, `strokes` | `frame` |
| `krita` | `doc`, `calls` | `results` |
| `changes` | `doc` | `changed`, `area`, `before`, `after` (two PNG paths) |
| `wait` | `doc`, `seconds` | `event`: `sent`, `nothing yet` or `still drawing`; with `sent` also `note` and the fields of `changes` |
| `result` | `of` | as above |

`doc` is the path of the file. `layer` is a section name such as `left/edge`. Areas are `[x, y, width, height]` in document pixels.

## 2. Jobs for the C++ library

`core_paint(job)` takes one JSON object:

- `doc`: unique id of the root node. `layer`: unique id of the layer. Both are needed, because copies of a file share layer ids.
- `frame`: number. `clear`: true to start from an empty layer (`replace`), false to paint on what is there.
- `inside`: null, or the path of a greyscale PNG with the size of the document. Dark means paint.
- `items`, painted in order:
  - `{"kind": "stroke", "preset": "<name>", "size": 7, "color": "#2b2b2b", "opacity": 1, "erase": false, "seed": 90211, "pens": [[x, y, pressure, tilt_x, tilt_y, ms], ...]}`. Pens are dense: about one every 2 pixels. Tilt is in degrees, -60 to 60.
  - `{"kind": "fill", "contours": [[[x, y], ...], ...], "color": "#d8d2c4", "opacity": 1, "soften": 12}`, non-zero fill rule
  - `{"kind": "image", "png": "<path>", "matrix": [a, b, c, d, e, f], "opacity": 1, "blend": "normal"}`. The matrix maps image pixels to document pixels.

- `area`: optional `[x, y, width, height]`, used with `clear`. Only this region is cleared, painted and placed. The items must be all strokes that touch the region. This makes correcting one stroke fast.

`soften` is how many pixels the edge fades on each side.

  - `{"kind": "wait", "steps": 100}`, `{"kind": "dry"}` and `{"kind": "tilt", "x": 0, "y": 8}` (degrees) let time pass for watercolour.
  - A stroke with a watercolour brush can have `wet`, `pigment` and `paint`. A fill can have `preset` and the same fields; then it is a wash.
  - A stroke with an oil brush can have `oil`: `{"load", "length", "mix", "relief", "bristles", "taper", "round", "grain", "colors"}`, all optional. They replace the settings of the brush for this stroke. Its `opacity` is the strength of a thin film.
  - Watercolour items that follow each other are painted together on a thread of their own. `core_place` answers `{"done": false}` until they are finished.

Replies, always JSON. Every function can give `{"error": "..."}`, and every reply is freed with `core_free`.

| Function | Reply |
|---|---|
| `core_paint(job)` | `{"job": 7}` |
| `core_place("[7, 8]")` | `{"done": false}`, also with `"busy": true` while the user draws, or `"again": true` when the layer changed and the job is painted again. At the end `{"done": true, "areas": [[x, y, w, h], ...], "snapshots": [12, 13]}`, in the order of the jobs |
| `core_cancel(7)` | `{"cancelled": 7}` |
| `core_snapshot(doc, layer, frame, action, id)` | action `keep` gives `{"done": true, "snapshot": 14}`; `restore` puts the pixels back as one step for undo; `drop` frees them |
| `core_engines()` | adds our oil and watercolour to Krita, with one brush each, and brings back brushes that Krita forgot |
| `core_store_paint(doc)` | puts the paint behind the pixels (wetness, thickness) into the document, before it is saved |
| `core_water_dry(doc, layer)` | `{"done": true, "was_wet": true}`. The pixels stay as they are |
| `core_frame(doc, layer, frame, action)` | action `blank`, `copy` or `remove`; `{"done": true, "frame": 12}` |

Call `core_place` every few milliseconds until it is done: each call also hands the next items to Krita, for at most about 14 ms. All jobs of one call are placed as one step for undo, or none is.

`core_brush` makes a brush and takes one JSON object:

- `name`, and `base`: the exact name of a brush. The new brush is called `name@1`, the next one with the same name `name@2`. Earlier ones stay.
- `tip`: null, or a list of 1 to 8 PNG paths. `tip_is`: `"ink"` (dark is paint) or `"height"` (needs an alpha channel: lightness is the height, alpha is the coverage). Tips larger than 512 pixels are made smaller.
- `texture`: null, or a PNG path. Dark is paint.
- `settings`: `size`, `spacing`, `angle`, `opacity`, `flow`, `scatter`, `relief`, `smudge`, `color_rate`, `texture_strength`, `blend`, `texture_scale`, `over_thick` (`add`, `replace`), `mix_with` (`all`, `own layer`), `bristles` (1 to 100), `paint_load` (pixels of stroke until the paint is gone), `soak`, `tip_order` (`random`, `in turn`, `pressure`, `direction`), `distance` (pixels of stroke that the `_by_distance` curves cover, 1000 if left out). The first ten also take `<setting>_by_<pressure|distance|speed|direction|tilt|random>` with a curve such as `"0,0.3; 1,1"`, which runs straight from point to point. For `tilt`, 1 is an upright pen. All other keys are Krita's own names.

It gives `name`, `version`, `changed` (`{"size": [10, 60]}`: before and after) and `no_effect` (`{"relief": "the tip is not a height map"}`).

`core_presets({"search": "wet"})` gives `{"brushes": [{"name", "engine"}]}`. `core_presets({"name": "..."})` gives `{"brush": {"name", "engine", "settings"}}`.

`core_engines()` adds the plugin's own engines and brushes to Krita. `core_look(document, {"relief", "shine", "from", "color"})` changes how wet paint is shown, as one undo step. `core_store_paint(document)` writes the wet paint into the file; call it before saving. These last two can answer `{"busy": true}`.

## 3. Stored strokes

Kept inside the `.kra` as document annotations. `krita-mcp/index` holds `{"version": 1, "next_order": 43, "sections": {"left/edge": {"layer": "{8f2c...}", "next_n": 2, "pixels": "<checksum>"}}}`. `krita-mcp/section/<layer id>` holds one section, compressed with zlib. `krita-mcp/brush/<name>@<version>` holds one brush version. `krita-mcp/paint/<layer id>` holds the wet paint of a layer and `krita-mcp/look` how it is shown, see [oil-paint.md](oil-paint.md).

A section is `{"strokes": [...]}`. Every stroke has:

- `n` (never used twice in a section), `order` (counts across the file), `frame`, `painter` (`"krita"`), `opacity`
- one shape: `points` with optional `straight`, or `path` with `pressure`, or `image`
- for strokes: `brush` (`name@version`), `size`, `color`, `seed`, `erase`, `curve` (version of the curve rule, now 1)
- for fills: `fill`, `soften`
- for watercolour: `wet`, `pigment`, `paint` (when a name was given), and `rules` (version of the watercolour rules, now 1). A wash is a fill with a `brush`
- for oil, only where given: `load`, `length`, `mix`, `relief`, `bristles`, `taper`, `round`, `grain` and `colors` (1 to 3 colours beside `color`)
- between watercolour strokes: `wait`, `dry` or `tilt` alone. They have a number like any stroke
- for images: `image` (checksum of the original, kept as `krita-mcp/image/<checksum>`), and the settings from `plan.md`
- also: `prepared` (checksum of the prepared picture), `inside` and `inside_matrix` (the mask the stroke was painted through, and how it moved since), `made` (made by `animate`)

A section can also have `made`, and `"pixels": "by hand"` when the user painted on it. Installed brushes are stored without `@version`. `core_brush_file` saves a brush into the file and loads it back. In a job, every item can have its own `inside`, which replaces the one of the job. In `krita` calls, `{"on": "krita"}` calls a function of the program instead of a layer.
