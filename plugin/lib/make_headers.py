# SPDX-License-Identifier: GPL-3.0-or-later
"""Writes the few headers that Krita's own build would generate.

Krita itself is not configured, because that needs all of its dependencies.
usage: make_headers.py <krita source> <output folder>
"""
import pathlib
import re
import sys

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
names = set()
for h in [*(src / "libs").rglob("*.h"), *(src / "plugins/paintops/libpaintop").rglob("*.h")]:
    names |= set(re.findall(r'#\s*include\s*[<"](\w+_export\.h)[>"]', h.read_text(errors="replace")))
for name in sorted(names):
    macro = name[:-len("_export.h")].upper()
    macro = {"KRITABRUSH": "BRUSH", "KRITAPAINTOP": "PAINTOP"}.get(macro, macro)      # Krita's build renames these two
    (out / name).write_text(
        f"#pragma once\n"
        f"#define {macro}_EXPORT __attribute__((visibility(\"default\")))\n"
        f"#define {macro}_NO_EXPORT __attribute__((visibility(\"hidden\")))\n"
        f"#define {macro}_EXPORT_TEMPLATE {macro}_EXPORT\n"
        f"#define {macro}_EXPORT_INSTANCE {macro}_EXPORT\n"
        f"#define {macro}_DEPRECATED\n")

# Values of the released macOS build. The size check in loader.py catches a wrong one.
CONFIG = {
    "config-hash-table-implementation.h": "#define USE_LOCK_FREE_HASH_TABLE 1\n",   # changes the layout of pixel storage
    "config-safe-asserts.h": "#define HIDE_SAFE_ASSERTS 1\n",
    "config-limit-long-tests.h": "",
    "config-memory-leak-tracker.h": "",
    "config-debug.h": "",
    "krandom.h": "",                             # named by one header of the tips, which uses nothing from it
    # HAVE_OPENEXR only adds 16-bit float colours, which we do not use, and needs another library.
    "KoConfig.h": "#define ENV64BIT\n#define _FILE_OFFSET_BITS 64\n#define HAVE_LCMS2 1\n#define HAVE_LCMS24 1\n",
    "kconfigcore_export.h": "#define KCONFIGCORE_EXPORT\n#define KCONFIGCORE_NO_EXPORT\n#define KCONFIGCORE_DEPRECATED\n"
                            "#define KCONFIGCORE_DEPRECATED_EXPORT\n#define KCONFIGCORE_DEPRECATED_VERSION(a, b, c)\n"
                            "#define KCONFIGCORE_ENABLE_DEPRECATED_SINCE(a, b) 1\n"
                            "#define KCONFIGCORE_BUILD_DEPRECATED_SINCE(a, b) 1\n",
    "ki18n_export.h": "#define KI18N_EXPORT\n#define KI18N_NO_EXPORT\n#define KI18N_DEPRECATED\n"
                      "#define KI18N_DEPRECATED_EXPORT\n#define KI18N_ENABLE_DEPRECATED_SINCE(a, b) 1\n"
                      "#define KI18N_BUILD_DEPRECATED_SINCE(a, b) 1\n#define KI18N_DEPRECATED_VERSION(a, b, c)\n",
}
for name, text in CONFIG.items():
    (out / name).write_text("#pragma once\n" + text)
print(f"{len(names)} export headers, {len(CONFIG)} config headers")
