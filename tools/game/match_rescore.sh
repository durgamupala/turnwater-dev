#!/bin/bash
# Re-shoot only the game side of earlier match_items.sh runs (Cycles images kept in /tmp/pm/match) and score again.
set -u; cd "$(dirname "$0")/../.."
for id in "$@"; do o=/tmp/pm/match/$id; [ -f "$o"_cycles.png ] || { echo "{\"id\":\"$id\",\"error\":\"no cycles\"}"; continue; }
  W=$(python3 -c "from PIL import Image;print(*Image.open('$o"_cycles.png"').size)")
  node tools/game/shot.mjs "view=hall&id=$id&match=$id&shot" "$o"_game.png $W >/dev/null 2>&1
  [ -s "$o"_mask.png ] || node tools/game/shot.mjs "view=hall&id=$id&match=$id&mask&shot" "$o"_mask.png $W >/dev/null 2>&1
  echo "{\"id\":\"$id\",\"score\":$(python3 tools/game/match_score.py "$o"_cycles.png "$o"_game.png "$o"_mask.png)}"
done
