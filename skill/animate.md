# Make it move

Krita keeps separate drawings of a layer at chosen frames, and shows each one until the next. There are two ways to fill them.

| Way | Tool | What happens |
|---|---|---|
| New drawings | `draw(frame=12, ...)` | paints a drawing at frame 12 |
| Poses | `animate(parts, poses)` | moves the stored strokes and paints them again for each frame, so lines stay sharp |

Both can be used in one drawing. Calling `animate` again replaces the frames it made before and keeps the frames drawn by hand.

## Parts and poses

```python
animate(doc="study.kra",
        parts=[{"name": "arm", "layers": ["left"], "pivot": [520, 600], "bend": [[520, 600], [560, 380]]},
               {"name": "hand", "layers": ["hand"], "pivot": [560, 380], "parent": "arm"}],
        poses=[{"part": "arm", "at": 12, "turn": 15, "take": 6}, {"part": "arm", "at": 30, "turn": 0, "take": 8}],
        swaps=[{"show": "mouth/open", "instead_of": "mouth/closed", "at": 20, "for": 4}])
```

- **A part** is a set of layers that move together around a `pivot`.
- **A pose** says where the part ends up: `turn` in degrees (positive is clockwise), `move` in pixels, and `scale`. The movement starts at frame `at` and takes `take` frames. It starts and ends gently.
- **`parent`:** the part follows another one. When the arm turns, the hand and its pivot go along.
- **`bend`:** the movement grows from the first point to the second, so the part bends instead of turning as a stiff piece. Images cannot bend.
- **A swap** shows one layer in place of another for some frames.

Every movement starts from the strokes as they were first drawn, never from an already moved drawing. The grain of the strokes stays still from frame to frame.

## Looking at it

- `view(frames=[0, 12, 18])` shows those frames side by side.
- `save(path="out/study.mp4", frames=[0, 48])` exports a video. A path that ends in `.gif` exports a GIF.
- The number of frames per second is set when the drawing is created: `open(..., fps=24)`.

## If a call fails

Each frame is placed as a whole, but not the whole call. The answer says which frames are done.

## To be written from experience

- Timing and pauses: how many frames a movement took in clips that worked.
- When a new drawing was needed instead of a pose.
- One example made with poses and one drawn frame by frame, with their calls.
