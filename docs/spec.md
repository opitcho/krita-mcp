# MCP server

## Job
A Python program that every agent connects to through MCP. It defines the tools, checks each call, turns points into pen samples, builds brushes, computes animation frames, and forwards the result to the core engine. It never touches Krita directly.

## Signatures
```python
status()                                             -> {krita, plugin, core, files[], queue}
files(action, path?, file?, width?, height?, format?)          # list | new | open | save | export
layers(action, file, layer?, agent?, key?, settings?)          # list | add | take | set
paint(file, layer, key, brush, color, size, strokes, group?, hand?, opacity?, erase?, clip?, frame?)
wash(file, layer, key, shape, color, strength?, edge?, brush?, group?, clip?, frame?)
undo(file, layer, key, steps=1)
look(file, area?, layer?, zoom?, grid?, beside?, frame?)       -> image
apply(operation, settings, file?, layer?, key?)
help(topic?, brushes?)
```

## Shared types
```text
Point    [x, y] or [x, y, pressure]     page pixels, floats, origin top left
Stroke   {points: Point[2..512], pressure: 0..1 = 0.6, hand?: Hand}
Area     [x, y, width, height]
Color    "#rrggbb"
Shape    [x, y][3..512], closed automatically
```

## From points to pen samples
`hand` is `"exact"`, `"natural"` (default) or an object.
```text
Hand  {drift: 0.15, variation: 0.24, taper: [0.12, 0.19], seed: int}
```
1. **Curve.** Cubic spline through the points. A turn sharper than 38 degrees stays a corner.
2. **Resample** every `max(0.5, 0.1 * size)` pixels.
3. **Drift.** Add three slow sine waves to x and y. The shortest wave is a third of the stroke. Amplitude is `drift * size`.
4. **Pressure.** `p(s) = pressure * taper(s) * (1 + variation * noise(s))`, clamped to 0..1. Taper lengths are fractions of the stroke.
5. **Time.** Constant 600 px/s, which gives each sample its time. Tilt is 0 unless given.

`exact` skips steps 3 and 4. The same seed gives the same samples. The engine never adds strokes: overlapping lines are separate strokes sent by the agent.

## Errors
Every error returns `{code, message, hint}`. Nothing is painted when a call fails.

| Code | When | Hint contains |
|---|---|---|
| `BAD_ARG` | wrong type or range | the argument and the allowed range |
| `NO_FILE`, `NO_LAYER`, `AMBIGUOUS` | name not found, or used twice | the open names |
| `BAD_KEY` | key missing, wrong or replaced | who holds the layer |
| `NO_BRUSH` | unknown brush | the three closest names |
| `TOO_LARGE` | over a limit | the limit |
| `TIMEOUT` | waited over 120 s | queue length |
| `UNDO_CONFLICT` | pixels changed since that batch | the area |
| `KRITA` | Krita refused | Krita's message |

## Limits
Starting values, to be tuned: 256 strokes and 16,384 points per call, 16 megapixels changed per call, 64 calls waiting, 8 MB per message.

## Files
Paths are resolved first, and must then be inside an approved folder. Before an existing file is overwritten, it is copied to `<name>.<time>.bak`.

## Tests
- Same call and seed twice: identical samples.
- A straight two-point stroke with `exact`: every sample within 0.01 px of the line.
- Paths with `..` or links that leave the approved folders are refused.

# Core engine

## Job
Runs inside Krita. It has two pieces: a Python loader that Krita starts as a normal plugin, and `core.dylib`, a small C++ library that the loader opens with `ctypes`.

| Piece | Does |
|---|---|
| Loader (Python) | socket, layer keys, queue, files, layers, export, pixel copies for undo |
| Core (C++) | full pen strokes, animation keyframes, brush import |

C++ is needed because Krita's Python call `paintLine` takes only whole-pixel points and pressure, and draws each segment as a separate stroke.

## C++ interface
Plain C functions, all called on Krita's main thread. They return 0, or an error code with a message.
```text
struct KmSample { double x, y, pressure, tilt_x, tilt_y, time_ms; };
struct KmRect   { int x, y, w, h; };

int km_version(char* out, int len);                       // core and Krita version it was built for
int km_stroke(const char* file_id, const char* layer_id,
              const char* brush_name, uint32_t rgba, double size, double opacity, int erase,
              const KmSample* samples, int count,
              KmRect* changed, char* err, int err_len);
int km_keyframe(const char* file_id, const char* layer_id, int frame, int copy_from, char* err, int err_len);
int km_import_brush(const char* kpp_path, char* err, int err_len);
```

## Inside km_stroke
1. Find the image and layer by id. Refuse if the layer is locked or not a paint layer.
2. Build a `KisResourcesSnapshot` with the brush, colour, size and opacity. The brush selected in Krita is not touched.
3. `KisImage::startStroke` with a `FreehandStrokeStrategy`.
4. For each pair of samples, `addJob` with two `KisPaintInformation` values.
5. `endStroke`, wait until the image is idle, return the changed area.

## Stored for each call
```text
{call_id, file, layer, group, tool, args, seed, area, pixels_before, hash_after}
```
Used by `undo`, animation and replay. The strokes are saved inside the `.kra` file as an annotation. Pixels stay in memory: 20 calls per layer, 512 MB in total, oldest dropped first.

## Undo
Restore `pixels_before` if the area's current hash equals `hash_after`. Otherwise return `UNDO_CONFLICT`. Krita's own undo history is not used.

## Messages from the server
Unix socket, mode 0600, in `~/Library/Application Support/krita-mcp/`. Each message is a 4-byte length and then JSON.
```text
-> {id, protocol: 1, op, args}
<- {id, ok: true, result} | {id, ok: false, error}
```
The first message compares protocol, plugin, core and Krita versions. A mismatch refuses every call except `status`.

## Build
- Target: Krita 5.3.5, Qt 5.15.7, KDE Frameworks 5.101, macOS arm64.
- Krita's source is needed for headers only: branch `release/6.0.5`, at the commit that matches 5.3.5.
- `cmake -G Ninja`, then link `core.dylib` to the libraries inside the installed `krita.app`. Sign it locally.
- It is installed next to the loader in the user's Krita folder. Nothing goes inside `krita.app`.
- A C++ change needs a Krita restart. A loader or server change does not touch the core.
- If versions differ, the loader does not open the core, and drawing calls return `KRITA`.

## Tests
- `km_version` matches the running Krita.
- A stroke at fractional positions differs from the same stroke rounded to whole pixels.
- A stroke lands in a file that is not selected, and the selected brush is unchanged.
- 100 strokes, then 100 undos: layer pixels identical to the start.
- Bad ids, empty samples and out-of-range values return errors and Krita keeps running.

## Not verified yet
Nothing here has been compiled. The function names were found in the installed Krita. Whether they can be used this way is the first thing to test. Fallback: build all of Krita once, then a Python-only plugin.

# Skill

## Job
A folder of short pages that an agent reads when it needs them. The tools say what is possible. The skill says how to do it well.

## Files
```text
skill/
  SKILL.md                 process and index, under 1,000 words
  topics/paint.md          topics/brushes.md     topics/colour.md
  topics/animation.md      topics/images.md      topics/agents.md
  examples/<name>/call.json      the exact calls
  examples/<name>/result.png     made by running them
  examples/<name>/notes.md       what to look for, common mistakes, under 150 words
```

## Rules
- Argument tables are generated from the server's own definitions, so they cannot drift.
- `result.png` is always produced by `call.json`. A script rebuilds all examples after a change.
- Drawing advice goes here, never into tool descriptions.

## First examples
| Example | Shows |
|---|---|
| `pencil-from-pictures` | `brush.create`, checking coverage at three pressures, and the ink-like mistake |
| `loose-outline` | one firm stroke with two or three pale ones beside it |
| `soft-wash` | a wash that stops short of the line |
| `turning-part` | part, bend, pose and swap |
| `image-to-layers` | white to transparent, cutting a part, filling behind it |

## Delivery
1. MCP Skills extension, as `skill://krita/...` resources.
2. The same folder installed as an ordinary skill.
3. `help(topic)`, which returns the same files.

## Test
An agent with only the tools and this skill completes each example's task without other instructions.

# One drawing step

## One drawing step
| | Agent | MCP server | Core engine | Krita |
|---|---|---|---|---|
| 1 | reads the skill page it needs | | | |
| 2 | `layers(add)` | checks the name | creates the layer, makes a key | shows the layer |
| 3 | `paint(...)` with points and key | checks, makes pen samples | checks the key, waits for its turn, draws | paints with its own brush |
| 4 | | returns the changed area | keeps a copy for undo | |
| 5 | `look(...)` | returns a picture | renders the area | |
| 6 | compares, corrects, repeats | | | |

## Who decides what
| Question | Answered by |
|---|---|
| What to draw, where, how hard to press | the agent |
| How to do it well | the skill |
| Is the call valid, what are the exact samples | the MCP server |
| Whose layer is it, whose turn is it | the core engine's loader |
| How the brush marks look | Krita |

# Several agents

## Setup
Every agent starts its own MCP server process, or shares its parent's. All servers connect to the same loader inside Krita, so the loader is the only place that knows every agent.
```text
Claude ─────────┐
 ├ helper 1 ────┤  one MCP server
 └ helper 2 ────┘        │
Codex ── its own server ─┤
                         ▼
        loader in Krita: keys, queue
                         ▼
        core.dylib ── Krita ── scene.kra, study.kra
```

## Dividing the work
1. One agent creates the file, sets the palette and sketches the big shapes on a `guide` layer.
2. It creates one layer per helper and passes each helper the file, the layer name and its key.
3. Helpers paint only on their layer. They can `look` at the whole page at any time.
4. The first agent checks the whole picture and asks for changes, or takes a layer back.

Agents can also work in different files. The same rules apply.

## What the loader stores
Kept in the plugin's memory, one record per claimed layer.
```text
Claim {file_id, layer_id, holder: string, key: string, last_used}
```
`file_id` and `layer_id` are Krita's own unique ids. The key is 128 random bits. `holder` is only a label: MCP does not identify the calling agent.

## Getting and losing a layer
| Call | Before | After | Returns |
|---|---|---|---|
| `layers add` | no layer | new layer, claimed | key |
| `layers take` | claimed or free | same layer, new key, old key invalid | key, previous holder |
| any change with the right key | claimed | unchanged, `last_used` updated | result |
| any change with another key | claimed | unchanged | `BAD_KEY` |
| Krita restarts | claimed | free | |

Claims do not expire. A layer made by hand starts as free. `look`, `status` and `list` need no key.

## Queue
- Krita paints on one thread. The plugin keeps one queue per key and serves them in rotation, one call at a time.
- `take`, `save`, `export` and `look` go through the same rotation, so they always run between calls.
- The key is checked when a call arrives and again when it starts. Calls still waiting with an old key return `BAD_KEY`.
- A call that waited 120 s is removed and returns `TIMEOUT`. A call that has started is never interrupted.

## Example: taking a layer back
```text
helper   paint(layer="lines", key=K1)      running
helper   paint(layer="lines", key=K1)      waiting
claude   layers(take, layer="lines")       waiting
         first paint finishes
         take runs: key K1 is replaced by K2
         second paint starts: BAD_KEY, held by "claude"
claude   paint(layer="lines", key=K2)      runs
```

## Tests
- Two clients, 200 mixed calls on two layers: no call changes the other layer.
- `take` while ten calls wait: all ten return `BAD_KEY`, and the running one completes.
- Save during painting: the file contains whole calls only.

# Brushes

## brush.create
Called through `apply`. The server does the measuring, and the core imports the result.
```text
settings {
  name:           string                         must not exist yet
  base?:          brush name                     default "c) Pencil-3 Large 4B"
  from_pictures?: {line: path, paper: path}
  set?:           {krita_setting: value}         applied last
}
-> {brush, sample: image, target: Response[3], measured: Response[3]}

Response {pressure, width_px, coverage, ink}     coverage 0..1, ink 0..255
```

## From pictures to a brush
1. **Paper.** Greyscale, subtract a blurred copy to remove blotches, spread the values evenly, blend 128 px at the edges, crop to a 1024 px tile.
2. **Line.** Find the light, medium and firm lines. Measure width, coverage and ink along each centre.
3. **Settings.** Write them into a copy of the base brush:

| Krita setting | Value |
|---|---|
| `Texture/Pattern/Pattern` | the paper tile |
| `Texture/Pattern/Scale` | grain is half the line width |
| `Texture/Pattern/isRandomOffsetX`, `Y` | `false`, so the grain stays fixed to the page |
| `Texture/Strength/Sensor` | pressure curve fitted to coverage |
| `OpacitySensor` | pressure curve fitted to ink |
| `PressureSize` | `false`, unless the measured width changes |

4. **Save** as a `.kpp` file and import it as a new brush.
5. **Fit.** Draw strokes at pressure 0.2, 0.5 and 0.9, measure them the same way, and correct the two curves. Stop when coverage is within 0.05 of the target, or after five rounds.

## Reference values
Measured on the pencil close-up. They are the first target.

| Line | Coverage | Ink |
|---|---|---|
| light | 0.18 | 71 |
| medium | 0.62 | 97 |
| firm | 0.85 | 122 |

## Other operations
```text
brush.copy    {from, name, set}
brush.change  {name, set}            only brushes made by these tools
brush.test    {name, size, beside?}  -> image: three pressures, a curve, a shaded patch
help(topic="brush.settings", brushes=name)  -> every setting of that brush, with its value
```

## Open risk
Krita may not reach the target through these settings. Then the C++ core draws the grain itself, with the same paper tile and curves.

# Animation

## Data
Operations sent through `apply` as `animate.<name>`. The server computes the frames, and the core writes them as keyframes.
```text
part    {name, groups: string[], pivot: [x,y], bend: [[x,y],[x,y]], parent?: part, spring?: {k: 60, c: 8}}
pose    {part, at: s, turn?: deg, shift?: [x,y], scale?: 1.0, take: s = 0.2}
swap    {show: group, hide: group, at: s, for: s}
frame   {file, layer, at: frame, from?: frame}          empty or copied keyframe
sound   {path, volume: 0..1}
export  {length: s, fps: 25, format: mp4 | gif | png, path}
```
`turn` is clockwise. `at` is when the movement starts.

## How a frame is computed
For each frame at time `t = i / fps`:
1. **Pose.** Interpolate from the previous pose with ease values `0, 0.10, 0.50, 0.92, 1.06, 1` over `take`. The 1.06 is a small overshoot.
2. **Spring**, if set: `a'' = -k*a - c*a' - k*v`, where `v` is the parent's turning speed.
3. **Bend.** For a point `p`, with `bend` running from `a` to `b`: `u = clamp(dot(p-a, b-a) / |b-a|^2)`, `w = u*u*(3-2*u)`. Turn, shift and scale are multiplied by `w`, so `a` stays still and `b` moves fully.
4. **Order.** Apply a part first, then its parents.
5. **Draw.** Strokes: move the stored samples and paint them again with the same seed. Washes: warp the pixels with the inverse movement.

## Output
- Equal states are drawn once. The prototype needed 35 drawings for 125 frames.
- Each new state becomes a Krita keyframe on the part's layer and holds until the next.
- `export` renders PNG frames, then runs the FFmpeg inside Krita for GIF and MP4.

## Not covered
Turning a figure to a new angle, and in-betweens of two different drawings. Those need new frames from the agent.

## Tests
- First and last frame identical when all poses return to zero.
- A held pose gives pixel-identical frames.
- Points at `a` move 0 px, and points at `b` match a rigid turn within 0.01 px.

