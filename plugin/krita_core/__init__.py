# SPDX-License-Identifier: GPL-3.0-or-later
"""Krita plugin of krita-mcp. Starts the socket that the MCP server talks to, and the panel."""
import traceback

try:
    from krita import DockWidgetFactory, DockWidgetFactoryBase, Extension, Krita
except ImportError:            # fast tests import the pure modules without Krita
    Krita = None
else:
    from . import loader, panel
    from .awake import keep_awake
    from .listen import Core

    class KritaCore(Extension):
        def setup(self):
            panel.core = Core()
            panel.core.start()
            keep_awake()
            try:
                loader.ready()      # the user's brushes can be ours, so they must be there from the start
            except Exception:       # must not stop the other plugins; the first use says what is wrong
                traceback.print_exc()

        def createActions(self, window):
            action = window.createAction("krita_core_send", "Send to agent", "tools/scripts")
            # the shortcut, Ctrl+Alt+Return, comes from krita_core.action
            action.triggered.connect(lambda *_: panel.send_from_shortcut())

    Krita.instance().addExtension(KritaCore(Krita.instance()))
    Krita.instance().addDockWidgetFactory(
        DockWidgetFactory("krita_core_agent", DockWidgetFactoryBase.DockRight, panel.AgentPanel))
