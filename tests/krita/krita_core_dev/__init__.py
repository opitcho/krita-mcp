# SPDX-License-Identifier: GPL-3.0-or-later
"""Test helper: runs Python sent over a private socket inside a TEST Krita, on its main thread."""
import io, json, os, socket, sys, threading, traceback
from contextlib import redirect_stdout
from PyQt5.QtCore import QObject, Qt, pyqtSignal
from krita import Extension, Krita

PATH = os.environ.get("KRITA_CORE_DEV_SOCKET")       # set only by tools/test_krita.sh


class Dev(QObject):
    arrived = pyqtSignal(object, str)

    def __init__(self):
        super().__init__()
        self.space = {"Krita": Krita}
        self.arrived.connect(self.run, Qt.QueuedConnection)
        if os.path.exists(PATH):
            os.unlink(PATH)
        self.server = socket.socket(socket.AF_UNIX); self.server.bind(PATH); os.chmod(PATH, 0o600); self.server.listen()
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            c, _ = self.server.accept()
            self.arrived.emit(c, json.loads(c.makefile().readline()))

    def run(self, conn, source):
        out = io.StringIO()
        with redirect_stdout(out):
            try:
                exec(source, self.space)
            except BaseException:
                traceback.print_exc(file=out)
        conn.sendall(json.dumps(out.getvalue()).encode() + b"\n"); conn.close()


class DevExtension(Extension):
    def setup(self):
        if PATH:
            self.dev = Dev()

    def createActions(self, window):
        pass


Krita.instance().addExtension(DevExtension(Krita.instance()))
