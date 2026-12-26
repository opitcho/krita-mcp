# krita-mcp

**Let AI agents draw and paint in [Krita](https://krita.org), with real brushes, together with you.**

An agent sends strokes: lines of points with pressure and tilt. Krita's own brush engines paint them in your open drawing. You can draw in the same window at the same time.

![A lemon, a cut half and leaves, in pencil and flat colour](docs/images/lemon.webp)

*Drawn by an agent with these tools only.*

It works with every agent program that speaks [MCP](https://modelcontextprotocol.io), the common standard for giving tools to AI agents.

## What it can do

| | |
|---|---|
| **Draw** | Strokes with pressure, tilt and speed, exact curves from SVG paths, fills with soft edges, erasing, painting inside a shape |
| **Correct** | Every stroke is stored in the `.kra` file. An agent can replace stroke 12 and leave all the others exactly as they are |
| **Look** | Pictures of the drawing or a part of it, with a grid, beside a reference, or with exact colours |
| **Use pictures** | Place, crop, cut out, put in perspective, recolour, and paint over them |
| **Mix with generated art** | An agent that can make images can turn them into things in the scene, brush tips, paper, guides or animation, and draw over them: [how](skill/generated-pictures.md) |
| **Use brushes** | Oil and watercolour that behave like paint, and all the brushes that come with Krita, each with a card that shows what it does |
| **Make brushes** | From any brush, with own tips, textures and settings. They appear in Krita, so you can use them too |
| **Animate** | Frame by frame, or by moving parts of a drawing; export to GIF and MP4 |
| **Work together** | Several agents in one drawing, each on its own named layers. You press *Send to agent* in Krita when it is their turn |

![The same mushroom drawn with four different pencils](docs/images/pencils.webp)

![The same sunflower painted with six thick-paint brushes](docs/images/sunflowers.webp)

*Two of the 20 brush families in the skill. Every picture is painted through the server.*

## Real paint

Krita's brushes stamp a shape along a line. That is fine for pencil and ink, but it does not behave like paint. So the plugin adds two engines of its own to Krita:

| **Oil** | **Watercolour** |
|---|---|
| ![A field with a tree and a low sun, in thick oil](docs/images/oil-field.webp) | ![A village at night under a full moon, in watercolour](docs/images/water-night.webp) |
| ![A head, painted in oil](docs/images/oil-head.webp) | ![A pear in watercolour](docs/images/water-pear.webp) |
| Bristles carry paint, drag the wet colour below along, and run dry. The paint has a thickness, shown only in lighter and darker tones of its own colour, so a night stays dark | Water flows, soaks into the paper and carries the pigment. Dark edges, soft wet borders and grain come out of that. 16 paints behave differently: some are grainy, some stain |

*All four are painted through the server.* Paint stays wet between calls, through undo, and after closing and opening the file. What they cannot do yet: oil has no real swirls, watercolour blooms do not branch like feathers, and paint does not mix between layers. How they work: [oil](docs/oil-paint.md) and [watercolour](skill/brushes/water/w-watercolour.md).

## Can it really draw?

Left: a picture that no agent had seen before. Right: an agent's drawing of it, about 100 curves in 7.5 minutes. It looked at the picture and wrote every curve itself. Nothing was traced by a program.

![A line drawing of a woman asleep on a bus, and the agent's drawing of it](docs/images/bus.webp)

How we test this, and how we avoid fooling ourselves, is in [docs/evaluation.md](docs/evaluation.md).

## Install

You need a Mac with an Apple processor, **Krita 5.3.5** in `/Applications`, and about 1.3 GB for the sources that the library is compiled against.

```sh
xcode-select --install            # Apple's compiler, if you do not have it yet
brew install cmake ninja uv
git clone https://github.com/opitcho/krita-mcp.git
cd krita-mcp
./install.sh                      # or: ./install.sh "/path/to/your/drawings"
```

Close Krita first. The installer builds a small library, links the plugin into Krita's folder for plugins, and turns it on. It changes nothing inside `krita.app`. Keep the `krita-mcp` folder: the plugin runs from there.

Then add the server to your agent program. Most programs take a block like this:

```json
{
  "mcpServers": {
    "krita": {
      "command": "uv",
      "args": ["run", "-q", "--project", "/path/to/krita-mcp", "krita-mcp"]
    }
  }
}
```

Now ask your agent to draw something. If Krita is closed, the server opens it.

## A first stroke

```python
open(doc="study.kra", width=1400, height=1000)

draw(doc="study.kra", layer="plant/stem",
     brush={"name": "c) Pencil-3 Large 4B", "size": 9, "color": "#2b2b2b"},
     strokes=[{"points": [[512, 640, 0.2], [530, 480, 0.8], [597, 331, 0.3]]}])     # x, y, pressure

view(doc="study.kra", beside="images/reference.png")

draw(doc="study.kra", layer="plant/stem", replace=[0],                              # change one stroke
     strokes=[{"path": "M 512 640 C 505 560, 540 420, 610 320", "pressure": [0.2, 0.9, 0.2]}])
```

There are 11 tools: `open` `save` `draw` `edit` `strokes` `undo` `view` `brushes` `make_brush` `animate` `krita`. The server also offers a skill, a set of pages that an agent reads when it needs them. It starts at [skill/SKILL.md](skill/SKILL.md).

## How it works

```text
agent program ── MCP ──> server (Python) ── local socket ──> plugin in Krita (Python) ──> library (C++)
```

- **Real strokes.** The library calls Krita's own stroke code. For the brushes where that can be compared, the result is pixel for pixel what Krita paints itself.
- **Painted aside, then placed.** Each call is painted on a hidden copy. When it is finished and you are not in the middle of a stroke, it lands in your drawing as one step for Ctrl+Z. If something fails, nothing changes.
- **The same strokes give the same pixels.** That is why one stroke can be corrected without its neighbours changing.
- **Local.** The server and the plugin talk over a private socket on your computer. Agents can only open files in the drawing folder.

## Good to know

- Early software: it runs on macOS with Krita 5.3.5 only. After an update of Krita the library stays off until it is built for the new version.
- Oil and watercolour have been painted by agents and with a simulated mouse. A real pen has not been tried yet.
- An agent's `undo` does not cover calls of the `krita` tool. Ctrl+Z in Krita does, for most of them.
- To remove it, delete `krita_core` and `krita_core.desktop` from `~/Library/Application Support/krita/pykrita`, and `krita_core.action` from `actions` beside it.

## More

| | |
|---|---|
| [docs/plan.md](docs/plan.md) | the design, and all tools with examples |
| [docs/formats.md](docs/formats.md) | how the parts talk, and how strokes are stored |
| [docs/execution.md](docs/execution.md) | what was built in which order, with test results |
| [docs/building.md](docs/building.md) | how the C++ library is built without building Krita |

```sh
uv run pytest                     # fast tests, without Krita
uv run pytest tests/krita         # tests in a separate Krita with its own settings
```

## Licence

MIT, except for `plugin/`, which is GPL-3.0-or-later because it uses Krita's code. See [LICENSE](LICENSE) and [plugin/LICENSE](plugin/LICENSE).
