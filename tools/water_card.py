# SPDX-License-Identifier: MIT
"""Paint the pictures of the watercolour card and of the paints page, through the krita-mcp server.

usage: python tools/water_card.py        (KRITA_CORE_SOCKET and KRITA_CORE_DRAWINGS choose the Krita)
"""
import asyncio
import os
import pathlib

from PIL import Image, ImageDraw, ImageFont

from paint_cards import ROOT, Server

from common.paints import PAINTS

NAME, OUT = "w) Watercolour", ROOT / "skill/brushes/water"
BLUE, RED = "ultramarine", "#c0392b"


def wash(x, y, w, h, color, **more):
    return {"points": [[x, y], [x + w, y], [x + w, y + h], [x, y + h]], "straight": True, "fill": color, **more}


def line(x, y, w, color=BLUE, size=36, bend=10, **more):
    return {"points": [[x, y + bend, .8], [x + w / 2, y - bend, 1], [x + w, y + bend * .6, .8]], "color": color, "size": size, **more}


def settings():
    out, notes = [], []
    for i, (wet, what) in enumerate(((.12, "0.12 dry brush"), (.4, "0.4"), (1.2, "1.2 usual"), (3, "3 a puddle"))):
        out.append(line(30, 60 + i * 62, 340, wet=wet)); notes.append((30, 60 + i * 62 - 40, f"wet {what}"))
    for i, pigment in enumerate((.2, .5, .8, 1.6)):
        out.append(line(430, 60 + i * 62, 340, pigment=pigment)); notes.append((430, 60 + i * 62 - 40, f"pigment {pigment}"))
    for i, (size, pressure) in enumerate(((12, 1), (36, .3), (36, 1), (50, 1))):
        one = line(830, 60 + i * 62, 340, size=size); one["points"] = [[p[0], p[1], pressure] for p in one["points"]]
        out.append(one); notes.append((830, 60 + i * 62 - 40, f"size {size}, pressure {pressure}"))
    out.append({"dry": True})
    x = [30, 325, 620, 915]
    out += [wash(x[0], 350, 260, 130, "#86abcf"), line(x[0] + 30, 415, 200, RED, 26)]; notes.append((x[0], 322, "red on the wet wash"))
    out += [wash(x[1], 350, 260, 130, "#86abcf")]; notes.append((x[1], 322, "red after dry"))
    out += [wash(x[2], 350, 120, 130, "hansa yellow"), wash(x[2] + 116, 350, 144, 130, "phthalo blue", pigment=.6)]; notes.append((x[2], 322, "yellow meets blue, wet"))
    out += [wash(x[3], 350, 260, 130, BLUE, pigment=.5), wash(x[3], 350, 260, 130, "burnt sienna", pigment=.5)]; notes.append((x[3], 322, "two paints in one wash"))
    out += [{"dry": True}, line(x[1] + 30, 415, 200, RED, 26), {"dry": True}]
    for i, (wait, what) in enumerate(((60, "water drop after 60"), (150, "after 150"), (210, "after 210"))):
        out += [wash(x[i], 540, 260, 140, "sap green"), {"wait": wait}, {"points": [[x[i] + 130, 610], [x[i] + 134, 612]], "size": 46, "wet": 3, "pigment": 0}, {"dry": True}]
        notes.append((x[i], 512, what))
    out += [{"tilt": [0, 12]}, *[{"points": [[x[3] + 40 + k * 60, 550], [x[3] + 42 + k * 60, 590]], "size": 40, "wet": 3.5, "color": c} for k, c in enumerate((BLUE, RED, "sap green", "burnt sienna"))], {"dry": True}]
    notes.append((x[3], 512, "wet 3.5 on tilted paper"))
    return out, notes


def paints():
    out, notes = [], []
    for i, name in enumerate(PAINTS):
        x, y = 24 + i % 4 * 294, 36 + i // 4 * 168
        out.append(wash(x, y, 270, 120, name)); notes.append((x, y - 26, name))
    out.append({"dry": True})
    out += [{"points": [[24 + i % 4 * 294 + 160, 96 + i // 4 * 168], [24 + i % 4 * 294 + 240, 94 + i // 4 * 168]], "size": 34, "erase": True} for i in range(len(PAINTS))]
    return out, notes


async def picture(server, drawings, name, size, layers, notes=(), out=OUT):
    doc = f"cards/water-{name}.kra"
    (drawings / "cards").mkdir(exist_ok=True)
    again = (drawings / doc).exists()
    await server.call("open", doc=doc, **({} if again else {"width": size[0], "height": size[1]}))
    for layer, strokes in layers:
        for i in range(0, len(strokes), 400):
            await server.call("draw", doc=doc, layer=layer, brush={"name": NAME, "size": 40}, strokes=strokes[i:i + 400], **({"replace": "all"} if again and i == 0 else {}))
    await server.call("save", doc=doc, path=doc[:-4] + ".png")
    await server.call("save", doc=doc, close=True)
    shown = Image.open(drawings / (doc[:-4] + ".png")).convert("RGB")
    pen, font = ImageDraw.Draw(shown), ImageFont.load_default(17)
    for x, y, text in notes:
        pen.text((x, y), text, fill="#666666", font=font)
    out.mkdir(parents=True, exist_ok=True)
    shown.save(out / f"{name}.webp", quality=90)


async def main():
    drawings = pathlib.Path(os.environ["KRITA_CORE_DRAWINGS"])
    async with Server() as server:
        for name, (strokes, notes) in (("w-watercolour-settings", settings()), ("paints", paints())):
            await picture(server, drawings, name, (1200, 700), [("sheet", strokes)], notes)
            print("painted", name)


if __name__ == "__main__":
    asyncio.run(main())
