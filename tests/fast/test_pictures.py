# SPDX-License-Identifier: MIT
import subprocess

import pytest
from PIL import Image, ImageDraw
from common import geometry as g
from server import pictures as pic, video


def dots(size, *places, paper="white"):
    im = Image.new("RGBA", size, paper)
    for x, y, c in places:
        ImageDraw.Draw(im).rectangle([x - 2, y - 2, x + 2, y + 2], fill=c)
    return im


def pink(px):
    return px[1] < 200 and px[0] > 200 and px[2] > 100


def test_grid_lines_stand_on_document_pixels():
    im = pic.with_grid(Image.new("RGB", (400, 200), "white"), [100, 50, 200, 100], 50)      # scale 2
    left, top = pic.MARGIN
    assert im.size == (400 + left, 200 + top)
    row, column = 30, 30
    assert [x for x in range(400) if pink(im.getpixel((left + x, top + row)))] == [0, 100, 200, 300, 399]
    assert [y for y in range(200) if pink(im.getpixel((left + column, top + y)))] == [0, 100, 199]
    assert any(im.getpixel((x, top + 100)) != (255, 255, 255) for x in range(left - 1))      # a number in the margin
    with pytest.raises(ValueError, match="too fine"):
        pic.with_grid(Image.new("RGB", (100, 100)), [0, 0, 1000, 1000], 10)


def test_layout_and_together():
    assert pic.layout(100, 100, 1)[0] == 1
    columns, scale = pic.layout(1000, 1000, 2)
    assert columns == 2 and 1000 * scale * 2 + pic.GAP == pytest.approx(pic.MAX_VIEW)
    assert pic.layout(1600, 400, 2)[0] == 1                                                   # wide pictures go below each other
    for n in (2, 3, 7, 12):
        columns, scale = pic.layout(640, 480, n, grid=True)
        size = (int(640 * scale), int(480 * scale))
        shown = [pic.with_grid(Image.new("RGB", size), [0, 0, 640, 480], 100) for _ in range(n)]
        assert max(pic.together(shown, ["t"] * n, columns).size) <= pic.MAX_VIEW


def test_reference_shows_the_same_place():
    # half as large as the drawing: its dot at (30, 20) belongs to document pixel (60, 40)
    ref = dots((100, 50), (30, 20, "red"))
    out, k = pic.reference(ref, (200, 100), [40, 20, 40, 40], (160, 160))
    assert k == 2 and out.getpixel((80, 80))[1] < 30 and out.getpixel((20, 20))[:3] == (255, 255, 255)
    square, k = pic.reference(ref, (200, 200), [0, 0, 200, 200], (200, 200))                  # other proportions: in the middle
    assert square.getpixel((60, 90))[1] < 30 and square.getpixel((5, 20))[:3] == (208, 208, 208)
    assert pic.reference(ref, (200, 200), [0, 0, 10, 10], (50, 50))[0].getpixel((5, 5))[:3] == (208, 208, 208)


def test_exact_colors():
    im = dots((20, 20), (5, 5, (1, 2, 3, 255)), (10, 10, (9, 9, 9, 0)))
    got = pic.colors_at(im, [100, 200, 20, 20], [[105.9, 205], [110, 210], [90, 200]])
    assert got[0] == {"at": [105.9, 205], "color": "#010203"}
    assert got[1]["color"] is None and got[1]["opacity"] == 0 and got[2]["color"] is None
    assert pic.color("rgb(255, 0, 16)") == "#ff0010"
    with pytest.raises(ValueError):
        pic.color("blackish")


def test_shape_mask_is_dark_inside():
    m = pic.shape_mask((100, 100), [[10, 10], [60, 10], [60, 60], [10, 60]])
    assert (m.getpixel((30, 30)), m.getpixel((80, 30)), m.getpixel((5, 5))) == (0, 255, 255)
    assert sum(m.histogram()[:128]) == pytest.approx(2500, abs=110)
    with pytest.raises(ValueError):
        pic.shape_mask((10, 10), [[20, 20], [30, 20], [30, 30]])


def test_edits():
    im = dots((100, 60), (50, 30, "red"))
    cut, box = pic.crop(im, [40, 20, 200, 20])
    assert cut.size == (60, 20) and box[:2] == (40, 20) and cut.getpixel((10, 10)) == (255, 0, 0, 255)
    shape, _ = pic.crop(im, [[40, 20], [60, 20], [40, 40]])
    assert shape.size == (20, 20) and shape.getpixel((2, 2))[3] == 255 and shape.getpixel((18, 18))[3] == 0
    gone = pic.clear(im, "#ffffff")
    assert gone.getpixel((0, 0))[3] == 0 and gone.getpixel((50, 30)) == (255, 0, 0, 255)
    mask = Image.new("L", (100, 60), 255)
    mask.paste(0, (0, 0, 50, 60))
    done, _ = pic.prepare({"crop": [40, 0, 20, 60]}, im, mask.convert("RGBA"), (500, 500))
    assert done.getpixel((9, 5))[3] == 255 and done.getpixel((11, 5))[3] == 0                 # the mask was cropped too


def test_adjust():
    im = Image.new("RGBA", (40, 40), (200, 100, 100, 128))
    at = lambda **how: pic.adjust(im, how).getpixel((20, 20))
    assert at(brightness=-1) == (0, 0, 0, 128) and at() == (200, 100, 100, 128)
    r, gr, b, a = at(saturation=-1)
    assert r == gr == b and a == 128
    r, gr, b, _ = at(hue=120)
    assert gr > 195 and abs(r - 100) < 4 and abs(b - 100) < 4                                 # red turned to green
    edge = Image.new("RGBA", (100, 20), (255, 0, 0, 255))
    edge.paste((255, 0, 0, 0), (50, 0, 100, 20))
    soft = pic.adjust(edge, {"blur": 4}, (2, 2))
    assert soft.getpixel((49, 10))[0] > 250 and 100 < soft.getpixel((49, 10))[3] < 170 and soft.getpixel((60, 10))[3] == 0


def test_placing_an_image():
    im = Image.new("RGBA", (200, 100))
    _, m = pic.prepare({"at": [500, 300], "width": 100}, im, None, (1000, 1000))
    assert g.apply(m, 0, 0) == (450, 275) and g.apply(m, 200, 100) == (550, 325)
    _, m = pic.prepare({"at": [500, 300], "width": 100, "height": 100, "turn": 90}, im, None, (1000, 1000))
    assert g.apply(m, 0, 0) == pytest.approx((550, 250))                                      # top left turns to top right
    _, m = pic.prepare({"mirror": "x"}, im, None, (1000, 600))
    assert g.apply(m, 0, 0) == (600, 250)


def test_four_corners():
    im = Image.new("RGBA", (200, 100), "white")
    im.paste((255, 0, 0, 255), (0, 0, 100, 50))                                               # the top left quarter is red
    quad = [[100, 100], [300, 120], [280, 260], [120, 240]]
    out, m = pic.prepare({"corners": quad}, im, None, (999, 999))
    assert m == [1, 0, 0, 1, 100, 100] and out.size == (200, 160)
    place = g.quad([0, 0, 200, 100], quad)
    look = lambda x, y: out.getpixel(tuple(round(v - 100) for v in place(x, y)))
    assert look(50, 25) == (255, 0, 0, 255) and look(94, 45) == (255, 0, 0, 255)
    assert look(106, 25)[:3] == (255, 255, 255) and look(50, 56)[:3] == (255, 255, 255)
    assert out.getpixel((2, 150))[3] == 0


def test_brush_pictures():
    im = dots((2000, 1000), (1000, 500, "black"))
    ink = pic.tip(im, "ink")
    assert ink.mode == "L" and ink.size == (1024, 512) and ink.getpixel((0, 0)) == 255
    with pytest.raises(ValueError, match="empty"):
        pic.tip(Image.new("RGBA", (10, 10), (0, 0, 0, 0)), "ink")
    ramp = Image.new("RGBA", (30, 10), (0, 0, 0, 255))
    ramp.paste((90, 90, 90, 255), (10, 0, 20, 10))
    ramp.paste((255, 255, 255, 255), (20, 0, 30, 10))
    height = pic.tip(ramp, "height")
    assert [height.getpixel((x, 5)) for x in (5, 15, 25)] == [(0, 0, 0, 0), (90, 90, 90, 27), (255, 255, 255, 255)]      # furrows cover less
    with pytest.raises(ValueError, match="all black"):
        pic.tip(Image.new("RGBA", (10, 10), "black"), "height")


def test_texture_repeats_without_a_seam():
    ramp = Image.linear_gradient("L").convert("RGBA")                                         # the worst case: dark to light
    for im in (ramp, ramp.transpose(Image.Transpose.TRANSPOSE)):
        s = pic.texture(im)
        across = max(abs(s.getpixel((0, y)) - s.getpixel((s.width - 1, y))) for y in range(s.height))
        down = max(abs(s.getpixel((x, 0)) - s.getpixel((x, s.height - 1))) for x in range(s.width))
        assert max(across, down) < 12


def test_reading(tmp_path):
    (tmp_path / "a.png").write_text("not a picture")
    Image.new("RGB", (9000, 2)).save(tmp_path / "b.png")
    Image.new("RGB", (5, 5)).save(tmp_path / "c.bmp")
    for name in ("a.png", "b.png", "c.bmp", "none.png"):
        with pytest.raises(ValueError, match=name):
            pic.read(tmp_path / name, name)


def test_encode_turns_huge_pictures_into_jpeg():
    assert pic.encode(Image.new("RGBA", (50, 50)))[1] == "png"
    noise = Image.merge("RGB", [Image.effect_noise((1200, 1200), 90) for _ in range(3)])
    assert pic.encode(noise)[1] == "jpeg"


@pytest.mark.parametrize("name", ["clip.mp4", "clip.gif"])
def test_video(tmp_path, name):
    try:
        program = video.ffmpeg()
    except ValueError:
        pytest.skip("no ffmpeg")
    for i in range(6):
        Image.new("RGB", (101, 51), (40 * i, 0, 255 - 40 * i)).save(tmp_path / f"{i:05d}.png")
    video.join(tmp_path, tmp_path / name, 12)
    subprocess.run([program, "-v", "error", "-i", tmp_path / name, "-fps_mode", "passthrough", tmp_path / "back%d.png"], check=True)
    back = sorted(tmp_path.glob("back*.png"))
    assert len(back) == 6
    r, _, b = Image.open(back[5]).convert("RGB").getpixel((50, 25))
    assert abs(r - 200) < 12 and abs(b - 55) < 12


def test_video_errors(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match=r"\.mp4 or \.gif"):
        video.join(tmp_path, tmp_path / "a.avi", 24)
    monkeypatch.setenv("KRITA_CORE_FFMPEG", "/nowhere")
    monkeypatch.setenv("PATH", "")
    with pytest.raises(ValueError, match="no ffmpeg"):
        video.ffmpeg()
