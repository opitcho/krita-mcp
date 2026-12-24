# SPDX-License-Identifier: MIT
"""Paint and write the brush cards of one family: a page that compares its brushes, and a card with three pictures for each.

usage: python tools/make_family.py <family> [--only example|sheets|text] [--brush "<part of a name>"] [--restart "tools/test_krita.sh restart c"]
KRITA_CORE_SOCKET and KRITA_CORE_DRAWINGS choose the Krita. Everything is painted through the krita-mcp server.

A family is a module in tools/families/ with
    TITLE, INTRO, MOTIF, W, H, COLUMNS
    BRUSHES       name -> {"how": arguments for `draw`, "sheet": size on the sheets, "what", "sets", "mix", "good", "weak"}
    draw(name, **how) -> [(layer, brush without name or None, strokes)], and optionally {"inside": ...} as a fourth value
"""
import argparse, asyncio, importlib, json, os, pathlib, subprocess

from PIL import Image, ImageDraw, ImageFont

import brush_cards
from paint_cards import LABELS, ROOT, Server, label, slug

BRUSHES = ROOT / "skill/brushes"


def layers_of(family, name):
    """(layer, brush, strokes, extra arguments) of the example. A brush without a name is the brush of the card."""
    for layer, brush, strokes, *extra in family.draw(name, **family.BRUSHES[name]["how"]):
        yield layer, brush and {"name": name, **brush}, strokes, (extra or [{}])[0]


async def paint(server, drawings, doc, width, height, calls):
    """Paint calls [(layer, brush, strokes, extra)] in a new drawing, or in place of what an earlier run painted."""
    old = {}
    if (drawings / doc).exists():
        answer = json.loads((await server.call("open", doc=doc)).content[0].text)
        if (answer["width"], answer["height"]) != (width, height):      # painted before at another size
            return await paint(server, drawings, f"{doc[:-4]}-{width}.kra", width, height, calls)
        old = {one["name"]: one for one in answer["layers"]}
    else:
        await server.call("open", doc=doc, width=width, height=height)
    seen = set()
    for layer, brush, strokes, extra in calls:
        extra = dict(extra)
        if layer in old and layer not in seen:
            extra["replace"] = "all"
        seen.add(layer)
        if brush:
            extra["brush"] = brush
        await server.call("draw", doc=doc, layer=layer, strokes=strokes, **extra)
    await server.call("save", doc=doc)
    await server.call("save", doc=doc, path=doc[:-4] + ".png")
    return drawings / (doc[:-4] + ".png")


async def example(server, drawings, family, key, name):
    png = await paint(server, drawings, f"cards/{slug(name)}-example.kra", family.W, family.H, list(layers_of(family, name)))
    im = Image.open(png).convert("RGB")
    zoom = getattr(family, "ZOOM", 1)
    if zoom > 1:
        im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
    out = BRUSHES / key / f"{slug(name)}-example.webp"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, quality=88)


async def sheets(server, drawings, key, name, size):
    calls = {}
    for call in brush_cards.calls(name, size):
        a = call["args"]
        if call["tool"] == "open":
            calls[a["doc"]] = (a["width"], a["height"], [])
        else:
            calls[a["doc"]][2].append((a["layer"], a["brush"], a["strokes"], {}))
    for doc, (w, h, parts) in calls.items():
        sheet = doc[:-4].rsplit("-", 1)[1]
        png = await paint(server, drawings, doc, w, h, parts)
        texts = [t for t in LABELS[sheet] if "without new paint" not in t[2] or name.startswith(brush_cards.NO_NEW_PAINT)]
        label(png, BRUSHES / key / f"{slug(name)}-{sheet}.webp", texts, size / 15)


def compare(family, key):
    """All examples of a family in one picture."""
    pictures = [(name, BRUSHES / key / f"{slug(name)}-example.webp") for name in family.BRUSHES]
    if not all(p.is_file() for _, p in pictures):
        return
    cell = 1600 // family.COLUMNS
    high = round(cell * family.H / family.W)
    rows = -(-len(pictures) // family.COLUMNS)
    sheet = Image.new("RGB", (cell * family.COLUMNS, rows * (high + 40)), "white")
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(18)
    for i, (name, path) in enumerate(pictures):
        x, y = i % family.COLUMNS * cell, i // family.COLUMNS * (high + 40)
        sheet.paste(Image.open(path).convert("RGB").resize((cell - 12, high - 12), Image.LANCZOS), (x + 6, y + 36))
        draw.text((x + 8, y + 10), name, fill="#444444", font=font)
    sheet.save(BRUSHES / f"{key}.webp", quality=86)


def snippet(family, name):
    """The draw calls of the example that use this brush, each shortened to one stroke with at most five points."""
    text, seen = [], set()
    for layer, brush, strokes, extra in layers_of(family, name):
        if not brush or brush["name"] != name or (brush.get("size"), layer) in seen:
            continue
        seen.add((brush.get("size"), layer))
        stroke = dict(strokes[len(strokes) // 3])
        for part in ("points",):
            if len(stroke.get(part, [])) > 5:
                stroke[part] = stroke[part][:5]
        more = "" if len(strokes) == 1 else ", ..."
        inside = ", inside=[...]" if extra.get("inside") else ""
        text.append(f'draw(doc, layer="{layer}", brush={json.dumps(brush)},\n     strokes=[{json.dumps(stroke)}{more}]{inside})')
    return "\n".join(text[:3])


def write(family, key):
    rows = []
    for name, card in family.BRUSHES.items():
        s, size = slug(name), card["sheet"]
        rows.append(f"| [{name}]({key}/{s}.md) | {card['what']} | {card['good']} | {card['weak']} |")
        shown = "" if size == 15 else f", shown at {round(1500 / size)} %"
        painted = f" at size {size:g}{shown}" if card.get("sized", True) else ""
        mixed = f" at size {round(size * 8 / 3)}{shown}" if card.get("sized", True) else ""
        (BRUSHES / key / f"{s}.md").write_text(f"""# {name}

{card['what']}

![{family.MOTIF}, with this brush]({s}-example.webp)

**The calls behind the picture**, shortened to one stroke each:

```python
{snippet(family, name)}
```

**Settings**{painted}, pressure 0.6 unless the picture says otherwise. {card['sets']}

![Pressure, size, opacity, tilt, and strokes side by side]({s}-settings.webp)

**Mixing**{mixed}. {card['mix']}

![Over another colour, in layers, dragged, and over thick paint]({s}-mixing.webp)
""", encoding="utf-8")
    (BRUSHES / f"{key}.md").write_text(f"""# {family.TITLE}

{family.INTRO}

![{family.TITLE} compared]({key}.webp)

| Brush | What it leaves | Works for | Limits |
|---|---|---|---|
""" + "\n".join(rows) + "\n\nSizes, pressures and colours of each example are in the cards.\n", encoding="utf-8")


async def main(key, only, part, restart):
    family = importlib.import_module(f"families.{key.replace('-', '_')}")
    names = [n for n in family.BRUSHES if part in n]
    if only != "text":
        drawings = pathlib.Path(os.environ["KRITA_CORE_DRAWINGS"])
        (drawings / "cards").mkdir(exist_ok=True)
        for k in range(0, len(names), 4):          # drawings stay open in Krita, so it starts afresh now and then
            if restart:
                subprocess.run(restart, shell=True, check=True, stdout=subprocess.DEVNULL)
            async with Server() as server:
                try:
                    for name in names[k:k + 4]:
                        if only != "sheets":
                            await example(server, drawings, family, key, name)
                        if only != "example":
                            await sheets(server, drawings, key, name, family.BRUSHES[name]["sheet"])
                        print("painted", name, flush=True)
                except Exception as error:         # stop at once: leaving a session with an error can wait for ever
                    print(f"stopped: {error}", flush=True)
                    os._exit(1)
    compare(family, key)
    if only in (None, "text"):
        write(family, key)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("family")
    a.add_argument("--only", choices=("example", "sheets", "text"))
    a.add_argument("--brush", default="")
    a.add_argument("--restart", help="a command that restarts the test Krita, run before every four brushes")
    a = a.parse_args()
    asyncio.run(main(a.family, a.only, a.brush, a.restart))
