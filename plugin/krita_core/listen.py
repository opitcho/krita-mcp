# SPDX-License-Identifier: GPL-3.0-or-later
"""The socket. Threads read and write lines; everything else happens on Krita's main thread."""
import json
import os
import queue
import socket
import sys
import threading
import traceback

from krita import Krita
from PyQt5.QtCore import QObject, Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import QApplication

from . import brushes, changes, drawing, editing, files, krita_calls, loader, paths, render
from .common import config
from .jobs import Jobs

LONGEST_LINE = 64 * 1024 * 1024     # bytes; pictures travel as files, so no message is larger
NO_SIGPIPE = 0x1022                 # SO_NOSIGPIPE on macOS, which Python does not name
TICK = 5                            # milliseconds between two slices of work


def hello(session):
    return {"krita": Krita.instance().version(), "home": os.path.expanduser("~"), "core": loader.ready()}


TOOLS = {
    "hello": hello, "documents": files.documents, "open": files.open, "save": files.save, "render": render.render,
    "draw": drawing.draw, "edit": editing.edit, "strokes": drawing.strokes, "undo": drawing.undo,
    "brushes": brushes.brushes, "make_brush": brushes.make_brush, "frame": drawing.frame,
    "krita": krita_calls.krita, "changes": changes.changes, "wait": changes.wait,
}
BESIDE = ("hello", "wait")                              # these never wait for other requests
CHANGING = ("draw", "edit", "undo", "frame", "krita")   # these wait while the user has pressed Pause


def socket_path():
    """One socket per Krita home folder, so a test Krita never answers for the user's."""
    default = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "krita-core", "krita.sock")
    return os.environ.get("KRITA_CORE_SOCKET", default)


def open_dialog():
    """A sentence when Krita shows a dialog, because nothing can be done until it is closed."""
    dialog = QApplication.activeModalWidget()
    if dialog is None:
        return None
    title = dialog.windowTitle() or type(dialog).__name__
    return f'Krita shows the dialog "{title}" and waits for the user. Nothing was done. Try again when it is closed.'


class Session:
    """One connection. Answers go through a queue, so a slow reader never holds up Krita."""

    def __init__(self, conn):
        # Writing to a session that has left must give an error. By default it is a signal that ends Krita.
        if sys.platform == "darwin":
            conn.setsockopt(socket.SOL_SOCKET, NO_SIGPIPE, 1)
        self.conn = conn
        self.out = queue.Queue()

    def send(self, message):
        try:
            line = json.dumps(message, allow_nan=False)
        except (TypeError, ValueError) as err:
            line = json.dumps({"id": message["id"], "error": f"The result cannot be sent as JSON ({err})."})
        self.out.put(line.encode() + b"\n")

    def write(self):
        while (line := self.out.get()) is not None:
            try:
                self.conn.sendall(line, getattr(socket, "MSG_NOSIGNAL", 0))
            except OSError:
                return                      # the session went away


class Core(QObject):
    arrived = pyqtSignal(object, object)    # session, message
    ended = pyqtSignal(object)              # session

    def __init__(self):
        super().__init__()
        self.sessions = []
        self.jobs = Jobs(TOOLS, BESIDE, CHANGING, open_dialog)
        self.timer = QTimer(self)
        self.timer.setInterval(TICK)
        self.timer.timeout.connect(self.tick)
        self.arrived.connect(self.take, Qt.QueuedConnection)
        self.ended.connect(self.forget, Qt.QueuedConnection)

    def start(self):
        drawing.paused = lambda: self.jobs.paused
        QApplication.instance().aboutToQuit.connect(loader.closed_normally)
        path = socket_path()
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        if os.path.exists(path):
            os.unlink(path)
        self.server = socket.socket(socket.AF_UNIX)
        before = os.umask(0o177)            # only this user may open the socket, from its first moment
        try:
            self.server.bind(path)
        finally:
            os.umask(before)
        self.server.listen()
        threading.Thread(target=self.accept, daemon=True).start()

    # ---- threads ----

    def accept(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            try:
                session = Session(conn)
            except OSError:                 # it has left already
                conn.close()
                continue
            threading.Thread(target=self.read, args=(session,), daemon=True).start()
            threading.Thread(target=session.write, daemon=True).start()

    def read(self, session):
        try:
            with session.conn.makefile("rb") as lines:
                while line := lines.readline(LONGEST_LINE):
                    if not line.endswith(b"\n"):
                        session.send({"id": None, "error": "The message is too long or was cut off."})
                        break
                    try:
                        message = json.loads(line)
                    except (ValueError, RecursionError) as err:
                        session.send({"id": None, "error": f"This is not JSON: {err}"})
                        continue
                    self.arrived.emit(session, message)
        except OSError:
            pass
        self.ended.emit(session)
        session.out.put(None)

    # ---- Krita's main thread: nothing may escape from here ----

    def take(self, session, message):
        try:
            if session not in self.sessions:
                self.sessions.append(session)
            self.jobs.submit(session, message)
            self.note_work(session, message)
            self.timer.start()
        except BaseException:
            traceback.print_exc()

    def note_work(self, session, message):
        """Remember who works on which drawing, for "Send to agent"."""
        if not isinstance(message, dict) or message.get("tool") in ("wait", "result", "hello"):
            return
        args = message.get("args")
        name = isinstance(args, dict) and (args.get("doc") or args.get("path"))
        if isinstance(name, str) and "\0" not in name:
            changes.worked[paths.real(os.path.join(config.drawings() or "", name))] = session

    def forget(self, session):
        try:
            if session in self.sessions:
                self.sessions.remove(session)
            self.jobs.session_ended(session)
            changes.session_ended(session)
            session.conn.close()
        except BaseException:
            traceback.print_exc()

    def tick(self):
        self.jobs.step()
        if not self.jobs.pending():
            self.timer.stop()

    # ---- for the panel ----

    def status(self):
        """One line: what is the agent doing?"""
        if self.jobs.paused:
            return "paused"
        now = self.jobs.current
        if now:
            args = now.args or {}
            return f"{'painting' if now.tool in CHANGING else now.tool} {args.get('layer') or ''}".strip()
        if not self.sessions:
            return "no agent"
        return "agent · waiting for you" if changes.waiting else "agent · connected"
