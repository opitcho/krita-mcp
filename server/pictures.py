# SPDX-License-Identifier: MIT
"""Everything the server does to pictures, with Pillow: grids, comparisons, colours, and image edits.

Positions on the canvas are always document pixels. An area is [x, y, width, height].
"""
import io
import math

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

from common import geometry as g

MAX_VIEW = 1568              # longest side of a picture given to the agent
MAX_IMAGE = 8192             # longest side of an image that is brought in
MARGIN = (38, 16)            # room for the grid numbers, left and top
GAP, TITLE = 10, 18
Image.MAX_IMAGE_PIXELS = MAX_IMAGE * MAX_IMAGE


# --- read and write ---------------------------------------------------------------------------

def read(path, name=None):
    """A PNG, JPEG or WebP as RGBA, upright."""
    name = name or path
    try:
        with Image.open(path, formats=("PNG", "JPEG", "WEBP")) as im:
            if max(im.size) > MAX_IMAGE:
                raise ValueError(f"{name} is {im.width} x {im.height} pixels. The most is {MAX_IMAGE} on a side")
            return ImageOps.exif_transpose(im).convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError(f"{name} is not a PNG, JPEG or WebP picture that can be read") from None


def flat(im, paper="#ffffff"):
    """The picture on white paper, without transparency."""
    if im.mode != "RGBA":
        return im.convert("RGB")
    return Image.alpha_composite(Image.new("RGBA", im.size, paper), im).convert("RGB")


def encode(im):
    """Bytes and format for the agent. A very large PNG becomes a JPEG."""
    im, out = flat(im), io.BytesIO()
    im.save(out, "PNG")
    if out.tell() < 2_000_000:
        return out.getvalue(), "png"
    out = io.BytesIO()
    im.save(out, "JPEG", quality=92, subsampling=0)
    return out.getvalue(), "jpeg"


def color(text):
    """Any usual way to write a colour, as #rrggbb."""
    try:
        return "#%02x%02x%02x" % ImageColor.getrgb(str(text))[:3]
    except ValueError:
        raise ValueError(f"{text!r} is not a colour. Write it as #rrggbb, such as #2b2b2b") from None


# --- what the agent sees ----------------------------------------------------------------------

def _font(size=11):
    return ImageFont.load_default(size)


def with_grid(im, area, spacing):
    """Numbered lines every `spacing` document pixels. `im` shows `area` and is already scaled.

    The numbers stand in a margin, so they hide nothing.
    """
    x0, y0, w, h = area
    sx, sy = im.width / w, im.height / h
    if spacing * min(sx, sy) < 5:
        raise ValueError(f"grid={spacing} is too fine for this view. Use {_round_up(5 / min(sx, sy))} or more, or a smaller area")
    left, top = MARGIN
    out = Image.new("RGB", (im.width + left, im.height + top), "#ffffff")
    lines = Image.new("RGBA", im.size, (0, 0, 0, 0))
    pen, text = ImageDraw.Draw(lines), ImageDraw.Draw(out)
    for start, length, scale, across in ((x0, w, sx, True), (y0, h, sy, False)):
        every = max(1, math.ceil((34 if across else 14) / (spacing * scale)))      # numbers must not touch
        for i in range(math.ceil(start / spacing - 1e-9), math.floor((start + length) / spacing + 1e-9) + 1):
            value, at = i * spacing, round((i * spacing - start) * scale)
            last = (im.width if across else im.height) - 1
            at = min(at, last)
            strong = i % every == 0
            ink = (230, 0, 110, 150 if strong else 70)
            pen.line([(at, 0), (at, im.height)] if across else [(0, at), (im.width, at)], fill=ink)
            if strong:
                label = f"{value:g}"
                if across:
                    text.text((left + at, 2), label, "#b00050", _font(), anchor="la" if at < 12 else "ra" if at > last - 12 else "ma")
                else:
                    text.text((left - 4, top + at), label, "#b00050", _font(), anchor="rb" if at > last - 6 else "rm")
    out.paste(flat(Image.alpha_composite(im.convert("RGBA"), lines)), (left, top))
    return out


def _round_up(v):
    for n in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if n >= v:
            return n
    return math.ceil(v)


def layout(width, height, count, grid=False, most=MAX_VIEW):
    """How to show `count` equal pictures together: (columns, largest scale at which they all fit)."""
    left, top = MARGIN if grid else (0, 0)
    best = (1, 0)
    for columns in range(1, count + 1):
        rows = math.ceil(count / columns)
        title = TITLE if count > 1 else 0
        scale = min(((most - GAP * (columns - 1)) / columns - left) / width, ((most - GAP * (rows - 1)) / rows - top - title) / height)
        if scale > best[1] * 1.0001:
            best = (columns, scale)
    return best


def together(pictures, titles, columns):
    """Pictures side by side in rows, each under its title."""
    if len(pictures) == 1:
        return flat(pictures[0])
    w, h = max(p.width for p in pictures), max(p.height for p in pictures) + TITLE
    rows = math.ceil(len(pictures) / columns)
    out = Image.new("RGB", (columns * (w + GAP) - GAP, rows * (h + GAP) - GAP), "#d0d0d0")
    pen = ImageDraw.Draw(out)
    for i, (p, title) in enumerate(zip(pictures, titles)):
        x, y = i % columns * (w + GAP), i // columns * (h + GAP)
        pen.text((x + 4, y + 3), title, "#202020", _font(12))
        out.paste(flat(p), (x, y + TITLE))
    return out


def scaled(im, size):
    size = max(1, round(size[0])), max(1, round(size[1]))
    if im.size == size:
        return im
    larger = size[0] > im.width
    return im.convert("RGBa").resize(size, Image.Resampling.BICUBIC if larger else Image.Resampling.LANCZOS).convert("RGBA")


def reference(im, document, area, size):
    """The part of a reference picture that belongs to `area`, at the size of the view.

    The reference is fitted inside the document, in the middle, and keeps its proportions.
    """
    k = min(document[0] / im.width, document[1] / im.height)
    left, top = (document[0] - im.width * k) / 2, (document[1] - im.height * k) / 2
    x, y, w, h = area
    sx, sy = size[0] / w, size[1] / h
    box = ((x - left) / k, (y - top) / k, (x + w - left) / k, (y + h - top) / k)
    # cut only what is inside the picture, then paste it at its place
    inside = max(0, box[0]), max(0, box[1]), min(im.width, box[2]), min(im.height, box[3])
    out = Image.new("RGBA", size, "#d0d0d0")
    if inside[2] - inside[0] < 1e-6 or inside[3] - inside[1] < 1e-6:
        return out, k
    part = max(1, round((inside[2] - inside[0]) * k * sx)), max(1, round((inside[3] - inside[1]) * k * sy))
    small = im.convert("RGBa").resize(part, Image.Resampling.LANCZOS, box=inside).convert("RGBA")
    out.paste(flat(small), (round((inside[0] - box[0]) * k * sx), round((inside[1] - box[1]) * k * sy)))
    return out, k


def colors_at(im, area, points):
    """The exact colour at each point. `im` shows `area` without any scaling."""
    im, out = im.convert("RGBA"), []
    for x, y in points:
        i, j = math.floor(x) - round(area[0]), math.floor(y) - round(area[1])
        if not (0 <= i < im.width and 0 <= j < im.height):
            out.append({"at": [x, y], "color": None, "why": "outside the drawing"})
            continue
        r, gr, b, a = im.getpixel((i, j))
        spot = {"at": [x, y], "color": "#%02x%02x%02x" % (r, gr, b) if a else None}
        if a < 255:
            spot["opacity"] = round(a / 255, 3)
        out.append(spot)
    return out


# --- shapes and masks: dark means paint -------------------------------------------------------

def shape_mask(size, points):
    """A greyscale picture that is dark inside the polygon, with smooth edges."""
    x, y, w, h = g.bounds([["M", *points[0]]] + [["L", *p] for p in points[1:]])
    x0, y0 = max(0, math.floor(x)), max(0, math.floor(y))
    x1, y1 = min(size[0], math.ceil(x + w)), min(size[1], math.ceil(y + h))
    if x1 <= x0 or y1 <= y0:
        raise ValueError("the shape lies completely outside")
    k = 4 if (x1 - x0) * (y1 - y0) < 4_000_000 else 1
    small = Image.new("L", ((x1 - x0) * k, (y1 - y0) * k), 255)
    ImageDraw.Draw(small).polygon([((px - x0) * k, (py - y0) * k) for px, py in points], fill=0)
    out = Image.new("L", size, 255)
    out.paste(small.reduce(k) if k > 1 else small, (x0, y0))
    return out


def grey(im, size=None):
    """A mask as greyscale on white, so that see-through parts do not paint."""
    im = flat(im).convert("L")
    return im if size is None or im.size == tuple(size) else im.resize(size, Image.Resampling.BILINEAR)


def layer_mask(im):
    """Dark where a layer has paint."""
    return ImageChops.invert(im.convert("RGBA").getchannel("A"))


def both(a, b):
    """Paint only where both masks allow it."""
    return ImageChops.lighter(a, b)


# --- the edits of an image, in the order of plan.md -------------------------------------------

def _keep(im, alpha):
    """Multiply the opacity of a picture with a greyscale picture."""
    im = im.copy()
    im.putalpha(ImageChops.multiply(im.getchannel("A"), alpha))
    return im


def crop(im, how):
    """[x, y, width, height], or a list of points to cut out a shape."""
    if isinstance(how[0], (list, tuple)):
        x, y, w, h = g.bounds([["M", *how[0]]] + [["L", *p] for p in how[1:]])
        im = _keep(im, ImageChops.invert(shape_mask(im.size, how)))
    else:
        x, y, w, h = how
    box = max(0, math.floor(x)), max(0, math.floor(y)), min(im.width, math.ceil(x + w)), min(im.height, math.ceil(y + h))
    if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError(f"crop lies outside the image, which is {im.width} x {im.height} pixels")
    return im.crop(box), box


def clear(im, paper):
    """Make one colour see-through. Colours close to it fade, so edges stay soft."""
    apart = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, color(paper))).split()
    far = ImageChops.lighter(ImageChops.lighter(apart[0], apart[1]), apart[2])
    return _keep(im, far.point([min(255, max(0, round((d - 12) * 255 / 48))) for d in range(256)]))


ADJUST = ("brightness", "contrast", "saturation", "hue", "blur", "sharpen")


def adjust(im, how, scale=(1, 1)):
    """Colour changes from -1 to 1 where 0 is no change, hue in degrees, blur in document pixels.

    `scale` is how much the picture will be enlarged later, so that the blur has the right width.
    """
    alpha = im.getchannel("A")
    rgb = im.convert("RGB")
    for key, tool in (("brightness", ImageEnhance.Brightness), ("contrast", ImageEnhance.Contrast), ("saturation", ImageEnhance.Color)):
        if how.get(key):
            rgb = tool(rgb).enhance(1 + how[key])
    if how.get("hue"):
        h, s, v = rgb.convert("HSV").split()
        shift = round(how["hue"] / 360 * 256)
        rgb = Image.merge("HSV", (h.point([(i + shift) % 256 for i in range(256)]), s, v)).convert("RGB")
    im = rgb.convert("RGBA")
    im.putalpha(alpha)
    if how.get("blur"):
        im = im.convert("RGBa").filter(ImageFilter.GaussianBlur((how["blur"] / scale[0], how["blur"] / scale[1]))).convert("RGBA")
    if how.get("sharpen"):
        alpha = im.getchannel("A")
        im = im.convert("RGB").filter(ImageFilter.UnsharpMask(2, round(how["sharpen"] * 150), 0)).convert("RGBA")
        im.putalpha(alpha)
    return im


def in_corners(im, corners):
    """The picture in perspective. Returns it with the position of its top left corner."""
    x, y, w, h = g.bounds([["M", *corners[0]]] + [["L", *p] for p in corners[1:]])
    x0, y0 = math.floor(x), math.floor(y)
    size = math.ceil(x + w) - x0, math.ceil(y + h) - y0
    if max(size) > MAX_IMAGE:
        raise ValueError(f"the four corners are too far apart. The most is {MAX_IMAGE} pixels")
    a, b, c, d = corners
    wide, high = max(math.dist(a, b), math.dist(d, c)), max(math.dist(a, d), math.dist(b, c))
    if im.width > wide * 1.5 or im.height > high * 1.5:         # shrink first, or fine detail turns into noise
        im = scaled(im, (min(im.width, max(1, wide)), min(im.height, max(1, high))))
    m = g.quad_matrix([0, 0, *im.size], [(p[0] - x0, p[1] - y0) for p in corners])
    (a, b, c), (d, e, f), (p, q, r) = m
    # Pillow asks where each new pixel comes from, so it needs the inverse
    inv = [e * r - f * q, c * q - b * r, b * f - c * e, f * p - d * r, a * r - c * p, c * d - a * f, d * q - e * p, b * p - a * q, a * e - b * d]
    inv = [v / inv[8] for v in inv[:8]]
    out = im.convert("RGBa").transform(size, Image.Transform.PERSPECTIVE, inv, Image.Resampling.BICUBIC)
    return out.convert("RGBA"), (x0, y0)


def prepare(entry, original, mask, document):
    """Do the edits of one `{"image": ...}` entry. Returns the new picture and the matrix that places it."""
    im, size = original, original.size
    box = (0, 0, *size)
    if entry.get("crop"):
        im, box = crop(im, entry["crop"])
    if entry.get("clear"):
        im = clear(im, entry["clear"])
    if mask is not None:                    # a mask of the whole image is cropped with it
        cut = grey(mask).crop(box) if mask.size == size else grey(mask, im.size)
        im = _keep(im, ImageChops.invert(cut))
    how = entry.get("adjust") or {}
    if entry.get("corners"):
        if entry.get("turn"):
            im = im.convert("RGBa").rotate(-entry["turn"], Image.Resampling.BICUBIC, expand=True).convert("RGBA")
        if entry.get("mirror"):
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT if entry["mirror"] == "x" else Image.Transpose.FLIP_TOP_BOTTOM)
        im, (x, y) = in_corners(im, entry["corners"])
        return adjust(im, how), [1, 0, 0, 1, x, y]
    width, height = entry.get("width"), entry.get("height")
    kx = width / im.width if width else height / im.height if height else 1
    ky = height / im.height if height else kx
    at = entry.get("at") or [document[0] / 2, document[1] / 2]
    place = g.change((0, 0), move=at, turn=entry.get("turn"), mirror=entry.get("mirror"))
    matrix = g.multiply(place, [kx, 0, 0, ky, -kx * im.width / 2, -ky * im.height / 2])
    return adjust(im, how, (kx, ky)), matrix


# --- pictures for brushes ---------------------------------------------------------------------

MAX_TIP, MAX_TEXTURE = 1024, 2048


def _at_most(im, side):
    k = side / max(im.size)
    return im if k >= 1 else im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.LANCZOS)


def tip(im, kind):
    """A tip picture, ready for Krita. The two kinds of picture mean opposite things.

    "ink": greyscale; dark paints, white and see-through parts do not.
    "height": black and see-through parts do not paint, and white is the highest ridge. The height stays as
    lightness. How well the paint covers is written as opacity: furrows cover less than ridges, so that a
    brush that runs dry leaves streaks.
    """
    if kind == "ink":
        im = _at_most(grey(im), MAX_TIP)
        if im.getextrema()[0] == 255:
            raise ValueError("the tip picture is empty: with tip_is=\"ink\" dark parts paint, and it has none")
        return im
    height = _at_most(flat(im, "#000000").convert("L"), MAX_TIP)
    if height.getextrema()[1] < 12:
        raise ValueError("the tip picture is empty: with tip_is=\"height\" light parts paint, and it is all black")
    out = Image.merge("RGB", [height] * 3).convert("RGBA")
    out.putalpha(height.point([0 if v < 12 else int(v * 0.3) if v < 100 else min(255, int(30 + 225 * ((v - 100) / 130) ** 1.2))
                               for v in range(256)]))
    return out


def texture(im):
    """Greyscale, with opposite edges blended so that it repeats without a seam."""
    im = _at_most(grey(im), MAX_TEXTURE)
    if min(im.size) < 8:
        raise ValueError("the texture picture is too small. Use at least 8 pixels on a side")
    for _ in range(2):                                          # left into right, then the same for top and bottom
        edge = im.width // 8 or 1
        body = im.crop((0, 0, im.width - edge, im.height))
        rest = im.crop((im.width - edge, 0, im.width, im.height))
        fade = Image.new("L", (edge, 1))
        fade.putdata([round(255 * (i + 1) / (edge + 1)) for i in range(edge)])
        start = Image.composite(im.crop((0, 0, edge, im.height)), rest, fade.resize((edge, im.height)))
        body.paste(start, (0, 0))
        im = body.transpose(Image.Transpose.TRANSPOSE)
    return im
