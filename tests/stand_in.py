# SPDX-License-Identifier: MIT
"""A stand-in for the plugin inside Krita. It speaks docs/formats.md over a socket and keeps simple state.

It paints with Pillow: thin lines and flat shapes, just enough to see where something is. It can be slow, break the
connection, or refuse, as a test asks. Every message in both directions is checked against common/formats.py.
"""
import json
import os
import socket
import tempfile
import threading
import time

from PIL import Image, ImageDraw

from common import formats, strokes as st


class Refuse(Exception):
    def __init__(self, text, closest=()):
        super().__init__(text)
        self.closest = list(closest)


class StandIn:
    def __init__(self, path, answer_within=45):
        self.path, self.answer_within = str(path), answer_within
        self.docs = {}               # path -> {width, height, fps, layers: {name: {frame: [strokes]}}, last: {}}
        self.seen = []               # every request, in order
        self.painted = 0             # how many requests really changed something
        self.known = {}              # id -> {"done": Event, "reply": ..., "state": ...}
        self.slow = {}               # tool -> seconds of work
        self.break_after = []        # tools after which the connection breaks once, before the answer
        self.refuse = {}             # tool -> Refuse, once
        self.messages, self.button = {}, threading.Condition()
        self.turn, self.guard = threading.Lock(), threading.Lock()
        self.temp = tempfile.mkdtemp(prefix="stand-in-")
        self.problems = []           # what the server did wrong
        self.connections = []
        self.start()

    def start(self):
        self.server = socket.socket(socket.AF_UNIX)
        self.server.bind(self.path)
        self.server.listen()
        threading.Thread(target=self.accept, args=(self.server,), daemon=True).start()

    def stop(self):
        self.server.close()
        os.unlink(self.path)
        for conn in self.connections:
            self.hang_up(conn)

    @staticmethod
    def hang_up(conn):
        try:
            conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    # ---- the socket ----

    def accept(self, server):
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            self.connections.append(conn)
            threading.Thread(target=self.read, args=(conn,), daemon=True).start()

    def read(self, conn):
        write = threading.Lock()
        try:
            with conn, conn.makefile("r", encoding="utf-8") as lines:
                for line in lines:
                    message = json.loads(line)
                    try:
                        formats.check_request(message)
                    except ValueError as err:
                        self.problems.append(f"{err}: {line[:200]}")
                    self.seen.append(message)
                    threading.Thread(target=self.answer, args=(conn, write, message), daemon=True).start()
        except OSError:
            pass

    def answer(self, conn, write, message):
        id, tool, args = message["id"], message["tool"], message["args"]
        asked = args["of"] if tool == "result" else id
        with self.guard:
            new = asked not in self.known
            if new and tool != "result":
                self.known[asked] = {"done": threading.Event(), "reply": None}
        if asked not in self.known:
            reply = {"error": f"There is no request with the id {asked}."}
        else:
            if new:
                threading.Thread(target=self.work, args=(asked, tool, args), daemon=True).start()
            if tool in self.break_after:
                self.break_after.remove(tool)
                self.hang_up(conn)
                return
            done = self.known[asked]["done"].wait(self.answer_within)
            reply = self.known[asked]["reply"] if done else {"state": "painting"}
        reply = {"id": id, **reply}
        formats.check_reply(reply)
        with write:
            try:
                conn.sendall((json.dumps(reply) + "\n").encode())
            except OSError:
                pass

    def work(self, id, tool, args):
        try:
            if tool in self.refuse:
                raise self.refuse.pop(tool)
            if tool == "wait":
                reply = {"ok": self.do_wait(**args)}
            else:
                with self.turn:
                    time.sleep(self.slow.get(tool, 0))
                    reply = {"ok": getattr(self, "do_" + tool)(**args)}
        except Refuse as err:
            reply = {"error": str(err), **({"closest": err.closest} if err.closest else {})}
        except Exception as err:
            self.problems.append(f"{tool}: {type(err).__name__}: {err}")
            reply = {"error": f"the stand-in failed: {err}"}
        self.known[id]["reply"] = reply
        self.known[id]["done"].set()

    def calls(self, tool):
        return [m["args"] for m in self.seen if m["tool"] == tool]

    # ---- the tools ----

    def doc(self, doc):
        if doc not in self.docs:
            raise Refuse(f"{doc} is not open in Krita.")
        return self.docs[doc]

    def about(self, path):
        d = self.docs[path]
        return {"doc": path, "path": path, "width": d["width"], "height": d["height"], "fps": d["fps"]}

    def do_hello(self):
        return {"krita": "stand-in", "home": "", "core": True}

    def do_documents(self):
        return {"docs": [self.about(p) for p in self.docs]}

    def do_open(self, path, width=None, height=None, fps=24):
        if path not in self.docs:
            if not os.path.exists(path):
                open(path, "w").close()
            if not path.endswith(".kra"):
                width, height = Image.open(path).size
                path = os.path.splitext(path)[0] + ".kra"
                open(path, "w").close()
            self.docs[path] = {"width": width or 400, "height": height or 300, "fps": fps, "layers": {}}
        layers = []
        for name, frames in self.docs[path]["layers"].items():
            for i in range(1, name.count("/") + 1):
                folder = "/".join(name.split("/")[:i])
                if folder not in [l["name"] for l in layers]:
                    layers.append({"name": folder, "type": "grouplayer", "area": [0, 0, 0, 0], "visible": True, "strokes": 0})
            strokes = frames.get(0, [])
            boxes = [st.bounds(s, brush=True) for s in strokes]
            x, y = min((b[0] for b in boxes), default=0), min((b[1] for b in boxes), default=0)
            area = [x, y, max((b[0] + b[2] for b in boxes), default=0) - x, max((b[1] + b[3] for b in boxes), default=0) - y]
            layers.append({"name": name, "type": "paintlayer", "area": area, "visible": True, "strokes": len(strokes)})
        return {**self.about(path), "layers": layers}

    def do_save(self, doc, path=None, close=False):
        self.doc(doc)
        with open(path or doc, "w") as f:
            f.write("saved")
        return {"path": path or doc}

    def do_draw(self, doc, layer, strokes, brush=None, replace=None, inside=None, frame=0):
        d, brush = self.doc(doc), brush or {}
        if inside:
            assert Image.open(inside).size == (d["width"], d["height"]) and Image.open(inside).mode == "L"
        old = d["layers"].setdefault(layer, {}).setdefault(frame, [])
        n = d.setdefault("next", {}).get(layer, 0)
        new = []
        for s in strokes:
            s = dict(s)
            if "image" in s:
                assert "png" not in s or Image.open(s.pop("png")).size == tuple(s["pixels"])       # a copied image has none
            elif "fill" not in s:
                s = {"brush": brush.get("name", "basic"), "size": brush.get("size", 5), "color": brush.get("color", "#000000"),
                     "erase": False, "seed": 7, "curve": 1, **s}
            s = {"opacity": brush.get("opacity", 1), **s, "n": n, "order": n, "frame": frame, "painter": "krita"}
            st.check(s)
            new.append(s)
            n += 1
        keep = [] if replace == "all" else [s for s in old if s["n"] not in (replace or [])]
        d["layers"][layer][frame] = keep + new
        d["next"][layer] = n
        self.painted += 1
        return {"strokes": [s["n"] for s in new], "area": [0, 0, 1, 1]}

    def do_edit(self, doc, what, **change):
        d, areas = self.doc(doc), {}
        for key in ("mask",):
            if change.get(key):
                assert Image.open(change[key]).size == (d["width"], d["height"])
        for name in d["layers"]:
            if any(name == w or name.startswith(w + "/") for w in what):
                if change.get("matrix"):
                    d["layers"][name][0] = [st.moved(s, change["matrix"]) for s in d["layers"][name][0]]
                areas[name] = [0, 0, 1, 1]
        self.painted += 1
        return {"areas": areas}

    def do_strokes(self, doc, layer, frame=0):
        layers = self.doc(doc)["layers"]
        if layer not in layers:
            raise Refuse(f"There is no section named {layer}.", [n for n in layers if n[:2] == layer[:2]])
        return {"strokes": layers[layer].get(frame, []), "in_sync": True}

    def do_undo(self, doc, layer, steps=1):
        self.doc(doc)["layers"].pop(layer, None)
        return {"undone": 1, "strokes": [], "area": [0, 0, 1, 1]}

    def do_render(self, doc, area=None, layers=None, frame=None, max_side=None, out=None):
        d = self.doc(doc)
        for name in layers or []:
            if not any(n == name or n.startswith(name + "/") for n in d["layers"]):
                raise Refuse(f"There is no section named {name}.")
        im = Image.new("RGBA", (d["width"], d["height"]), (0, 0, 0, 0) if layers else "white")
        pen = ImageDraw.Draw(im)
        for name, frames in d["layers"].items():
            if layers and not any(name == w or name.startswith(w + "/") for w in layers):
                continue
            held = max((f for f in frames if f <= (frame or 0)), default=None)
            for s in frames.get(held, []):
                if "image" in s:
                    x, y, w, h = st.bounds(s)
                    pen.rectangle([x, y, x + w, y + h], fill="blue")
                elif "fill" in s:
                    pen.polygon([tuple(p) for p in st.contours(s)[0]], fill=s["fill"])
                else:
                    pen.line([tuple(p[:2]) for p in st.pens(s)], fill=s["color"], width=max(1, round(s["size"])))
        x, y, w, h = [round(v) for v in area or [0, 0, *im.size]]
        x, y, right, bottom = max(0, x), max(0, y), min(im.width, x + w), min(im.height, y + h)
        if right <= x or bottom <= y:
            raise Refuse("The area is outside the drawing.")
        im, scale = im.crop((x, y, right, bottom)), 1
        if max_side and max(im.size) > max_side:
            scale = max_side / max(im.size)
            im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))))
        if out is None:
            handle, out = tempfile.mkstemp(suffix=".png", dir=self.temp)
            os.close(handle)
        im.save(out)
        return {"png": out, "area": [x, y, right - x, bottom - y], "scale": scale}

    def do_brushes(self, search=None, name=None):
        every = ["c) Pencil-3 Large 4B", "c) Pencil-2", "i) Wet Paint"]
        if name:
            if name not in every:
                raise Refuse(f"There is no brush {name}.", every[:1])
            return {"brush": {"name": name, "settings": {"size": 5}}}
        return {"brushes": [{"name": n, "engine": "paintbrush"} for n in every if (search or "").lower() in n.lower()]}

    def do_make_brush(self, name, base, tip=None, tip_is=None, texture=None, settings=None):
        modes = [Image.open(p).mode for p in tip or []]
        assert all(m == ("L" if tip_is == "ink" else "RGBA") for m in modes)
        assert texture is None or Image.open(texture).mode == "L"
        handle, out = tempfile.mkstemp(suffix=".png", dir=self.temp)
        os.close(handle)
        Image.new("RGB", (300, 200), "white").save(out)
        return {"name": name, "version": 1, "changed": settings or {}, "no_effect": [], "png": out}

    def do_frame(self, doc, layer, action, frame=None, strokes=None):
        frames = self.doc(doc)["layers"][layer]
        if action == "remove":
            for f in [f for f in frames if f and (frame is None or f == frame)]:
                del frames[f]
        else:
            frames[frame] = {"add": strokes, "copy": frames.get(0), "blank": []}[action]
        self.painted += 1
        return {"frame": frame}

    def do_krita(self, doc, calls):
        self.doc(doc)
        return {"results": [None] * len(calls)}

    def do_changes(self, doc):
        if doc not in self.messages:
            return {"changed": [], "area": None, "before": None, "after": None}
        paths = []
        for color in ("white", "red"):
            handle, path = tempfile.mkstemp(suffix=".png", dir=self.temp)
            os.close(handle)
            Image.new("RGB", (60, 40), color).save(path)
            paths.append(path)
        return {"changed": ["mine"], "area": [10, 10, 60, 40], "before": paths[0], "after": paths[1]}

    def do_wait(self, doc, seconds):
        self.doc(doc)
        with self.button:
            if not self.button.wait_for(lambda: doc in self.messages, seconds):
                return {"event": "nothing yet"}
            found = self.do_changes(doc)
            return {"event": "sent", "note": self.messages.pop(doc), **found}

    def press_send(self, doc, note):
        with self.button:
            self.messages[doc] = note
            self.button.notify_all()
