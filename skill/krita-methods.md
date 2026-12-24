# What `krita` can call

`krita(doc, calls)` calls functions of Krita's Python API by name. It is there for what the other tools do not do: layer order, opacity, blend modes, masks, selections, filters, shapes, text and sound.

```python
krita(doc="study.kra", calls=[
    {"on": "layer:left/shade", "do": "setBlendingMode", "args": ["multiply"]},
    {"on": "layer:left/shade", "do": "setOpacity", "args": [180]}])
```

- `on` is `"doc"`, a layer such as `"layer:left/shade"` (`"layer:/"` is the root), or the result of an earlier call, `"$0"`, `"$1"` and so on.
- `do` is a method from the lists below, `args` its arguments in order. `null` means none.
- A method that is not allowed is refused, with the closest allowed names. File names start from the drawing folder.
- If a call changes pixels, `undo` takes it back.

**Status:** these lists were read from the source of Krita 5.3.5. The plugin's own list of allowed methods is not written yet. When it is, this page must be generated from it, so that both are the same.

## The document (`"on": "doc"`)

| Methods | What they do |
|---|---|
| `width`, `height`, `bounds`, `resolution`, `colorModel`, `colorDepth`, `colorProfile` | return facts about the drawing |
| `topLevelNodes`, `rootNode`, `nodeByName(name)` | find layers |
| `createNode(name, type)` | make a layer or mask. Types: `paintlayer`, `grouplayer`, `filelayer`, `filterlayer`, `filllayer`, `clonelayer`, `vectorlayer`, `transparencymask`, `filtermask`, `transformmask`, `selectionmask` |
| `createGroupLayer(name)`, `createVectorLayer(name)`, `createCloneLayer(name, layer)` | make one of these layers |
| `createFileLayer(name, file, scaling, filter)` | make a layer that shows a picture file. `scaling`: `None`, `ImageToSize` or `ImageToPPI` |
| `createFilterLayer(name, filter, selection)`, `createFillLayer(name, generator, settings, selection)` | make a layer that filters what is below, or fills itself |
| `createTransparencyMask(name)`, `createFilterMask(name, filter, selection)`, `createTransformMask(name)`, `createSelectionMask(name)`, `createColorizeMask(name)` | make a mask |
| `selection`, `setSelection(selection)` | read or set the selection |
| `backgroundColor`, `setBackgroundColor(color)` | read or set the paper colour |
| `crop(x, y, w, h)`, `resizeImage(x, y, w, h)`, `scaleImage(w, h, xres, yres, strategy)`, `rotateImage(radians)`, `shearImage(x, y)`, `flatten()` | change the whole drawing, for everybody who works on it |
| `framesPerSecond`, `setFramesPerSecond(fps)`, `animationLength`, `setFullClipRangeStartTime(frame)`, `setFullClipRangeEndTime(frame)`, `setPlayBackRange(first, last)` | read or set the length and speed of an animation |
| `audioTracks`, `setAudioTracks(files)`, `audioLevel`, `setAudioLevel(level)` | sound |
| `refreshProjection()` | make Krita show the result |

A new layer or mask is not in the drawing until `addChildNode` puts it there.

## A layer or mask (`"on": "layer:..."`)

| Methods | What they do |
|---|---|
| `name`, `type`, `bounds`, `position`, `index`, `parentNode`, `childNodes`, `findChildNodes(name, recursive, partial)` | return facts |
| `opacity`, `setOpacity(0 to 255)` | opacity of the whole layer |
| `blendingMode`, `setBlendingMode(mode)` | how it mixes with the layers below |
| `visible`, `setVisible(yes)`, `locked`, `setLocked(yes)` | hide, lock |
| `alphaLocked`, `setAlphaLocked(yes)` | paint only where there is paint already |
| `inheritAlpha`, `setInheritAlpha(yes)` | show the layer only where the layers below it in the same folder have paint |
| `setName(name)`, `setColorLabel(number)`, `setCollapsed(yes)` | how it looks in the layer list |
| `addChildNode(layer, above)`, `removeChildNode(layer)`, `remove()`, `duplicate()`, `mergeDown()` | add, order, remove, copy, merge |
| `move(x, y)`, `rotateNode(radians)`, `scaleNode(origin, w, h, strategy)`, `shearNode(x, y)`, `cropNode(x, y, w, h)` | change the pixels. The stored strokes no longer match them afterwards; `edit` changes the strokes too |
| `layerStyleToAsl()`, `setLayerStyleFromAsl(text)` | layer styles, such as a shadow |
| `animated`, `enableAnimation()`, `hasKeyframeAtTime(frame)` | animation |

Some kinds have more:

| Kind | Methods |
|---|---|
| folder | `passThroughMode`, `setPassThroughMode(yes)` |
| file layer | `path`, `setProperties(file, scaling, filter)`, `resetCache()` |
| filter layer, filter mask | `filter`, `setFilter(filter)` |
| fill layer | `generatorName`, `setGenerator(name, settings)` |
| clone layer | `sourceNode`, `setSourceNode(layer)` |
| transparency mask, selection mask | `selection`, `setSelection(selection)` |
| transform mask | `toXML()`, `fromXML(text)` |
| colorize mask | `setEdgeDetectionSize(size)`, `setUseEdgeDetection(yes)`, `setCleanUpAmount(amount)`, `setLimitToDeviceBounds(yes)`, `setShowOutput(yes)`, `updateMask(force)` |
| vector layer | `shapes`, `addShapesFromSvg(svg)`, `toSvg()`, `shapeAtPosition(point)`, `createGroupShape(name, shapes)`, `setAntialiased(yes)` |

A shape on a vector layer has `name`, `setName`, `type`, `position`, `setPosition`, `boundingBox`, `zIndex`, `setZIndex`, `setVisible`, `toSvg` and `remove`. Text goes in as SVG `<text>` through `addShapesFromSvg`.

## Selections

`select(x, y, w, h, value)`, `selectAll(layer, value)`, `clear()`, `invert()`, `move(x, y)`, `resize(w, h)`, `grow(x, y)`, `shrink(x, y, edge_lock)`, `border(x, y)`, `feather(radius)`, `smooth()`, `erode()`, `dilate()`, `contract(value)`, `add(selection)`, `subtract(selection)`, `intersect(selection)`, `symmetricdifference(selection)`, `replace(selection)`, `duplicate()`, `cut(layer)`, `copy(layer)`, `paste(layer, x, y)`. A value goes from 0, not selected, to 255, fully selected.

## Filters

A filter has `name`, `configuration`, `setConfiguration(settings)` and `apply(layer, x, y, w, h)`. Its settings have `properties` and `setProperty(name, value)`.

| Group | Names |
|---|---|
| Colour | `autocontrast`, `asc-cdl`, `burn`, `dodge`, `colorbalance`, `colortoalpha`, `colortransfer`, `crosschannel`, `desaturate`, `gradientmap`, `hsvadjustment`, `indexcolors`, `invert`, `levels`, `perchannel`, `posterize`, `threshold` |
| Blur and sharpen | `blur`, `gaussian blur`, `lens blur`, `motion blur`, `sharpen`, `unsharp`, `mean removal` |
| Texture and effect | `edge detection`, `emboss`, `halftone`, `noise`, `oilpaint`, `pixelize`, `raindrops`, `randompick`, `roundcorners`, `smalltiles`, `wave` |
| Clean up | `gaussiannoisereducer`, `waveletnoisereducer`, `maximize`, `minimize`, `propagatecolors`, `resettransparent` |
| For 3D programs | `height to normal`, `normalize`, `phongbumpmap` |

**To be checked in the test Krita:** the names against `Krita.filters()`, and the settings of each filter.

## Blend modes

`normal`, `multiply`, `screen`, `overlay`, `darken`, `lighten`, `burn`, `linear_burn`, `dodge`, `linear_dodge`, `hard_light`, `soft_light`, `vivid_light`, `pin_light`, `linear light`, `add`, `subtract`, `divide`, `diff`, `exclusion`, `grain_merge`, `grain_extract`, `hue`, `saturation`, `color`, `luminize`, `behind`, `erase`, `dissolve`. Krita has more; these are the common ones.

## Not allowed

- Opening, saving, exporting and closing: `open` and `save` do this.
- Painting (`paintLine` and others) and raw pixels (`setPixelData`): `draw` does this, and stores the strokes.
- Annotations: the stored strokes are kept there.
- Windows, dialogs, settings and other parts of the program.

## Examples

Place a picture as a reference on its own layer, at the top:

```python
krita(doc="study.kra", calls=[
    {"on": "doc", "do": "createFileLayer", "args": ["reference", "images/sketch.png", "None"]},
    {"on": "layer:/", "do": "addChildNode", "args": ["$0", null]}])
```

**To be written and tried in the test Krita:** making white transparent, adding a mask, putting a filter on a layer, writing text. The first three need a way for a call to make a new filter, settings or selection object. The plan does not say yet how.
