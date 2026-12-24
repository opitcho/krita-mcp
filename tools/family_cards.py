# SPDX-License-Identifier: MIT
"""Paint and write the cards of a whole family of brushes, through the krita-mcp server.

usage: python tools/family_cards.py sheets|examples|text <family> [part of a brush name]

What is painted is in card_motifs.py, what is written is in card_texts.py.
KRITA_CORE_SOCKET and KRITA_CORE_DRAWINGS choose the Krita. The pages go to skill/brushes/<family>/.
"""
import asyncio, json, os, pathlib, sys

from PIL import Image, ImageDraw, ImageFont

import brush_cards, card_motifs, card_texts
from paint_cards import LABELS, ROOT, Server, label, slug

BRUSHES = ROOT / "skill/brushes"
SMEAR = {"color_rate": 0}                  # turns a smudge brush into one that adds no paint


async def paint(server, drawings, doc, size, parts):
    """Open a drawing, or paint it again, and export it. parts: (layer, brush, strokes)."""
    again = {"replace": "all"} if (drawings / doc).exists() else {}
    await server.call("open", doc=doc, **({} if again else {"width": size[0], "height": size[1]}))
    layers = {}                            # several parts on one layer become one call, because brushes only mix within a layer
    for layer, brush, strokes in parts:
        layers.setdefault(layer, []).extend({"brush": brush} | x for x in strokes)
    for layer, strokes in layers.items():
        brush = strokes[-1]["brush"]
        await server.call("draw", doc=doc, layer=layer, brush=brush, strokes=strokes, **again)
    await server.call("save", doc=doc)
    await server.call("save", doc=doc, path=doc[:-4] + ".png")
    picture = Image.open(drawings / (doc[:-4] + ".png")).convert("RGBA")
    paper = Image.new("RGBA", picture.size, "white")
    paper.alpha_composite(picture)
    return paper.convert("RGB")


async def sheets(server, drawings, family, names):
    for name in names:
        size, unpainted = card_motifs.SHEET_SIZE.get(name, 40), None
        if name in card_motifs.SMEARS:
            made = json.loads((await server.call("make_brush", name=f"no paint {slug(name)}", base=name, settings=SMEAR)).content[0].text)
            unpainted = made["name"]
        docs = {}
        for call in brush_cards.calls(name, size, unpainted):
            args = call["args"]
            if call["tool"] == "open":
                docs[args["doc"]] = ((args["width"], args["height"]), [])
            else:
                docs[args["doc"]][1].append((args["layer"], args["brush"], args["strokes"]))
        for doc, (page, parts) in docs.items():
            doc = doc.replace("cards/", f"cards/{size}px-")               # an existing drawing keeps its size, so each size has its own file
            sheet = doc[:-4].rsplit("-", 1)[1]
            await paint(server, drawings, doc, page, parts)
            edge = unpainted or name.startswith(brush_cards.NO_NEW_PAINT)
            texts = [t for t in LABELS[sheet] if edge or "without new paint" not in t[2]]
            label(drawings / (doc[:-4] + ".png"), BRUSHES / family / f"{slug(name)}-{sheet}.webp", texts, size / 15)
        print("sheets of", name, flush=True)


async def examples(server, drawings, family, names):
    motif = card_motifs.MOTIFS[family]
    before = getattr(motif, "before", None)
    if before and not (BRUSHES / family / "before.webp").exists():
        picture = await paint(server, drawings, f"cards/{family}-before.kra", motif.size, before())
        picture.save(BRUSHES / family / "before.webp", quality=88)
    for name in names:
        parts = motif(name)
        if parts:
            picture = await paint(server, drawings, f"cards/{slug(name)}-example.kra", motif.size, (before() if before else []) + parts)
            picture.save(BRUSHES / family / f"{slug(name)}-example.webp", quality=88)
            print("example of", name, flush=True)


def compare(family, names):
    """One picture with the examples of the whole family."""
    pictures = [("before", "before")] if (BRUSHES / family / "before.webp").exists() else []
    pictures += [(name, f"{slug(name)}-example") for name in names if (BRUSHES / family / f"{slug(name)}-example.webp").exists()]
    w, h = card_motifs.MOTIFS[family].size
    w, h = 400, round(400 * h / w)
    columns = 3 if len(pictures) in (3, 5, 6, 9) else 4
    sheet = Image.new("RGB", (columns * (w + 10), -(-len(pictures) // columns) * (h + 40)), "white")
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(20)
    for i, (name, file) in enumerate(pictures):
        x, y = i % columns * (w + 10), i // columns * (h + 40)
        sheet.paste(Image.open(BRUSHES / family / f"{file}.webp").resize((w, h), Image.LANCZOS), (x, y + 34))
        draw.text((x + 6, y + 8), name, fill="#444444", font=font)
    sheet.save(BRUSHES / f"{family}.webp", quality=86)


def text(family, names):
    page = card_texts.FAMILIES[family]
    motif, rows = card_motifs.MOTIFS[family], []
    before = getattr(motif, "before", None)
    for name in names:
        t, s = card_texts.CARDS[name], slug(name)
        size = card_motifs.SHEET_SIZE.get(name, 40)
        out = [f"# {name}", t["what"]]
        if (BRUSHES / family / f"{s}-example.webp").exists():
            if before:
                out.append(f"![{page['before']}](before.webp)")
            out += [f"![{page['example']}]({s}-example.webp)", "**The calls behind the picture**, shortened to one stroke each:"]
            lines = []
            for layer, brush, strokes in motif(name):
                first = next((x for x in strokes if "points" in x and "fill" not in x and "brush" not in x), None)
                if first and brush["name"] == name:
                    one = {k: v for k, v in first.items() if k != "points"} | {"points": first["points"][:4]}
                    lines.append(f"draw(doc, layer={json.dumps(layer)}, brush={json.dumps(brush)},\n     strokes=[{json.dumps(one)}, ...])")
            out.append("```python\n" + "\n".join(lines[:2]) + "\n```")
        out += [f"**Settings** at size {size}, pressure 0.6 unless the picture says otherwise. {t['settings']}",
                f"![Pressure, size, opacity, tilt, and strokes side by side]({s}-settings.webp)",
                f"**Mixing** at size {round(size * 8 / 3)}. {t['mixing']}",
                f"![Over another colour, in layers, dragged, and over thick paint]({s}-mixing.webp)"]
        (BRUSHES / family / f"{s}.md").write_text("\n\n".join(out) + "\n")
        rows.append(f"| [{name}]({family}/{s}.md) | {t['what']} | {t['works']} | {t['limits']} |")
    (BRUSHES / f"{family}.md").write_text(f"# {page['title']}\n\n{page['intro']}\n\n![{page['title']} compared]({family}.webp)\n\n"
                                          "| Brush | What it leaves | Works for | Limits |\n|---|---|---|---|\n" + "\n".join(rows) + f"\n\n{page['note']}\n")


async def main(what, family, part=""):
    everything = card_motifs.BRUSHES[family]
    names = [n for n in everything if part in n]
    (BRUSHES / family).mkdir(parents=True, exist_ok=True)
    if what == "text":
        return text(family, everything)
    drawings = pathlib.Path(os.environ["KRITA_CORE_DRAWINGS"])
    (drawings / "cards").mkdir(exist_ok=True)
    async with Server() as server:
        for name in names:
            try:
                await (sheets if what == "sheets" else examples)(server, drawings, family, [name])
            except RuntimeError as error:
                print("FAILED", name, error, flush=True)
    if what == "examples":
        compare(family, everything)


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:]))
