# SPDX-License-Identifier: GPL-3.0-or-later
"""The socket. One thread per session reads lines; Krita's main thread does the work."""
import json
import os
import socket
import threading
import traceback

from PyQt5.QtCore import QObject, Qt, pyqtSignal
from krita import Krita


def socket_path():
    """One socket per Krita home folder, so a test Krita never answers for the user's."""
    default = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "krita-core", "krita.sock")
    return os.environ.get("KRITA_CORE_SOCKET", default)


class Core(QObject):
    arrived = pyqtSignal(object, dict)

    def __init__(self):
        super().__init__()
        self.arrived.connect(self.handle, Qt.QueuedConnection)

    def start(self):
        path = socket_path()
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        if os.path.exists(path):
            os.unlink(path)
        self.server = socket.socket(socket.AF_UNIX)
        self.server.bind(path)
        os.chmod(path, 0o600)
        self.server.listen()
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            conn, _ = self.server.accept()
            threading.Thread(target=self.read, args=(conn,), daemon=True).start()

    def read(self, conn):
        with conn, conn.makefile("r", encoding="utf-8") as lines:
            for line in lines:
                try:
                    self.arrived.emit(conn, json.loads(line))
                except ValueError as err:
                    reply(conn, {"id": None, "error": f"not JSON: {err}"})

    def handle(self, conn, req):
        try:
            if req.get("tool") != "hello":
                raise ValueError(f"unknown tool {req.get('tool')}")
            answer = {"ok": {"krita": Krita.instance().version(), "home": os.path.expanduser("~")}}
        except Exception as err:            # an error must never escape into Krita
            traceback.print_exc()
            answer = {"error": str(err)}
        reply(conn, {"id": req.get("id"), **answer})


def reply(conn, message):
    try:
        conn.sendall((json.dumps(message) + "\n").encode())
    except OSError:
        pass                                # the session went away
