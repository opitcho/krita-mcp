# What `krita` can call

`krita(doc, calls)` calls functions of Krita's Python API by name. It is there for what the other tools do not do: layer order, opacity, blend modes, masks, selections, filters, shapes, text and sound.

```python
krita(doc="study.kra", calls=[
    {"on": "layer:left/shade", "do": "setBlendingMode", "args": ["multiply"]},
    {"on": "layer:left/shade", "do": "setOpacity", "args": [180]}])
```

- `on` is `"doc"`, `"krita"` to make a filter, settings or a selection, a layer such as `"layer:left/shade"` (`"layer:/"` is the root), or the result of an earlier call, `"$0"`, `"$1"` and so on.
- `do` is a method from the lists below, `args` its arguments in order. `null` means none.
- A method that is not allowed is refused, with the closest allowed names. File names start from the drawing folder.
- `undo` does not take these calls back. Ctrl+Z in Krita does for added, removed and changed layers, but not for opacity, blend mode or names: set the old value again.

## Methods

"$0" is also how an object is passed on: a filter, settings or a selection made with `"on": "krita"`. `null` for a selection means everything. A new layer or mask is not in the drawing until `addChildNode` puts it there. A `?` marks an argument that can be left out.

<!-- methods: start, written by tools/krita_methods.py -->
### Making objects (`"on": "krita"`)

| Method | What it does |
|---|---|
| `filter(name, settings?)` | a filter; settings that are left out keep their defaults |
| `InfoObject(values?)` | settings for createFillLayer, such as {"color": "#ff0000"} |
| `Selection(x?, y?, width?, height?)` | a selection of this area, or an empty one |

### The drawing (`"on": "doc"`)

| Method | What it does |
|---|---|
| `width()` | width in pixels |
| `height()` | height in pixels |
| `bounds()` | the area of the canvas |
| `resolution()` | pixels per inch |
| `colorModel()` | such as RGBA |
| `colorDepth()` | such as U8 |
| `colorProfile()` | name of the colour profile |
| `backgroundColor()` | colour behind all layers |
| `rootNode()` | the folder that holds everything |
| `topLevelNodes()` | layers that are in no folder |
| `selection()` | the current selection, or null |
| `framesPerSecond()` | frame rate |
| `currentTime()` | the frame that is shown |
| `animationLength()` | number of frames |
| `playBackStartTime()` | first frame of playback |
| `playBackEndTime()` | last frame of playback |
| `audioLevel()` | volume, 0 to 1 |
| `createNode(name, type)` | a new layer; add it with addChildNode. `type` is paintlayer, grouplayer. |
| `createGroupLayer(name)` | a new folder |
| `createFileLayer(name, picture, size)` | a layer that shows a picture file. `size` is None, ToImageSize, ToImagePPI. |
| `createVectorLayer(name)` | a new vector layer, for shapes and text |
| `createCloneLayer(name, source)` | a layer that repeats another one |
| `createFilterLayer(name, filter, where)` | changes everything below it |
| `createFillLayer(name, generator, settings, where)` | a filled layer. `generator` is color, gradient, pattern, multigridpatterngenerator, screentone, simplex_noise. |
| `createFilterMask(name, filter, where)` | changes the one layer it is added to |
| `createTransparencyMask(name)` | hides parts of a layer |
| `createSelectionMask(name)` | a selection kept as a mask |
| `createTransformMask(name)` | moves or bends a layer without changing its pixels |
| `setSelection(selection)` | select an area, or null for everything |
| `setBackgroundColor(color)` | colour behind all layers |
| `resizeImage(x, y, width, height)` | change the canvas, not the paint |
| `scaleImage(width, height, xres, yres, method)` | scale everything |
| `crop(x, y, width, height)` | cut the drawing to an area |
| `rotateImage(radians)` | turn everything |
| `shearImage(x, y)` | slant everything |
| `flatten()` | merge all layers into one |
| `setColorSpace(model, depth, profile)` | convert the drawing |
| `setFramesPerSecond(fps)` | frame rate |
| `setCurrentTime(frame)` | show another frame |
| `setPlayBackRange(first, last)` | the part that is played |
| `setFullClipRangeStartTime(frame)` | first frame of the clip |
| `setFullClipRangeEndTime(frame)` | last frame of the clip |
| `setAudioTracks(files)` | sound for the animation |
| `setAudioLevel(level)` | volume, 0 to 1 |
| `refreshProjection()` | compute the picture again |
| `paintLight(relief, shine?, from?, color?)` | how thick oil paint is shown in the whole drawing. relief 1 is normal, 0 is flat. shine 0 is normal: no light is added. from: where the lamp is, 0 right, 90 above, 180 left; 126 is normal. No stroke is painted again |

### Every layer and mask

| Method | What it does |
|---|---|
| `name()` | the layer's own name, without its folders |
| `type()` | such as paintlayer or filtermask |
| `bounds()` | the area it covers |
| `position()` | its offset |
| `index()` | its place in its folder, 0 is the lowest |
| `visible()` | is it shown |
| `locked()` | is it locked |
| `opacity()` | 0 to 255 |
| `blendingMode()` | how it mixes with what is below |
| `colorLabel()` | colour label in the layer list |
| `animated()` | has it frames |
| `hasKeyframeAtTime(frame)` | is there a drawing at this frame |
| `parentNode()` | the folder it is in |
| `childNodes()` | what is in it, lowest first |
| `setName(name)` | rename; its stored strokes follow |
| `setVisible(on)` | show or hide |
| `setLocked(on)` | lock or unlock |
| `setOpacity(value)` | 0 to 255 |
| `setBlendingMode(mode)` | such as normal, multiply, screen, overlay |
| `setColorLabel(label)` | 0 to 8 |
| `setCollapsed(on)` | fold it in the layer list |
| `move(x, y)` | set its offset |
| `duplicate()` | a copy; add it with addChildNode |
| `remove()` | take it out of the drawing |
| `addChildNode(child, above)` | put a layer or mask in it, above another one or null for the top |

### Layers, not masks

| Method | What it does |
|---|---|
| `alphaLocked()` | is transparency locked |
| `inheritAlpha()` | does it follow the shape of the layers below |
| `setAlphaLocked(on)` | paint only where there is paint |
| `setInheritAlpha(on)` | show only where the layers below have paint |
| `layerStyleToAsl()` | layer style as text |
| `setLayerStyleFromAsl(style)` | layer style such as a shadow, as text |
| `enableAnimation()` | let it have frames |
| `mergeDown()` | merge it with the layer below; stored strokes of both are lost |
| `scaleNode(origin, width, height, method)` | scale its pixels |
| `rotateNode(radians)` | turn its pixels |
| `cropNode(x, y, width, height)` | cut its pixels to an area |
| `shearNode(x, y)` | slant its pixels |
| `setColorSpace(model, depth, profile)` | convert the layer |

### Folders

| Method | What it does |
|---|---|
| `passThroughMode()` | do its layers mix with what is below the folder |
| `setPassThroughMode(on)` | let its layers mix with what is below the folder |

### File layers

| Method | What it does |
|---|---|
| `path()` | its picture file |
| `scalingMethod()` | how the picture is scaled |
| `setProperties(picture, size, method)` | show another picture. `size` is None, ToImageSize, ToImagePPI. |
| `resetCache()` | read the picture file again |

### Clone layers

| Method | What it does |
|---|---|
| `sourceNode()` | the layer it repeats |

### Fill layers

| Method | What it does |
|---|---|
| `generatorName()` | what fills it |
| `filterConfig()` | its settings |

### Filter layers

| Method | What it does |
|---|---|
| `filter()` | its filter and settings |
| `setFilter(filter)` | use another filter |

### Filter masks

| Method | What it does |
|---|---|
| `filter()` | its filter and settings |
| `setFilter(filter)` | use another filter |

### Selection masks

| Method | What it does |
|---|---|
| `selection()` | its selection |
| `setSelection(selection)` | use another selection |

### Transparency masks

| Method | What it does |
|---|---|
| `selection()` | what it shows |
| `setSelection(selection)` | show only this part |

### Transform masks

| Method | What it does |
|---|---|
| `toXML()` | its settings as text |
| `fromXML(settings)` | its settings, in the form that toXML gives |

### Vector layers

| Method | What it does |
|---|---|
| `shapes()` | its shapes |
| `toSvg()` | everything in it as SVG |
| `addShapesFromSvg(svg)` | add shapes or text |
| `setAntialiased(on)` | smooth edges |

### Selections

| Method | What it does |
|---|---|
| `x()` | left edge |
| `y()` | top edge |
| `width()` | width |
| `height()` | height |
| `duplicate()` | a copy |
| `select(x, y, width, height, value)` | 255 selects an area, 0 removes it |
| `selectAll(layer, value)` | select what a layer covers |
| `add(other)` | join |
| `subtract(other)` | take away |
| `intersect(other)` | keep what both have |
| `invert()` | swap inside and outside |
| `feather(radius)` | soften the edge |
| `grow(x, y)` | make it larger |
| `shrink(x, y, edges)` | make it smaller |
| `border(x, y)` | only the edge |
| `smooth()` | round it |
| `move(x, y)` | move its corner to this point |

### Filters

| Method | What it does |
|---|---|
| `name()` | its name |
| `configuration()` | its settings; change them with setProperty |

### Settings

| Method | What it does |
|---|---|
| `properties()` | all settings with their values |
| `setProperty(name, value)` | change one setting |

### Shapes

| Method | What it does |
|---|---|
| `name()` | its name |
| `type()` | its type |
| `boundingBox()` | the area it covers, in points |
| `visible()` | is it shown |
| `zIndex()` | its place in the stack |
| `toSvg()` | as SVG |
<!-- methods: end -->

## Filters

`{"on": "krita", "do": "filter", "args": ["gaussian blur", {"horizRadius": 7}]}` makes a filter for `createFilterMask`, `createFilterLayer` or `setFilter`. A wrong setting is refused with the names that exist, and `configuration` on the filter returns all of them.

| Group | Names |
|---|---|
| Colour | `autocontrast`, `asc-cdl`, `burn`, `dodge`, `colorbalance`, `colortoalpha`, `colortransfer`, `crosschannel`, `desaturate`, `gradientmap`, `hsvadjustment`, `indexcolors`, `invert`, `levels`, `perchannel`, `posterize`, `threshold` |
| Blur and sharpen | `blur`, `gaussian blur`, `lens blur`, `motion blur`, `sharpen`, `unsharp`, `mean removal` |
| Texture and effect | `edge detection`, `emboss`, `halftone`, `noise`, `oilpaint`, `pixelize`, `raindrops`, `randompick`, `roundcorners`, `smalltiles`, `wave` |
| Clean up | `gaussiannoisereducer`, `waveletnoisereducer`, `maximize`, `minimize`, `propagatecolors`, `resettransparent` |
| For 3D programs | `height to normal`, `normalize`, `phongbumpmap` |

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

Blur the left half of a layer. The mask can be changed or removed later, and the paint stays:

```python
krita(doc="study.kra", calls=[
    {"on": "krita", "do": "filter", "args": ["gaussian blur", {"horizRadius": 7, "vertRadius": 7}]},
    {"on": "krita", "do": "Selection", "args": [0, 0, 1200, 1600]},
    {"on": "doc", "do": "createFilterMask", "args": ["soft", "$0", "$1"]},
    {"on": "layer:left/shade", "do": "addChildNode", "args": ["$2", null]}])
```

Write text:

```python
krita(doc="study.kra", calls=[
    {"on": "doc", "do": "createVectorLayer", "args": ["words"]},
    {"on": "layer:/", "do": "addChildNode", "args": ["$0", null]},
    {"on": "$0", "do": "addShapesFromSvg", "args": ["<svg xmlns='http://www.w3.org/2000/svg'><text x='50' y='80' font-size='24'>hello</text></svg>"]}])
```
