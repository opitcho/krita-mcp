# SPDX-License-Identifier: MIT
"""Compare drawings with their originals, and make a page where a person scores them.

usage: python tests/evaluation/score.py RUNS [--pictures FOLDER] [--list pictures.json]

RUNS holds one folder per drawing. Its name is the picture id, or the id, a dash and a note:
    A1/result.png             the drawing
    A1/points.json            {"<landmark name>": [x, y], ...} as shares of the drawing's width and height,
                              or null for a landmark that is not in the drawing. Marked by a person or an agent.
    A1/log.jsonl              the server log of this drawing, one call per line (optional)
    A1-own-brushes/...        the same picture, drawn in another way

FOLDER holds the originals. Without --pictures, the environment variable KRITA_EVAL_PICTURES is used.

Written into RUNS: measured.json, and page.html, which saves the person's scores as person.json.

A line of the log is a JSON object with `tool` and `time` (seconds, when the call arrived). `seconds` is how long
the call took. A refused call has `error`, the sentence that the agent got.
"""
import argparse, html, json, os, pathlib, urllib.parse
from PIL import Image, ImageChops, ImageFilter, ImageStat

HERE = pathlib.Path(__file__).parent
SIDE = 400                                  # both pictures are compared at this width
BLUR = 8                                    # 2 percent of the width: strokes disappear, areas of light and dark stay
QUESTIONS = {"by_hand": "Does it look made by hand?", "captures": "Does it capture the original?"}


def landmarks(picture, points):
    """Distance between matching points, as a share of the picture width."""
    names = [m["name"] for m in picture["landmarks"]]
    unknown = sorted(set(points) - set(names))
    if unknown:
        raise ValueError(f"{picture['id']} has no landmark {unknown[0]!r}. It has: {', '.join(names)}")
    tall = picture["height"] / picture["width"]
    each = {}
    for m in picture["landmarks"]:
        p = points.get(m["name"])
        each[m["name"]] = None if p is None else round(((p[0] - m["x"]) ** 2 + ((p[1] - m["y"]) * tall) ** 2) ** 0.5, 4)
    found = [d for d in each.values() if d is not None]
    return {"mean_distance": round(sum(found) / len(found), 4) if found else None, "found": len(found), "of": len(each), "each": each}


def light(file, size):
    im = Image.open(file).convert("RGBA")
    im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im)
    return im.convert("L").resize(size).filter(ImageFilter.GaussianBlur(BLUR))


def light_and_dark(original, result):
    """Both from 0 to 1. `difference` ignores the direction; `lighter` is below 0 when the drawing is too dark."""
    w, h = Image.open(original).size
    size = (SIDE, max(1, round(SIDE * h / w)))
    a, b = light(original, size), light(result, size)
    mean = lambda im: ImageStat.Stat(im).mean[0] / 255
    return {"difference": round(mean(ImageChops.difference(a, b)), 4), "lighter": round(mean(b) - mean(a), 4)}


def log(file):
    calls = [json.loads(line) for line in file.read_text().splitlines() if line.strip()]
    tools = {}
    for c in calls:
        tools[c["tool"]] = tools.get(c["tool"], 0) + 1
    end = max((c["time"] + c.get("seconds", 0) for c in calls), default=0)
    refused = [c["error"] for c in calls if c.get("error")]
    return {"calls": len(calls), "tools": tools, "seconds": round(end - min((c["time"] for c in calls), default=0), 1),
            "refused": len(refused), "refusals": refused}


def score(folder, picture, pictures):
    original, result = pictures / picture["file"], folder / "result.png"
    size, shape = Image.open(result).size, picture["width"] / picture["height"]
    points, lines = folder / "points.json", folder / "log.jsonl"
    return {"name": folder.name, "id": picture["id"], "size": list(size), "same_shape": abs(size[0] / size[1] / shape - 1) < 0.02,
            "landmarks": landmarks(picture, json.loads(points.read_text())) if points.exists() else None,
            "light": light_and_dark(original, result),
            "log": log(lines) if lines.exists() else None}


def page(scores, runs, pictures, files):
    def src(path):
        return html.escape(urllib.parse.quote(os.path.relpath(path, runs)))
    parts = []
    for s in scores:
        name = html.escape(s["name"])
        fields = "".join(
            f'<fieldset data-name="{name}" data-question="{key}"><legend>{text}</legend>' +
            "".join(f'<label><input type="radio" name="{name}/{key}" value="{n}">{n}</label>' for n in range(1, 6)) + "</fieldset>"
            for key, text in QUESTIONS.items())
        parts.append(f'<section><h2>{name}</h2><div class="pair">'
                     f'<figure><img src="{src(pictures / files[s["id"]])}" alt="original"><figcaption>Original</figcaption></figure>'
                     f'<figure><img src="{src(runs / s["name"] / "result.png")}" alt="drawing"><figcaption>Drawing</figcaption></figure></div>'
                     f'{fields}<details><summary>Measured</summary><pre>{html.escape(json.dumps(s, indent=1))}</pre></details></section>')
    return PAGE.replace("SECTIONS", "\n".join(parts))


PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Drawings and originals</title>
<style>
body { font: 16px system-ui, sans-serif; margin: 2rem; background: #fff; color: #222 }
.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem }
figure { margin: 0 } img { width: 100%; max-height: 85vh; object-fit: contain }
fieldset { display: inline-block; margin: .5rem 1rem .5rem 0 } label { margin-right: 1rem }
section { margin-bottom: 4rem } .bar { position: sticky; bottom: 0; background: #fff; padding: 1rem 0; border-top: 1px solid #ccc }
</style></head><body>
<h1>Drawings and originals</h1><p>1 is the lowest score, 5 the highest.</p>
SECTIONS
<div class="bar"><button id="save">Save scores</button> <span id="left"></span></div>
<script>
const sets = [...document.querySelectorAll("fieldset")];
function read() {
  const out = {}; let left = 0;
  for (const f of sets) {
    const on = f.querySelector("input:checked");
    (out[f.dataset.name] ??= {})[f.dataset.question] = on ? Number(on.value) : null;
    if (!on) left++;
  }
  document.getElementById("left").textContent = left ? "empty scores: " + left : "all scores given";
  return out;
}
document.addEventListener("change", read);
document.getElementById("save").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(read(), null, 1)], {type: "application/json"}));
  a.download = "person.json"; a.click();
};
read();
</script></body></html>
"""


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("runs", type=pathlib.Path)
    a.add_argument("--pictures", type=pathlib.Path, default=os.environ.get("KRITA_EVAL_PICTURES"))
    a.add_argument("--list", type=pathlib.Path, default=HERE / "pictures.json")
    a = a.parse_args(argv)
    if not a.pictures:
        raise SystemExit("Give the folder with the originals: --pictures FOLDER, or KRITA_EVAL_PICTURES")
    runs, pictures = a.runs.resolve(), pathlib.Path(a.pictures).resolve()
    known = {p["id"]: p for p in json.loads(a.list.read_text())}
    scores = []
    for file in sorted(runs.glob("*/result.png")):
        key = file.parent.name.split("-")[0]
        if key not in known:
            raise SystemExit(f"{file.parent.name}: no picture {key} in {a.list.name}")
        scores.append(score(file.parent, known[key], pictures))
    if not scores:
        raise SystemExit(f"no */result.png in {a.runs}")
    (runs / "measured.json").write_text(json.dumps(scores, indent=1) + "\n")
    (runs / "page.html").write_text(page(scores, runs, pictures, {k: p["file"] for k, p in known.items()}))
    for s in scores:
        m, l = s["landmarks"], s["log"]
        print(s["name"], f"distance {m['mean_distance']} ({m['found']} of {m['of']})" if m else "no points",
              f"light {s['light']['difference']} ({s['light']['lighter']:+})",
              f"{l['calls']} calls, {l['seconds']} s, {l['refused']} refused" if l else "no log", "" if s["same_shape"] else "OTHER SHAPE")


if __name__ == "__main__":
    main()
