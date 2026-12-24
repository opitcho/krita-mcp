# SPDX-License-Identifier: MIT
"""The settings that the server and the plugin both read."""
import json
import os


def file():
    return os.path.join(os.path.expanduser("~"), "Library", "Application Support", "krita-core", "config.json")


def drawings():
    """The drawing folder: KRITA_CORE_DRAWINGS, or "drawings" in config.json, or None."""
    if os.environ.get("KRITA_CORE_DRAWINGS"):
        return os.environ["KRITA_CORE_DRAWINGS"]
    try:
        with open(file(), encoding="utf-8") as f:
            folder = json.load(f)["drawings"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return os.path.expanduser(folder) if isinstance(folder, str) and folder else None
