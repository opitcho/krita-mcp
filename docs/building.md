# Building the C++ core

We compile only our own small library, against the headers of the matching Krita source, and link it to the libraries inside the installed Krita app. **This is the intended workflow. It has not been tried yet.**

## Target
- Krita 5.3.5 for macOS (Qt 5.15.7, KDE Frameworks 5.101, library version 20).
- Source: `release/6.0.5` in <https://invent.kde.org/graphics/krita>. It builds 5.3.x by default and 6.0.x with `BUILD_WITH_QT6`. The branch now says 5.3.5.1, so step 1 must find the commit that matches the installed 5.3.5.

## Once
1. Install CMake and Ninja.
2. Get the matching Krita source and the Qt and KDE headers it was built with.
3. Configure the source, so its generated headers exist.

## Every change
1. Compile the core.
2. Sign it locally and place it beside the Python loader, in the user's Krita folder. Nothing goes inside `krita.app`.
3. Start a development copy of Krita, with its own settings folder if that proves possible.
4. The loader compares versions, opens the core and draws a test stroke in a scratch file.

## After a Krita update
The core stays off until it is rebuilt for the new version.

## If this fails
1. Build all of Krita once, to get matching headers and libraries.
2. Otherwise, fall back to a Python-only plugin.
