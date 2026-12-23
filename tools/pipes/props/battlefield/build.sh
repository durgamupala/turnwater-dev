#!/bin/bash
# Battlefield props (town round): atlas -> build (pip bpy) -> low specular -> webp + meshopt -> gates.
#   QA=<qa dir (hukg42 + ehgxiu gates)> bash build.sh OUTDIR walls|tents|fences|camp ...
# Writes OUTDIR/<id>.glb + OUTDIR/gates/*.json; exit 1 if a gate fails.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=${1:-/tmp/bf}; shift; QA=${QA:-$HERE/../../qa}; GT=${GT:-/tmp/gt/node_modules/.bin/gltf-transform}
PY=${PY:-python3}; mkdir -p "$OUT/gates" "$OUT/out"
[ -f "$OUT/atlas/cells.json" ] || $PY "$HERE/atlas.py" "$OUT/atlas" --src "${PH_SRC:-$OUT/atlas/src}"
IDS=()
touch "$OUT/out/.stamp"; sleep 1   # a failed build must not pack the last good raw (checked by mtime below)
for g in "${@:-walls}"; do
  case $g in
    walls) nice -n 10 $PY "$HERE/walls.py" "$OUT/atlas/cells.json" "$OUT/out" straight straight_b breach end 2>&1 | grep -E '^BUILD|Error|assert|Trace' ; IDS+=(town_stone_wall_straight town_stone_wall_straight_b town_stone_wall_breach town_stone_wall_end);;
    breach|end) nice -n 10 $PY "$HERE/walls.py" "$OUT/atlas/cells.json" "$OUT/out" $g 2>&1 | grep -E '^BUILD|Error|assert|Trace' ; IDS+=(town_stone_wall_$g);;
    wall) nice -n 10 $PY "$HERE/walls.py" "$OUT/atlas/cells.json" "$OUT/out" straight 2>&1 | grep -E '^BUILD|Error|assert|Trace' ; IDS+=(town_stone_wall_straight);;
    tents) nice -n 10 $PY "$HERE/tents.py" "$OUT/atlas/cells.json" "$OUT/out" a b 2>&1 | grep -E '^BUILD|Error|assert|Trace' ; IDS+=(town_camp_tent_a town_camp_tent_b);;
    fences) nice -n 10 $PY "$HERE/fences.py" "$OUT/atlas/cells.json" "$OUT/out" rail gate 2>&1 | grep -E '^BUILD|Error|assert|Trace' ; IDS+=(town_fence_post_rail town_fence_gate);;
    camp) nice -n 10 $PY "$HERE/camp_kit.py" "$OUT/atlas/cells.json" "$OUT/out" 2>&1 | grep -E '^BUILD|Error|assert|Trace' ; IDS+=(town_camp_kit);;
  esac
done
st=0
for id in "${IDS[@]}"; do [ "$OUT/out/${id}_raw.glb" -nt "$OUT/out/.stamp" ] || { echo "BUILD FAILED $id"; exit 1; }; done
for id in "${IDS[@]}"; do
  cp "$OUT/out/${id}_raw.glb" "$OUT/out/${id}_ls.glb"; case $id in *tent*) LS=0.12;; *) LS=0.3;; esac; LOW_SPEC=$LS $PY "$QA/low_spec.py" "$OUT/out/${id}_ls.glb" >/dev/null   # canvas: lower specular (the marquee roof read as blue tarp)
  $GT webp "$OUT/out/${id}_ls.glb" "$OUT/out/${id}_w.glb" --quality 90 >/dev/null
  $GT meshopt "$OUT/out/${id}_w.glb" "$OUT/$id.glb" --level medium >/dev/null; rm -f "$OUT/out/${id}_w.glb" "$OUT/out/${id}_ls.glb"
  echo "PACKED $id $(stat -c %s "$OUT/$id.glb") B"
  $PY "$QA/glb_audit.py" "$OUT/$id.glb" --json "$OUT/gates/${id}_glb_audit.json" | tail -2 || st=1
  $PY "$QA/finish_gate.py" "$OUT/$id.glb" --json "$OUT/gates/${id}_finish.json" | tail -1 || st=1
  (cd "$QA" && $PY grounded.py "$OUT/$id.glb" "$OUT/gates/${id}_grounded.json" 2>&1 | grep -E '^GROUNDED|FAIL' | tail -3); grep -q '"verdict": "PASS"' "$OUT/gates/${id}_grounded.json" || st=1
  (cd "$QA" && UNPACK_CWD=/tmp/gt BLENDER_CMD=${BLENDER_CMD:-/tmp/e1/bin/blender} $PY world_rules.py -- "$OUT/gates/${id}_world.json" "$OUT/$id.glb" item 2>&1 | grep -E '^WORLD_RULES') || st=1
done
$PY "$HERE/bf_gate.py" "$OUT" "${IDS[@]}" || st=1
$PY "$HERE/bf_look.py" "$OUT" "${IDS[@]}" || st=1
exit $st
