#!/usr/bin/env bash
# The street in real depth becomes the street everybody sees: bash tools/game/walkstreet/join.sh (from the top of the repository).
# It turns the switch in game/src/foot/deeper.ts and lets the page carry the new files instead of the old ones they replace. The old street stays in the repository and can be looked at with ?flat on the development server.
set -euo pipefail
sed -i 's/const ON = false/const ON = true/' game/src/foot/deeper.ts
L=game/tests/foot_files.txt; grep -v -E '^street/(near|far|ground|home)(_gone)?(_[a-z]+)?\.' "$L" | grep -v '^street_deep/' > "$L.new"
(cd game/public && ls street_deep/* | grep -v 'street_deep/board.json') >> "$L.new"; mv "$L.new" "$L"; grep -c '^street' "$L"
