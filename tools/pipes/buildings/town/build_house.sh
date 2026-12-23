#!/bin/bash
# Town houses, end to end: shared house atlas -> LOD0 + LOD1 glbs per id -> low specular -> webp + meshopt -> gates.
#   QA=<dir with the full tools/pipes/qa> bash build_house.sh OUTDIR id [id ...]
# Writes OUTDIR/<id>.glb, OUTDIR/<id>_lod1.glb, OUTDIR/gates/<id>_*.json; exit 1 if a gate fails.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=${1:-/tmp/house_build}; shift; QA=${QA:-$HERE/../../qa}; GT=${GT:-/tmp/gt/node_modules/.bin/gltf-transform}
PY=${PY:-python3}; mkdir -p "$OUT/gates"
[ -f "$OUT/atlas/cells.json" ] || nice -n 10 $PY "$HERE/house_atlas.py" "$OUT/atlas" --src "${PH_SRC:-$OUT/atlas/src}"
st=0
for ID in "$@"; do
  rm -f "$OUT/raw_${ID}_0.glb" "$OUT/raw_${ID}_1.glb" "$OUT/facade_${ID}.json" "$OUT/gates/${ID}_lod_match.json"   # round 7: a failed build left the old glbs and every gate passed on them
  # LOD0, then the LOD1 facade bake from it (orthographic unlit albedo per facade), then the LOD1 on that bake
  nice -n 10 $PY "$HERE/town_house.py" -- "$OUT/atlas/cells.json" "$OUT/atlas" "$OUT/raw_${ID}_0.glb" $ID 0 2>&1 | grep -E 'HOUSE_DONE|Error|Traceback' | cut -c1-260
  nice -n 10 $PY "$HERE/bake_facades.py" -- "$OUT/raw_${ID}_0.glb" "$OUT/raw_${ID}_0_frames.json" "$OUT/facade_${ID}.png" "$OUT/facade_${ID}.json" ${FACADE_SIZE:-2048} 2>&1 | grep -E 'FACADE_BAKE|Error|Traceback' | cut -c1-260
  FACADE="$OUT/facade_${ID}.json" nice -n 10 $PY "$HERE/town_house.py" -- "$OUT/atlas/cells.json" "$OUT/atlas" "$OUT/raw_${ID}_1.glb" $ID 1 2>&1 | grep -E 'HOUSE_DONE|Error|Traceback' | cut -c1-260
  if [ ! -s "$OUT/raw_${ID}_0.glb" ] || [ ! -s "$OUT/raw_${ID}_1.glb" ]; then echo "BUILD FAIL $ID: no fresh raw glb"; st=1; continue; fi
  $PY "$QA/low_spec.py" "$OUT/raw_${ID}_0.glb" "$OUT/raw_${ID}_1.glb" >/dev/null
  for L in 0 1; do
    N=$ID; [ $L = 1 ] && N=${ID}_lod1
    $GT webp "$OUT/raw_${ID}_$L.glb" "$OUT/w_${ID}_$L.glb" --quality 88 >/dev/null
    $GT meshopt "$OUT/w_${ID}_$L.glb" "$OUT/$N.glb" --level medium >/dev/null
    ls -la "$OUT/$N.glb" | awk '{print "PACKED", $9, $5}'
  done
  cd "$OUT"
  $PY "$QA/glb_audit.py" $ID.glb ${ID}_lod1.glb --json gates/${ID}_glb_audit.json | tail -3 || st=1
  $PY "$QA/finish_gate.py" $ID.glb ${ID}_lod1.glb --json gates/${ID}_finish.json | tail -2 || st=1
  for f in $ID ${ID}_lod1; do $PY "$QA/grounded.py" $f.glb gates/grounded_$f.json 2>&1 | grep -E '^GROUNDED|FAIL' | cut -c1-300; grep -q '"verdict": "PASS"' gates/grounded_$f.json || st=1; done
  (cd "$QA" && UNPACK_CWD=/tmp/gt BLENDER_CMD=${BLENDER_CMD:-/tmp/e1/bin/blender} $PY world_rules.py -- "$OUT/gates/${ID}_world_rules.json" "$OUT/$ID.glb" building 2>&1 | grep -E '^WORLD_RULES' | cut -c1-600) || st=1
  grep -q '"verdict": "PASS"' "$OUT/gates/${ID}_world_rules.json" || st=1
  $PY "$HERE/house_gate.py" gates/${ID}_house_gate.json $ID.glb ${ID}_lod1.glb || st=1
  nice -n 10 $PY "$HERE/lod_match.py" -- "$OUT/gates/${ID}_lod_match.json" "$OUT/w_${ID}_0.glb" "$OUT/w_${ID}_1.glb" 2>&1 | grep -E "^LOD_MATCH|Error" | cut -c1-300; grep -q '"verdict": "PASS"' "$OUT/gates/${ID}_lod_match.json" || st=1
  cd - >/dev/null
done
exit $st
