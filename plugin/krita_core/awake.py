# SPDX-License-Identifier: GPL-3.0-or-later
"""macOS slows down the timers of a program whose window is hidden. While agents paint, Krita often is.

A call that takes half a second took seven. So Krita tells macOS that it is doing something for the user.
The computer may still go to sleep.
"""
import ctypes
import ctypes.util
import sys

USER_INITIATED = 0x00EFFFFF         # NSActivityUserInitiatedAllowingIdleSystemSleep
_activity = None


def keep_awake():
    global _activity
    if sys.platform != "darwin" or _activity:
        return
    objc = ctypes.CDLL(ctypes.util.find_library("objc"))
    objc.objc_getClass.restype = objc.sel_registerName.restype = ctypes.c_void_p
    objc.objc_getClass.argtypes = objc.sel_registerName.argtypes = [ctypes.c_char_p]

    def send(target, name, *args, types=()):
        call = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, *types)(("objc_msgSend", objc))
        return call(target, objc.sel_registerName(name), *args)
    reason = send(objc.objc_getClass(b"NSString"), b"stringWithUTF8String:", b"an agent paints", types=[ctypes.c_char_p])
    info = send(objc.objc_getClass(b"NSProcessInfo"), b"processInfo")
    activity = send(info, b"beginActivityWithOptions:reason:", USER_INITIATED, reason, types=[ctypes.c_uint64, ctypes.c_void_p])
    _activity = send(activity, b"retain")
