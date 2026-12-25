# SPDX-License-Identifier: MIT
"""One labelled picture. usage: compare.py <target.png> <folder>"""
import sys
from PIL import Image, ImageDraw, ImageFont
target, out = sys.argv[1:]; H = 560; font = ImageFont.load_default(28)
rows = [("Target, made by an image generator (strokes only)", [target]), ("Bent pictures of whole strokes", [f"{out}/{n}-pictures.png" for n in ("five", "pear", "field")]),
        ("Krita's own best thick brush: m) RGBA 02 Thickpaint", [f"{out}/{n}-thickpaint.png" for n in ("five", "pear", "field")]), ("Our own oil engine, running inside Krita", [f"{out}/{n}-oil.png" for n in ("five", "pear", "field")])]
sheet = Image.new("RGB", (2600, 4 * (H + 60)), "white"); d = ImageDraw.Draw(sheet); y = 0
for label, files in rows:
    d.text((12, y + 12), label, fill="black", font=font); x = 0
    for f in files:
        im = Image.open(f).convert("RGB")
        if "pear-" in f: im = im.crop((1080, 0, 1800, 490))
        im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS); sheet.paste(im, (x, y + 56)); x += im.width + 10
    y += H + 60
sheet.crop((0, 0, x - 10, y)).save(f"{out}/comparison.png")
