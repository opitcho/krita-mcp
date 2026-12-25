# SPDX-License-Identifier: MIT
"""Paint the test sheets of brushes through the krita-mcp server, label them, and save them in the skill.

usage: python tools/paint_cards.py <family> <size>:"<brush>" ...
KRITA_CORE_SOCKET and KRITA_CORE_DRAWINGS choose the Krita. Writes skill/brushes/<family>/<brush>-settings.webp and -mixing.webp.
"""
import asyncio, os, pathlib, re, sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import brush_cards

LABELS = {
    "settings": [(40, 30, "pressure 0.2, 0.5, 0.9"), (440, 30, "size: a third, normal, 8 thirds"), (840, 30, "opacity 0.3 and 1"),
                 (40, 370, "tilt 0, 30, 60 degrees"), (440, 370, "strokes side by side")],
    "mixing": [(40, 20, "yellow over blue"), (440, 20, "same colour 2 and 5 times"), (840, 20, "yellow dragged into blue"),
               (40, 380, "edge blended without new paint"), (440, 380, "over thick paint")],
}


def labels(sheet, name):
    return [t for t in LABELS[sheet] if ("without new paint" not in t[2] or name.startswith(brush_cards.NO_NEW_PAINT))
            and not (t[2].startswith("opacity") and name.startswith(brush_cards.NO_OPACITY))]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class Server:
    """The real MCP server, as an agent program starts it."""

    async def __aenter__(self):
        params = StdioServerParameters(command=sys.executable, args=["-m", "server.main"], env=dict(os.environ), cwd=str(ROOT))
        self.stdio = stdio_client(params)
        self.session = ClientSession(*await self.stdio.__aenter__())
        await self.session.__aenter__()
        await self.session.initialize()
        return self

    async def __aexit__(self, *error):
        await self.session.__aexit__(*error)
        await self.stdio.__aexit__(*error)

    async def call(self, tool, **args):
        answer = await self.session.call_tool(tool, args)
        if answer.is_error:
            raise RuntimeError(f"{tool}: {answer.content[0].text}")
        return answer


def label(png, out, texts, k):
    im = Image.open(png).convert("RGBA")
    paper = Image.new("RGBA", im.size, "white")
    paper.alpha_composite(im)
    paper = paper.convert("RGB").resize((1200, 700), Image.LANCZOS)
    draw, font = ImageDraw.Draw(paper), ImageFont.load_default(20)
    for x, y, text in texts:
        draw.text((x, y), text, fill="#666666", font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    paper.save(out, quality=88)


async def main(family, brushes):
    drawings = pathlib.Path(os.environ["KRITA_CORE_DRAWINGS"])
    (drawings / "cards").mkdir(exist_ok=True)
    async with Server() as server:
        for one in brushes:
            size, name = one.split(":", 1)
            docs = []
            for call in brush_cards.calls(name, float(size)):
                if call["tool"] == "open":
                    docs.append(call["args"]["doc"])
                    again = {"replace": "all"} if (drawings / docs[-1]).exists() else {}      # paint a sheet again
                    if again:
                        call["args"] = {"doc": docs[-1]}
                else:
                    call["args"].update(again)
                await server.call(call["tool"], **call["args"])
            for doc in docs:
                sheet = doc[:-4].rsplit("-", 1)[1]
                await server.call("save", doc=doc)
                await server.call("save", doc=doc, path=doc[:-4] + ".png")
                label(drawings / (doc[:-4] + ".png"), ROOT / "skill/brushes" / family / f"{slug(name)}-{sheet}.webp", labels(sheet, name), float(size) / 15)
            print("painted", name)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2:]))
