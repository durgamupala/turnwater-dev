#!/bin/bash
# Town clock tower, end to end: atlas -> LOD0 + LOD1 glbs -> low specular -> webp + meshopt -> gates.
#   QA=<dir with qa/ from tools/pipes (hukg42 + ehgxiu round-1 gates)> bash build_tower.sh OUTDIR
# Writes OUTDIR/town_clock_tower.glb, OUTDIR/town_clock_tower_lod1.glb, OUTDIR/gates/*.json; exit 1 if a gate fails.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=${1:-/tmp/tower_build}; QA=${QA:-$HERE/../../qa}; GT=${GT:-/tmp/gt/node_modules/.bin/gltf-transform}
PY=${PY:-python3}; mkdir -p "$OUT/gates"
[ -f "$OUT/atlas/cells.json" ] || nice -n 10 $PY "$HERE/atlas.py" "$OUT/atlas" --src "${PH_SRC:-$OUT/atlas/src}"
for L in 0 1; do
  nice -n 10 $PY "$HERE/clock_tower.py" -- "$OUT/atlas/cells.json" "$OUT/atlas" "$OUT/raw$L.glb" $L 2>&1 | grep -E 'TOWER_DONE|Error' | cut -c1-200
done
$PY "$QA/low_spec.py" "$OUT/raw0.glb" "$OUT/raw1.glb"
for L in 0 1; do
  N=town_clock_tower; [ $L = 1 ] && N=town_clock_tower_lod1
  $GT webp "$OUT/raw$L.glb" "$OUT/w$L.glb" --quality 88 >/dev/null
  $GT meshopt "$OUT/w$L.glb" "$OUT/$N.glb" --level medium >/dev/null
  ls -la "$OUT/$N.glb" | awk '{print "PACKED", $9, $5}'
done
cd "$OUT"
st=0
$PY "$QA/glb_audit.py" town_clock_tower.glb town_clock_tower_lod1.glb --json gates/glb_audit.json | tail -4 || st=1
$PY "$QA/finish_gate.py" town_clock_tower.glb town_clock_tower_lod1.glb --json gates/finish.json | tail -3 || st=1
for f in town_clock_tower town_clock_tower_lod1; do $PY "$QA/grounded.py" $f.glb gates/grounded_$f.json 2>&1 | grep -E '^GROUNDED|FAIL'; grep -q '"verdict": "PASS"' gates/grounded_$f.json || st=1; done
QA=$QA $PY "$HERE/tower_gate.py" town_clock_tower.glb town_clock_tower_lod1.glb gates/tower_gate.json 2>&1 | grep -E 'TOWER_GATE|FAIL' || st=1
(cd "$QA" && UNPACK_CWD=/tmp/gt BLENDER_CMD=${BLENDER_CMD:-/tmp/e1/bin/blender} $PY world_rules.py -- "$OUT/gates/world_rules.json" "$OUT/town_clock_tower.glb" building 2>&1 | grep -E '^WORLD_RULES') || st=1
exit $st
