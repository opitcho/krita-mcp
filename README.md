# krita-mcp

An MCP server and a C++ Krita plugin that let AI agents draw, paint and animate in Krita with a natural hand.

**Status:** planning. No code yet.

- **MCP server (Python):** nine tools, request checks, the hand engine and a skill.
- **Krita plugin:** a small Python loader and a C++ core for full pen strokes, their undo and animation frames.

See [docs/tools.md](docs/tools.md), [docs/plan.md](docs/plan.md) and [docs/building.md](docs/building.md).

## Licence
- MIT for everything outside `plugin/`. See [LICENSE](LICENSE).
- GPL-3.0 for `plugin/`, because it uses Krita's code. See [plugin/LICENSE](plugin/LICENSE).
- Any other part that takes in GPL code becomes GPL too.
