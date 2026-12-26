# How the oil paint works

The plugin adds a brush engine, "Oil", to Krita. The paint of a layer is kept next to its pixels, so that later strokes find it.

## The parts

| File | What it holds |
|---|---|
| `plugin/lib/wet_paint` | A sheet of paint in small tiles. Copies share the tiles that did not change |
| `plugin/lib/wet_store` | Which paint belongs to which pixels, the light of the drawing, and saving. Any wet engine can use it |
| `plugin/lib/oil` | The brush and the look. It needs only Qt |
| `plugin/lib/oil_op` | The engine in Krita, its settings page and the brush `o) Oil` |

`tools/oil_try.sh` builds a small program that paints strokes from a JSON file without Krita.

## Paint that belongs to pixels

Every state of the paint is stored with a fingerprint of the pixels it was shown as. Before a stroke, the store looks at the pixels of the layer and takes the paint with the same fingerprint. Ctrl+Z, redo, `undo` and opening a file change the pixels, so the right paint is found without knowing what happened.

If no state fits, somebody changed the layer with another tool. The newest state is used, and only the changed pixels become dry, flat paint.

Krita has a place of its own for such data, `KisInterstrokeData`. It is not used: Krita throws it away when another tool changes the layer, does not copy it with the layer, and does not save it.

## New settings and old paintings

`taper`, `round`, `grain`, `colors` and `opacity` are off when they are not given. Then the engine must paint exactly as before, because old strokes are painted again when one of them is changed. `tools/oil_try.sh` can check that: the same file of strokes, painted by the old and the new program, gives the same picture.

## In the file

- `krita-mcp/paint/<layer id>`: the newest paint of a layer, packed. It is written shortly after each change, and before `save`.
- `krita-mcp/look`: relief, and the lamp if there is one.

A field of 1100 x 760 pixels, covered with 543 strokes, makes a file of 36 MB.

## Limits

- At most 384 MB of paint is kept in memory. The oldest states go first, and the layer being painted keeps at least six. An undo further back than that finds its pixels, but no thickness.
- Only the first frame of a layer remembers its paint.
- The lumps and folds are placed by rules. There is no simulation of flowing paint.
- Paint that Krita reads before the plugin has started has no engine yet. The plugin puts brushes that Krita left out for that reason back in the list.
