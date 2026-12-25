# SPDX-License-Identifier: GPL-3.0-or-later
"""The docker "Agent": what the agent does, a note, Send to agent, and Pause."""
import traceback

from krita import DockWidget, Krita
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from . import changes, loader, nodes, paths

core = None         # set by the plugin when it starts
panels = []


def send(note=""):
    """Give the active drawing and a note to the agent. Returns a line for the user."""
    try:
        doc = Krita.instance().activeDocument()
        if doc is None:
            return "Open a drawing first."
        if not doc.fileName() or not paths.is_inside(doc.fileName()):
            return "Save this drawing in the drawing folder first."
        changes.send(nodes.path_of(doc), note)
        waits = any(path == nodes.path_of(doc) for _, path in changes.waiting)
        return "Sent." if waits else "No agent is waiting. The next one that does gets your message."
    except Exception as err:            # nothing may escape into Krita
        traceback.print_exc()
        return f"Not sent: {err}"


def dry_layer():
    """The watercolour on the active layer is dry from now on. Returns a line for the user."""
    try:
        doc = Krita.instance().activeDocument()
        if doc is None or doc.activeNode() is None or doc.activeNode().type() != "paintlayer":
            return "Choose a paint layer first."
        answer = loader.call("core_water_dry", nodes.layer_id(doc.rootNode()), nodes.layer_id(doc.activeNode()))
        return "Try again in a moment." if answer.get("busy") else "Dry." if answer["was_wet"] else "It was dry already."
    except Exception as err:            # nothing may escape into Krita
        return f"Not dried: {err}"


def send_from_shortcut():
    """The shortcut sends the note that is typed in the panel, if there is one."""
    if panels:
        panels[0].press()
    else:
        send()


class AgentPanel(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Agent")
        self.state = QLabel("no agent")
        self.answer = QLabel("")
        self.answer.setWordWrap(True)
        self.note = QLineEdit()
        self.note.setPlaceholderText("a note, if you want")
        self.note.returnPressed.connect(self.press)
        button = QPushButton("Send to agent")
        button.clicked.connect(self.press)
        self.pause = QPushButton("Pause")
        self.pause.setCheckable(True)
        self.pause.setToolTip("The agent changes nothing until you press this again")
        self.pause.clicked.connect(self.set_pause)
        self.turn_on = QPushButton("Turn painting on")
        self.turn_on.setToolTip("Painting for agents is off, because Krita crashed the last time it was used")
        self.turn_on.clicked.connect(lambda *_: loader.turn_on())
        dry = QPushButton("Dry the paint")
        dry.setToolTip("Watercolour on the active layer stays wet between strokes. This dries it")
        dry.clicked.connect(lambda *_: self.answer.setText(dry_layer()))
        row = QHBoxLayout()
        row.addWidget(button)
        row.addWidget(self.pause)
        inside = QWidget(self)
        column = QVBoxLayout(inside)
        for part in (self.state, self.note):
            column.addWidget(part)
        column.addLayout(row)
        column.addWidget(self.answer)
        column.addWidget(dry)
        column.addWidget(self.turn_on)
        column.addStretch()
        self.setWidget(inside)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(500)
        panels.append(self)

    def canvasChanged(self, canvas):
        pass

    def press(self, *_):
        self.answer.setText(send(self.note.text()))
        self.note.clear()

    def set_pause(self, on):
        if core:
            core.jobs.paused = on

    def refresh(self):
        try:
            self.state.setText(core.status() if core else "not started")
            self.turn_on.setVisible(loader.crashed)
            self.pause.setChecked(bool(core and core.jobs.paused))
        except Exception:
            traceback.print_exc()
