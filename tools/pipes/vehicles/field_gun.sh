#!/bin/bash
# Field gun + limber: build (field_gun.py, pip bpy), pack like game/public/next (webp + meshopt + quantization), gate.
#   bash vehicles/field_gun.sh [SPEC] [OUTDIR]       (GT_DIR = node dir with @gltf-transform + meshoptimizer, default /tmp/gt)
set -e
H=$(cd "$(dirname "$0")/.." && pwd); SPEC=${1:-$H/vehicles/specs/town_field_gun.json}; OUT=${2:-/tmp/field_gun}
mkdir -p "$OUT"; nice -n 10 python3 "$H/vehicles/field_gun.py" "$SPEC" "$OUT" 2>&1 | grep -E 'BUILD|BLOTCH|MATMATCH|Error|assert|Trace|GUN_|LIMBER_' 
for id in $(python3 -c "import json,sys;s=json.load(open(sys.argv[1]));print(s['gun_id'],s['limber_id'])" "$SPEC"); do
  npx -y @gltf-transform/cli webp "$OUT/${id}_raw.glb" "$OUT/${id}_w.glb" --quality 92 >/dev/null
  npx -y @gltf-transform/cli meshopt "$OUT/${id}_w.glb" "$OUT/$id.glb" >/dev/null; rm -f "$OUT/${id}_w.glb"
  python3 "$H/qa/low_spec.py" "$OUT/$id.glb" >/dev/null
  echo "packed $OUT/$id.glb $(stat -c %s "$OUT/$id.glb") B"
done
G=$(python3 -c "import json,sys;s=json.load(open(sys.argv[1]));print(s['gun_id'])" "$SPEC"); L=$(python3 -c "import json,sys;s=json.load(open(sys.argv[1]));print(s['limber_id'])" "$SPEC")
python3 "$H/qa/gun_gate.py" "$OUT/$G.glb" "$OUT/$L.glb" --json "$OUT/gun_gate.json" | tail -40
python3 "$H/qa/glb_audit.py" "$OUT/$G.glb" "$OUT/$L.glb" --json "$OUT/glb_audit.json" | tail -12
python3 "$H/qa/finish_gate.py" "$OUT/$G.glb" "$OUT/$L.glb" --json "$OUT/finish_gate.json" | tail -6
for id in $G $L; do
  (cd "$H/qa" && UNPACK="node" python3 grounded.py "$OUT/$id.glb" "$OUT/${id}_grounded.json" 2>&1 | grep -vE '^(Info|Fra|Read|Import|Data|  )' | tail -4)
  (cd "$H/qa" && blender -b -P world_rules.py -- "$OUT/${id}_world.json" "$OUT/$id.glb" item 2>&1 | grep -E 'PASS|FAIL|WARN|verdict' | tail -12)
done
