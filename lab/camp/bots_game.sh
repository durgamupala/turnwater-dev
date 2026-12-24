#!/bin/bash
# the bots on the game's own rules (game/src/war/camp_rules.ts): N=30 bash bots_game.sh
cd "$(dirname "$0")"; T=$(mktemp -d); (cd ../../game && npx esbuild ../lab/camp/shim.ts --bundle --format=esm --log-level=error --outfile="$T/rules.js"); cp bots.mjs bots.sh "$T"; echo '{"type":"module"}' > "$T/package.json"; RULES=both bash "$T/bots.sh"
