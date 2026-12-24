# SPDX-License-Identifier: MIT
"""Paint the example of each pencil card, the same mushroom with every pencil, and the picture that compares them.

usage: python tools/paint_examples.py        (KRITA_CORE_SOCKET and KRITA_CORE_DRAWINGS choose the Krita)
"""
import asyncio, json, math, os, pathlib, random

from PIL import Image, ImageDraw, ImageFont

from paint_cards import ROOT, Server, slug

# name: size of the lines, size of the shading, pressure of lines, pressure of shading, distance between shading strokes
PENCILS = {
    "c) Pencil-1 Hard": (7, 7, 1.0, 0.75, 6),
    "c) Pencil-2": (6, 7, 0.75, 0.42, 7),
    "c) Pencil-3 Large 4B": (8, 16, 0.62, 0.36, 8),
    "c) Pencil-4 Soft": (10, 20, 0.95, 0.6, 9),
    "c) Pencil-5 Tilted": (30, 60, 1.0, 0.9, 12),
    "c) Pencil-6 Quick Shade": (11, 60, 0.85, 0.5, 18),
    "c) Pencil 1 Sketch (mypaint)": (2.5, 3.5, 0.7, 0.4, 7),
    "c) Pencil 2b (mypaint)": (3, 5, 0.7, 0.4, 7),
}
TILT = {"c) Pencil-5 Tilted": (15, 55)}          # degrees for lines and for shading
W, H = 700, 700


def curve(points, low, high, rng, wobble=0.8):
    """A line that starts and ends light, as a hand does it."""
    n = len(points) - 1
    return {"points": [[round(x + rng.uniform(-wobble, wobble), 1), round(y + rng.uniform(-wobble, wobble), 1),
                        round(low + (high - low) * math.sin(math.pi * (i + 0.35) / (n + 0.7)), 2)] for i, (x, y) in enumerate(points)]}


def cap(x):       # upper edge of the cap
    u = (x - 350) / 220
    return 330 - 190 * max(0, 1 - u * u) ** 0.62 + 12 * u


def rim(x, k=1):  # lower edge: the near side of an oval
    u = (x - 350) / 220
    return 330 + 12 * u + k * 42 * max(0, 1 - u * u) ** 0.5


def mushroom(size, shade, line, tone, gap, seed=3):
    rng = random.Random(seed)
    xs = [130 + 440 * i / 14 for i in range(15)]
    lines = [curve([(x, cap(x)) for x in xs], line * 0.55, line, rng), curve([(x, rim(x)) for x in xs], line * 0.6, line, rng),
             curve([(296, 372), (300, 440), (292, 520), (278, 590)], line * 0.6, line, rng),
             curve([(404, 372), (408, 440), (416, 520), (434, 592)], line * 0.7, line, rng),
             curve([(278, 590), (320, 610), (380, 612), (434, 592)], line * 0.4, line * 0.8, rng)]
    lines += [curve([(300, 432), (330, 446), (372, 447), (407, 434)], line * 0.4, line * 0.8, rng),
              curve([(298, 440), (318, 462), (340, 456), (362, 468), (386, 454), (409, 442)], line * 0.4, line * 0.7, rng)]
    for i in range(23):                                                  # gills, from the rim to the stem
        x = 150 + 400 * i / 22
        top, end = rim(x, 0.12), rim(x, 0.86)
        lines.append(curve([(350 + (x - 350) * 0.72, top), (350 + (x - 350) * 0.88, (top + end) / 2), (x, end)], line * 0.15, line * 0.5, rng, 0.5))
    shading = []
    x = 360
    while x < 610:                                                       # the shadow side of the cap, along its form
        a, b = max(cap(min(x, 566)) + 14, 150), rim(min(x, 560)) - 46
        if b - a > 14:
            shading.append(curve([(x - 6, a), (x + 9, (a + b) / 2), (x + 3 - rng.uniform(0, 14), b)], tone * 0.2, tone * min(1, 0.25 + (x - 360) / 210), rng))
        x += gap
    y = 385
    while y < 600:                                                       # the shadow side of the stem
        w = 408 + (y - 380) * 0.1
        shading.append(curve([(w - 2, y), (w - 24, y + 7), (w - 46 - rng.uniform(0, 12), y + 5)], tone * 0.3, tone * 0.95, rng))
        y += gap
    for i in range(int(230 / gap)):                                      # the shadow on the ground
        y = 606 + rng.uniform(0, 22)
        x = 400 + i * gap
        shading.append(curve([(x, y), (x + 42, y + 3), (x + 80, y + 1)], tone * 0.3, tone * max(0.35, 1 - i * gap / 330), rng))
    grass = []
    for x0, lean, tall in ((236, -34, 88), (252, -8, 120), (262, 22, 70), (452, 10, 96), (468, 38, 74), (224, -58, 52)):
        grass.append(curve([(x0, 618), (x0 + lean * 0.35, 618 - tall * 0.55), (x0 + lean, 618 - tall)], line * 0.3, line * 0.9, rng))
    spots = [curve([(x + r * math.cos(a), y + 0.6 * r * math.sin(a)) for a in [k * math.pi / 4 + 0.4 for k in range(9)]], line * 0.3, line * 0.7, rng, 0.6)
             for x, y, r in ((262, 232, 24), (336, 186, 17), (212, 292, 14), (356, 268, 21), (440, 226, 15))]
    return [("lines", size, lines + spots + grass), ("shading", shade, shading)]


async def main():
    drawings, out = pathlib.Path(os.environ["KRITA_CORE_DRAWINGS"]), ROOT / "skill/brushes/pencils"
    (drawings / "cards").mkdir(exist_ok=True)
    pictures = []
    async with Server() as server:
        for name, how in PENCILS.items():
            doc = f"cards/{slug(name)}-example.kra"
            again = {"replace": "all"} if (drawings / doc).exists() else {}
            await server.call("open", doc=doc, **({} if again else {"width": W, "height": H}))
            for layer, size, strokes in mushroom(*how):
                for stroke in strokes if name in TILT else []:
                    stroke["points"] = [[*p, TILT[name][layer == "shading"], 0] for p in stroke["points"]]
                await server.call("draw", doc=doc, layer=layer, brush={"name": name, "size": size, "color": "#2b2b2b"}, strokes=strokes, **again)
            await server.call("save", doc=doc)
            await server.call("save", doc=doc, path=doc[:-4] + ".png")
            paper = Image.new("RGBA", (W, H), "white")
            paper.alpha_composite(Image.open(drawings / (doc[:-4] + ".png")).convert("RGBA"))
            paper.convert("RGB").save(out / f"{slug(name)}-example.webp", quality=88)
            pictures.append((name, paper.convert("RGB").resize((400, 400), Image.LANCZOS)))
    sheet = Image.new("RGB", (4 * 400, 2 * 440), "white")
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(20)
    for i, (name, im) in enumerate(pictures):
        x, y = i % 4 * 400, i // 4 * 440
        sheet.paste(im, (x, y + 40))
        draw.text((x + 16, y + 14), name, fill="#444444", font=font)
    sheet.save(out.parent / "pencils.webp", quality=88)


if __name__ == "__main__":
    asyncio.run(main())
