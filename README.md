# krita-mcp

An MCP server, a Krita plugin and a skill that let several AI agents draw, make brushes and animate in Krita.

**Status:** planning. No code yet.

- [docs/plan.md](docs/plan.md): the parts, all the tools with examples, and the build steps
- [docs/execution.md](docs/execution.md): the order of work, code layout, tests and open questions
- [docs/evaluation.md](docs/evaluation.md): the drawings and tasks we test with, and how they are scored
- [docs/evaluation-prompts.md](docs/evaluation-prompts.md): the prompts for the test pictures
- [docs/building.md](docs/building.md): how the C++ library will be compiled

## Licence
- MIT for everything outside `plugin/`. See [LICENSE](LICENSE).
- GPL-3.0 for `plugin/`, because it uses Krita's code. See [plugin/LICENSE](plugin/LICENSE).
- Any other part that takes in GPL code becomes GPL too.
