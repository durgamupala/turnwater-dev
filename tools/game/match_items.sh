#!/bin/bash
# Render-match a list of frozen items: pipeline Cycles shot (prop_shot.py + camera post) vs the game's identical frame.
#   tools/game/match_items.sh quern reed_basket ...   (vite on :5173, bpy, /tmp/pm set up, gltf-transform in /tmp/gt; see match_cycles.py)
# Prints one JSON line per item; images in /tmp/pm/match/.
set -u; cd "$(dirname "$0")/../.."; mkdir -p /tmp/pm/match game/public/match
for id in "$@"; do
  g=game/public/freeze/$id.glb; o=/tmp/pm/match/$id
  [ -f "$g" ] || { echo "{\"id\":\"$id\",\"error\":\"no glb\"}"; continue; }
  cp tools/game/unpack_glb.mjs /tmp/gt/ && node /tmp/gt/unpack_glb.mjs "$PWD/$g" "$o"_bl.glb >/dev/null 2>&1 || { echo "{\"id\":\"$id\",\"error\":\"unpack\"}"; continue; }
  (cd /tmp/pm && GREY=0 timeout 400 python3 "$OLDPWD"/tools/game/match_cycles.py "$o"_bl.glb "$o" >"$o".log 2>&1) || { echo "{\"id\":\"$id\",\"error\":\"cycles\"}"; continue; }
  cp "$o"_cycles.json game/public/match/"$id"_cycles.json
  W=$(python3 -c "from PIL import Image;print(*Image.open('$o"_cycles.png"').size)")
  node tools/game/shot.mjs "view=hall&id=$id&match=$id&shot" "$o"_game.png $W >/dev/null 2>&1
  node tools/game/shot.mjs "view=hall&id=$id&match=$id&mask&shot" "$o"_mask.png $W >/dev/null 2>&1
  echo "{\"id\":\"$id\",\"score\":$(python3 tools/game/match_score.py "$o"_cycles.png "$o"_game.png "$o"_mask.png)}"
done
