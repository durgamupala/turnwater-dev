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
SPECS=$H/specs IMG=0 CRAFTS=${CRAFTS:-1} exec bash "$H/../invent/run.sh" "$@"
