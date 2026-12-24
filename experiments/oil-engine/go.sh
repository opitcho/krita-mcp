#!/bin/sh
# builds, then paints a scene. usage: go.sh <scene.json> <out.png> <width> <height>
cd "$(dirname "$0")" && mkdir -p build && clang++ -std=c++17 -O3 -ffast-math -o build/render render.cpp && ${PY:-python3} paint.py "$@"
