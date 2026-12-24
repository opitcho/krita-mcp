# SPDX-License-Identifier: MIT
"""PNG frames to MP4 or GIF, with the ffmpeg that comes inside Krita."""
import os
import pathlib
import shutil
import subprocess

PLACES = ("/Applications/krita.app", "~/Applications/krita.app")


def ffmpeg():
    """The ffmpeg inside Krita, or else one that is installed."""
    given = os.environ.get("KRITA_CORE_FFMPEG")
    for path in [given] if given else [os.path.expanduser(p) + "/Contents/MacOS/ffmpeg" for p in PLACES]:
        if os.access(path, os.X_OK):
            return path
    found = shutil.which("ffmpeg")
    if not found:
        raise ValueError("no ffmpeg found. It normally comes with Krita, in /Applications/krita.app")
    return found


def _run(command):
    try:
        done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=600)
    except subprocess.TimeoutExpired:
        raise ValueError("ffmpeg took more than ten minutes and was stopped") from None
    return done.returncode == 0, (done.stderr.strip().splitlines() or ["no reason given"])[-1]


def _encoders(program):
    listed = subprocess.run([program, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=30).stdout
    # Krita's own build has no libx264
    return [e for e in ("libx264", "h264_videotoolbox", "libopenh264") if f" {e} " in listed]


def join(folder, path, fps):
    """Join folder/00000.png, 00001.png, ... into `path`. Its ending decides the type."""
    program, kind = ffmpeg(), pathlib.Path(path).suffix.lower()
    start = [program, "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(fps), "-start_number", "0",
             "-i", os.path.join(folder, "%05d.png")]
    if kind == ".gif":
        tries = [["-filter_complex", "split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=sierra2_4a", "-loop", "0"]]
    elif kind == ".mp4":
        # MP4 players need even sizes. The colours are written in the way that players expect (BT.709).
        shape = ("pad=ceil(iw/2)*2:ceil(ih/2)*2:color=white,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
                 "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709")
        rate = {"libx264": ["-crf", "16"], "h264_videotoolbox": ["-q:v", "75"], "libopenh264": ["-b:v", "12M"]}
        tries = [["-vf", shape, "-c:v", e, *rate[e], "-movflags", "+faststart"] for e in _encoders(program)]
    else:
        raise ValueError(f"cannot make a {kind or 'nameless'} video. Use .mp4 or .gif")
    why = "this ffmpeg cannot write H.264"
    for options in tries:
        ok, why = _run([*start, *options, str(path)])
        if ok:
            return
    raise ValueError(f"ffmpeg could not make the video: {why}")
