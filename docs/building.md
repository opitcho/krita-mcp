# Building the C++ core

We compile only our own small library, against the headers of the matching Krita source, and link it to the libraries inside the installed Krita app. Krita itself is not built. `install.sh` does all of this: `tools/get_sources.sh` gets the sources, `plugin/lib/make_headers.py` writes the headers that Krita's own build would generate, and `plugin/lib/CMakeLists.txt` compiles.

## Target
- Krita 5.3.5 for macOS (Qt 5.15.7, KDE Frameworks 5.101, library version 20).
- Source: `release/6.0.5` in <https://invent.kde.org/graphics/krita>. It builds 5.3.x by default and 6.0.x with `BUILD_WITH_QT6`. The branch now says 5.3.5.1. The tag `v6.0.5` builds 5.3.5, the installed version.

## Once
1. Install CMake and Ninja.
2. Get the Krita source at the tag `v6.0.5`. The Qt 5.15.7 headers are already inside `krita.app`.
3. Get the headers of Boost and of KDE's KI18n 5.101.
4. Write by hand the few headers that Krita's build normally generates (`*_export.h` and some `config-*.h`). We do not configure Krita itself, because that needs all of its dependencies.
5. Compare the sizes of the shared data types with the running Krita before painting anything.

## Every change
1. Compile the core.
2. Sign it locally and place it beside the Python loader, in the user's Krita folder. Nothing goes inside `krita.app`.
3. Restart the test Krita. It has its own home folder, plugins and brushes. The user's own Krita is restarted only after asking.
4. The loader compares versions, opens the core and draws a test stroke in a scratch file.

## After a Krita update
The core stays off until it is rebuilt for the new version.

## If this fails
1. Build our own copy of Krita 5.3 from the same source, with the library included. Agents then draw in that copy.
2. If that fails too, use Python only, without tilt, speed or positions finer than one pixel. Ask the user before accepting this.
