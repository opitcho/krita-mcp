# SPDX-License-Identifier: MIT
"""The list of Krita methods that agents may call, and ways around it."""
import pytest

from krita_core import krita_calls
from krita_core.errors import ToolError
from tools import krita_methods

FORBIDDEN = """setParent parent children deleteLater metaObject staticMetaObject connect sender dynamicPropertyNames
installEventFilter save saveAs exportImage close clone setFileName fileName setModified setAnnotation annotation
removeAnnotation setPixelData pixelData importAnimation setAutosave lock unlock setBatchmode paintLine paintPath
openDocument openWindow activeWindow windows action actions addProfile writeSetting readSetting setDocumentInfo
setSourceNode setChildNodes startFilter apply setConfiguration""".split()


def test_the_list_has_no_way_out():
    for kind, methods in krita_calls.ALLOWED.items():
        assert not set(methods) & set(FORBIDDEN), kind
        assert all(name.isalnum() and says for name, (_, _, says) in methods.items())


def test_every_argument_type_exists():
    for methods in krita_calls.ALLOWED.values():
        for name, (arguments, _, _) in methods.items():
            assert all("/" in type_name or type_name.rstrip("?") in krita_calls.READERS for _, type_name in arguments), name


def test_a_refusal_names_the_closest():
    with pytest.raises(ToolError) as err:
        krita_calls.method_for(["paintlayer", "layer", "any"], "setOpacty")
    assert "setOpacity" in err.value.closest
    for bad in (None, ["setOpacity"], {}, "setOpacity!", "setOpacity ", "doc.setOpacity", "__class__"):
        with pytest.raises(ToolError):
            krita_calls.method_for(["any"], bad)


@pytest.mark.parametrize("svg", [
    '<svg><image href="file:///etc/passwd"/></svg>', '<svg><image xlink:href="/x.png" xmlns:xlink="http://www.w3.org/1999/xlink"/></svg>',
    '<svg><image href="&#102;ile:///x"/></svg>', "<svg><style>@import 'x.css'</style></svg>", '<svg><rect fill="url(file:///x)"/></svg>',
    '<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg>&x;</svg>', "<svg>", "<html/>", 3])
def test_svg_may_not_load_files(svg):
    with pytest.raises(ToolError):
        krita_calls._svg(svg, None)


def test_plain_svg_is_accepted():
    good = '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(#a)" width="3" height="4"/><text>hello</text></svg>'
    assert krita_calls._svg(good, None) == good


def test_the_skill_page_is_written_from_the_list(tmp_path, monkeypatch):
    page = tmp_path / "krita-methods.md"
    page.write_text(f"before\n{krita_methods.START}\nprevious text\n{krita_methods.END}\nafter\n")
    monkeypatch.setattr("sys.argv", ["", str(page)])
    krita_methods.main()
    text = page.read_text()
    assert text.startswith("before\n") and text.endswith("after\n") and "previous text" not in text
    assert all(f"`{name}(" in text for methods in krita_calls.ALLOWED.values() for name in methods)
