# SPDX-License-Identifier: GPL-3.0-or-later
"""The watercolour rules without Krita: compiled alone, on a small sheet."""
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).parents[2]
SCENE = """canvas 420 300
tilt 0 0.03
fill 8 #2f5fa8 0.8 1.2 0 1 4 20 20 1 200 20 1 200 280 1 20 280 1
wait 90
stroke 50 #ffffff 0 3 0 2 2 100 140 1 104 142 1
stroke 40 burnt_sienna 0.9 1.1 0 3 3 230 60 0.8 320 90 1 400 60 0.7
stroke 30 #3f7a4a 0.9 0.3 0 4 2 230 200 1 400 210 1
dry
fill 8 #c0392b 1 1.2 0 5 4 240 120 1 400 120 1 400 180 1 240 180 1
"""


@pytest.fixture(scope="module")
def render(tmp_path_factory):
    if not shutil.which("clang++"):
        pytest.skip("no clang++")
    folder = tmp_path_factory.mktemp("water")
    subprocess.run(["clang++", "-std=c++17", "-O2", "-fno-math-errno", "-o", folder / "render", ROOT / "tests/water/render.cpp", ROOT / "plugin/lib/water.cpp"], check=True)

    def run(scene, threads):
        (folder / "in.txt").write_text(scene)
        subprocess.run([folder / "render", folder / "in.txt", folder / "out.ppm", str(threads)], check=True, capture_output=True)
        return (folder / "out.ppm").read_bytes()
    return run


def test_the_number_of_threads_changes_nothing(render):
    one = render(SCENE, 1)
    assert one == render(SCENE, 4) == render(SCENE, 3)


def test_a_colour_comes_out_as_asked(render):
    data = render(SCENE, 4)[-420 * 300 * 3:]
    pixels = [data[(y * 420 + x) * 3 + k] for k in range(3) for y in range(135, 165) for x in range(270, 370)]
    mean = [sum(pixels[k * 3000:(k + 1) * 3000]) / 3000 for k in range(3)]
    assert all(abs(m - c * w / 255) < 6 for m, c, w in zip(mean, (0xC0, 0x39, 0x2B), (250, 248, 241))), mean


def test_paint_spreads_on_wet_paper_and_not_on_dry(render):
    """Two strokes with a gap of 30 pixels between them: on wet paper they meet."""
    strokes = "stroke 50 #2f5fa8 0.9 1.2 0 1 3 60 150 1 100 150 1 160 150 1\nstroke 50 #2f5fa8 0.9 1.2 0 2 3 240 150 1 300 150 1 360 150 1\n"
    def gap(first):                                     # how much of the red light is missing in the middle, against the strokes
        data = render("canvas 420 300\n" + first + strokes, 4)[-420 * 300 * 3:]
        red = lambda x0, x1: sum(data[(y * 420 + x) * 3] for y in range(140, 160) for x in range(x0, x1)) / 20 / (x1 - x0)
        return (250 - red(196, 204)) / (250 - red(90, 130))
    assert gap("") < .02
    assert gap("fill 8 #ffffff 0 1.4 0 9 4 10 10 1 410 10 1 410 290 1 10 290 1\n") > .15


def test_the_version_of_the_rules_is_the_same_everywhere():
    asked = re.search(r"RULES = (\d+)", (ROOT / "plugin/lib/water.h").read_text())[1]
    assert asked == re.search(r"^RULES = (\d+)", (ROOT / "plugin/krita_core/painting.py").read_text(), re.M)[1]
