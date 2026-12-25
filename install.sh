#!/bin/zsh
# Build the painting library, and link the plugin into Krita. Nothing inside krita.app is changed.
# usage: ./install.sh [folder for drawings]        default: ~/Pictures/Krita MCP
# Run it again after an update of this repository. KRITA_MCP_SOURCES can name a folder that holds the sources already.
set -e
REPO=${0:A:h}; APP=/Applications/krita.app; DRAWINGS=${1:-$HOME/Pictures/Krita MCP}; NEEDS=5.3.5
SOURCES=${KRITA_MCP_SOURCES:-$REPO/build/sources}
RES="$HOME/Library/Application Support/krita"; OWN="$HOME/Library/Application Support/krita-core"; RC="$HOME/Library/Preferences/kritarc"
stop() { echo "$1" >&2; exit 1; }

[[ $(uname -sm) == "Darwin arm64" ]] || stop "This works only on a Mac with an Apple processor for now."
[[ -d $APP ]] || stop "Krita is not in /Applications. Get version $NEEDS from https://krita.org."
VERSION=$(/usr/libexec/PlistBuddy -c "Print CFBundleShortVersionString" $APP/Contents/Info.plist)
[[ $VERSION == $NEEDS* ]] || stop "The painting library is made for Krita $NEEDS, and this is Krita $VERSION."
for tool in git cmake ninja uv clang++; do command -v $tool >/dev/null || stop "$tool is missing. Get it with: brew install cmake ninja uv, and xcode-select --install"; done

"$REPO/tools/get_sources.sh" "$SOURCES"
echo "building the painting library"
cmake -S "$REPO/plugin/lib" -B "$REPO/build/lib" -G Ninja -DCMAKE_BUILD_TYPE=Release -DSOURCES_DIR="$SOURCES" >/dev/null
cmake --build "$REPO/build/lib" | tail -1
(cd "$REPO" && uv sync -q --no-dev)

mkdir -p "$RES/pykrita" "$RES/actions" "$OWN" "$DRAWINGS/images" "${RC:h}"
ln -sfn "$REPO/plugin/krita_core" "$RES/pykrita/krita_core"
ln -sfn "$REPO/plugin/krita_core.desktop" "$RES/pykrita/krita_core.desktop"
ln -sfn "$REPO/plugin/krita_core.action" "$RES/actions/krita_core.action"
/usr/bin/python3 - "$OWN/config.json" "$DRAWINGS" <<'P'
import json, os, sys
path, folder = sys.argv[1:]
config = json.load(open(path)) if os.path.exists(path) else {}
config["drawings"] = folder
json.dump(config, open(path, "w"), indent=1)
P

# Krita writes its settings when it closes, so they can only be changed while it is closed.
running() { ps -axo args= | grep "^$APP/Contents/MacOS/krita" | grep -qv -- "--resource-location"; }
if grep -qs "^enable_krita_core=true" "$RC"; then echo "the plugin is on"
elif [[ -z $KRITA_MCP_TEST ]] && running; then echo "Krita is open. Turn the plugin on yourself: Settings > Configure Krita > Python Plugin Manager > Krita Core. Then restart Krita."
else
  [[ -f $RC ]] && cp "$RC" "$RC.before-krita-mcp"
  touch "$RC"
  if grep -q "^\[python\]" "$RC"; then sed -i '' $'s/^\\[python\\]$/[python]\\\nenable_krita_core=true/' "$RC"
  else printf '\n[python]\nenable_krita_core=true\n' >> "$RC"; fi
  echo "the plugin is on"
fi

cat <<T

Ready. Drawings go to: $DRAWINGS
Add this server to your agent program:

  command: uv
  arguments: run -q --project "$REPO" krita-mcp
T
