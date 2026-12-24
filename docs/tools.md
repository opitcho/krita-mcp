# The nine tools

First proposal. Names may change while we build. Nothing here exists yet.

The normal way to draw: `layers` creates a layer and returns its key, `paint` draws with that key, `look` shows the result.

## `status`
Check that everything works.

No arguments.

```python
status()
```

Gives back: Whether Krita is ready, open drawings, the version, and anything that is stuck.

## `files`
Work with drawings.

| Argument | Needed | What it is |
|---|---|---|
| `action` | yes | `list`, `new`, `open`, `save` or `export` |
| `path` | for new, open, export | Where the file is, inside an approved folder |
| `file` | for save, export | Which open drawing |
| `width, height` | for new | Page size in pixels |
| `format` | no | For export: `png`, `jpg`, `gif` or `mp4` |

```python
files(action="new", path="scene.kra", width=3000, height=2000)
```

Gives back: The name to use for the drawing in later calls.

## `layers`
Create, take over and arrange layers.

| Argument | Needed | What it is |
|---|---|---|
| `action` | yes | `list`, `add`, `take` or `set` |
| `file` | yes | Which open drawing |
| `layer` | yes, except list | Name of the layer |
| `agent` | for add, take | A label, so others can see who has the layer |
| `kind` | no | For add: `paint` (normal), `group`, `vector` or `fill` |
| `key` | for set | The key to that layer |
| `opacity, blend, above, visible` | no | For set: how the layer looks and where it sits |

```python
layers(action="add", file="scene", layer="lines", agent="claude")
```

Gives back: For add and take: the key to the layer.

## `paint`
Draw strokes.

| Argument | Needed | What it is |
|---|---|---|
| `file` | yes | Which open drawing |
| `layer` | yes | Which layer |
| `key` | yes | The key the agent got when it created or took over that layer |
| `brush` | yes | Name of any installed brush |
| `color` | yes | Such as `#4a4543` |
| `size` | yes | Line thickness in pixels |
| `strokes` | yes | A list of lines. Each has `points` and a `pressure` from 0 to 1 |
| `group` | no | A name for these strokes, so they can be found later |
| `hand` | no | How loose the line is: `exact`, `natural` (normal), `broken`, `overlapping` or `open` |
| `opacity` | no | 0 to 1 |
| `erase` | no | Erase instead of paint |
| `clip` | no | A shape the paint must stay inside |
| `frame` | no | Which animation frame |

```python
paint(file="scene", layer="lines", key="k_7f3a9c",
      brush="Soft pencil", color="#4a4543", size=6, group="outline",
      strokes=[{"pressure": 0.65,
                "points": [[128, 1040], [126, 850], [150, 700]]}])
```

Gives back: The area that changed, and any warnings.

## `wash`
Fill a shape with colour.

| Argument | Needed | What it is |
|---|---|---|
| `file` | yes | Which open drawing |
| `layer` | yes | Which layer |
| `key` | yes | The key the agent got when it created or took over that layer |
| `shape` | yes | Points around the area to fill |
| `color` | yes | Such as `#dbe4f0` |
| `strength` | no | 0 to 1, how much colour |
| `edge` | no | `soft` (normal), `dark` or `hard` |
| `brush` | no | A watercolour brush to use |
| `group, clip, frame` | no | The same as in `paint` |

```python
wash(file="scene", layer="colour", key="k_b210",
     shape=[[100, 700], [500, 690], [520, 900], [90, 910]],
     color="#dbe4f0", strength=0.4, edge="soft")
```

Gives back: The area that changed.

## `undo`
Remove the last changes on one layer.

| Argument | Needed | What it is |
|---|---|---|
| `file` | yes | Which open drawing |
| `layer` | yes | Which layer |
| `key` | yes | The key the agent got when it created or took over that layer |
| `steps` | no | How many requests to remove. Normally 1 |

```python
undo(file="scene", layer="lines", key="k_7f3a9c")
```

Gives back: What was removed.

## `look`
See the drawing.

| Argument | Needed | What it is |
|---|---|---|
| `file` | yes | Which open drawing |
| `area` | no | Only this part: x, y, width, height |
| `layer` | no | Only this layer |
| `zoom` | no | Enlarge the picture |
| `grid` | no | Draw numbered lines every so many pixels |
| `beside` | no | Path of a reference picture to show next to it |
| `frame` | no | Which animation frame |

```python
look(file="scene", area=[100, 600, 400, 400], zoom=3, grid=50)
```

Gives back: A picture.

## `apply`
Everything else, by name.

| Argument | Needed | What it is |
|---|---|---|
| `operation` | yes | What to do. See the list below |
| `settings` | yes | Depends on the operation. `help` explains each one |
| `file, layer, key` | when it changes a layer | The same as in `paint` |

```python
apply(operation="brush.create",
      settings={"name": "Soft pencil", "from_pictures": ["line.png", "paper.png"]})
```

Gives back: Depends on the operation. A new brush returns a sample picture.

## `help`
Read the guide and find brushes.

| Argument | Needed | What it is |
|---|---|---|
| `topic` | no | A guide page, such as `animation` or `brush.create` |
| `brushes` | no | Words to search for, such as `soft pencil` |

```python
help(brushes="pencil")
```

Gives back: A guide page, or matching brushes with small pictures.

## Operations for `apply`

| For | Operations |
|---|---|
| Brushes | `brush.create`, `brush.copy`, `brush.change`, `brush.test` |
| Images | `image.place`, `image.white_to_transparent`, `image.cut_to_layer` |
| Layers | `layer.mask`, `layer.move`, `layer.filter`, `layer.add_shapes` |
| Colours | `palette.save`, `palette.use` |
| Animation | `animate.part`, `animate.pose`, `animate.swap`, `animate.frame`, `animate.sound`, `animate.export` |
