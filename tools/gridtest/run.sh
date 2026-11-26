#!/usr/bin/env bash
# Tests the select-grid layout (patches/0008) with rosters of 1 to 5000 fighters.
# Needs Go only; no engine build. Usage: tools/gridtest/run.sh
set -e
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
# arena_grid.go is a new file inside the patch: take its added lines
awk '/^\+\+\+ b\/src\/arena_grid.go/{on=1;next} /^diff --git/{on=0} on && /^\+/{print substr($0,2)}' \
  "$root/patches/0008-select-grid-big-rosters.patch" > "$tmp/arena_grid.go"
cp "$here/stubs.go" "$here/grid_test.go" "$tmp/"
cp "$root/data/arena/system.def" "$tmp/system.def"
printf 'module gridtest\n\ngo 1.21\n' > "$tmp/go.mod"
cd "$tmp" && go test -count=1 ./... "$@"
