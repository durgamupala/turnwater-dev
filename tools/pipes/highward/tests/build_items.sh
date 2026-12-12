#!/bin/bash
# Build Highward items on CPU for test_highward_rules.py: craft (small bake, the geometry is the same as on a pod) ->
# props/lod.py -> vehicles/fit_vehicle.py (+ highward/physics.py). One folder per item id in OUT.
#   BLENDER_CMD=blender bash build_items.sh OUT [id ...]        (default: every spec; 4 at a time)
#   BPY_PYTHON=/path/to/python-with-bpy bash build_items.sh OUT   (no Blender install: minds/bpy_blender.sh)
# Then: HW_BUILDS=OUT python3 -m unittest discover -s tools/pipes/highward/tests -p 'test_*.py' -v
set -u
H=$(cd "$(dirname "$0")/.." && pwd); P=$(dirname "$H"); SRC=$(dirname "$(dirname "$P")")
OUT=$1; shift; mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
BL=${BLENDER_CMD:-$P/minds/bpy_blender.sh}; RES=${RES:-128}; JOBS=${JOBS:-4}
ids=("$@"); [ ${#ids[@]} -gt 0 ] || ids=($(cd "$H/specs" && ls *.json | sed 's/\.json$//'))
one() {
  id=$1; R=$OUT/$id; mkdir -p "$R"; spec=$H/specs/$id.json
  read size tris < <(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['size'], d['tris'])" "$spec")
  t0=$(date +%s)
  "$BL" -b -P "$P/invent/craft.py" -- "$spec" "$SRC/public/tex/pbr" "$R/raw_5.glb" 1 "$RES" > "$R/craft.log" 2>&1 || { echo "CRAFT FAIL $id"; return 1; }
  KEEP_POSE=1 "$BL" -b -P "$P/props/lod.py" -- "$R/raw_5.glb" "$R" "$id" "$size" "$tris" "$RES" - > "$R/lod.log" 2>&1 || { echo "LOD FAIL $id"; return 1; }
  cp "$R/$id.glb" "$R/${id}_lod_bl.glb"   # always refresh (a rebuild into the same DIR used to keep the FIRST lod_bl: stale fits, 12 Dec); the pod's gltf-transform webp step only recompresses textures
  USE_JSON=$R/raw_5.use.json "$BL" -b -P "$P/vehicles/fit_vehicle.py" -- "$R/${id}_lod_bl.glb" "$spec" "$R/fit" > "$R/fit.log" 2>&1 || { echo "FIT FAIL $id"; return 1; }
  echo "BUILT $id $(( $(date +%s) - t0 ))s $(python3 -c "import json,sys; f=json.load(open(sys.argv[1]))['fit']; print(f['verdict'], f['issues'])" "$R/fit/fit.json")"
}
export -f one; export OUT H P SRC BL RES
printf '%s\n' "${ids[@]}" | xargs -P "$JOBS" -I{} bash -c 'one {}'
