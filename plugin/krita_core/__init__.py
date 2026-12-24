# SPDX-License-Identifier: GPL-3.0-or-later
"""Krita plugin of krita-mcp. Starts the socket that the MCP server talks to."""
try:
    from krita import Extension, Krita
except ImportError:            # fast tests import the pure modules without Krita
    Krita = None
else:
    class KritaCore(Extension):
        def __init__(self, parent):
            super().__init__(parent)
            self.core = None

        def setup(self):
            from .listen import Core
            self.core = Core()
            self.core.start()

        def createActions(self, window):
            pass

    Krita.instance().addExtension(KritaCore(Krita.instance()))
