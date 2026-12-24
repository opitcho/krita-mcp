# SPDX-License-Identifier: MIT
"""Runs a Python file inside a test Krita and prints its output. usage: run.py <file> [name]"""
import json, pathlib, socket, sys

HERE = pathlib.Path(__file__).resolve().parent

def run(source, name="a", timeout=110):
    s = socket.socket(socket.AF_UNIX); s.settimeout(timeout); s.connect(f"/tmp/krita-core-dev-{name}.sock")
    s.sendall(json.dumps(source).encode() + b"\n")
    return json.loads(s.makefile().readline())

if __name__ == "__main__":
    base = f"REPO = {str(HERE.parent.parent)!r}\n" + (HERE / "core_base.py").read_text()
    print(run(base + open(sys.argv[1]).read(), *sys.argv[2:]), end="")
