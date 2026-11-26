#!/usr/bin/env bash
# Assemble a runnable game folder from a built engine + this repo's content.
#   build/assemble.sh <engine-repo-dir> <out-dir>
# The engine must be built with patches/ applied (see patches/README.md).
set -euo pipefail
ENGINE="$1"; OUT="$2"; HERE="$(cd "$(dirname "$0")/.." && pwd)"
rm -rf "$OUT"; mkdir -p "$OUT"
# engine binary under the game's name (Windows/Linux build into the engine root, macOS into bin/)
for b in Ikemen_GO.exe:QuantumAI_Arena.exe Ikemen_GO_Linux:QuantumAI_Arena_Linux Ikemen_GO_MacOSARM:QuantumAI_Arena_MacOS; do
  src="${b%%:*}"; dst="${b##*:}"
  for d in "$ENGINE" "$ENGINE/bin"; do [ -f "$d/$src" ] && cp "$d/$src" "$OUT/$dst"; done
done
[ -d "$ENGINE/lib" ] && cp -r "$ENGINE/lib" "$OUT"/
cp -r "$ENGINE/data" "$ENGINE/external" "$OUT"/
cp -r "$HERE/data/"* "$OUT/data/"
cp -r "$HERE/chars" "$HERE/stages" "$HERE/font" "$OUT"/
cp -r "$HERE/external/"* "$OUT/external/"          # controller DB (SDL_GameControllerDB, zlib)
mkdir -p "$OUT/save" && [ -f "$OUT/save/config.ini" ] || cp "$HERE/save/config.ini" "$OUT/save/"   # never clobber a player's bindings
cp "$HERE/README.md" "$HERE/LICENSE" "$HERE/docs/CREDITS.md" "$HERE/docs/CONTROLS.md" "$OUT"/
rm -rf "$OUT"/chars/*/_frames
echo "assembled: $OUT"
