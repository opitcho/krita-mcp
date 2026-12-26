# SPDX-License-Identifier: MIT
"""The 11 tools. Each docstring is what an agent reads, so together they must be enough to draw.

A tool returns a dictionary, or (dictionary, [pictures]). A ValueError is a sentence for the agent.
"""
import asyncio
import contextvars
import math
import os
import pathlib
import re
import shutil
import tempfile
import time
from typing import Any, Literal

from common import geometry as g, movement, strokes as st
from common.formats import need, number

from . import checks, pictures as pic, video
from .link import KritaError

KRA = [".kra"]
PNG = [".png"]
SKILL = pathlib.Path(__file__).resolve().parent.parent / "skill"
STILL_DRAWING = 600                     # after ten minutes without the button, the agent may stop
MOST_VIDEO_FRAMES = 2000
state = contextvars.ContextVar("state")  # what the call that is running now waits for


class Tools:
    def __init__(self, folder, link, wait_seconds):
        self.folder, self.link, self.wait_seconds = folder, link, wait_seconds
        self.used = []                  # drawings of this session, for the list of resources
        self.watches = {}               # full path -> Watch
        self.on_message = None          # called with the full path when the user has pressed "Send to agent"

    def watch(self, full):
        return self.watches.setdefault(full, Watch(self, full))

    # ---- files ----

    async def open(self, doc: str | None = None, width: int | None = None, height: int | None = None, fps: int = 24):
        """Open a drawing, or create it when width and height are given. Without doc, list the open drawings.

        open(doc="study.kra", width=2400, height=1600)
        File names start from the drawing folder. A picture (PNG, JPEG, WebP) can be opened to start a drawing from it.
        Returns the size, the frame rate, and every layer with its name, area [x, y, width, height] and number of strokes.
        A drawing that exists keeps its size. If you gave another one, the answer starts with a warning.
        Use the returned `doc` in all other calls. Opening a drawing that is already open does no harm."""
        if doc is None:
            need(width is None and height is None, "to create a drawing, also give doc, such as \"study.kra\"")
            docs = (await self.krita("documents"))["docs"]
            return {"docs": [self.named(d) for d in docs]}
        need((width is None) == (height is None), "give both width and height to create a drawing, or neither to open one")
        path = self.folder.full(doc, [*KRA, *checks.PICTURES], "doc", must_exist=False)
        there = os.path.isfile(path)
        if width is None and not there:
            near = checks.closest(self.folder.short(path), self.folder.files([*KRA, *checks.PICTURES]))
            raise ValueError(f"there is no file {doc}. To create a drawing, give width and height.{near}")
        if width is not None:
            width, height = checks.whole(width, 1, 16384, "width"), checks.whole(height, 1, 16384, "height")
            need(there or path.lower().endswith(".kra"), "a new drawing must end in .kra")
        answer = await self.krita("open", path=path, width=width, height=height, fps=checks.whole(fps, 1, 120, "fps"))
        self.use(self.folder.full(answer["doc"], [""], must_exist=False))
        warning = {}
        if width is not None and [width, height] != [answer["width"], answer["height"]]:
            warning = {"warning": f"This drawing already existed. It keeps its size of {answer['width']} x {answer['height']} and was not made "
                       f"{width} x {height}. To change the canvas: krita(doc, calls=[{{\"on\": \"doc\", \"do\": \"resizeImage\", "
                       f"\"args\": [0, 0, {width}, {height}]}}])"}
        return {**warning, **self.named(answer)}            # first, because the list of layers can be long

    async def save(self, doc: str, path: str | None = None, frames: list[int] | None = None,
                   layers: list[str] | None = None, area: list[float] | None = None, close: bool = False):
        """Save the .kra, or export to the type in `path`: .png, .gif or .mp4.

        save(doc="study.kra")
        save(doc="study.kra", path="out/study.png", layers=["plant"], area=[400, 200, 800, 600])
        save(doc="study.kra", path="out/study.mp4", frames=[0, 48])
        close=True also closes the drawing in Krita, once nobody works on it any more. Open drawings make Krita slower.
        layers and area export only a part. frames is [first, last] for a video, or [n] for one PNG.
        An overwritten file is kept beside the new one as name.previous.ending.
        Returns the path, and in `file` where it is on this computer."""
        full = self.doc(doc)
        if path is None or path.lower().endswith(".kra"):
            need(frames is None and layers is None and area is None, "frames, layers and area work only when exporting: give a path that ends in .png, .gif or .mp4")
            target = self.folder.full(path, KRA, "path", must_exist=False) if path is not None else None
            need(not (close and path is not None), "close works only without path, when the drawing itself is saved")
            done = await self.krita("save", doc=full, path=target, **({"close": True} if close else {}))
            return {"path": self.folder.short(done["path"]), "file": done["path"], **({"closed": True} if close else {})}
        need(not close, "close works only without path, when the drawing itself is saved")
        target = self.folder.full(path, [*PNG, ".gif", ".mp4"], "path", must_exist=False)
        layers = checks.names(layers, "layers") if layers is not None else None
        area = checks.area(area) if area is not None else None
        frames = [checks.whole(f, 0, checks.MOST_FRAME, "a frame") for f in frames] if frames is not None else None
        if target.lower().endswith(".png"):
            need(frames is None or len(frames) == 1, "a PNG shows one frame, such as frames=[12]")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            done = await self.krita("render", doc=full, area=area, layers=layers, frame=frames[0] if frames else None, out=target)
            return {"path": path, "file": target, "area": done["area"]}
        need(frames is not None and len(frames) == 2 and frames[0] <= frames[1], "a video needs its first and last frame, such as frames=[0, 48]")
        need(frames[1] - frames[0] < MOST_VIDEO_FRAMES, f"a video can have at most {MOST_VIDEO_FRAMES} frames")
        fps = (await self.document(full))["fps"]
        with tempfile.TemporaryDirectory(prefix="krita-mcp-") as temp:
            for i, frame in enumerate(range(frames[0], frames[1] + 1)):
                im, _ = await self.render(full, area, layers, frame)
                await asyncio.to_thread(pic.flat(im).save, os.path.join(temp, f"{i:05d}.png"), compress_level=1)
            made = os.path.join(temp, "video" + os.path.splitext(target)[1].lower())
            await asyncio.to_thread(video.join, temp, made, fps)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            base, ending = os.path.splitext(target)
            if os.path.isfile(target):
                os.replace(target, f"{base}.previous{ending}")
            shutil.move(made, target)
        return {"path": path, "file": target, "frames": frames, "fps": fps}

    # ---- draw ----

    async def draw(self, doc: str, layer: str, strokes: list[dict[str, Any]], brush: dict[str, Any] | str | None = None,
                   replace: list[int] | Literal["all"] | None = None,
                   inside: list[list[float]] | str | None = None, frame: int = 0):
        """Paint strokes, filled shapes and images, in order, on one named section. All of the call appears, or nothing.

        draw(doc="study.kra", layer="left/edge", brush={"name": "c) Pencil-3 Large 4B", "size": 7, "color": "#2b2b2b"},
             strokes=[{"points": [[512, 340, 0.2], [548, 322, 0.6], [597, 331, 0.3]]},
                      {"path": "M 512 340 C 530 310, 570 310, 597 331", "pressure": [0.2, 0.6, 0.3]}])

        layer: the name of this group of strokes. "left/edge" is the layer edge in the folder left. Missing ones are created.
        brush: {"name", "size", "color", "opacity" (0 to 1), "erase"}. Find names with `brushes`. Without it, the last brush
          used on this layer is used again. A brush named without a size has the size it was
          made with. Any stroke can have its own brush, size, color, opacity or erase.
        strokes: each entry is one of these. Positions are document pixels, with [0, 0] at the top left.
          {"points": [[x, y, pressure, tilt_x, tilt_y, milliseconds], ...]}: a smooth line through the points. Only x and y are
            required; pressure is 0 to 1 (1 if left out). The same point twice makes a sharp corner. "straight": true for straight lines.
          {"path": "<SVG path>", "pressure": [...]}: an exact curve. Pressure is spread evenly along it, or placed with
            [position, pressure] pairs, position 0 to 1. "tilt" ([tilt_x, tilt_y] values) and "time" (milliseconds) work in the same way.
          {"points" or "path", "fill": "#d8d2c4", "soften": 12}: a filled closed shape. soften blurs its edge by that many pixels.
          {"copy": "left/edge", "strokes": [0, 1], "move": [600, 0], "scale": 1, "turn": 12, "mirror": "x"}: strokes that
            exist already, once more. It can have another brush, color or size.
          {"image": "images/leaf.png", "at": [900, 420] (its centre), "width": 300, "height", "turn", "mirror"}: a picture.
            Also: "crop": [x, y, width, height] or points; "clear": "#ffffff" makes a colour see-through; "mask": a picture, dark is kept;
            "corners": four points, for perspective; "adjust": {"brightness", "contrast", "saturation" (-1 to 1), "hue" (degrees),
            "blur" (pixels), "sharpen"}; "opacity"; "blend": "multiply".
          {"svg": "images/leaf.svg", "at", "width"}: every line in an SVG file becomes a stroke with the chosen brush.
          Watercolour, brush "w) Watercolour": the paint stays wet from stroke to stroke and from call to call. {"dry": true} dries it,
            {"wait": 100} lets the water run (a wash is half dry after about 150), {"tilt": [0, 8]} leans the paper so that paint runs
            down. "wet" is the water in the brush (0.1 dry brush, 1.2 usual, 3 a puddle), "pigment" the paint in it (0 clear water,
            0.8 usual). color is any colour, or a paint such as "ultramarine". A "fill" with this brush is a wash. erase lifts paint.
          Oil, brush "o) Oil": thick paint that stays wet. The call's brush, or any stroke, can also have "taper" (0 to 1: light pressure
            makes the stroke narrower), "round" (0 to 1: round ends instead of square ones), "load" (0.1 to 2, 0.35 is a dry brush), "length"
            (brush widths until the paint runs out), "mix" (0 to 1: takes wet paint along), "relief" (0 to 2: thickness), "bristles",
            "grain" (0 to 1: catches only on the threads of the canvas) and "colors": up to 3 more colours in the same stroke, as
            streaks. opacity below 1 is a thin film. A natural stroke: taper 0.8, round 1, pressure that rises and falls.
        replace: numbers of strokes to replace, such as [1], or "all". With strokes=[], they are only removed.
        inside: paint only inside a shape: points, the name of another layer, or a picture where dark means paint.
        frame: the animation frame.
        At most 500 strokes per call. For more, make several calls on the same layer, with replace only in the first. Returns the numbers of the new strokes, which never change, and the changed area."""
        full, layer = self.doc(doc), checks.layer(layer)
        need(strokes or replace, "strokes is empty. Only together with replace, to remove strokes, can it be empty")
        if isinstance(replace, list):
            replace = [checks.whole(n, 0, 10 ** 9, "a stroke number in replace") for n in replace]
        frame = checks.whole(frame, 0, checks.MOST_FRAME, "frame")
        whole_call = checks.paint({"brush": brush}, "the call's")
        if "brush" in whole_call:
            whole_call["name"] = whole_call.pop("brush")
        with tempfile.TemporaryDirectory(prefix="krita-mcp-") as temp:
            ready, left_out, plain = [], set(), []

            async def check_plain():
                """Strokes in a row are checked together in one thread: long lists must not hold up other calls,
                and a thread for each stroke took three times as long as the checks."""
                if plain:
                    batch = plain[:]
                    plain.clear()
                    ready.extend(await asyncio.to_thread(lambda: [checks.stroke(entry, where) for entry, where in batch]))

            for i, entry in enumerate(strokes):
                where = f"strokes[{i}]"
                try:
                    kind = checks.kind(entry, where)
                except ValueError:
                    await check_plain()             # a mistake in an earlier stroke is reported first
                    raise
                if kind not in ("copy", "image", "wait", "dry", "tilt", "svg"):
                    plain.append((entry, where))
                    continue
                await check_plain()
                if kind == "copy":
                    ready += await self.copied(full, entry, frame, where)
                elif kind == "image":
                    ready.append(await self.image(full, entry, where, os.path.join(temp, f"image-{i}.png")))
                elif kind in ("wait", "dry", "tilt"):
                    ready.append(checks.mark(entry, where))
                else:
                    ready += await self.svg(full, entry, "color" in whole_call, where, left_out)
            await check_plain()
            need(len(ready) <= checks.MOST_STROKES, f"this call has {len(ready)} strokes. The most is {checks.MOST_STROKES}. Split it into several calls on "
                 "the same layer, with replace only in the first one: the later calls add to it")
            if inside is not None:
                inside = await self.inside(full, inside, os.path.join(temp, "inside.png"))
            answer = await self.krita("draw", doc=full, layer=layer, strokes=ready, brush=whole_call or None, replace=replace,
                                      inside=inside, frame=frame)
        return {**answer, **({"left_out_of_svg": sorted(left_out)} if left_out else {})}

    async def copied(self, full, entry, frame, where):
        source = checks.layer(entry["copy"], f"{where} copy")
        checks.change(entry, where)
        found = (await self.krita("strokes", doc=full, layer=source, frame=frame))["strokes"]
        if entry.get("strokes") is not None:
            need(isinstance(entry["strokes"], list), f"{where} strokes must be a list of stroke numbers")
            by_n = {s["n"]: s for s in found}
            for n in entry["strokes"]:
                need(number(n) and n in by_n, f"{where}: {source!r} has no stroke {n!r}. It has: {', '.join(map(str, by_n)) or 'none'}")
            found = [by_n[n] for n in entry["strokes"]]
        need(found, f"{where}: {source!r} has no stored strokes to copy")
        shapes = [s for s in found if not st.is_mark(s)]
        need(shapes, f"{where}: there are no strokes among these")
        x, y, w, h = g.join([st.bounds(s) for s in shapes])
        matrix = g.change((x + w / 2, y + h / 2), entry.get("move"), entry.get("scale"), entry.get("turn"), entry.get("mirror"))
        other = checks.paint(entry, where)
        if "brush" in other:                            # the settings of an oil stroke belong to its brush
            found = [{k: v for k, v in s.items() if k not in (*checks.OIL, "colors")} for s in found]
        elif "color" in other:
            found = [{k: v for k, v in s.items() if k != "colors"} for s in found]
        # without its seed, a copy gets a grain of its own
        plain = [{k: v for k, v in s.items() if k not in (*checks.STORED, "seed")} for s in found]
        return [st.moved(s, matrix) if st.is_mark(s) else {**st.moved(s, matrix), **({k: v for k, v in other.items() if k == "opacity"} if "image" in s or "fill" in s else other)} for s in plain]

    async def image(self, full, entry, where, out):
        checks.image(entry, where)
        source = self.folder.full(entry["image"], checks.PICTURES, f"{where} image")
        mask = self.folder.full(entry["mask"], checks.PICTURES, f"{where} mask") if entry.get("mask") is not None else None
        about = await self.document(full)

        def work():
            im, matrix = pic.prepare(entry, pic.read(source, entry["image"]), pic.read(mask, entry["mask"]) if mask else None,
                                     (about["width"], about["height"]))
            im.save(out, compress_level=1)
            return matrix, list(im.size)
        matrix, pixels = await asyncio.to_thread(work)
        settings = {k: entry[k] for k in ("crop", "clear", "mask", "corners", "adjust") if entry.get(k) is not None}
        return {"image": source, "png": out, "matrix": matrix, "pixels": pixels, **settings,
                "opacity": 1 if entry.get("opacity") is None else entry["opacity"], "blend": entry.get("blend") or "normal"}

    async def svg(self, full, entry, has_color, where, left_out):
        """Lines become strokes. A shape that has a fill colour and no line becomes a fill."""
        checks.image({k: v for k, v in entry.items() if k in checks.PLACE}, where)
        paint = checks.paint(entry, where)
        source = self.folder.full(entry["svg"], [".svg"], f"{where} svg")
        need(os.path.getsize(source) < 20_000_000, f"{entry['svg']} is larger than 20 MB")
        about = await self.document(full)
        out, others = await asyncio.to_thread(svg_strokes, pathlib.Path(source).read_bytes(), entry, paint, has_color,
                                              (about["width"], about["height"]), where)
        left_out.update(others)
        return out

    async def inside(self, full, inside, out):
        about = await self.document(full)
        size = about["width"], about["height"]
        if isinstance(inside, list):
            mask = await asyncio.to_thread(pic.shape_mask, size, checks.points(inside, 3, "inside"))
        elif inside.lower().endswith(checks.PICTURES):
            path = self.folder.full(inside, checks.PICTURES, "inside")
            mask = await asyncio.to_thread(lambda: pic.grey(pic.read(path, inside), size))
        else:
            im, _ = await self.render(full, None, [checks.layer(inside, "inside")], None)
            mask = await asyncio.to_thread(pic.layer_mask, im)
        await asyncio.to_thread(mask.save, out)
        return out

    async def edit(self, doc: str, what: list[str] | str, group: str | None = None, move: list[float] | None = None,
                   scale: float | None = None, turn: float | None = None, mirror: Literal["x", "y"] | None = None,
                   corners: list[list[float]] | None = None, crop: list[Any] | None = None, mask: str | None = None,
                   adjust: dict[str, float] | None = None, opacity: float | None = None, blend: str | None = None):
        """Change what is already on the canvas: sections or folders, together, around their common centre.

        edit(doc="study.kra", what=["plant/leaf", "stem", "pot"], group="plant", scale=0.6, turn=8, move=[120, 0])
        what: names of sections or folders. group: also put them in a folder with this name.
        move [x, y] in pixels, scale (1 is no change), turn in degrees clockwise, mirror "x" (left and right) or "y".
        corners: fit them to four points instead: top left, top right, bottom right, bottom left.
        crop: keep only [x, y, width, height] or a shape of points, in document pixels. mask: a picture, dark is kept.
        adjust: {"brightness", "contrast", "saturation" (-1 to 1), "hue" (degrees), "blur" (pixels), "sharpen"}.
        opacity 0 to 1. blend: a blend mode such as "multiply".
        Strokes are painted again at their new place, so they stay sharp, and their brush size scales with them.
        One call is one step for `undo`. Returns the new area of each section."""
        full, what = self.doc(doc), checks.names(what, "what")
        change = {"move": move, "scale": scale, "turn": turn, "mirror": mirror}
        checks.change(change, "edit")
        moves = any(v is not None for v in change.values())
        need(not (corners and moves), "use either corners, or move, scale, turn and mirror")
        need(moves or any(v is not None for v in (group, corners, crop, mask, adjust, opacity, blend)), "say what to change, such as move=[120, 0]")
        group = checks.layer(group, "group") if group is not None else None
        corners = checks.corners(corners, "corners") if corners is not None else None
        adjust = checks.adjust(adjust, "edit") if adjust is not None else None
        opacity = checks.in_range(opacity, 0, 1, "opacity") if opacity is not None else None
        crop = checks.crop(crop, "crop") if crop is not None else None
        mask_path = self.folder.full(mask, checks.PICTURES, "mask") if mask is not None else None
        about = await self.krita("open", path=full)
        box = self.common_area(about["layers"], what)
        matrix = None
        if moves:
            need(box, "these sections are empty, so there is nothing to move")
            matrix = g.change((box[0] + box[2] / 2, box[1] + box[3] / 2), move, scale, turn, mirror)
        with tempfile.TemporaryDirectory(prefix="krita-mcp-") as temp:
            made = None
            if crop is not None or mask is not None:
                made = os.path.join(temp, "mask.png")
                await asyncio.to_thread(self.edit_mask, (about["width"], about["height"]), box, crop, mask_path, mask, made)
            return await self.krita("edit", doc=full, what=what, group=group, matrix=matrix, corners=corners, mask=made,
                                    adjust=adjust, opacity=opacity, blend=blend)

    @staticmethod
    def edit_mask(size, box, crop, mask_path, name, out):
        """One mask as large as the drawing. A mask picture of another size is laid over the area of the sections."""
        whole = pic.Image.new("L", size, 0)
        if crop is not None:
            if not isinstance(crop[0], list):
                x, y, w, h = crop
                crop = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
            whole = pic.shape_mask(size, crop)
        if mask_path:
            im = pic.read(mask_path, name)
            if im.size == size:
                over = pic.grey(im)
            else:
                need(box, "these sections are empty, so there is nothing to mask")
                over = pic.Image.new("L", size, 255)
                over.paste(pic.grey(im, (max(1, round(box[2])), max(1, round(box[3])))), (round(box[0]), round(box[1])))
            whole = pic.both(whole, over)
        whole.save(out)

    async def strokes(self, doc: str, layer: str, frame: int = 0):
        """Read the stored strokes of a section, to continue or change work, also work of another agent.

        strokes(doc="study.kra", layer="left/edge")
        Returns every stroke with its number n, brush, size, color and points or path. For a path, on_line lists points on it.
        An entry can be sent back to `draw`, for example changed and with replace=[n].
        in_sync false means that somebody changed the pixels by hand: single strokes cannot be replaced then, only added."""
        answer = await self.krita("strokes", doc=self.doc(doc), layer=checks.layer(layer), frame=checks.whole(frame, 0, checks.MOST_FRAME, "frame"))

        def work():
            for s in answer["strokes"]:
                if "path" in s:
                    line = g.Line(g.split(s["path"])[0])
                    s["on_line"] = [[round(v, 1) for v in line.point(line.length * i / 8)] for i in range(9)]
        await asyncio.to_thread(work)
        return answer

    async def undo(self, doc: str, layer: str, steps: int = 1):
        """Take back the last calls that changed this layer or folder. Other layers are not touched.

        undo(doc="study.kra", layer="left/edge")
        One call of `draw` or `edit` is one step. The last 20 are kept until Krita closes."""
        return await self.krita("undo", doc=self.doc(doc), layer=checks.layer(layer), steps=checks.whole(steps, 1, 20, "steps"))

    # ---- see ----

    async def view(self, doc: str, area: list[float] | None = None, layers: list[str] | None = None, frames: list[int] | None = None,
                   grid: float | None = None, beside: str | None = None, colors: list[list[float]] | None = None,
                   changes: bool = False, wait: bool = False):
        """Look at the drawing. Returns a picture, the area it shows and the scale. Look often, and correct what is wrong.

        view(doc="study.kra", area=[480, 280, 160, 120], grid=20)
        area: zoom in on [x, y, width, height] in document pixels. layers: show only these layers or folders.
        frames: animation frames to show side by side, such as [0, 12, 18].
        grid: numbered lines every so many document pixels, on this picture only. Use the numbers directly in `draw`.
        beside: a reference picture, such as "images/reference.png", next to the drawing. It is fitted to the size of the
          drawing, so both show the same place at the same scale, and the same grid.
        colors: points [x, y]; also returns the exact colour at each one.
        changes=True: what the user drew since you last looked, before and after.
        wait=True: wait until the user presses "Send to agent" in Krita, then return the note and the changes. It answers
          "nothing yet" after 45 seconds: call it again, until it says that you can stop."""
        full = self.doc(doc)
        spacing = checks.in_range(grid, 0.1, checks.FAR, "grid") if grid is not None else None
        if wait or changes:
            need(not any((area, layers, frames, beside, colors)), "changes and wait show the part that changed, so only grid can be added")
            return await self.changed(full, spacing, wait)
        area = checks.area(area) if area is not None else None
        layers = checks.names(layers, "layers") if layers is not None else None
        frames = [checks.whole(f, 0, checks.MOST_FRAME, "a frame") for f in frames] if frames else [None]
        need(len(frames) <= 24, "at most 24 frames fit in one picture")
        points = checks.points(colors, 1, "colors") if colors else []
        other = self.folder.full(beside, checks.PICTURES, "beside") if beside is not None else None
        about = await self.document(full)
        size = about["width"], about["height"]
        if area:                                                    # only what is inside the drawing
            x, y = max(0, math.floor(area[0])), max(0, math.floor(area[1]))
            w, h = min(size[0], math.ceil(area[0] + area[2])) - x, min(size[1], math.ceil(area[1] + area[3])) - y
            need(w > 0 and h > 0, f"area lies outside the drawing, which is {size[0]} x {size[1]} pixels")
            area = [x, y, w, h]
        w, h = area[2:] if area else size
        columns, scale = pic.layout(w, h, len(frames) + bool(other), bool(spacing))
        panels, titles = [], []
        for frame in frames:
            im, shown = await self.render(full, area, layers, frame, max(1, math.floor(max(w, h) * min(1, scale) + 1e-6)))
            if max(im.size) < 800:                                  # zoom in, up to 8 times
                k = min(scale, 8, 1000 / max(shown[2:]))
                im = pic.scaled(im, (shown[2] * k, shown[3] * k)) if k > 1 else im
            panels.append(im)
            titles.append("drawing" if frame is None else f"frame {frame}")
        answer = {"area": shown, "scale": round(panels[0].width / shown[2], 4)}
        if other:
            reference = await asyncio.to_thread(pic.read, other, beside)
            im, k = pic.reference(reference, size, shown, panels[0].size)
            panels.append(im)
            titles.append(beside)
            answer["beside_scale"] = round(k, 4)
        if spacing:
            panels = [await asyncio.to_thread(pic.with_grid, im, shown, spacing) for im in panels]
        if points:
            answer["colors"] = await self.colors(full, points, layers, frames[0], size)
        return answer, [await asyncio.to_thread(pic.together, panels, titles, columns)]

    async def colors(self, full, points, layers, frame, size):
        """Colours are read from pixels that were not scaled."""
        on = [p for p in points if 0 <= p[0] < size[0] and 0 <= p[1] < size[1]]
        if not on:
            return [{"at": p, "color": None, "why": "outside the drawing"} for p in points]
        x, y = min(math.floor(p[0]) for p in on), min(math.floor(p[1]) for p in on)
        area = [x, y, max(math.floor(p[0]) for p in on) + 1 - x, max(math.floor(p[1]) for p in on) + 1 - y]
        im, shown = await self.render(full, area, layers, frame)
        return pic.colors_at(im, shown, points)

    async def changed(self, full, spacing, wait):
        if wait:
            found = await self.watch(full).take(self.wait_seconds)
            if found["event"] == "nothing yet":
                return {"event": "nothing yet", "next": "The user is still drawing. Call view(wait=True) again."}
            if found["event"] != "sent":
                return {"event": "still drawing", "next": "The user is still drawing, you can stop. The message is kept for your next view(wait=True)."}
        else:
            found = await self.krita("changes", doc=full)
        answer = {k: found[k] for k in ("event", "note", "changed", "area") if k in found}
        if not found.get("changed") and not found.get("area"):
            return {**answer, "changed": [], "next": "The user changed nothing since you last looked."}
        if not (found.get("before") and found.get("after")):
            return answer
        before, after = found["before"], found["after"]
        both = [im if not isinstance(im, str) else await asyncio.to_thread(self.take_picture, im) for im in (before, after)]
        if spacing:
            both = [pic.with_grid(im, found["area"], spacing) for im in both]
        columns, _ = pic.layout(*both[1].size, 2)
        return answer, [pic.together(both, ["before", "after"], columns)]

    # ---- brushes ----

    async def brushes(self, search: str | None = None, name: str | None = None):
        """Find a brush, or read about one.

        brushes(search="pencil") returns the matching names with their engine. Without arguments it lists all of them.
        brushes(name="c) Pencil-3 Large 4B") returns its card, if there is one, and every setting with its value."""
        need(search is None or name is None, "use search to find brushes, or name to read about one, not both")
        if name is None:
            answer = await self.krita("brushes", search=search)
            if search and not answer["brushes"]:
                every = [b["name"] if isinstance(b, dict) else b for b in (await self.krita("brushes"))["brushes"]]
                words = [n for n in every if any(w in n.lower() for w in search.lower().split())][:20]
                hint = f" Some of the words are in: {', '.join(words)}." if words else checks.closest(search, every)
                raise ValueError(f"no brush matches {search!r}.{hint} Without search, brushes lists all of them")
            return answer
        answer = await self.krita("brushes", name=name)
        text, pictures = brush_card(name)
        return {**({"card": text} if text else {}), **answer}, pictures

    async def make_brush(self, name: str, base: str, tip: list[str] | str | None = None, tip_is: Literal["ink", "height"] | None = None,
                         texture: str | None = None, settings: dict[str, Any] | None = None):
        """Make a new brush from an existing one, or a new version of a brush that you made. Use it in `draw` by its name.

        make_brush(name="tree bark", base="c) Pencil-3 Large 4B", tip=["images/bark-1.png", "images/bark-2.png"], tip_is="ink",
                   texture="images/grain.png", settings={"spacing": 0.3, "size_by_pressure": "0,0.3; 1,1", "tip_order": "random"})
        base: any brush. It decides the engine, and so which settings exist.
        tip: the shape that is stamped along the stroke, one picture or several versions of the same mark. It needs tip_is:
          "ink": dark parts paint and white does not. "height": for thick paint; black does not paint, and white is the highest ridge.
        texture: the paper or grain that shows through; dark means paint. Its edges are blended so that it repeats without a seam.
        settings: such as size, spacing, opacity, scatter, blend, texture_scale, texture_strength, tip_order (random, in turn, pressure, direction),
          relief, over_thick (add, replace), bristles, paint_load, soak, mix_with. A setting can follow the stroke, as in
          size_by_pressure, opacity_by_distance, angle_by_direction, size_by_random, with a curve "input,output; input,output"
          from 0 to 1. All others keep Krita's own names, which brushes(name=...) lists.
        Returns a test sheet, the settings that differ from the base, the settings that have no effect,
          and a warning if a test stroke left almost nothing."""
        need(name.strip(), "the new brush needs a name")
        need(base.strip(), "base must be the name of an existing brush")
        tips = [tip] if isinstance(tip, str) else tip
        need(tips is None or tips, "tip is an empty list")
        need(tips is None or tip_is, "say what the tip picture means with tip_is. \"ink\": dark parts paint and white does not, as in an "
             "ordinary tip. \"height\": the picture is a height map for thick paint, where black does not paint and white is the highest ridge")
        need(tips is not None or tip_is is None, "tip_is says what the tip picture means, so it needs a tip")
        settings = checks.settings(settings) if settings is not None else None
        files = [self.folder.full(t, checks.PICTURES, "tip") for t in tips or []]
        grain = self.folder.full(texture, checks.PICTURES, "texture") if texture is not None else None
        with tempfile.TemporaryDirectory(prefix="krita-mcp-") as temp:
            made = [os.path.join(temp, f"tip-{i}.png") for i in range(len(files))]

            def work():
                for path, shown, out in zip(files, tips or [], made):
                    pic.tip(pic.read(path, shown), tip_is).save(out)
                if grain:
                    pic.texture(pic.read(grain, texture)).save(os.path.join(temp, "texture.png"))
            await asyncio.to_thread(work)
            answer = await self.krita("make_brush", name=name, base=base, tip=made or None, tip_is=tip_is,
                                      texture=os.path.join(temp, "texture.png") if grain else None, settings=settings)
        sheet = answer.pop("png", None)
        return answer, [await asyncio.to_thread(self.take_picture, sheet)] if sheet else []

    # ---- animate ----

    async def animate(self, doc: str, parts: list[dict[str, Any]], poses: list[dict[str, Any]], swaps: list[dict[str, Any]] = []):
        """Turn a drawing into frames by moving its strokes. They are painted again for each frame, so lines stay sharp.

        animate(doc="study.kra",
                parts=[{"name": "arm", "layers": ["left"], "pivot": [520, 600], "bend": [[520, 600], [560, 380]]},
                       {"name": "hand", "layers": ["hand"], "pivot": [560, 380], "parent": "arm"}],
                poses=[{"part": "arm", "at": 12, "turn": 15, "take": 6}, {"part": "arm", "at": 30, "turn": 0, "take": 8}],
                swaps=[{"show": "mouth/open", "instead_of": "mouth/closed", "at": 20, "for": 4}])
        parts: layers or folders that move together around a pivot. parent: follow another part. bend: the movement grows from
          the first point to the second, so the part bends instead of turning stiffly.
        poses: where a part ends up, always measured from the drawing as first drawn: turn (degrees clockwise), move [x, y],
          scale. It starts at frame `at` and takes `take` frames, with a gentle start and end. Without take it jumps.
        swaps: show one layer in place of another for some frames.
        Calling it again replaces the frames it made before and keeps those drawn by hand. Each frame is one step, so if
        it fails, the answer says which frames are done. Returns a strip of the new frames. For frame by frame drawing, use draw(frame=...)."""
        full = self.doc(doc)
        checks.movement(parts, poses, swaps)
        layers = (await self.krita("open", path=full))["layers"]
        parts = [{**p, "layers": self.sections(layers, p["layers"])} for p in parts]
        for s in swaps:
            for key in ("show", "instead_of"):
                need(self.sections(layers, [s[key]]) == [s[key]], f"swaps can only show one layer, but {s[key]!r} is a folder")
        plan = movement.plan(parts, poses, swaps)
        need(plan, "nothing moves: every pose is the same as the drawing")
        need(len(plan) <= 5000, f"this needs {len(plan)} drawings, and the most is 5000. Use fewer layers or frames")
        drawn = {}
        for name in dict.fromkeys(layer for _, layer, _ in plan):
            drawn[name] = (await self.krita("strokes", doc=full, layer=name, frame=0))["strokes"]
            moves = any(place and place.key() != movement.Place({"pivot": (0, 0)}, [], 0).key() for _, layer, place in plan if layer == name)
            need(drawn[name] or not moves, f"{name!r} has no stored strokes, so it cannot be moved. Only sections made with draw can")
            await self.krita("frame", doc=full, layer=name, action="remove")      # what animate made before
        done = []
        # frame 0 comes last, because a layer without stored strokes is copied from it
        for frame, name, place in sorted(plan, key=lambda p: p[0] == 0):
            try:
                if place is None:
                    await self.krita("frame", doc=full, layer=name, frame=frame, action="blank")
                elif drawn[name]:
                    moved = await asyncio.to_thread(lambda: [place.stroke(s) for s in drawn[name]])
                    await self.krita("frame", doc=full, layer=name, frame=frame, action="add", strokes=moved)
                else:
                    await self.krita("frame", doc=full, layer=name, frame=frame, action="copy")
            except KritaError as err:
                frames = sorted(set(done))
                raise KritaError(f"Frame {frame} of {name!r} failed: {err} Frames that are done: {frames or 'none'}.", err.closest) from None
            done.append(frame)
        frames = sorted(set(done))
        few = frames if len(frames) <= 12 else [frames[round(i * (len(frames) - 1) / 11)] for i in range(12)]
        _, strip = await self.view(doc, frames=few)
        return {"frames": frames, "shown": few}, strip

    # ---- organise ----

    async def krita_tool(self, doc: str, calls: list[dict[str, Any]]):
        """Call functions of Krita itself, for what the other tools do not do: layer order, opacity, blend mode, masks,
        selections, filters, vector shapes, text, sound, and placing a reference picture.

        krita(doc="study.kra", calls=[{"on": "layer:left/shade", "do": "setBlendingMode", "args": ["multiply"]},
                                      {"on": "layer:left/shade", "do": "setOpacity", "args": [180]}])
        A reference on its own layer: {"on": "doc", "do": "createFileLayer", "args": ["reference", "images/sketch.png", "None"]}
          and then {"on": "layer:/", "do": "addChildNode", "args": ["$0", null]}.
        on: "doc", "krita" (makes a filter, settings or a selection), "layer:<name>" ("layer:/" is the whole drawing), or "$0" for the result of the first call, "$1" for the second.
        Only listed functions are allowed: the skill page krita-methods.md has them. A refusal names the closest ones.
        File names start from the drawing folder. Returns each result."""
        need(isinstance(calls, list) and calls, "calls must be a list of {\"on\": ..., \"do\": ..., \"args\": [...]}")
        for i, call in enumerate(calls):
            where = f"calls[{i}]"
            checks.known(call, ("on", "do", "args"), where)
            need(isinstance(call.get("on"), str) and re.match(r"doc$|krita$|layer:.|\$\d+$", call["on"]), f"{where}: on must be \"doc\", \"krita\", \"layer:<name>\" or \"$0\"")
            need(isinstance(call.get("do"), str), f"{where}: do must be the name of a function")
            need(isinstance(call.get("args", []), list), f"{where}: args must be a list")
            for text in texts(call.get("args", [])):
                self.not_outside(text)
        return await self.krita("krita", doc=self.doc(doc), calls=calls)

    def not_outside(self, text):
        """The plugin checks file names too. This catches the plain cases before they leave the server."""
        if len(text) < 1024 and "\n" not in text and "\0" not in text and (os.path.isabs(text) or ".." in text.split("/")):
            path = os.path.realpath(os.path.join(self.folder.root, text))
            need(path.startswith(self.folder.root + os.sep), f"{text} is outside the drawing folder. Only files inside it can be used")

    # ---- helpers ----

    async def krita(self, tool, **args):
        mine = state.get(None)
        return await self.link.call(tool, args, on_state=(lambda s: mine.update(state=s)) if mine is not None else lambda s: None)

    def doc(self, name):
        path = self.folder.full(name, [""], "doc", must_exist=False)
        if not os.path.exists(path):
            raise ValueError(f"there is no drawing {name}.{checks.closest(self.folder.short(path), self.folder.files(KRA))} `open` creates one")
        self.use(path)
        return path

    def use(self, path):
        if path not in self.used:
            self.used.append(path)

    def named(self, about):
        """What Krita says about a drawing, with the file name as the agent writes it."""
        return {**{k: v for k, v in about.items() if k != "path"}, "doc": self.folder.short(os.path.realpath(about["doc"]))}

    async def document(self, full):
        docs = (await self.krita("documents"))["docs"]
        for d in docs:
            if os.path.realpath(d["doc"]) == full:
                return d
        names = ", ".join(self.folder.short(os.path.realpath(d["doc"])) for d in docs)
        raise ValueError(f"{self.folder.short(full)} is not open in Krita. Call open first. Open now: {names or 'nothing'}")

    async def render(self, full, area, layers, frame, max_side=None):
        """A picture without any grid, and the area it shows."""
        done = await self.krita("render", doc=full, area=area, layers=layers, frame=frame, max_side=max_side)
        return await asyncio.to_thread(self.take_picture, done["png"]), done["area"]

    def take_picture(self, path):
        """Read a picture that the plugin made for us, and delete it."""
        with pic.Image.open(path) as im:
            im = im.convert("RGBA")
        if not os.path.realpath(path).startswith(self.folder.root + os.sep):
            os.unlink(path)
        return im

    @staticmethod
    def sections(layers, names):
        """The painted layers that these names mean. A folder means everything in it."""
        every = [l["name"].strip("/") for l in layers]
        out = []
        for name in names:
            need(name in every, f"there is no section named {name!r}.{checks.closest(name, every)}")
            folder = [n for n in every if n.startswith(name + "/")]
            types = {l["name"].strip("/"): l.get("type") or "" for l in layers}
            found = [n for n in folder if types[n] != "grouplayer" and not types[n].endswith("mask")]
            out += found if types[name] == "grouplayer" else [name]
        return list(dict.fromkeys(out))

    def common_area(self, layers, names):
        areas = {l["name"].strip("/"): l.get("area") for l in layers}
        boxes = [areas[n] for n in self.sections(layers, names) if areas[n] and areas[n][2] > 0 and areas[n][3] > 0]
        return g.join(boxes) if boxes else None


class Watch:
    """The wait for "Send to agent" in one drawing.

    The message stays here until a `view(wait=True)` really takes it, so it is not lost when a program stops waiting.
    When a client has subscribed to the drawing, the wait goes on in the background.
    """

    def __init__(self, tools, full):
        self.tools, self.full = tools, full
        self.subscribed, self.message, self.asking, self.began = False, None, None, None

    def start(self):
        if self.message is None and (self.asking is None or self.asking.done()):
            self.asking = asyncio.create_task(self.ask())
            self.asking.add_done_callback(lambda t: t.cancelled() or t.exception())    # nobody may be there to hear it

    async def ask(self):
        while True:
            try:
                found = await self.tools.link.call("wait", {"doc": self.full, "seconds": self.tools.wait_seconds}, may_open=not self.subscribed)
            except KritaError:                  # Krita is closed, or the drawing is
                if not self.subscribed:
                    raise
                await asyncio.sleep(5)
                continue
            if found["event"] == "sent":
                for key in ("before", "after"):
                    if found.get(key):
                        found[key] = await asyncio.to_thread(self.tools.take_picture, found[key])
                self.message = found
                await self.tools.on_message(self.full)
                return found
            if not self.subscribed:
                return found

    async def take(self, seconds):
        end = time.monotonic() + seconds
        self.began = self.began or time.monotonic()
        stop = False                            # the plugin says when ten minutes have passed; so does this server
        while self.message is None and not stop and (left := end - time.monotonic()) > 0:
            self.start()                        # an earlier wait may still be open, and then this one joins it
            await asyncio.wait([self.asking], timeout=left)
            stop = self.asking.done() and self.asking.result()["event"] == "still drawing"
        if self.message is None:
            if not stop and time.monotonic() - self.began < STILL_DRAWING:
                return {"event": "nothing yet"}
            self.began = None
            return {"event": "still drawing"}
        found, self.message, self.began = self.message, None, None
        if self.subscribed:
            self.start()
        return found


def svg_strokes(data, entry, paint, has_color, document, where):
    """The strokes and fills of an SVG file at their place in the document, and what could not become one."""
    file = g.svg_file(data)
    need(len(file["shapes"]) <= checks.MOST_STROKES, f"{where}: the SVG has {len(file['shapes'])} shapes. The most in one call is {checks.MOST_STROKES}")
    x, y, w, h = file["box"]
    width, height = entry.get("width"), entry.get("height")
    need(w > 0 or not width, f"{where}: the SVG has no width")
    need(h > 0 or not height, f"{where}: the SVG has no height")
    kx = width / w if width else height / h if height else 1
    ky = height / h if height else kx
    at = entry.get("at") or [document[0] / 2, document[1] / 2]
    place = g.multiply(g.change((0, 0), move=at, turn=entry.get("turn"), mirror=entry.get("mirror")),
                       [kx, 0, 0, ky, -kx * (x + w / 2), -ky * (y + h / 2)])
    out = []
    for shape in file["shapes"]:
        if shape["fill"] == "none" and shape["stroke"] == "none":
            continue                                                # invisible
        path, fill, line = g.transform(shape["path"], place), svg_color(shape["fill"]), svg_color(shape["stroke"])
        need(len(path) <= checks.MOST_POINTS, f"{where}: a shape in the SVG has {len(path)} pieces. The most is {checks.MOST_POINTS}")
        if fill:
            area = {"path": path, "fill": fill, "soften": 0, **({"opacity": paint["opacity"]} if "opacity" in paint else {})}
            if st.contours(area):
                out.append(area)
            if not line:
                continue
        color = {"color": line} if line and not has_color else {}
        out += [{**color, "path": part, **paint} for part in g.split(path)]
    return out, file["left_out"]


def svg_color(text):
    """A plain colour of an SVG file, or None for no colour, a gradient or a colour that is not given."""
    try:
        return pic.color(text) if text else None
    except ValueError:
        return None


def texts(value):
    """Every text inside lists and objects."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, tuple, dict)):
        for v in value.values() if isinstance(value, dict) else value:
            yield from texts(v)


def brush_card(name):
    """The text and pictures of a brush card in the skill: a page under brushes/ that begins with the name of the brush."""
    for page in sorted((SKILL / "brushes").glob("*/*.md")):
        text = page.read_text(encoding="utf-8")
        head = [line.strip("#* \t") for line in text.splitlines() if line.strip()][:1]
        if head == [name]:
            links = [(page.parent / link).resolve() for link in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", text)]
            return text, [pic.read(p, p.name) for p in links if p.is_file() and p.is_relative_to(SKILL)]
    return None, []
