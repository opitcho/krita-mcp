# SPDX-License-Identifier: MIT
"""Every brush of a family has a card that starts with its name and shows three pictures."""
import importlib
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from paint_cards import slug  # noqa: E402

FAMILIES = sorted(p.stem for p in (ROOT / "tools/families").glob("[a-z]*.py"))


@pytest.mark.parametrize("key", FAMILIES)
def test_cards_are_complete(key):
    family, page = importlib.import_module(f"families.{key}"), key.replace("_", "-")
    index = (ROOT / "skill/brushes/index.md").read_text(encoding="utf-8")
    overview = (ROOT / "skill/brushes" / f"{page}.md").read_text(encoding="utf-8")
    assert (ROOT / "skill/brushes" / f"{page}.webp").is_file() and f"]({page}.md)" in index
    for name in family.BRUSHES:
        card = ROOT / "skill/brushes" / page / f"{slug(name)}.md"
        assert card.read_text(encoding="utf-8").startswith(f"# {name}\n")
        assert f"`{name}`" in index and f"]({page}/{card.name})" in overview
        for picture in ("example", "settings", "mixing"):
            assert (card.parent / f"{slug(name)}-{picture}.webp").is_file()
