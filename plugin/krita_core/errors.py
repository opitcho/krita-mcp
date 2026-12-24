# SPDX-License-Identifier: GPL-3.0-or-later
"""The one kind of error that is meant for the agent."""
import difflib


class ToolError(Exception):
    """A sentence for the agent, and the closest names that would have worked."""

    def __init__(self, text, closest=()):
        super().__init__(text)
        self.closest = list(closest)


def nearest(name, names):
    """Up to three of `names` that look like `name`. Upper and lower case count as the same."""
    by_lower = {str(n).lower(): n for n in names}
    found = difflib.get_close_matches(str(name).lower(), list(by_lower), n=3, cutoff=0.5)
    return [by_lower[f] for f in found]
