# krita-mcp

**An [MCP](https://modelcontextprotocol.io) server that lets AI agents draw and paint in [Krita](https://krita.org), together with you.**

![A Paris garden in autumn, in dabs of paint and pencil, with trees and leaves moving in the wind](docs/images/garden-in-the-wind.webp)

*An agent painted this garden in Krita, dab by dab. A small web page then redraws the stored strokes and lets the wind move them.*

## Key features

- Direct access to Krita's brush engines: strokes with pressure, angle and speed
- Custom oil and watercolour engines
- Multi-agent support: several agents and you in one drawing
- Animation support, with GIF and MP4 export
- Editable strokes: change one, and the others stay as they are
- Custom brushes, made from any picture

## Oil and watercolour

The plugin adds two paint engines of its own to Krita. The paint stays wet, mixes and runs dry like real paint.

| Oil | Watercolour |
|---|---|
| ![A field with a tree and a low sun, in thick oil](docs/images/oil-field.webp) | ![A village at night under a full moon, in watercolour](docs/images/water-night.webp) |

## Install

You need a Mac with an Apple processor, **Krita 5.3.5** in `/Applications`, and 1.3 GB of space. Close Krita, then:

```sh
xcode-select --install            # Apple's compiler, if you do not have it yet
brew install cmake ninja uv
git clone https://github.com/opitcho/krita-mcp.git
cd krita-mcp && ./install.sh
```

Keep the folder: the plugin runs from there. Add the server to your agent program, and ask it to draw something:

```json
{ "mcpServers": { "krita": { "command": "uv", "args": ["run", "-q", "--project", "/path/to/krita-mcp", "krita-mcp"] } } }
```

## Good to know

- Early software, for macOS and Krita 5.3.5 only. A real pen has not been tried with the oil and watercolour brushes yet.
- Agents can only open files in the drawing folder, `~/Pictures/Krita MCP`. The server and the plugin run on your computer.
- To remove it, delete `krita_core` and `krita_core.desktop` from `~/Library/Application Support/krita/pykrita`, and `krita_core.action` from `actions` beside it.

**More:** [the skill that agents read](skill/SKILL.md) · [all tools with examples](docs/plan.md) · [how it is built](docs/building.md) · [how we test it](docs/evaluation.md) · [oil](docs/oil-paint.md) and [watercolour](skill/brushes/water/w-watercolour.md)

**Licence:** MIT, except `plugin/`, which is GPL-3.0-or-later because it uses Krita's code.
