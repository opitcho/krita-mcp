# SPDX-License-Identifier: MIT
"""What the brush cards show: which brushes, at which size, and one motif for each family."""
import math, random

BRUSHES = {
    "bristles": [
        "f) Bristles-1 Details",
        "f) Bristles-2 Flat Rough",
        "f) Bristles-3 Large Smooth",
        "f) Bristles-4 Glaze",
        "f) Bristles-5 Flat",
        "f) Charcoal Rock Soft",
        "f) Dry Roller",
    ],
    "dry-bristles": [
        "g) Dry Bristles",
        "g) Dry Bristles Eroded",
        "g) Dry Brushing",
        "g) Dry Textured Creases",
    ],
    "wet-paint": [
        "i) Wet Bristles",
        "i) Wet Bristles Rough",
        "i) Wet Circle",
        "i) Wet Knife",
        "i) Wet Knife Plus (mypaint)",
        "i) Wet Paint",
        "i) Wet Paint Details",
        "i) Wet Paint Plus (mypaint)",
        "i) Wet Smear",
        "i) Wet Textured Soft",
    ],
    "watercolour": [
        "j) WaterC Basic Lines-Dry",
        "j) WaterC Basic Lines-Wet",
        "j) WaterC Basic Lines-Wet-Pattern",
        "j) WaterC Basic Round-Fringe 02",
        "j) WaterC Basic Round-Grain",
        "j) WaterC Basic Round-Grunge",
        "j) WaterC Flat Big-Grain Tilt",
        "j) WaterC Flat Decay Tilt",
        "j) WaterC Special Blobs",
        "j) WaterC Special Splats",
        "j) WaterC Spread",
        "j) WaterC Spread WideArea",
        "j) WaterC Spread-Pattern",
        "j) WaterC Water-Pattern",
        "j) Watercolor Fringe",
        "j) Watercolor Texture",
        "j) Waterpaint Hard Edges",
        "j) Waterpaint Soft Edges",
    ],
    "blenders": [
        "k) Blender Basic",
        "k) Blender Blur",
        "k) Blender Knife Edge",
        "k) Blender Pixelize",
        "k) Blender Rake",
        "k) Blender Smear",
        "k) Blender Textured Soft",
    ],
    "adjust": [
        "l) Adjust Color",
        "l) Adjust Dodge",
        "l) Adjust Lighten",
        "l) Adjust Multiply",
        "l) Adjust Overlay Burn",
    ],
    "thick-paint": [
        "m) RGBA 01 Thick-dry",
        "m) RGBA 02 Thickpaint",
        "m) RGBA 03 Rake",
        "m) RGBA 04 Impasto",
        "m) RGBA 05 Impasto-details",
        "m) RGBA 06 Rock",
    ],
    "special": [
        "v) Clone Tool",
        "v) Distort Grow",
        "v) Distort Move",
        "v) Distort Shrink",
        "v) Experimental Webs",
        "v) Sketching-1 Chrome Thin",
        "v) Sketching-2 Chrome Large",
        "v) Sketching-3 Leaky",
        "v) Texture Impressionism",
        "v) Texture Pointillism",
    ],
    "stamps": [
        "z) Stamp Bokeh",
        "z) Stamp Floor",
        "z) Stamp Grass",
        "z) Stamp Grass Patch",
        "z) Stamp Hearts",
        "z) Stamp Herbals",
        "z) Stamp Leaves",
        "z) Stamp Mountains Distant",
        "z) Stamp Shoujo Bubbles",
        "z) Stamp Sparkles",
        "z) Stamp Stylised Tree",
        "z) Stamp Vegetal",
        "z) Stamp Water",
    ],
}
# Size on the settings sheet; 40 if it is not named here.
SHEET_SIZE = {"f) Bristles-1 Details": 16, "i) Wet Paint Details": 15, "v) Sketching-3 Leaky": 4,
              "j) WaterC Basic Lines-Dry": 100, "j) WaterC Spread": 100, "j) WaterC Spread-Pattern": 100}
# Smudge brushes that add paint. Without paint they show how they blend an edge.
SMEARS = [n for n in BRUSHES["wet-paint"] if "mypaint" not in n] + ["j) Watercolor Fringe"]
MOTIFS = {}


# ---- helpers ----

def pick(rng, colors, spread=8):
    """One of the colours, slightly different each time."""
    c = rng.choice(colors) if isinstance(colors, (list, tuple)) else colors
    return "#" + "".join(f"{max(0, min(255, int(c[i:i + 2], 16) + rng.randint(-spread, spread))):02x}" for i in (1, 3, 5))


def line(points, high, color=None, size=None, low=None, tilt=(), rng=None, wobble=0):
    """A stroke whose pressure swells from low to high and back. `low` equal to `high` gives an even stroke."""
    low, n, out = high * 0.6 if low is None else low, len(points) - 1, []
    for i, (x, y) in enumerate(points):
        if wobble:
            x, y = x + rng.uniform(-wobble, wobble), y + rng.uniform(-wobble, wobble)
        p = low + (high - low) * math.sin(math.pi * (i + 0.35) / (n + 0.7))
        out.append([round(x, 1), round(y, 1), round(min(1, p), 2)] + (list(tilt) if tilt else []))
    return {"points": out} | ({"color": color} if color else {}) | ({"size": round(size, 1)} if size else {})


def fill(points, color, soften=1, **more):
    return {"points": points, "fill": color, "soften": soften} | more


def bow(x0, y0, x1, y1, bend=0.0, n=5):
    """Points from one place to another, bent sideways."""
    dx, dy = x1 - x0, y1 - y0
    return [(x0 + dx * t - dy * bend * math.sin(math.pi * t), y0 + dy * t + dx * bend * math.sin(math.pi * t)) for t in (i / (n - 1) for i in range(n))]


def oval(cx, cy, rx, ry, start=0, end=360, n=24):
    return [(cx + rx * math.cos(math.radians(start + (end - start) * i / n)), cy + ry * math.sin(math.radians(start + (end - start) * i / n))) for i in range(n + 1)]


def motif(family, size):
    def register(f):
        f.size = size
        MOTIFS[family] = f
        return f
    return register


# ---- a sailing boat: flat areas, long strokes, small shapes ----

BOAT = {  # size of the strokes, pressure, distance between strokes
    "f) Bristles-1 Details": (0.75, 0.95, .7), "f) Bristles-2 Flat Rough": (1, 0.95, 1), "f) Bristles-3 Large Smooth": (1, 0.9, 1),
    "f) Bristles-4 Glaze": (1, 0.78, .75), "f) Bristles-5 Flat": (1.25, 0.9, .5), "f) Charcoal Rock Soft": (0.85, 0.85, .7), "f) Dry Roller": (1, 0.9, .85),
}


@motif("bristles", (800, 600))
def boat(name, seed=5):
    k, p, gap = BOAT[name]
    rng, brush = random.Random(seed), {"name": name, "size": round(70 * k, 1), "color": "#8fb4c8"}
    sky, sea, ship = [], [], []
    step = 34 * gap
    for i in range(int(350 / step) + 1):
        y, t = i * step + 6, i * step / 350
        colors = ["#7fa9c4", "#8bb3c9"] if t < 0.35 else ["#a9c6cf", "#bcd0cf"] if t < 0.7 else ["#e2d3b8", "#ecd9b4"]
        cut = rng.uniform(260, 540)
        for a, b in ((-40, cut + 40), (cut - 40, 840)):
            sky.append(line(bow(a, y + rng.uniform(-10, 10), b, y + rng.uniform(-10, 10), rng.uniform(-.02, .02)), p, pick(rng, colors), 74 * k, p * .85))
    step = 25 * gap
    for i in range(int(250 / step) + 1):
        y, t = 358 + i * step, i * step / 250
        colors = ["#5f97a3", "#6da5ab"] if t < 0.3 else ["#2f6f86", "#3b7c8c"] if t < 0.65 else ["#1f566f", "#28627a"]
        x = -60 - rng.uniform(0, 100)
        while x < 820:
            w = rng.uniform(190, 330)
            sea.append(line([(x, y), (x + w * .3, y - 7), (x + w * .6, y + 5), (x + w, y - 3)], p, pick(rng, colors), 48 * k, p * .8))
            x += w * .8
    for y, w in ((474, 170), (496, 130), (520, 96), (546, 58)):                 # reflection
        sea.append(line([(410 - w / 2, y), (420, y + 5), (410 + w / 2, y - 2)], p, pick(rng, ["#e8dfca", "#c98a6a"]), 15 * k + 3, p * .7))
    for i in range(5):                                                          # hull
        y = 414 + i * 10
        ship.append(line([(268 + i * 13, y - 4), (400, y + 8), (562 - i * 12, y - 8)], p, pick(rng, "#8c3b2e" if i < 4 else "#5e2620", 6), 20, p * .9))
    for i in range(9):                                                          # main sail
        x = 418 + i * 15
        ship.append(line(bow(414 + i * 4, 84 + i * 33, x + 8, 392, -.05), p, pick(rng, "#f3ead6" if i < 5 else "#dccbb0", 6), 24, p * .9))
    for i in range(6):                                                          # front sail
        ship.append(line(bow(392 - i * 5, 130 + i * 42, 384 - i * 18, 390, .05), p, pick(rng, "#f7f0e0" if i > 2 else "#d9c4a6", 6), 21, p * .9))
    ship.append(line([(405, 66), (404, 240), (403, 412)], p, "#4a3227", 9, p))
    ship.append(line([(405, 70), (424, 76), (446, 70)], p, "#c2452f", 14, p * .7))
    return [("sky", brush, sky), ("sea", brush | {"size": round(48 * k, 1)}, sea), ("boat", brush | {"size": 24, "color": "#f3ead6"}, ship)]


# ---- birches: broken marks on bark, grass and a pale wood behind them ----

BIRCH = {"g) Dry Bristles": (.6, .8), "g) Dry Bristles Eroded": (.75, .85), "g) Dry Brushing": (1.5, 1), "g) Dry Textured Creases": (.6, .85)}   # size of small marks, background


@motif("dry-bristles", (800, 600))
def birches(name, seed=8):
    m, p = BIRCH[name]
    k = 1
    rng, brush = random.Random(seed), {"name": name, "size": 100, "color": "#7f97a3"}
    wood, trunks, marks, grass = [], [], [], []
    for i in range(30):
        x = -20 + i * 29 + rng.uniform(-12, 12)
        wood.append(line(bow(x, -20, x + rng.uniform(-20, 20), 480, rng.uniform(-.03, .03)), p, pick(rng, ["#8aa0a8", "#a3b3b2", "#6f8894", "#b6bfb4"]), 74 * k, p * .8))
    for i in range(26):
        x = rng.uniform(-40, 760)
        y = 470 + i * 5.2
        wood.append(line(bow(x, y, x + rng.uniform(140, 260), y + rng.uniform(-10, 10)), p, pick(rng, ["#b08a4a", "#94743e", "#c29c57"]), 60 * k, p * .7))
    for x, w, base, lean in ((178, 58, 548, 14), (352, 84, 585, -10), (596, 66, 560, 20)):
        for j in range(4):
            u = (j - 1.5) / 1.5
            shade = ["#f6f1e6", "#efe8da", "#ddd6ca", "#a9aab0"][j]
            trunks.append(line(bow(x + u * w * .33, base, x + lean + u * w * .26, -30, .008), 1, pick(rng, shade, 5), w * .62, .95))
        y = base - 20
        while y > 0:
            side = rng.choice((-1, 1))
            a, long = x + lean * (1 - y / base) - side * w * .42, rng.uniform(.3, .7) * w
            marks.append(line([(a, y), (a + side * long * .5, y + 5), (a + side * long, y + 2)], p, pick(rng, "#2d2a2b", 6), rng.uniform(10, 20) * m, p * .5))
            y -= rng.uniform(16, 52)
        for _ in range(9):
            gx = x + rng.uniform(-w, w)
            grass.append(line(bow(gx, base + 26, gx + rng.uniform(-34, 34), base - rng.uniform(30, 90), rng.uniform(-.1, .1), 4), p, pick(rng, ["#7d6a34", "#c9a75c", "#5f5a34"]), rng.uniform(12, 20) * m, p * .5))
    return [("wood", brush, wood), ("trunks", brush | {"color": "#f6f1e6", "size": 50}, trunks), ("bark", brush | {"color": "#2d2a2b", "size": 16}, marks),
            ("grass", brush | {"color": "#c9a75c", "size": 16}, grass)]


# ---- a sunset: wet colours pulled into each other, all on one layer ----

SUNSET = {n: (1, 0.8) for n in BRUSHES["wet-paint"]} | {"i) Wet Paint Details": (0.55, 0.85), "i) Wet Knife Plus (mypaint)": (.7, .8), "i) Wet Paint Plus (mypaint)": (.7, .8)}


@motif("wet-paint", (800, 600))
def sunset(name, seed=4):
    k, p = SUNSET[name]
    rng, brush, out = random.Random(seed), {"name": name, "size": round(70 * k, 1), "color": "#f2a03c"}, []
    bands = ["#31456f", "#4b5a8a", "#7d6c9c", "#b97a95", "#e08a6e", "#f2a855", "#f8cf74"]
    for i, c in enumerate(bands):
        for j in range(2):
            y = 14 + i * 54 + j * 27
            out.append(line(bow(-40, y, 840, y + rng.uniform(-8, 8), rng.uniform(-.015, .015), 7), 1, pick(rng, c, 5), 62, 1))
    sea = ["#e79a5c", "#b9766c", "#7f5f7c", "#4d5077", "#33436a", "#263659"]
    for i, c in enumerate(sea):
        for j in range(2):
            y = 392 + i * 38 + j * 19
            out.append(line(bow(-40, y, 840, y + rng.uniform(-4, 4), 0, 7), 1, pick(rng, c, 5), 44, 1))
    for i in range(16):                                                          # clouds, dragged through the wet bands
        x, y = rng.uniform(-40, 620), rng.uniform(40, 300)
        w = rng.uniform(150, 300)
        c = "#f7b98a" if y < 170 else "#fbe0a0" if y > 240 else "#e8939a"
        out.append(line([(x, y + 10), (x + w * .35, y - 8), (x + w * .7, y + 3), (x + w, y - 14)], p, pick(rng, c), rng.uniform(26, 48) * k, p * .45))
    for r in (24, 12, 3):
        out.append(line(oval(520, 330, r, r * .95, n=16), 1, "#fff1b8", 26, 1))
    for i in range(15):                                                          # light on the water
        y, w = 388 + i * 14, 30 + i * 9
        x = 520 + rng.uniform(-16, 16)
        out.append(line([(x - w / 2, y), (x, y + 4), (x + w / 2, y - 1)], p, pick(rng, "#ffdf95"), (10 + i * .9), p * .4))
    for i in range(7):                                                           # far headland
        out.append(line(bow(-40, 376 - i * 4, 250 - i * 34, 378 - i * 1.5, -.02), 1, pick(rng, "#3a3654", 4), 16, .8))
    if name == "i) Wet Knife":                                                   # the blade stands across the stroke only when the pen is tilted
        for x in out:
            x["points"] = [[*q, 0, 45] for q in x["points"]]
    return [("sunset", brush, out)]


# ---- misty hills over a lake: one wash over another ----

HILLS = {  # size, pressure, distance between strokes
    "j) WaterC Basic Lines-Dry": (1.8, 1.8, .3), "j) WaterC Basic Lines-Wet": (1.9, .95, .5), "j) WaterC Basic Lines-Wet-Pattern": (1.7, .9, .6),
    "j) WaterC Basic Round-Fringe 02": (1.3, .85, .85), "j) WaterC Basic Round-Grain": (1.2, .9, .8), "j) WaterC Flat Decay Tilt": (1, .85, .8),
    "j) WaterC Special Blobs": (2.4, .8, 1.1), "j) WaterC Special Splats": (1.6, .7, 1.8), "j) WaterC Spread": (2.6, 1.6, .4), "j) WaterC Spread WideArea": (1.3, .85, 1.1),
    "j) WaterC Spread-Pattern": (2.6, 1.7, .35), "j) Watercolor Texture": (1.5, .8, 1.2), "j) Waterpaint Soft Edges": (1.2, .9, .4),
}


@motif("watercolour", (800, 600))
def hills(name, seed=6):
    k, p, gap = HILLS.get(name, (1, .8, 1))
    rng, brush = random.Random(seed), {"name": name, "size": round(120 * k), "color": "#7fa6c0"}
    if name == "j) WaterC Water-Pattern":                                        # it adds no paint, so the hills are painted first
        under = "j) WaterC Basic Round-Grunge"
        paint = [{"brush": brush} | x for _, brush, strokes in hills(under) for x in strokes]
        drops = [{"points": [[x, y, .9], [x + 90, y + 14, .9]]} for x, y in ((130, 70), (330, 120), (560, 60), (690, 150), (90, 330), (300, 380), (520, 330), (680, 400))]
        return [("hills", {"name": under, "size": 120, "color": "#7fa6c0"}, paint), ("hills", {"name": name, "size": 150, "color": "#7fa6c0"}, drops)]
    sky, layers = [], []
    y = 20
    while y < 210:
        sky.append(line(bow(-40, y, 840, y - 20, .02, 7), p, pick(rng, "#7fa6c0" if y < 110 else "#e3b89a", 6), 110 * k, p * .7))
        y += 58 * gap
    ridges = (("far hills", "#8fa6b8", 250, 34, 90), ("middle hills", "#5f8590", 320, 46, 90), ("near hills", "#2f5d58", 395, 40, 74))
    parts = [("sky", brush, sky)]
    for n, (layer, color, base, high, size) in enumerate(ridges):
        ridge = lambda x: base - high * math.sin(x / (95 + 30 * n) + n * 1.9) - high * .5 * math.sin(x / 47 + n)
        strokes = []
        for j in range(max(1, round((3 - (n == 2)) / gap))):
            pts = [(x, ridge(x) + size * k * .42 + j * 40 * gap) for x in range(-40, 881, 92)]
            strokes.append(line(pts, p * (1 - .18 * j * min(1, gap)), pick(rng, color, 5), size * k, p * (.85 - .18 * j * min(1, gap))))
        parts.append((layer, brush | {"color": color, "size": round(size * k)}, strokes))
    lake = [line([(x, y), (x + 120, y + 5), (x + 250, y - 2)], p * .8, pick(rng, ["#7fa0ae", "#a9bdc2"], 5), 38 * k, p * .4)
            for x, y in ((60, 500), (330, 520), (520, 496), (160, 548), (430, 566))]
    parts.append(("lake", brush | {"color": "#7fa0ae", "size": round(38 * k)}, lake))
    trees = []
    for x, h in ((96, 120), (134, 88), (168, 62), (652, 96), (690, 136), (734, 104)):
        for j in range(4):
            trees.append(line([(x, 474 - h + j * h / 4), (x + rng.uniform(-3, 3), 474 - h + (j + 1.4) * h / 4)], p, pick(rng, "#1f4440", 5), (10 + j * 9) * (k if k < 1.4 else 1.4), p * .7))
    parts.append(("trees", brush | {"color": "#1f4440", "size": 30}, trees))
    return parts


# ---- an apple in hard patches, then blended along its form ----

APPLE = {"k) Blender Knife Edge": (46, .8), "k) Blender Rake": (70, .8), "k) Blender Pixelize": (16, .8), "k) Blender Blur": (54, .9), "k) Blender Smear": (46, .8)}


def apple_patches():
    body = [(400 + (205 + 14 * math.cos(3 * a)) * math.cos(a), 320 + (178 - 22 * math.exp(-((a - 4.71) / .35) ** 2)) * math.sin(a)) for a in (i * math.tau / 48 for i in range(48))]
    band = lambda x, y, rx, ry, turn: [(x + rx * math.cos(a) * math.cos(turn) - ry * math.sin(a) * math.sin(turn), y + rx * math.cos(a) * math.sin(turn) + ry * math.sin(a) * math.cos(turn)) for a in (i * math.tau / 30 for i in range(30))]
    return [fill([(0, 0), (800, 0), (800, 390), (0, 390)], "#cfd8d2", straight=True), fill([(0, 390), (800, 390), (800, 600), (0, 600)], "#b9a27f", straight=True),
            fill(oval(450, 490, 235, 34, n=30)[:-1], "#7d6a55"), fill(body, "#c23a2b"), fill(band(478, 372, 128, 106, .5), "#8f2323"), fill(band(505, 408, 84, 66, .6), "#641a22"),
            fill(band(330, 270, 98, 82, -.5), "#df6a3a"), fill(band(312, 246, 58, 44, -.5), "#f2a65a"), fill(band(300, 232, 24, 15, -.6), "#fff0d2"),
            fill(band(402, 170, 46, 13, .05), "#7a2a20"), fill([(396, 172), (404, 172), (424, 96), (412, 92)], "#54402c", straight=True)]


@motif("blenders", (800, 600))
def apple(name, seed=2):
    size, p = APPLE.get(name, (50, .85))
    strokes = []
    for ring in (.30, .52, .74, .90):                                            # around the form
        for a0 in range(20, 380, 40):
            strokes.append(line(oval(400, 330, 200 * ring, 158 * ring, a0, a0 + 62, 6), p, None, None, p * .8))
    for a in range(-30, 240, 24):                                                # from the light to the shadow
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        strokes.append(line(bow(330 + 60 * c, 270 + 50 * s, 400 + 178 * c, 330 + 138 * s, .12), p, None, None, p * .6))
    for x in (290, 380, 470, 560, 640):                                          # the edge of the shadow on the table
        strokes.append(line(bow(x - 60, 508, x + 60, 508, .05), p, None, None, p * .7))
    return [("apple", {"name": name, "size": size, "color": "#c23a2b"}, strokes)]


apple.before = lambda: [("apple", {"name": "b) Basic-5 Size", "size": 10, "color": "#c23a2b"}, apple_patches())]


# ---- a lamp in a grey street: light and shade added over the paint ----

def street():
    out = [fill([(0, 0), (800, 0), (800, 420), (0, 420)], "#5f6c80", straight=True), fill([(0, 200), (800, 260), (800, 420), (0, 420)], "#78808c", 60, straight=True),
           fill([(0, 412), (800, 412), (800, 600), (0, 600)], "#59595f", straight=True)]
    for x, y, w, c in ((-20, 150, 190, "#474f5e"), (170, 210, 150, "#535b69"), (560, 180, 150, "#4b5361"), (710, 120, 120, "#434a58")):
        out += [fill([(x, y), (x + w, y), (x + w, 420), (x, 420)], c, straight=True), fill([(x - 8, y), (x + w / 2, y - 62), (x + w + 8, y)], "#3a3f4b", straight=True)]
        out += [fill([(a, b), (a + 24, b), (a + 24, b + 36), (a, b + 36)], "#8b8f94", straight=True) for a in (x + 34, x + w - 60) for b in (y + 36, y + 110)]
    out += [fill([(414, 170), (424, 170), (426, 470), (412, 470)], "#2c2e35", straight=True), fill([(398, 470), (440, 470), (446, 486), (392, 486)], "#2c2e35", straight=True),
            fill([(400, 172), (438, 172), (446, 122), (392, 122)], "#c9c3ae", straight=True), fill([(386, 124), (452, 124), (419, 96)], "#2c2e35", straight=True)]
    return out


@motif("adjust", (800, 600))
def lamp(name):
    light = {"l) Adjust Color": 1, "l) Adjust Dodge": .55, "l) Adjust Lighten": .8, "l) Adjust Multiply": .8, "l) Adjust Overlay Burn": 1}[name]
    warm = [line([(419, 140), (419, 200)], light * .7, "#ffb347", 330, light * .7), line([(300, 440), (420, 450), (540, 440)], light * .5, "#ffb347", 260, light * .3)]
    cool = [line([(40, 60), (30, 300), (60, 560)], light * .8, "#3a5fae", 330, light * .8), line([(770, 60), (780, 300), (750, 560)], light * .8, "#3a5fae", 330, light * .8)]
    return [("street", {"name": name, "size": 330, "color": "#ffb347"}, warm + cool)]


lamp.before = lambda: [("street", {"name": "b) Basic-5 Size", "size": 10, "color": "#5f6c80"}, street())]


# ---- a sunflower: single strokes that keep their ridges ----

SUNFLOWER = {"m) RGBA 04 Impasto": (2.6, 1), "m) RGBA 05 Impasto-details": (3, .75), "m) RGBA 03 Rake": (2.2, .95), "m) RGBA 06 Rock": (1.3, .8)}


@motif("thick-paint", (800, 600))
def sunflower(name, seed=9):
    k, p = SUNFLOWER.get(name, (1, .9))
    rng, brush = random.Random(seed), {"name": name, "size": round(60 * k), "color": "#3f7f8f"}
    ground, flower = [], []
    for i in range(168):                                                         # in a loose grid, so that little stays open
        x, y = -10 + (i % 14) * 63 + rng.uniform(-30, 30), 10 + (i * 5 % 12) * 53 + rng.uniform(-24, 24)
        a, w = rng.uniform(-.5, .5) + (y - 300) / 500, rng.uniform(100, 170)
        ground.append(line(bow(x - w / 2 * math.cos(a), y - w / 2 * math.sin(a), x + w / 2 * math.cos(a), y + w / 2 * math.sin(a), .08), p, pick(rng, ["#3f7f8f", "#5a9a9c", "#2f6678", "#86b3a4"]), 62 * k, p * .85))
    for i in range(3):
        flower.append(line(bow(412 + i * 9, 350, 440 + i * 9, 640, -.05), p, pick(rng, ["#4e7a35", "#6d9440", "#37602f"][i], 6), 24 * k, p))
    for i, (x1, y1, b) in enumerate(((600, 520, .2), (590, 548, .12), (290, 560, -.2), (300, 584, -.12))):
        flower.append(line(bow(436, 560, x1, y1, b), p, pick(rng, ["#6d9440", "#4e7a35"][i % 2], 6), 36 * k, p * .6))
    for ring, (r0, r1, n, colors, size) in enumerate(((70, 205, 21, ["#d98a1c", "#c8741a"], 40), (62, 182, 19, ["#f2b72a", "#f7c93f"], 36), (58, 140, 15, ["#fbd95a", "#f6c63a"], 28))):
        for i in range(n):
            a = math.tau * (i + ring * .37) / n + rng.uniform(-.06, .06)
            r = r1 * rng.uniform(.9, 1.08)
            flower.append(line(bow(415 + r0 * math.cos(a), 265 + r0 * .95 * math.sin(a), 415 + r * math.cos(a), 265 + r * .95 * math.sin(a), rng.uniform(-.12, .12)), p, pick(rng, colors), size * k, p * .75))
    for x in (28, 15, 3):
        flower.append(line(oval(415, 265, x * 1.5, x * 1.4, n=14), p, "#4a2a1c", 44 * k, p))
    for i in range(46):
        a, r = i * 2.4, 66 * math.sqrt((i + .5) / 46)
        x, y = 415 + r * math.cos(a), 265 + r * .95 * math.sin(a)
        flower.append(line([(x, y), (x + 12 * math.cos(a + 1.2), y + 12 * math.sin(a + 1.2))], p, pick(rng, ["#4a2a1c", "#6b3d20", "#38211a"] if r > 30 else ["#7d5a24", "#5a3a1e"]), 17 * k, p * .8))
    return [("background", brush, ground), ("flower", brush | {"color": "#f2b72a", "size": round(36 * k)}, flower)]


# ---- a jellyfish: lines, dots and paint that is moved ----

def jellyfish(p, size, k=1.0, seed=3, sea=False):
    rng, out = random.Random(seed), []
    for j, c in enumerate(("#d98bb0", "#e8a9c4", "#f2c9d8", "#fbe6ec")):
        out.append(line([(x, y) for x, y in oval(400, 235, 168 - j * 34, 140 - j * 30, 184, 356, 12)], p, c, size * 1.3, p * .7))
    out.append(line([(236, 240), (290, 258), (345, 244), (400, 260), (455, 244), (510, 258), (564, 240)], p, "#c46a98", size, p * .7))
    for i in range(9):
        x, bend = 262 + i * 34, rng.uniform(10, 26)
        out.append(line([(x + bend * math.sin(t * .9 + i) * (t / 6 + .3), 256 + t * (36 + 5 * (i % 3))) for t in range(8)], p, pick(rng, ["#b5639a", "#8f63b0", "#d98bb0"]), size * .6 * k, p * .35))
    for i in range(4):
        x = 340 + i * 38
        out.append(line([(x + 17 * math.sin(t * 1.5 + i), 256 + t * 24) for t in range(8)], p, pick(rng, ["#f2b6cf", "#e58fb4"]), size * 1.2 * k, p * .5))
    return out


SPECIAL = {  # brush: size, pressure
    "v) Experimental Webs": (10, .5), "v) Sketching-1 Chrome Thin": (150, .9), "v) Sketching-2 Chrome Large": (150, .7), "v) Sketching-3 Leaky": (4, .8),
    "v) Texture Impressionism": (24, .55), "v) Texture Pointillism": (22, .8),
}


@motif("special", (800, 600))
def special(name):
    if name == "v) Clone Tool":
        return []
    if name in SPECIAL:
        size, p = SPECIAL[name]
        return [("jellyfish", {"name": name, "size": size, "color": "#d98bb0"}, jellyfish(p, size))]
    under = {"name": "b) Basic-5 Size", "size": 24, "color": "#d98bb0"}
    if name == "v) Distort Move":
        moves = [line([(270 + i * 65, 330 + 50 * (i % 2)), (330 + i * 65, 340 + 50 * (i % 2)), (380 + i * 65, 330 + 50 * (i % 2))], .9, low=.9) for i in range(4)]
        size = 110
    else:
        moves, size = [line([(330, 200), (400, 190), (470, 200)] * 3, .9, low=.9)], 190
    return [("jellyfish", under, jellyfish(.9, 24)), ("jellyfish", {"name": name, "size": size, "color": "#d98bb0"}, moves)]


# ---- two rows of stamps: small and pale behind, large and dark in front ----

STAMPS = {  # colour behind, colour in front, size behind, size in front
    "z) Stamp Bokeh": ("#e9c46a", "#e76f51", 120, 260), "z) Stamp Floor": ("#b9a58a", "#7a624a", 200, 330), "z) Stamp Grass": ("#a9c08a", "#4d7a3a", 90, 220),
    "z) Stamp Grass Patch": ("#a9c08a", "#4d7a3a", 180, 360), "z) Stamp Hearts": ("#f0b8c4", "#c8385a", 160, 300), "z) Stamp Herbals": ("#a3bfa0", "#3f7355", 130, 270),
    "z) Stamp Leaves": ("#d9b26a", "#a3552a", 90, 200), "z) Stamp Mountains Distant": ("#b4c0cf", "#4f6580", 230, 420), "z) Stamp Shoujo Bubbles": ("#b8c8ea", "#7f7fc8", 160, 300),
    "z) Stamp Sparkles": ("#e8cf7a", "#c79a20", 110, 240), "z) Stamp Stylised Tree": ("#a9c2b0", "#3c6b52", 110, 250), "z) Stamp Vegetal": ("#a9c08a", "#51783c", 80, 180),
    "z) Stamp Water": ("#a9cbd8", "#2f7596", 160, 320),
}


SINGLE = {"z) Stamp Leaves": 5, "z) Stamp Stylised Tree": 4, "z) Stamp Vegetal": 5, "z) Stamp Mountains Distant": 3}    # touches in the front row


@motif("stamps", (800, 600))
def stamps(name):
    pale, dark, small, large = STAMPS[name]
    row = lambda y, wave, n: [(-20 + 840 * i / n, y + wave * math.sin(i * 1.3)) for i in range(n + 1)]
    if name in SINGLE:                                                           # one touch for each motif
        dots = lambda y, n, p: [{"points": [[round(x, 1), round(y + 12 * math.sin(i * 1.7), 1), p]]} for i, x in enumerate(20 + 760 * i / (n - 1) for i in range(n))]
        return [("behind", {"name": name, "size": small, "color": pale}, dots(200, SINGLE[name] + 3, .9)), ("in front", {"name": name, "size": large, "color": dark}, dots(420, SINGLE[name], 1))]
    return [("behind", {"name": name, "size": small, "color": pale}, [line(row(200, 14, 8), .9, low=.9)]),
            ("in front", {"name": name, "size": large, "color": dark}, [line(row(420, 20, 8), 1, low=1)])]
