# SPDX-License-Identifier: MIT
import json, pathlib
import pytest
from PIL import Image, ImageChops, ImageDraw
from tests.evaluation import score

LIST = pathlib.Path(score.__file__).with_name("pictures.json")


def scene(boxes):
    im = Image.new("RGB", (300, 200), "#e0e0e0")
    for b in boxes:
        ImageDraw.Draw(im).rectangle(b, fill="#303030")
    return im


ORIGINAL = scene([(30, 40, 120, 150)])
MARKS = [{"name": f"mark {i}", "x": 0.1 + i * 0.05, "y": 0.2 + i * 0.05} for i in range(10)]
SAME = {m["name"]: [m["x"], m["y"]] for m in MARKS}


@pytest.fixture
def run(tmp_path):
    """Scores made-up drawings: run({"T1": (picture, points)})"""
    (tmp_path / "originals").mkdir()
    ORIGINAL.save(tmp_path / "originals/one.png")
    (tmp_path / "list.json").write_text(json.dumps([{"id": "T1", "file": "one.png", "width": 300, "height": 200, "landmarks": MARKS}]))

    def go(results, log=None):
        for name, (im, points) in results.items():
            d = tmp_path / "runs" / name; d.mkdir(parents=True)
            im.save(d / "result.png"); (d / "points.json").write_text(json.dumps(points))
            if log is not None:
                (d / "log.jsonl").write_text("\n".join(map(json.dumps, log)))
        score.main([str(tmp_path / "runs"), "--pictures", str(tmp_path / "originals"), "--list", str(tmp_path / "list.json")])
        return {s["name"]: s for s in json.loads((tmp_path / "runs/measured.json").read_text())}
    return go


def test_identical(run):
    s = run({"T1": (ORIGINAL, SAME)})["T1"]
    assert s["landmarks"]["mean_distance"] == 0 and s["landmarks"]["found"] == 10
    assert s["light"] == {"difference": 0, "lighter": 0} and s["same_shape"]


def test_shifted_is_measured_in_picture_widths(run):
    right = {k: [x + 0.1, y] for k, (x, y) in SAME.items()}
    down = {k: [x, y + 0.15] for k, (x, y) in SAME.items()}      # 30 of 200 pixels, the same as 0.1 of the width
    r = run({"T1-right": (ImageChops.offset(ORIGINAL, 30, 0), right), "T1-down": (ImageChops.offset(ORIGINAL, 0, 30), down)})
    for s in r.values():
        assert s["landmarks"]["mean_distance"] == pytest.approx(0.1, abs=1e-3)
        assert s["light"]["difference"] > 0.05 and abs(s["light"]["lighter"]) < 0.01


def test_too_dark(run):
    s = run({"T1": (ORIGINAL.point(lambda v: v // 2), SAME)})["T1"]
    assert s["landmarks"]["mean_distance"] == 0
    assert s["light"]["lighter"] < -0.2 and s["light"]["difference"] == pytest.approx(-s["light"]["lighter"], abs=1e-3)


def test_wrong_picture_is_worse_than_a_shifted_one(run):
    wrong = scene([(180, 10, 290, 190)])
    r = run({"T1-near": (ImageChops.offset(ORIGINAL, 6, 0), {k: [x + 0.02, y] for k, (x, y) in SAME.items()}),
             "T1-wrong": (wrong, {k: [1 - x, y] for k, (x, y) in list(SAME.items())[:4]} | {"mark 9": None})})
    near, bad = r["T1-near"], r["T1-wrong"]
    assert bad["landmarks"]["found"] == 4 and bad["landmarks"]["each"]["mark 9"] is None
    assert bad["landmarks"]["mean_distance"] > 5 * near["landmarks"]["mean_distance"]
    assert bad["light"]["difference"] > 5 * near["light"]["difference"]


def test_other_shape_and_unknown_landmark(run):
    assert not run({"T1": (ORIGINAL.resize((200, 200)), SAME)})["T1"]["same_shape"]
    with pytest.raises(ValueError, match="mark 0"):
        run({"T1-bad": (ORIGINAL, {"nose": [0, 0]})})


def test_log(run):
    lines = [{"tool": "open", "time": 100, "seconds": 1}, {"tool": "draw", "time": 110, "seconds": 5},
             {"tool": "draw", "time": 130, "seconds": 2.5, "error": "a point is outside the drawing"}]
    s = run({"T1": (ORIGINAL, SAME)}, lines)["T1"]["log"]
    assert (s["calls"], s["seconds"], s["refused"]) == (3, 32.5, 1) and s["tools"] == {"open": 1, "draw": 2}


def test_page(run, tmp_path):
    run({"T1": (ORIGINAL, SAME), "T1-own-brushes": (ORIGINAL, SAME)})
    text = (tmp_path / "runs/page.html").read_text()
    assert text.count("<fieldset") == 4 and text.count('type="radio"') == 20
    assert 'src="../originals/one.png"' in text and 'src="T1-own-brushes/result.png"' in text
    assert str(tmp_path) not in text


def test_the_list_of_pictures():
    pictures = json.loads(LIST.read_text())
    assert [p["id"] for p in pictures] == [f"A{i}" for i in range(1, 9)]
    for p in pictures:
        names = [m["name"] for m in p["landmarks"]]
        assert len(names) == len(set(names)) == 10 and p["why"] and p["does_not_match"]
        assert p["file"].startswith(p["id"] + "-") and "/" not in p["file"]
        assert all(0 <= m["x"] <= 1 and 0 <= m["y"] <= 1 for m in p["landmarks"])
