# SPDX-License-Identifier: MIT
"""Runs a Python file inside a test Krita and prints its output. usage: run.py <file> [name]"""
import json, socket, sys

def run(source, name="a", timeout=50):
    s = socket.socket(socket.AF_UNIX); s.settimeout(timeout); s.connect(f"/tmp/krita-core-dev-{name}.sock")
    s.sendall(json.dumps(source).encode() + b"\n")
    return json.loads(s.makefile().readline())

if __name__ == "__main__":
    print(run(open(sys.argv[1]).read(), *sys.argv[2:]), end="")
