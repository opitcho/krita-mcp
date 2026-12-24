# SPDX-License-Identifier: GPL-3.0-or-later
"""File names. Everything an agent names must be inside the drawing folder."""
import fcntl
import os
import shutil
import sys
import tempfile
import time

from .common import config
from .errors import ToolError, nearest

PICTURES = (".png", ".jpg", ".jpeg", ".webp")
_temp = None


def real(path):
    """The one true name of a file: symlinks followed, and upper and lower case as on the disk.

    macOS treats A.kra and a.kra as the same file, so without this it could be open twice.
    """
    full = os.path.realpath(path)
    if sys.platform != "darwin":
        return full
    there, missing = full, []
    while not os.path.exists(there):
        there, last = os.path.split(there)
        missing.insert(0, last)
    try:
        handle = os.open(there, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:                     # not readable: leave the name as it is
        return full
    try:
        there = fcntl.fcntl(handle, 50, bytes(1024)).rstrip(b"\0").decode()     # 50 is F_GETPATH
    finally:
        os.close(handle)
    return os.path.join(there, *missing)


def folder():
    """The drawing folder that the server uses too. See common/config.py."""
    path = config.drawings()
    if not path or not os.path.isdir(path) or os.path.realpath(path) in ("/", os.path.realpath(os.path.expanduser("~"))):
        raise ToolError("There is no drawing folder. Set KRITA_CORE_DRAWINGS, or \"drawings\" in config.json, to an existing folder "
                        "that is only for drawings, and start Krita again.")
    return real(path)


def is_inside(path):
    """Is this path in the drawing folder, after following every symlink?"""
    root = folder()
    return real(path).startswith(root + os.sep)


def inside(path, endings, must_exist=False):
    """The full path of a file named by an agent. Relative names start from the drawing folder."""
    if not isinstance(path, str) or not path.strip() or "\0" in path:
        raise ToolError("A file name must be text and not empty.")
    root = folder()
    full = real(os.path.join(root, path))
    if not full.startswith(root + os.sep):
        raise ToolError(f"{path} is outside the drawing folder. Only files inside it can be used.")
    if os.path.isdir(full):
        raise ToolError(f"{path} is a folder, not a file.")
    if not full.lower().endswith(tuple(endings)):
        raise ToolError(f"{path} must end in {' or '.join(endings)}.")
    if must_exist and not os.path.isfile(full):
        near = os.path.dirname(full)
        names = os.listdir(near) if os.path.isdir(near) else []
        names = [os.path.relpath(os.path.join(near, n), root) for n in names if n.lower().endswith(tuple(endings))]
        raise ToolError(f"There is no file {path}.", nearest(os.path.relpath(full, root), names))
    return full


def previous(path):
    """study.kra -> study.previous.kra"""
    base, ending = os.path.splitext(path)
    return base + ".previous" + ending


def keep_previous(path):
    """Before `path` is overwritten, copy what is there beside it."""
    old = previous(path)
    if os.path.isfile(path):
        if os.path.islink(old):         # never write through a link that leads somewhere else
            os.unlink(old)
        shutil.copy2(path, old)


def picture_file(path):
    """A PNG that the server made for one call. It may be outside the drawing folder."""
    if not isinstance(path, str) or "\0" in path or not path.lower().endswith(".png") or not os.path.isfile(path):
        raise ToolError(f"There is no picture {path}.")
    return path


def temporary_png():
    """A new file name in a folder that only this user can open. The server deletes the files."""
    global _temp
    if _temp is None or not os.path.isdir(_temp):
        _temp = tempfile.mkdtemp(prefix="krita-core-")
    for name in os.listdir(_temp):      # pictures that nobody fetched
        old = os.path.join(_temp, name)
        if time.time() - os.path.getmtime(old) > 3600:
            os.unlink(old)
    handle, path = tempfile.mkstemp(suffix=".png", dir=_temp)
    os.close(handle)
    return path
