# krita-mcp

**Let AI agents draw and paint in [Krita](https://krita.org), with real brushes, together with you.**

| Oil | Watercolour |
|---|---|
| ![A field with a tree and a low sun, in thick oil](docs/images/oil-field.webp) | ![A village at night under a full moon, in watercolour](docs/images/water-night.webp) |

It works with every agent program that speaks [MCP](https://modelcontextprotocol.io).

- **Real strokes** with pressure and tilt, painted by Krita's own brushes
- **Oil and watercolour that behave like paint**: they stay wet, mix, run dry and soak into the paper
- **Single strokes can be corrected** later; all the others stay exactly as they are
- **New brushes** from any picture, and [generated art](skill/generated-pictures.md) as things in the scene, paper or guides
- **Animation**, exported as GIF or MP4
- **Several agents and you** in the same drawing, at the same time

## Install

You need a Mac with an Apple processor, **Krita 5.3.5**, and 1.3 GB of space. Close Krita, then:

```sh
brew install cmake ninja uv
git clone https://github.com/opitcho/krita-mcp.git
cd krita-mcp && ./install.sh
```

Add the server to your agent program, and ask it to draw something:

```json
{ "mcpServers": { "krita": { "command": "uv", "args": ["run", "-q", "--project", "/path/to/krita-mcp", "krita-mcp"] } } }
```

## Can it really draw?

Left: a picture the agent had never seen. Right: its own drawing, about 100 curves in 7.5 minutes, nothing traced.

![A line drawing of a woman asleep on a bus, and the agent's drawing of it](docs/images/bus.webp)

## Good to know

- Early software, for macOS and Krita 5.3.5 only. A real pen has not been tried with the oil and watercolour brushes yet.
- Agents can only open files in the drawing folder, `~/Pictures/Krita MCP`. Everything runs on your computer.
- To remove it, delete `krita_core` and `krita_core.desktop` from `~/Library/Application Support/krita/pykrita`.

**More:** [the skill that agents read](skill/SKILL.md) · [all tools with examples](docs/plan.md) · [how it is built](docs/building.md) · [how we test it](docs/evaluation.md)

**Licence:** MIT, except `plugin/`, which is GPL-3.0-or-later because it uses Krita's code.
