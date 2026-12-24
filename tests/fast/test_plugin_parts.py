# SPDX-License-Identifier: MIT
"""File names, layer names, the store, and comparing pictures, with stand-ins for Krita's objects."""
import pathlib

import pytest

from common.formats import check_stored
from krita_core import changes, history, nodes, paths, pictures, store
from krita_core.errors import ToolError


def run(generator):
    try:
        while True:
            next(generator)
    except StopIteration as stop:
        return stop.value


# ---- file names ----

@pytest.fixture
def folder(tmp_path, monkeypatch):
    root = tmp_path / "drawings"
    root.mkdir()
    monkeypatch.setenv("KRITA_CORE_DRAWINGS", str(root))
    return root.resolve()


def test_names_start_in_the_folder(folder):
    assert paths.inside("a/b.kra", [".kra"]) == str(folder / "a/b.kra")
    assert paths.inside(str(folder / "b.KRA"), [".kra"]) == str(folder / "b.KRA")


def test_escapes_are_refused(folder, tmp_path):
    (tmp_path / "secret.kra").write_text("x")
    (tmp_path / "drawings-2").mkdir()
    (folder / "link").symlink_to(tmp_path)
    (folder / "file.kra").symlink_to(tmp_path / "secret.kra")
    for bad in ("../secret.kra", "/etc/x.kra", "link/secret.kra", "file.kra", "../drawings-2/x.kra", "", "a\0.kra", None, 3, "a.txt"):
        with pytest.raises(ToolError):
            paths.inside(bad, [".kra"])


def test_upper_and_lower_case_are_one_file(folder):
    (folder / "Study.kra").write_text("x")
    if (folder / "study.kra").exists():
        assert paths.inside("STUDY.kra", [".kra"]) == paths.inside("study.kra", [".kra"]) == str(folder / "Study.kra")


def test_missing_file_names_the_closest(folder):
    (folder / "study.kra").write_text("x")
    with pytest.raises(ToolError) as err:
        paths.inside("studdy.kra", [".kra"], must_exist=True)
    assert err.value.closest == ["study.kra"]


def test_the_previous_version_is_kept_and_links_are_not_followed(folder, tmp_path):
    (folder / "a.kra").write_text("one")
    outside = tmp_path / "outside"
    outside.write_text("safe")
    (folder / "a.previous.kra").symlink_to(outside)
    paths.keep_previous(str(folder / "a.kra"))
    assert (folder / "a.previous.kra").read_text() == "one" and outside.read_text() == "safe"


# ---- layers and the store ----

class Id:
    def __init__(self, text):
        self.text = text

    def toString(self):
        return self.text


class Rect:
    def __init__(self, *area):
        self.area = area

    def x(self): return self.area[0]
    def y(self): return self.area[1]
    def width(self): return self.area[2]
    def height(self): return self.area[3]


class Node:
    count = 0

    def __init__(self, name, *children, type="paintlayer"):
        Node.count += 1
        self.id, self.own, self.children, self.kind, self.on = f"{{{Node.count}}}", name, list(children), type, True
        self.pixels = b"\0"

    def name(self): return self.own
    def type(self): return self.kind
    def childNodes(self): return self.children
    def uniqueId(self): return Id(self.id)
    def bounds(self): return Rect(0, 0, 1, 1)
    def setVisible(self, on): self.on = on
    def animated(self): return False
    def pixelData(self, *area): return self.pixels


class Doc:
    def __init__(self, *children):
        self.root, self.notes, self.changed = Node("root", *children, type="grouplayer"), {}, False

    def rootNode(self): return self.root
    def width(self): return 10
    def bounds(self): return Rect(0, 0, 10, 10)
    def annotationTypes(self): return list(self.notes)
    def annotation(self, key): return self.notes[key]
    def setAnnotation(self, key, text, data): self.notes[key] = data
    def removeAnnotation(self, key): del self.notes[key]
    def setModified(self, on): self.changed = on


STROKE = {"frame": 0, "painter": "krita", "opacity": 1, "points": [[1, 2, 0.5]], "brush": "ink@1", "size": 3,
          "color": "#000000", "seed": 1, "erase": False, "curve": 1}


def small_doc():
    edge, shade = Node("edge"), Node("shade")
    return Doc(Node("paper"), Node("left", edge, shade, type="grouplayer")), edge, shade


def test_names_with_folders():
    doc, edge, _ = small_doc()
    assert [n for n, _ in nodes.walk(doc.root)] == ["left", "left/shade", "left/edge", "paper"]
    assert nodes.find(doc, "left/edge") is edge
    with pytest.raises(ToolError) as err:
        nodes.find(doc, "left/egde")
    assert err.value.closest[0] == "left/edge"
    edge.own = "shade"
    with pytest.raises(ToolError, match="2 layers are named left/shade"):
        nodes.find(doc, "left/shade")


def test_strokes_are_stored_as_in_formats_md():
    doc, edge, shade = small_doc()
    assert store.put(doc, edge, [STROKE, STROKE], "sha1:1") == [0, 1] and doc.changed
    assert store.put(doc, shade, [STROKE], "sha1:2") == [0]
    kept = store.strokes(doc, edge)
    assert store.put(doc, edge, [kept[0], STROKE], "sha1:3") == [0, 2]      # 1 is never used again
    index = store.index(doc)
    assert index["next_order"] == 4 and set(index["sections"]) == {"left/edge", "left/shade"}
    assert index["sections"]["left/edge"] == {"layer": edge.id, "next_n": 3, "pixels": "sha1:3"}
    check_stored(index, {"strokes": store.strokes(doc, edge)})
    assert set(doc.notes) == {"krita-mcp/index", f"krita-mcp/section/{edge.id}", f"krita-mcp/section/{shade.id}"}


def test_rename_swap_and_duplicate_names_lose_nothing():
    doc, edge, shade = small_doc()
    store.put(doc, edge, [STROKE], "sha1:e")
    store.put(doc, shade, [STROKE, STROKE], "sha1:s")
    edge.own, shade.own = "shade", "edge"
    assert store.index(doc)["sections"]["left/edge"]["layer"] == shade.id
    shade.own = "shade"
    store.put(doc, edge, [STROKE] * 3, "sha1:e2")
    assert (len(store.strokes(doc, edge)), len(store.strokes(doc, shade))) == (3, 2)
    assert store.section(doc, shade)["pixels"] == "sha1:s"
    edge.own = "edge"
    assert set(store.index(doc)["sections"]) == {"left/edge", "left/shade"}


def test_a_deleted_layer_keeps_its_strokes_until_the_file_is_opened_again():
    doc, edge, shade = small_doc()
    store.put(doc, edge, [STROKE], "sha1:e")
    folder = doc.root.children[1]
    folder.children.remove(edge)
    store.put(doc, shade, [STROKE], "sha1:s")
    folder.children.append(edge)                                            # Ctrl+Z
    assert len(store.strokes(doc, edge)) == 1 and store.section(doc, edge)
    folder.children.remove(edge)
    store.remove_lost(doc)
    assert set(store.index(doc)["sections"]) == {"left/shade"} and len(doc.notes) == 2


def test_ctrl_z_brings_back_the_strokes_of_that_moment(monkeypatch):
    monkeypatch.setattr(history, "moments", {})
    doc, edge, _ = small_doc()
    first = run(store.checksum(doc, edge))
    store.put(doc, edge, [STROKE], first)
    assert run(history.state(doc, edge)) == (True, first)
    edge.pixels = b"\1"
    second = run(store.checksum(doc, edge))
    store.put(doc, edge, [STROKE, STROKE], second)
    assert run(history.state(doc, edge)) == (True, second)
    edge.pixels = b"\0"                                                     # Ctrl+Z
    assert run(history.state(doc, edge)) == (True, first) and len(store.strokes(doc, edge)) == 1
    edge.pixels = b"\1"                                                     # and again forward
    assert run(history.state(doc, edge)) == (True, second) and len(store.strokes(doc, edge)) == 2
    edge.pixels = b"\2"                                                     # the user painted
    in_sync, third = run(history.state(doc, edge))
    assert not in_sync and third not in (first, second) and len(store.strokes(doc, edge)) == 2


@pytest.mark.parametrize("key, data", [("index", b"{"), ("index", b'{"version": 2}'), ("section/", b"no zlib")])
def test_damaged_or_newer_data_gives_a_sentence(key, data):
    doc, edge, _ = small_doc()
    doc.notes["krita-mcp/" + key + (edge.id if key == "section/" else "")] = data
    with pytest.raises(ToolError):
        store.index(doc) if key == "index" else store.strokes(doc, edge)


# ---- pictures ----

def test_area_and_size():
    canvas = [0, 0, 400, 300]
    assert pictures.wanted_area(None, canvas) == canvas
    assert pictures.wanted_area([10.5, -5, 20, 30], canvas) == [10, 0, 21, 25]
    for bad in ([500, 0, 10, 10], [0, 0, 0, 5], [0, 0, 5], "all", [0, 0, float("nan"), 5], [True, 0, "3", 1]):
        with pytest.raises(ToolError):
            pictures.wanted_area(bad, canvas)
    assert pictures.scaled_size(400, 300, 100) == (100, 75) and pictures.scaled_size(40, 30, 100) == (40, 30)
    assert pictures.scaled_size(5000, 1, 100) == (100, 1)


def test_show_only_keeps_folders_contents_and_masks():
    mask, hidden = Node("mask", type="transparencymask"), Node("hidden")
    hidden.on = False
    edge = Node("edge", mask)
    left = Node("left", edge, hidden, type="grouplayer")
    other = Node("other")
    root = Node("root", left, other, type="grouplayer")
    pictures.show_only(root, {edge.id})
    assert (left.on, edge.on, mask.on, other.on) == (True, True, True, False)
    left.on, other.on = False, True
    pictures.show_only(root, {left.id})
    assert (left.on, edge.on, hidden.on, other.on) == (True, True, False, False)


def test_changed_area():
    before = bytes(4 * 20 * 10)
    after = bytearray(before)
    assert changes.changed_area(before, bytes(after), 20) is None
    for x, y in ((3, 2), (17, 2), (5, 8)):
        after[(y * 20 + x) * 4 + 1] = 9
    assert changes.changed_area(before, bytes(after), 20) == [3, 2, 15, 7]


def test_changed_layers():
    before = {1: ("a", "x"), 2: ("b", "x"), 3: ("c", "x")}
    after = {1: ("a", "x"), 2: ("b", "y"), 4: ("d", "x")}
    assert changes.changed_layers(before, after) == ["b", "d", "c"]


def test_a_message_goes_to_the_agent_that_worked_last(monkeypatch):
    monkeypatch.setattr(changes, "waiting", {("one", "p"), ("two", "p")})
    monkeypatch.setattr(changes, "worked", {"p": "one"})
    assert changes.is_for("one", "p") and not changes.is_for("two", "p")
    changes.waiting.discard(("one", "p"))
    assert changes.is_for("two", "p")


def test_notes_that_nobody_read_are_kept(monkeypatch):
    monkeypatch.setattr(changes, "messages", {})
    for note in ("one", "", "two"):
        changes.send("p", note)
    assert changes.messages == {"p": "one\ntwo"}


def test_no_personal_paths_in_the_plugin():
    for file in pathlib.Path(paths.__file__).parent.glob("*.py"):
        text = file.read_text()
        assert text.startswith("# SPDX-License-Identifier: GPL-3.0-or-later") and "/Users/" not in text, file


def test_the_drawing_folder_comes_from_the_environment_or_the_shared_file(tmp_path, monkeypatch):
    from common import config
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("KRITA_CORE_DRAWINGS", raising=False)
    assert config.drawings() is None
    with pytest.raises(ToolError, match="no drawing folder"):
        paths.folder()
    file = pathlib.Path(config.file())
    file.parent.mkdir(parents=True)
    (tmp_path / "art").mkdir()
    file.write_text('{"drawings": "~/art"}')
    assert paths.folder() == str((tmp_path / "art").resolve())
    file.write_text('{"drawings": "~"}')                                    # never the whole home folder
    with pytest.raises(ToolError):
        paths.folder()
    monkeypatch.setenv("KRITA_CORE_DRAWINGS", str(tmp_path / "art"))
    assert config.drawings() == str(tmp_path / "art")


def test_the_skill_page_is_up_to_date():
    from tools import krita_methods
    page = (pathlib.Path(__file__).parents[2] / "skill/krita-methods.md").read_text()
    assert page.split(krita_methods.START)[1].split(krita_methods.END)[0] == f"\n{krita_methods.page()}"


# ---- saving ----

class Open:
    def width(self):
        return 100


def test_saving_waits_for_krita_s_own_automatic_copy():
    answers = [False, False, True]
    assert run(nodes.saved(Open(), lambda: answers.pop(0))) is True and answers == []


def test_saving_gives_up_in_the_end():
    assert run(nodes.saved(Open(), lambda: False, seconds=0.3)) is False
