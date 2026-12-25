# SPDX-License-Identifier: MIT
"""Checks for the shared formats in docs/formats.md. No Krita needed."""
import re

TOOLS = ("hello documents open save render draw edit strokes undo brushes make_brush frame krita changes wait result").split()
STATES = ("waiting", "painting", "ready")
COLOR = re.compile(r"#[0-9a-fA-F]{6}$")


def need(ok, text):
    if not ok:
        raise ValueError(text)


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")


def check_request(m):
    need(set(m) == {"id", "tool", "args"}, "a request has id, tool and args")
    need(isinstance(m["id"], str) and m["id"], "id is text")
    need(m["tool"] in TOOLS, f"unknown tool {m['tool']}")
    need(isinstance(m["args"], dict), "args is an object")


def check_reply(m):
    kinds = [k for k in ("ok", "error", "state") if k in m]
    need("id" in m and len(kinds) == 1, "a reply has an id and exactly one of ok, error, state")
    need(set(m) <= {"id", "ok", "error", "state", "closest"}, "unknown field in reply")
    need(kinds[0] != "state" or m["state"] in STATES, "unknown state")
    need(kinds[0] != "error" or (isinstance(m["error"], str) and m["error"]), "error is a sentence")


def check_job(j):
    need(set(j) == {"doc", "layer", "frame", "clear", "inside", "items"}, "a job has doc, layer, frame, clear, inside, items")
    need(isinstance(j["frame"], int) and j["frame"] >= 0, "frame is 0 or more")
    for i in j["items"]:
        need(0 <= i["opacity"] <= 1, "opacity is 0 to 1")
        if i["kind"] == "stroke":
            need(COLOR.match(i["color"]) and i["size"] > 0 and isinstance(i["seed"], int), "color, size and seed")
            need(i["pens"] and all(len(p) == 6 and all(map(number, p)) for p in i["pens"]), "a pen is six numbers")
            need(all(0 <= p[2] <= 1 and abs(p[3]) <= 60 and abs(p[4]) <= 60 for p in i["pens"]), "pressure 0 to 1, tilt -60 to 60")
        elif i["kind"] == "fill":
            need(COLOR.match(i["color"]) and i["soften"] >= 0 and all(len(c) > 2 for c in i["contours"]), "a contour has 3 or more points")
        elif i["kind"] == "image":
            need(len(i["matrix"]) == 6 and all(map(number, i["matrix"])), "matrix is six numbers")
        elif i["kind"] == "wait":
            need(isinstance(i["steps"], int) and i["steps"] > 0, "steps")
        elif i["kind"] == "tilt":
            need(number(i["x"]) and number(i["y"]), "x and y in degrees")
        elif i["kind"] != "dry":
            raise ValueError(f"unknown kind {i['kind']}")


def check_stroke(s):
    need({"n", "order", "frame", "painter", "opacity"} <= set(s), "n, order, frame, painter, opacity")
    if not any(k in s for k in ("points", "path", "image")):        # something that happens between strokes of watercolour
        need(sum(k in s for k in ("wait", "dry", "tilt")) == 1, "exactly one of points, path, image, wait, dry, tilt")
        need("wait" not in s or (isinstance(s["wait"], int) and 0 < s["wait"] <= 5000), "wait is 1 to 5000 steps")
        need("dry" not in s or s["dry"] is True, "dry is true")
        need("tilt" not in s or (len(s["tilt"]) == 2 and all(map(number, s["tilt"]))), "tilt is [x, y] in degrees")
        return
    need(sum(k in s for k in ("points", "path", "image")) == 1, "exactly one of points, path, image")
    if "image" not in s and "fill" not in s:
        need({"brush", "size", "color", "seed", "erase", "curve"} <= set(s), "brush, size, color, seed, erase, curve")


def check_stored(index, section):
    need(index["version"] == 1, "version 1")
    ns = [s["n"] for s in section["strokes"]]
    need(len(ns) == len(set(ns)), "n is never used twice")
    for s in section["strokes"]:
        check_stroke(s)
        need(s["order"] < index["next_order"], "order is below next_order")
