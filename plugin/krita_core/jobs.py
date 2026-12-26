# SPDX-License-Identifier: GPL-3.0-or-later
"""The request list. No Krita and no Qt here, so it can be tested alone.

A tool is a function `tool(session, **args)` that returns a dictionary, or a generator that yields
while something is unfinished and returns the dictionary at the end. It may yield one of the states
"waiting", "painting" or "ready". A timer calls `step()` often, and every step is short.

A session is anything with `send(message)`.
"""
import inspect
import time
import traceback
from collections import OrderedDict

from .errors import ToolError, nearest

STATES = ("waiting", "painting", "ready")
ANSWER_WITHIN = 45      # seconds; after this the agent is told the state instead of the result
SLICE = 0.012           # seconds of work in one step, so that Krita's window never freezes
REMEMBERED = 200        # finished requests that can be asked for again


class Request:
    def __init__(self, id, tool, args, session, now):
        self.id, self.tool, self.args, self.session, self.arrived = id, tool, args, session, now
        self.state = "waiting"
        self.work = None            # the running generator
        self.reply = None           # set once, when finished
        self.listeners = []         # (session, id to answer, when to answer at the latest)


class Jobs:
    def __init__(self, tools, beside=(), changing=(), blocked=lambda: None, clock=time.monotonic):
        self.tools = tools              # name -> function
        self.beside_tools = beside      # tools that do not wait for their turn, such as `wait`
        self.changing = changing        # tools that wait while the user has pressed Pause
        self.blocked = blocked          # returns a sentence when Krita cannot work now, such as an open dialog
        self.clock = clock
        self.paused = False
        self.busy = False               # true during a step: Krita may call the timer again inside a tool
        self.queue = []
        self.beside = []
        self.current = None
        self.known = OrderedDict()      # id -> Request

    # ---- requests come in ----

    def submit(self, session, message):
        """Take one message. Every message gets an answer, now or later."""
        id = message.get("id") if isinstance(message, dict) else None
        try:
            if not isinstance(id, str) or not id:
                raise ToolError("A request needs an id, which is text.")
            tool, args = message.get("tool"), message.get("args", {})
            if not isinstance(args, dict):
                raise ToolError("args must be an object.")
            if tool == "result":
                asked = self.known.get(args.get("of")) if isinstance(args.get("of"), str) else None
                if asked is None:
                    raise ToolError(f"There is no request with the id {args.get('of')}. Only the last {REMEMBERED} are kept.")
                self.listen(session, id, asked)
                return
            if id in self.known:                    # the same call sent twice: nothing is done twice
                self.listen(session, id, self.known[id])
                return
            self.check(tool, args)
        except ToolError as err:
            session.send(error(id, err))
            return
        request = Request(id, tool, args, session, self.clock())
        self.known[id] = request
        (self.beside if tool in self.beside_tools else self.queue).append(request)
        self.listen(session, id, request)

    def check(self, tool, args):
        """Is there such a tool, and does it take these arguments?"""
        if not isinstance(tool, str) or tool not in self.tools:
            raise ToolError(f"There is no tool {tool}.", nearest(tool, [*self.tools, "result"]))
        takes = list(inspect.signature(self.tools[tool]).parameters.values())[1:]
        names = [p.name for p in takes]
        for name in args:
            if name not in names:
                raise ToolError(f"{tool} has no argument {name}. It takes: {', '.join(names) or 'none'}.", nearest(name, names))
        for p in takes:
            if p.default is p.empty and args.get(p.name) is None:
                raise ToolError(f"{tool} needs the argument {p.name}.")

    def listen(self, session, id, request):
        if request.reply:
            session.send({**request.reply, "id": id})
        else:
            request.listeners.append((session, id, self.clock() + ANSWER_WITHIN))

    def session_ended(self, session):
        """Cancel what this session still waits for. A request that has started is finished."""
        for request in [*self.queue, *self.beside, *([self.current] if self.current else [])]:
            request.listeners = [one for one in request.listeners if one[0] is not session]
            if request is not self.current and request.session is session and not request.listeners:
                self.drop(request)
                self.finish(request, {"error": "Cancelled, because the session that asked for it ended."})

    # ---- the timer ----

    def pending(self):
        return bool(self.queue or self.beside or self.current)

    def step(self):
        """One short slice of work. Nothing that goes wrong here may reach Krita."""
        if self.busy:
            return
        self.busy = True
        try:
            for request in list(self.beside):
                self.advance(request)
            if self.current is None:
                self.current = self.next_request()
            if self.current:
                self.advance(self.current)
            self.answer_late_ones()
        except BaseException:
            traceback.print_exc()
        finally:
            self.busy = False

    def next_request(self):
        """The oldest request that may start now."""
        if not self.queue:
            return None
        why = self.blocked()
        if why:
            for request in list(self.queue):
                if self.clock() - request.arrived > ANSWER_WITHIN - 1:
                    self.drop(request)
                    self.finish(request, {"error": why})
            return None
        for request in self.queue:
            if not (self.paused and request.tool in self.changing):
                self.queue.remove(request)
                return request
        return None

    def advance(self, request):
        """Run a request until it has to wait for Krita, or until this slice of time is over.

        A yield of a state means that Krita must do something first. A bare yield only offers a pause, and
        most of them are not needed: with one yield for each stroke, 480 strokes waited 480 times for the timer.
        """
        if request.reply:                   # cancelled in the meantime
            return
        try:
            if request.work is None:
                result = self.tools[request.tool](request.session, **request.args)
                if inspect.isgenerator(result):
                    request.work = result
                else:
                    self.end(request, {"ok": result})
                    return
            end = self.clock() + SLICE
            while (state := next(request.work)) is None and self.clock() < end and not request.reply:
                pass
            if state in STATES:
                request.state = state
        except StopIteration as stop:
            self.end(request, {"ok": stop.value})
        except ToolError as err:
            self.end(request, error(None, err))
        except BaseException as err:        # also SystemExit: it must never reach Krita
            traceback.print_exc()
            self.end(request, {"error": f"{request.tool} failed inside Krita ({type(err).__name__}: {err})."})

    def end(self, request, reply):
        self.drop(request)
        self.finish(request, reply)

    def drop(self, request):
        """Take a request out of the lists."""
        if request is self.current:
            self.current = None
        for one_list in (self.queue, self.beside):
            if request in one_list:
                one_list.remove(request)

    def finish(self, request, reply):
        if request.reply:                   # the first reply stays
            return
        request.reply = {**reply, "id": request.id}
        request.work = request.args = None
        for session, id, _ in request.listeners:
            session.send({**request.reply, "id": id})
        request.listeners = []
        finished = [id for id, r in self.known.items() if r.reply]
        for id in finished[:-REMEMBERED]:
            del self.known[id]

    def answer_late_ones(self):
        """After 45 seconds, tell the state. The request itself goes on."""
        now = self.clock()
        for request in [*self.queue, *self.beside, *([self.current] if self.current else [])]:
            late = [one for one in request.listeners if one[2] <= now]
            request.listeners = [one for one in request.listeners if one[2] > now]
            for session, id, _ in late:
                session.send({"id": id, "state": request.state})


def error(id, err):
    reply = {"id": id, "error": str(err)}
    if getattr(err, "closest", None):
        reply["closest"] = err.closest
    return reply
