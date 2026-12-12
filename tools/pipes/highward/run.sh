#!/bin/bash
# Highward pipeline: Highward sky-city and future-tech items (highward/specs/*.json, hand-written to real proportions and
# real engineering) through the same path and gates as vehicles and inventions: highward/forms.py builds them inside
# invent/craft.py from parts + Poly Haven scans (highward/tex2k), real clear glass kept out of the bake; lod ->
# vehicles/fit_vehicle.py + highward/physics.py (mass by material, ISA air at altitude, girder deflection/frequency,
# headroom, doors, rails, glide balance) -> delight per material (MATID) -> meshopt -> studio + field shots (spec
# photo.backplate) -> photo bar vs real photos with a real scanned control -> colour/top/sheen/paste -> use_gate.
#   bash run.sh RESULTS_DIR [id ...]
H=$(cd "$(dirname "$0")" && pwd)
for f in $H/*.py; do python3 -m py_compile $f || exit 1; done   # forms/physics are exec'd inside Blender: a syntax slip would only show as a missing model
SPECS=$H/specs IMG=0 CRAFTS=${CRAFTS:-1} bash "$H/../invent/run.sh" "$@"; rc=$?
# walk-through (qa/usable.py, buildings 12 Dec: 0.2 m walker, every door leaf swept in <= 15 mm steps): anything people
# board (a 'board' use point) is brought to platform level by usable_prep.py and must let a person in and to every seat
R=$1; BL=${BLENDER_CMD:-blender}; Q=$H/../qa
if grep -q slide_axis $Q/usable.py 2>/dev/null; then
  for g in $R/props/*/c*/fit/*_bl.glb; do
    [ -f "$g" ] || continue; grep -q '"use": "board"' $(dirname "$g")/fit.json 2>/dev/null || continue
    d=$(dirname "$g"); $BL -b -P $H/usable_prep.py -- "$g" $d/usable_in.glb > $d/usable.log 2>&1 && \
      timeout 1800 $BL -b -P $Q/usable.py -- $d/usable_in.glb $d/usable.json $d/usable.png >> $d/usable.log 2>&1
    echo "USABLE $(basename "$g" _bl.glb) $(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d.get('verdict'), d.get('gates'))" $d/usable.json 2>/dev/null || echo ERROR)"
  done
else echo "USABLE skipped: qa/usable.py without sliding doors on this branch"; fi
# rules across items (lift hull sized for the cabin it carries, dock level with the cabin floor and doors): cross_check.py
python3 $H/cross_check.py "$R" || echo "CROSS ERROR"
exit $rc
