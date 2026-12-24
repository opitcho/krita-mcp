# SPDX-License-Identifier: MIT
"""Writes the list of methods that the `krita` tool allows, from the plugin's own list.

usage: krita_methods.py              prints the list
       krita_methods.py <page.md>    puts it in the page, between the two marker lines
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "plugin"))
from krita_core.krita_calls import ALLOWED     # noqa: E402

START, END = "<!-- methods: start, written by tools/krita_methods.py -->", "<!-- methods: end -->"
TITLES = {
    "krita": 'Making objects (`"on": "krita"`)', "doc": 'The drawing (`"on": "doc"`)', "any": "Every layer and mask",
    "layer": "Layers, not masks", "grouplayer": "Folders", "filelayer": "File layers", "clonelayer": "Clone layers",
    "filllayer": "Fill layers", "filterlayer": "Filter layers", "filtermask": "Filter masks",
    "selectionmask": "Selection masks", "transparencymask": "Transparency masks", "transformmask": "Transform masks",
    "vectorlayer": "Vector layers", "selection": "Selections", "filter": "Filters", "settings": "Settings", "shape": "Shapes",
}


def page():
    parts = []
    for kind, methods in ALLOWED.items():
        parts.append(f"### {TITLES[kind]}\n\n| Method | What it does |\n|---|---|")
        for name, (arguments, _, says) in methods.items():
            shown = ", ".join(argument + ("?" if type_name.endswith("?") else "") for argument, type_name in arguments)
            choices = "".join(f" `{a}` is {', '.join(t.split('/'))}." for a, t in arguments if "/" in t)
            parts.append(f"| `{name}({shown})` | {says}{'.' + choices if choices else ''} |")
        parts.append("")
    return "\n".join(parts)


def main():
    if len(sys.argv) == 1:
        print(page())
        return
    path = pathlib.Path(sys.argv[1])
    text = path.read_text()
    if START not in text or END not in text:
        sys.exit(f"{path} needs these two lines around the list:\n{START}\n{END}")
    before, after = text.split(START)[0], text.split(END)[1]
    path.write_text(f"{before}{START}\n{page()}{END}{after}")


if __name__ == "__main__":
    main()
