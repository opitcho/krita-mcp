# SPDX-License-Identifier: GPL-3.0-or-later
"""The tool `krita`: call functions of Krita's Python API, but only the ones listed here.

A call is {"on": "doc" | "krita" | "layer:<name>" | "$n", "do": "<method>", "args": [...]}. "$n" is the
result of call n in the same request. "layer:/" is the drawing itself, the folder that holds everything.
"krita" only makes the objects that other methods need: a filter, settings, or a selection.

METHODS is the whole list: what the object is, the method, its arguments, and what it does. A name
that is not in the list is never looked up on the Krita object, so there is no way from here to
Python itself. Every argument has a type from READERS, which checks it before Krita sees it; many
Krita functions crash on a missing or wrong object. To allow a method, add a line.
"""
import math
import re
from xml.etree import ElementTree

from . import changes, drawing, nodes, paths
from .errors import ToolError, nearest

# Kinds: krita; doc; any (layers and masks); layer; a type such as grouplayer; selection; filter; settings; shape.
# "!" after the method: it changes the drawing. "?" after an argument: it can be left out.
METHODS = """
krita | filter | name:filter_name, settings:values? | a filter; settings that are left out keep their defaults
krita | InfoObject | values:values? | settings for createFillLayer, such as {"color": "#ff0000"}
krita | Selection | x:whole?, y:whole?, width:side?, height:side? | a selection of this area, or an empty one
doc | width |  | width in pixels
doc | height |  | height in pixels
doc | bounds |  | the area of the canvas
doc | resolution |  | pixels per inch
doc | colorModel |  | such as RGBA
doc | colorDepth |  | such as U8
doc | colorProfile |  | name of the colour profile
doc | backgroundColor |  | colour behind all layers
doc | rootNode |  | the folder that holds everything
doc | topLevelNodes |  | layers that are in no folder
doc | selection |  | the current selection, or null
doc | framesPerSecond |  | frame rate
doc | currentTime |  | the frame that is shown
doc | animationLength |  | number of frames
doc | playBackStartTime |  | first frame of playback
doc | playBackEndTime |  | last frame of playback
doc | audioLevel |  | volume, 0 to 1
doc | createNode! | name:name, type:paintlayer/grouplayer | a new layer; add it with addChildNode
doc | createGroupLayer! | name:name | a new folder
doc | createFileLayer! | name:name, picture:picture, size:None/ToImageSize/ToImagePPI | a layer that shows a picture file
doc | createVectorLayer! | name:name | a new vector layer, for shapes and text
doc | createCloneLayer! | name:name, source:layer | a layer that repeats another one
doc | createFilterLayer! | name:name, filter:filter, where:selection | changes everything below it
doc | createFillLayer! | name:name, generator:color/gradient/pattern/multigridpatterngenerator/screentone/simplex_noise, settings:settings, where:selection | a filled layer
doc | createFilterMask! | name:name, filter:filter, where:selection | changes the one layer it is added to
doc | createTransparencyMask! | name:name | hides parts of a layer
doc | createSelectionMask! | name:name | a selection kept as a mask
doc | createTransformMask! | name:name | moves or bends a layer without changing its pixels
doc | setSelection! | selection:selection | select an area, or null for everything
doc | setBackgroundColor! | color:color | colour behind all layers
doc | resizeImage! | x:whole, y:whole, width:side, height:side | change the canvas, not the paint
doc | scaleImage! | width:side, height:side, xres:side, yres:side, method:text | scale everything
doc | crop! | x:whole, y:whole, width:side, height:side | cut the drawing to an area
doc | rotateImage! | radians:number | turn everything
doc | shearImage! | x:degrees, y:degrees | slant everything
doc | flatten! |  | merge all layers into one
doc | setColorSpace! | model:text, depth:text, profile:text | convert the drawing
doc | setFramesPerSecond! | fps:fps | frame rate
doc | setCurrentTime! | frame:frame | show another frame
doc | setPlayBackRange! | first:frame, last:frame | the part that is played
doc | setFullClipRangeStartTime! | frame:frame | first frame of the clip
doc | setFullClipRangeEndTime! | frame:frame | last frame of the clip
doc | setAudioTracks! | files:sounds | sound for the animation
doc | setAudioLevel! | level:part | volume, 0 to 1
doc | refreshProjection |  | compute the picture again
doc | paintLight! | relief:thickness, shine:part?, from:turn?, color:color? | how thick oil paint is shown in the whole drawing. relief 1 is normal, 0 is flat. shine 0 is normal: no light is added. from: where the lamp is, 0 right, 90 above, 180 left; 126 is normal. No stroke is painted again
any | name |  | the layer's own name, without its folders
any | type |  | such as paintlayer or filtermask
any | bounds |  | the area it covers
any | position |  | its offset
any | index |  | its place in its folder, 0 is the lowest
any | visible |  | is it shown
any | locked |  | is it locked
any | opacity |  | 0 to 255
any | blendingMode |  | how it mixes with what is below
any | colorLabel |  | colour label in the layer list
any | animated |  | has it frames
any | hasKeyframeAtTime | frame:frame | is there a drawing at this frame
any | parentNode |  | the folder it is in
any | childNodes |  | what is in it, lowest first
any | setName! | name:name | rename; its stored strokes follow
any | setVisible! | on:switch | show or hide
any | setLocked! | on:switch | lock or unlock
any | setOpacity! | value:byte | 0 to 255
any | setBlendingMode! | mode:text | such as normal, multiply, screen, overlay
any | setColorLabel! | label:label | 0 to 8
any | setCollapsed! | on:switch | fold it in the layer list
any | move! | x:whole, y:whole | set its offset
any | duplicate! |  | a copy; add it with addChildNode
any | remove! |  | take it out of the drawing
any | addChildNode! | child:new, above:child | put a layer or mask in it, above another one or null for the top
layer | alphaLocked |  | is transparency locked
layer | inheritAlpha |  | does it follow the shape of the layers below
layer | setAlphaLocked! | on:switch | paint only where there is paint
layer | setInheritAlpha! | on:switch | show only where the layers below have paint
layer | layerStyleToAsl |  | layer style as text
layer | setLayerStyleFromAsl! | style:text | layer style such as a shadow, as text
layer | enableAnimation! |  | let it have frames
layer | mergeDown! |  | merge it with the layer below; stored strokes of both are lost
layer | scaleNode! | origin:point, width:side, height:side, method:text | scale its pixels
layer | rotateNode! | radians:number | turn its pixels
layer | cropNode! | x:whole, y:whole, width:side, height:side | cut its pixels to an area
layer | shearNode! | x:degrees, y:degrees | slant its pixels
layer | setColorSpace! | model:text, depth:text, profile:text | convert the layer
grouplayer | passThroughMode |  | do its layers mix with what is below the folder
grouplayer | setPassThroughMode! | on:switch | let its layers mix with what is below the folder
filelayer | path |  | its picture file
filelayer | scalingMethod |  | how the picture is scaled
filelayer | setProperties! | picture:picture, size:None/ToImageSize/ToImagePPI, method:text | show another picture
filelayer | resetCache! |  | read the picture file again
clonelayer | sourceNode |  | the layer it repeats
filllayer | generatorName |  | what fills it
filllayer | filterConfig |  | its settings
filterlayer | filter |  | its filter and settings
filterlayer | setFilter! | filter:filter | use another filter
filtermask | filter |  | its filter and settings
filtermask | setFilter! | filter:filter | use another filter
selectionmask | selection |  | its selection
selectionmask | setSelection! | selection:selection | use another selection
transparencymask | selection |  | what it shows
transparencymask | setSelection! | selection:selection | show only this part
transformmask | toXML |  | its settings as text
transformmask | fromXML! | settings:text | its settings, in the form that toXML gives
vectorlayer | shapes |  | its shapes
vectorlayer | toSvg |  | everything in it as SVG
vectorlayer | addShapesFromSvg! | svg:svg | add shapes or text
vectorlayer | setAntialiased! | on:switch | smooth edges
selection | x |  | left edge
selection | y |  | top edge
selection | width |  | width
selection | height |  | height
selection | duplicate |  | a copy
selection | select! | x:whole, y:whole, width:side, height:side, value:byte | 255 selects an area, 0 removes it
selection | selectAll! | layer:layer, value:byte | select what a layer covers
selection | add! | other:selection | join
selection | subtract! | other:selection | take away
selection | intersect! | other:selection | keep what both have
selection | invert! |  | swap inside and outside
selection | feather! | radius:radius | soften the edge
selection | grow! | x:radius, y:radius | make it larger
selection | shrink! | x:radius, y:radius, edges:switch | make it smaller
selection | border! | x:radius, y:radius | only the edge
selection | smooth! |  | round it
selection | move! | x:whole, y:whole | move its corner to this point
filter | name |  | its name
filter | configuration |  | its settings; change them with setProperty
settings | properties |  | all settings with their values
settings | setProperty | name:text, value:value | change one setting
shape | name |  | its name
shape | type |  | its type
shape | boundingBox |  | the area it covers, in points
shape | visible |  | is it shown
shape | zIndex |  | its place in the stack
shape | toSvg |  | as SVG
"""


def _table():
    table = {}
    for line in METHODS.strip().splitlines():
        kind, method, arguments, says = (part.strip() for part in line.split("|"))
        types = [one.strip().split(":") for one in arguments.split(",")] if arguments else []
        table.setdefault(kind, {})[method.rstrip("!")] = (types, method.endswith("!"), says)
    return table


ALLOWED = _table()
REFERENCE = re.compile(r"\$(\d+)$")


# ---- reading arguments ----

def _whole(low, high):
    def read(value, context):
        if type(value) is not int or not low <= value <= high:
            raise ToolError(f"must be a whole number from {low} to {high}")
        return value
    return read


def _number(low, high):
    def read(value, context):
        if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
            raise ToolError(f"must be a number from {low} to {high}")
        return float(value)
    return read


def _text(value, context):
    if not isinstance(value, str) or "\0" in value:
        raise ToolError("must be text")
    return value


def _name(value, context):
    if not _text(value, context).strip() or "/" in value:
        raise ToolError("must be a name without /. To put a layer in a folder, use addChildNode")
    return value


def _switch(value, context):
    if not isinstance(value, bool):
        raise ToolError("must be true or false")
    return value


def _color(value, context):
    from PyQt5.QtGui import QColor
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ToolError('must be a colour such as "#2b2b2b"')
    return QColor(value)


def _point(value, context):
    from PyQt5.QtCore import QPointF
    if not isinstance(value, list) or len(value) != 2:
        raise ToolError("must be [x, y]")
    return QPointF(*(_number(-100000, 100000)(v, context) for v in value))


def _picture(value, context):
    return paths.inside(value, paths.PICTURES, must_exist=True)


def _sounds(value, context):
    if not isinstance(value, list):
        raise ToolError("must be a list of file names")
    return [paths.inside(one, (".wav", ".mp3", ".ogg", ".flac"), must_exist=True) for one in value]


def _svg(value, context):
    """SVG text may not point to files or addresses, only to things inside itself."""
    if re.search(r"<!(DOCTYPE|ENTITY)", _text(value, context), re.IGNORECASE):
        raise ToolError("must be SVG without a DOCTYPE")
    try:
        root = ElementTree.fromstring(value)
    except (ElementTree.ParseError, ValueError) as err:
        raise ToolError(f"is not valid SVG: {err}")
    if not root.tag.endswith("svg"):
        raise ToolError("must start with an <svg> element")
    for element in root.iter():
        for key, link in element.attrib.items():
            if key.split("}")[-1] in ("href", "src") and not link.strip().startswith(("#", "data:")):
                raise ToolError(f"may not link to {link}. Place pictures with createFileLayer")
        for text in [*element.attrib.values(), element.text or ""]:
            if re.search(r"@import|url\(\s*[\"']?\s*(?!#)[^\s\"']", text, re.IGNORECASE):
                raise ToolError("may not load other files")
    return value


def _node(value, context):
    """A layer or mask: "$n" or "layer:<name>"."""
    if isinstance(value, str) and (REFERENCE.match(value) or value.startswith("layer:")):
        found = context.find(value)
        if kinds_of(found)[-1:] == ["any"]:
            return found
    raise ToolError('must be a layer: "layer:<name>" or "$n"')


def _layer(value, context):
    found = _node(value, context)
    if "layer" not in kinds_of(found) or found.parentNode() is None:
        raise ToolError("must be a layer that is in the drawing, not a mask")
    return found


def _new(value, context):
    found = _node(value, context)
    if found.parentNode() is not None or found == context.doc.rootNode():
        raise ToolError("is in the drawing already. Call remove on it first, then add it")
    return found


def _child(value, context):
    return None if value is None else _node(value, context)


def _object(kind, how):
    """An object that an earlier call made."""
    def read(value, context):
        if isinstance(value, str) and REFERENCE.match(value):
            found = context.find(value)
            if kinds_of(found) == [kind]:
                return found
        raise ToolError(f'must be "$n", the result of {how}')
    return read


def _selection(value, context):
    """null selects everything."""
    if value is None:
        return make_selection(context, *nodes.rectangle(context.doc.bounds()))
    return _object("selection", 'the call Selection on "krita", or null for everything')(value, context)


def _value(value, context):
    if type(value) not in (str, int, float, bool):
        raise ToolError("must be text, a number, true or false")
    return value


def _values(value, context):
    if not isinstance(value, dict):
        raise ToolError("must be an object with names and values")
    return {key: _value(one, context) for key, one in value.items()}


def _filter_name(value, context):
    from krita import Krita
    names = Krita.instance().filters()
    if value not in names:
        raise ToolError(f"names no filter: {value}. There are: {', '.join(sorted(names))}", nearest(value, names))
    return value


# ---- making objects ("on": "krita") ----

def make_filter(context, name, values=None):
    from krita import Krita
    made = Krita.instance().filter(name)
    settings = made.configuration()             # the filter's own settings, so changing them is enough
    context.keep += [made, settings]
    known = settings.properties()
    for key, value in (values or {}).items():
        if known and key not in known:
            raise ToolError(f"{name} has no setting {key}. It has: {', '.join(sorted(known))}.", nearest(key, known))
        settings.setProperty(key, value)
    return made


def make_settings(context, values=None):
    from krita import InfoObject
    made = InfoObject()
    made.setProperties(values or {})
    return made


def make_selection(context, *area):
    from krita import Selection
    if len(area) not in (0, 4):
        raise ToolError("Selection takes x, y, width and height, or nothing.")
    made = Selection()
    if area:
        made.select(*area, 255)
    context.keep.append(made)
    return made


MAKERS = {"filter": make_filter, "InfoObject": make_settings, "Selection": make_selection}


READERS = {
    "text": _text, "name": _name, "switch": _switch, "color": _color, "point": _point, "svg": _svg,
    "picture": _picture, "sounds": _sounds, "selection": _selection,
    "filter": _object("filter", 'the call filter on "krita"'), "filter_name": _filter_name,
    "settings": _object("settings", 'the call InfoObject on "krita"'), "values": _values, "value": _value,
    "layer": _layer, "new": _new, "child": _child,
    "whole": _whole(-100000, 100000), "side": _whole(1, nodes.MAX_SIDE), "byte": _whole(0, 255), "label": _whole(0, 8),
    "radius": _whole(0, 1000), "frame": _whole(0, 100000), "fps": _whole(1, 120),
    "number": _number(-100000, 100000), "degrees": _number(-89, 89), "part": _number(0, 1),
    "thickness": _number(0, 3), "turn": _number(0, 360),
}


def read_argument(name, type_name, value, context):
    try:
        if "/" in type_name:                # a choice, such as None/ToImageSize/ToImagePPI
            choices = type_name.split("/")
            if value not in choices:
                raise ToolError(f"must be one of {', '.join(choices)}", nearest(value, choices))
            return value
        return READERS[type_name](value, context)
    except ToolError as err:
        raise ToolError(f"{name} {err}", err.closest)


# ---- calling ----

def kinds_of(thing):
    """Under which kinds of METHODS this object is listed, the most special first."""
    from krita import Filter, InfoObject, Node, Selection, Shape
    if thing is MAKERS:
        return ["krita"]
    if isinstance(thing, Node):
        type_name = thing.type()
        return [type_name, "any"] if type_name.endswith("mask") else [type_name, "layer", "any"]
    if isinstance(thing, Selection):
        return ["selection"]
    for kind, one in (("filter", Filter), ("settings", InfoObject), ("shape", Shape)):
        if isinstance(thing, one):
            return [kind]
    return []


def method_for(kinds, method, allowed=ALLOWED):
    """The line of METHODS for this method, or a refusal with the closest names."""
    names = {name: line for kind in reversed(kinds) for name, line in allowed.get(kind, {}).items()}
    if isinstance(method, str) and method in names:
        return names[method]
    what = kinds[0] if kinds else "this result"
    raise ToolError(f"{method} is not an allowed method of {what}.", nearest(method, names))


class Context:
    """What one request can refer to."""

    def __init__(self, doc):
        self.doc, self.results, self.keep = doc, [], []

    def find(self, reference):
        """The object behind "doc", "krita", "layer:<name>" or "$n"."""
        if reference == "doc":
            return self.doc
        if reference == "krita":
            return MAKERS
        if isinstance(reference, str) and reference.startswith("layer:"):
            name = reference[len("layer:"):]
            return self.doc.rootNode() if name == "/" else nodes.find(self.doc, name)
        number = REFERENCE.match(reference) if isinstance(reference, str) else None
        if number is None:
            raise ToolError(f'"on" is "doc", "krita", "layer:<name>" or "$n", not {reference}.')
        if int(number[1]) >= len(self.results):
            raise ToolError(f"There is no result {reference} yet. Results are numbered from $0.")
        found = self.results[int(number[1])]
        if found is None or isinstance(found, (str, int, float, bool, list, dict)):
            raise ToolError(f"{reference} is a value, not an object of Krita: {plain(found, self.doc)}.")
        return found


def plain(value, doc):
    """A result as JSON."""
    from krita import Filter, InfoObject, Node, Selection, Shape
    from PyQt5.QtCore import QPoint, QPointF, QRect, QRectF
    from PyQt5.QtGui import QColor
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, (list, tuple)):
        return [plain(one, doc) for one in value]
    if isinstance(value, dict):
        return {str(key): plain(one, doc) for key, one in value.items()}
    if isinstance(value, Node):
        return {"layer": full_name(value), "type": value.type()}
    if isinstance(value, Selection):
        return {"selection": [value.x(), value.y(), value.width(), value.height()]}
    if isinstance(value, Shape):
        return {"shape": value.name(), "type": value.type()}
    if isinstance(value, Filter):
        return {"filter": value.name(), "settings": plain(value.configuration().properties(), doc)}
    if isinstance(value, InfoObject):
        return plain(value.properties(), doc)
    if isinstance(value, (QRect, QRectF)):
        return [value.x(), value.y(), value.width(), value.height()]
    if isinstance(value, (QPoint, QPointF)):
        return [value.x(), value.y()]
    if isinstance(value, QColor):
        return value.name()
    return str(value)


def full_name(node):
    """`left/edge`, or "/" for the drawing itself."""
    parts = [node.name()]
    above = node.parentNode()
    if above is None:
        return "/" if node.name() == "root" else node.name()
    while above.parentNode() is not None:
        parts.append(above.name())
        above = above.parentNode()
    return "/".join(reversed(parts))


def check_special(doc, target, method, args):
    """The few cases that Krita does not check itself, and that would damage the drawing or crash."""
    root = doc.rootNode()
    if target == root and method in ("remove", "duplicate", "setName", "move", "setColorSpace", "mergeDown", "setCollapsed"):
        raise ToolError(f"{method} is not possible on the drawing itself.")
    if method == "addChildNode":
        child, above = args
        kind, is_mask = target.type(), child.type().endswith("mask")
        if (kind != "grouplayer") if not is_mask else (kind.endswith("mask") or target == root):
            raise ToolError("Layers can only be put in folders, and masks only on layers.")
        if above is not None and above.parentNode() != target:
            raise ToolError("above must be a layer that is in the same folder already.")
        if target != root and target.parentNode() is None:
            raise ToolError("Add the folder to the drawing first, then the layers in it.")
    if method == "mergeDown":
        below = target.parentNode() and target.index() > 0 and target.parentNode().childNodes()[target.index() - 1]
        if not below or below.type().endswith("mask"):
            raise ToolError("There is no layer below it to merge with.")
    if method in ("scaleImage", "resizeImage", "crop"):
        nodes.check_size(*(args[:2] if method == "scaleImage" else args[2:4]))


def light_of(call):
    types, _, _ = ALLOWED["doc"]["paintLight"]
    given = call.get("args") or []
    if set(call) - {"on", "do", "args"} or not isinstance(given, list) or not 1 <= len(given) <= len(types):
        raise ToolError("paintLight takes these arguments: relief, and if you want shine, from and color.")
    args = {name: read_argument(name, kind.rstrip("?"), value, None) for (name, kind), value in zip(types, given)}
    return {name: value.name() if name == "color" else value for name, value in args.items()}


def run_one(context, call):
    if not isinstance(call, dict) or not {"on", "do"} <= set(call) <= {"on", "do", "args"}:
        raise ToolError('A call is {"on": ..., "do": ..., "args": [...]}.')
    method, given = call["do"], call.get("args") or []
    target = context.find(call["on"])
    kinds = ["doc"] if target is context.doc else kinds_of(target)
    types, changing, _ = method_for(kinds, method)
    least = sum(not type_name.endswith("?") for _, type_name in types)
    if not isinstance(given, list) or not least <= len(given) <= len(types):
        raise ToolError(f"{method} takes these arguments: {', '.join(name for name, _ in types) or 'none'}.")
    args = [read_argument(name, type_name.rstrip("?"), value, context) for (name, type_name), value in zip(types, given)]
    check_special(context.doc, target, method, args)
    result = MAKERS[method](context, *args) if target is MAKERS else getattr(target, method)(*args)
    if changing and (result is False or (result is None and method.startswith("create"))):
        raise ToolError(f"Krita refused {method} with these arguments.")
    if method == "addChildNode" and args[0].parentNode() is None:
        raise ToolError("Krita refused to put this layer there.")
    if changing:
        context.doc.setModified(True)
    return result


RESIZING = ("scaleImage", "resizeImage", "crop", "rotateImage", "shearImage")


def krita(session, doc, calls):
    """Run the calls in order. When one fails, the ones before it stay done, and the error says so."""
    if not isinstance(calls, list) or not 1 <= len(calls) <= 200:
        raise ToolError("calls must be a list of 1 to 200 calls.")
    doc = nodes.document(doc)
    watched = any(path == nodes.path_of(doc) for _, path in changes.seen)
    before = (yield from changes.look(doc)) if watched else None
    context = Context(doc)
    answers, failed = [], None
    for number, call in enumerate(calls):
        resizes = isinstance(call, dict) and call.get("on") == "doc" and call.get("do") in RESIZING
        yield from (nodes.shown(doc) if resizes else nodes.idle(doc))
        try:
            if isinstance(call, dict) and call.get("on") == "doc" and call.get("do") == "paintLight":
                result = yield from drawing.paint_light(doc, light_of(call))
            else:
                result = run_one(context, call)
        except Exception as err:
            done = f" Calls 0 to {number - 1} were done." if number > 1 else " Call 0 was done." if number else ""
            failed = ToolError(f"Call {number}: {err}{'' if str(err).endswith('.') else '.'}{done}", getattr(err, "closest", ()))
            break
        context.results.append(result)
        answers.append(plain(result, doc))
        if resizes:
            yield from nodes.shown(doc)
    yield from nodes.idle(doc)
    doc.waitForDone()                   # fill layers and transform masks are painted a little later
    if any(call["do"].startswith("set") for call in calls[:len(answers)]):
        doc.refreshProjection()         # Krita does not show a new opacity or blend mode by itself
    if before:
        yield from changes.absorb(doc, before)
    if failed:
        raise failed
    return {"results": answers}
