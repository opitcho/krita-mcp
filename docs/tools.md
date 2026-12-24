# The nine tools

First proposal. Nothing here exists yet.

```python
status()                                              # is Krita ready, what is open
files(action, path, width, height, format)            # list, new, open, save, export
layers(action, file, layer, agent, key, settings)     # list, add, take, set. Adding returns a key
paint(file, layer, key, brush, color, size, strokes)  # draw lines
wash(file, layer, key, shape, color, strength, edge)  # fill a shape with colour
undo(file, layer, key, steps)                         # remove the last changes on that layer
look(file, area, layer, zoom, grid, beside)           # get a picture
apply(operation, settings, file, layer, key)          # everything else, by name
help(topic, brushes)                                  # read the guide, find a brush
```

- `file, layer`: Which open drawing, and which layer in it.
- `key`: Shows that the layer belongs to this agent.
- `strokes`: A list of lines: points on the page, and how hard to press, from 0 to 1.
- `grid, beside`: Add numbered lines, or show a reference picture next to the drawing.

Optional: `paint` and `wash` also accept `group` (a name for the strokes), `clip` (stay inside a shape) and `frame` (for animation). `paint` also accepts `hand` (how loose the line is), `opacity` and `erase`.

## Normal use

```python
layers(action="add", file="scene", layer="lines", agent="claude")
# returns key "k_7f3a9c"

paint(file="scene", layer="lines", key="k_7f3a9c",
      brush="Soft pencil", color="#4a4543", size=6,
      strokes=[{"pressure": 0.65, "points": [[128, 1040], [126, 850], [150, 700]]}])

look(file="scene", beside="reference.png")
```

## Operations for `apply`

- Brushes: `brush.create`, `copy`, `change`, `test`
- Images: `image.place`, `white_to_transparent`, `cut_to_layer`
- Layers: `layer.mask`, `move`, `filter`, `add_shapes`
- Colours: `palette.save`, `use`
- Animation: `animate.part`, `pose`, `swap`, `frame`, `sound`, `export`
