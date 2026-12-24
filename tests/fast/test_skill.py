# SPDX-License-Identifier: MIT
"""The skill folder as resources, and brush cards, with a small folder made for the test."""
import asyncio
from types import SimpleNamespace

import pytest
from PIL import Image
from mcp.shared.exceptions import MCPError
from server import main, tools


@pytest.fixture
def skill(tmp_path, monkeypatch):
    folder = tmp_path.resolve() / "skill"
    (folder / "brushes/pencils").mkdir(parents=True)
    (folder / "SKILL.md").write_text("---\nname: x\ndescription: How to draw.\n---\n# Drawing\n")
    (folder / "brushes/pencils/pencil-2.md").write_text("# c) Pencil-2\n\nThin and dry. ![example](pencil-2.png) ![no](../../../secret.png)\n")
    Image.new("RGB", (30, 20), "red").save(folder / "brushes/pencils/pencil-2.png")
    Image.new("RGB", (30, 20)).save(tmp_path / "secret.png")
    monkeypatch.setattr(main, "SKILL", folder)
    monkeypatch.setattr(tools, "SKILL", folder)
    return folder


def test_brush_card(skill):
    text, pictures = tools.brush_card("c) Pencil-2")
    assert "Thin and dry" in text and [p.size for p in pictures] == [(30, 20)]       # and not the picture outside the skill
    assert tools.brush_card("c) Pencil-3") == (None, [])


def test_pages_as_resources(skill, tmp_path):
    app = main.App(tmp_path)
    read = lambda uri: asyncio.run(app.read_resource(None, SimpleNamespace(uri=uri))).contents[0]
    listed = {r.uri: r for r in asyncio.run(app.list_resources(None, None)).resources}
    assert listed["skill://krita-drawing/SKILL.md"].description == "How to draw." and len(listed) == 3
    assert "Drawing" in read("skill://krita-drawing/SKILL.md").text
    assert read("skill://krita-drawing/brushes/pencils/pencil-2.png").mime_type == "image/png"
    with pytest.raises(MCPError):
        read("skill://krita-drawing/../secret.png")
