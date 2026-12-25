# SPDX-License-Identifier: MIT
"""The MCP server, started by the agent program: `uv run krita-mcp`, or `python -m server.main`.

It uses only the MCP standard. The tools are in tools.py; this file connects them to MCP, writes the log, answers
within 45 seconds, and offers the skill and the drawings as resources.

Settings: the drawing folder is KRITA_CORE_DRAWINGS, or "drawings" in config.json (see common/config.py). KRITA_CORE_SOCKET, KRITA_CORE_OPEN
(a command that opens Krita) and KRITA_CORE_FFMPEG are only needed for a Krita in an unusual place.
"""
import asyncio
import base64
import datetime
import inspect
import io
import json
import logging
import mimetypes
import os
import sys
import time
import urllib.parse
import uuid

import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.server.mcpserver.tools import Tool
from mcp.server.stdio import stdio_server
from mcp.server.subscriptions import InMemorySubscriptionBus, ListenHandler, ResourceUpdated
from mcp.shared.exceptions import MCPError
from pydantic import ValidationError

from common import config

from . import checks, pictures
from .link import KritaError, Link
from .tools import SKILL, Tools, state

ANSWER_WITHIN = float(os.environ.get("KRITA_CORE_ANSWER_WITHIN", 44))      # many programs give up after 60 seconds
KEEP = {True: 60, False: 600}            # seconds that a late result waits to be asked for: only looking, or changing
ONLY_LOOKS = ("strokes", "view", "brushes")
NAMES = "open save draw edit strokes undo view brushes make_brush animate krita".split()
SKILL_URI, DRAWING_URI = "skill://krita-drawing/", "krita-drawing://open/"
ABOUT = """Draw, paint, make brushes and animate in Krita with real brush strokes.
Start with `open`. Paint with `draw`, always on a named section such as "left/edge". Look with `view`, and correct single strokes.
All positions are document pixels. File names start from the drawing folder; pictures belong in images/.
If a tool answers {"status": "painting"}, call it again with exactly the same arguments: it goes on waiting, and nothing is done twice.
If you can also generate pictures, they can become things in the scene, brushes, textures, references or animation: see skill://krita-drawing/generated-pictures.md.
The resource skill://krita-drawing/SKILL.md says more, and leads to pages about brushes, animation and Krita's own functions."""
log = logging.getLogger("krita-mcp")


class App:
    def __init__(self, root):
        self.folder = checks.Folder(root)
        self.link = Link(self.folder.root)
        self.tools = Tools(self.folder, self.link, max(0.2, ANSWER_WITHIN - 2))
        self.tools.on_message = self.notify
        self.late = {}                          # (tool, arguments) -> list of (task, id, state, until)
        self.bus = InMemorySubscriptionBus()
        self.listen = ListenHandler(self.bus)
        self.subscribers = {}                   # uri -> (full path, list of sessions); None is a listener of the bus
        self.table = {}
        for name in NAMES:
            fn = getattr(self.tools, "krita_tool" if name == "krita" else name)
            self.table[name] = Tool.from_function(fn, name=name, description=inspect.cleandoc(fn.__doc__), structured_output=False)
        self.server = Server("krita-mcp", version="0.1.0", instructions=ABOUT, on_list_tools=self.list_tools, on_call_tool=self.call_tool,
                             on_list_resources=self.list_resources, on_read_resource=self.read_resource,
                             on_list_resource_templates=self.list_templates, on_subscribe_resource=self.subscribe,
                             on_unsubscribe_resource=self.unsubscribe, on_subscriptions_listen=self.on_listen)

    # ---- tools ----

    async def list_tools(self, ctx, params):
        return types.ListToolsResult(tools=[
            types.Tool(name=t.name, description=t.description, input_schema=t.parameters,
                       annotations=types.ToolAnnotations(read_only_hint=t.name in ONLY_LOOKS, open_world_hint=False))
            for t in self.table.values()])

    async def call_tool(self, ctx, params):
        """Run one tool, write a line in the log, and turn every outcome into an answer."""
        name, given, start, began = params.name, params.arguments or {}, time.time(), time.monotonic()
        error = None
        try:
            answer, images = await self.answer(name, given)
            content = [types.TextContent(type="text", text=json.dumps(answer, ensure_ascii=False))]
            for im in images:
                data, kind = await asyncio.to_thread(pictures.encode, im)
                content.append(types.ImageContent(type="image", data=base64.b64encode(data).decode(), mime_type=f"image/{kind}"))
            return types.CallToolResult(content=content)
        except KritaError as err:
            error = str(err)
            if err.closest and not any(c in error for c in map(str, err.closest)):
                error += f" Did you mean {' or '.join(repr(c) for c in err.closest)}?"
        except ValueError as err:
            error = sentence(str(err))
        except asyncio.CancelledError:
            error = "the agent program stopped waiting"
            raise
        except Exception as err:                # a mistake in this server
            log.exception("%s failed", name)
            error = f"The server failed in {name} ({type(err).__name__}: {err})."
        finally:
            self.write_log({"tool": name, "time": round(start, 3), "seconds": round(time.monotonic() - began, 3),
                            "args": given, **({"error": error} if error else {})})
        return types.CallToolResult(content=[types.TextContent(type="text", text=error)], is_error=True)

    async def answer(self, name, given):
        """The result of a call, or after 45 seconds its status. The same call again goes on waiting for the first one."""
        if name not in self.table:
            raise ValueError(f"there is no tool {name}.{checks.closest(name, NAMES)}")
        key, now = json.dumps([name, given], sort_keys=True), time.monotonic()
        for k in list(self.late):               # results that nobody asked for
            self.late[k] = [one for one in self.late[k] if not one[0].done() or one[3] > now]
            if not self.late[k]:
                del self.late[k]
        if key in self.late:
            task, id, current, _ = self.late[key].pop(0)
        else:
            args, id, current = arguments(self.table[name], given), str(uuid.uuid4()), {}
            task = asyncio.create_task(self.run(name, args, current))
        try:
            done, _ = await asyncio.wait([task], timeout=ANSWER_WITHIN)
        except asyncio.CancelledError:          # the program stopped waiting, but Krita may be painting: keep the result
            if given.get("wait"):
                task.cancel()                   # a message from the user is kept in tools.Watch instead
            else:
                self.keep(key, name, task, id, current)
            raise
        if done:
            return task.result()
        self.keep(key, name, task, id, current)
        why = {"waiting": "Krita is busy with something else, or shows a dialog.", "ready": "It is painted, and appears when the user lifts the pen "
               "or ends the pause."}.get(current.get("state"), "It takes longer than usual.")
        return {"status": current.get("state", "painting"), "id": id,
                "next": f"{why} Call {name} again with exactly the same arguments to go on waiting. Nothing is done twice."}, []

    def keep(self, key, name, task, id, current):
        task.add_done_callback(lambda t: t.cancelled() or t.exception())       # so that asyncio does not complain about it
        self.late.setdefault(key, []).append((task, id, current, time.monotonic() + KEEP[name in ONLY_LOOKS]))

    async def run(self, name, args, current):
        state.set(current)
        result = await self.table[name].fn(**args)
        return result if isinstance(result, tuple) else (result, [])

    def write_log(self, line):
        """One line for each call in logs/, without image data."""
        if not self.folder.usable():
            return
        try:
            folder = os.path.join(self.folder.root, "logs")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, f"{datetime.date.today()}.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
        except OSError as err:
            log.warning("cannot write the log: %s", err)

    # ---- resources: the skill, and the drawings of this session ----

    async def list_resources(self, ctx, params):
        found = []
        for path in sorted(p for p in SKILL.rglob("*") if p.suffix in (".md", ".png", ".jpg", ".webp")):
            name = path.relative_to(SKILL).as_posix()
            first = title(path) if path.suffix == ".md" else None
            found.append(types.Resource(uri=SKILL_URI + urllib.parse.quote(name), name=name, description=first, mime_type=mime(path)))
        for path in self.tools.used:
            found.append(types.Resource(uri=self.uri(path), name=self.folder.short(path), description="A drawing, as a picture", mime_type="image/png"))
        return types.ListResourcesResult(resources=found)

    async def list_templates(self, ctx, params):
        return types.ListResourceTemplatesResult(resource_templates=[types.ResourceTemplate(
            uri_template=DRAWING_URI + "{+doc}", name="drawing", mime_type="image/png",
            description="A drawing as a picture. A subscriber is told when the user presses \"Send to agent\" in Krita")])

    async def read_resource(self, ctx, params):
        uri = str(params.uri)
        try:
            if uri.startswith(SKILL_URI):
                path = (SKILL / urllib.parse.unquote(uri[len(SKILL_URI):])).resolve()
                if not (path.is_file() and path.is_relative_to(SKILL)):
                    raise ValueError(f"the skill has no page {uri[len(SKILL_URI):]}")
                if path.suffix == ".md":
                    content = types.TextResourceContents(uri=uri, mime_type="text/markdown", text=path.read_text(encoding="utf-8"))
                else:
                    content = types.BlobResourceContents(uri=uri, mime_type=mime(path), blob=base64.b64encode(path.read_bytes()).decode())
            else:
                im, _ = await self.tools.render(self.drawing(uri), None, None, None, pictures.MAX_VIEW)
                out = io.BytesIO()
                pictures.flat(im).save(out, "PNG")
                content = types.BlobResourceContents(uri=uri, mime_type="image/png", blob=base64.b64encode(out.getvalue()).decode())
        except ValueError as err:
            raise MCPError(types.INVALID_PARAMS, sentence(str(err))) from None
        return types.ReadResourceResult(contents=[content])

    def uri(self, path):
        return DRAWING_URI + urllib.parse.quote(self.folder.short(path))

    def drawing(self, uri):
        if not uri.startswith(DRAWING_URI):
            raise ValueError(f"there is no resource {uri}")
        return self.tools.doc(urllib.parse.unquote(uri[len(DRAWING_URI):]))

    # ---- "the drawing has changed" ----

    def watch(self, uri, session):
        """Start to wait for the button in Krita. `session` is None for a listener of the bus."""
        try:
            path = self.drawing(uri)
        except ValueError as err:
            raise MCPError(types.INVALID_PARAMS, sentence(str(err))) from None
        self.subscribers.setdefault(uri, (path, []))[1].append(session)
        watch = self.tools.watch(path)
        watch.subscribed = True
        watch.start()

    def unwatch(self, uri, session):
        path, sessions = self.subscribers.get(uri, (None, []))
        if session in sessions:
            sessions.remove(session)
        if path and not sessions:
            del self.subscribers[uri]
            if path not in [p for p, _ in self.subscribers.values()]:
                self.tools.watch(path).subscribed = False       # the wait ends by itself, so no message is lost

    async def notify(self, path):
        for uri, (subscribed, sessions) in list(self.subscribers.items()):
            if subscribed != path:
                continue
            await self.bus.publish(ResourceUpdated(uri=uri))
            for session in [s for s in sessions if s is not None]:
                try:
                    await session.send_resource_updated(uri)
                except Exception as err:        # that client is gone; the message stays for `view`
                    log.warning("could not notify: %s", err)

    async def subscribe(self, ctx, params):
        self.watch(str(params.uri), ctx.session)
        return types.EmptyResult()

    async def unsubscribe(self, ctx, params):
        self.unwatch(str(params.uri), ctx.session)
        return types.EmptyResult()

    async def on_listen(self, ctx, params):
        """The newer way to subscribe (MCP of July 2026): one request that stays open."""
        uris = [str(u) for u in params.notifications.resource_subscriptions or [] if str(u).startswith(DRAWING_URI)]
        watched = []
        try:
            for uri in uris:
                self.watch(uri, None)
                watched.append(uri)
            return await self.listen(ctx, params)
        finally:
            for uri in watched:
                self.unwatch(uri, None)

    async def serve(self):
        async with stdio_server() as (read, write):
            await self.server.run(read, write, self.server.create_initialization_options())


def arguments(tool, given):
    """Check names and types of the arguments against the signature."""
    allowed = list(tool.parameters["properties"])
    for key in given:
        if key not in allowed:
            raise ValueError(f"{tool.name} has no argument {key!r}.{checks.closest(key, allowed)} It has: {', '.join(allowed)}")
    try:
        return tool.fn_metadata.validate_arguments(given)
    except ValidationError as err:
        problems = {}
        for e in err.errors():
            spot = str(e["loc"][0]) + "".join(f"[{p}]" for p in e["loc"][1:] if isinstance(p, int))
            problems.setdefault(spot, "is missing" if e["type"] == "missing" else e["msg"].replace("Input should be", "should be").lower())
        raise ValueError(f"{tool.name}: " + "; ".join(f"{spot} {text}" for spot, text in problems.items())) from None


def sentence(text):
    return text if text.endswith((".", "?", "!", "}")) else text + "."


def title(path):
    """What a page is about: the description of the skill, or the first heading."""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("description:") or line.startswith("# "):
            return line.split(" ", 1)[1].strip()


def mime(path):
    return "text/markdown" if path.suffix == ".md" else mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def main():
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)      # standard output belongs to MCP
    asyncio.run(App(config.drawings() or "/").serve())


if __name__ == "__main__":
    main()
