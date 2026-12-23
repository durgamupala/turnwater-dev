#!/bin/bash
# Highward fight deck (factory batch 2 review, 22 Dec): rebuild hw_district_island (sealed hull skin + weathering bake,
# biosolar roof, dressed sky deck with a clear ~30 x 30 m fight space) and hw_glass_bridge (fritted see-through floor
# glass, portal towers, sagging cables, real anchorages) from the shipped glbs, then gate them.
#   bash run.sh SHIPPED_DIR OUT_DIR
#   SHIPPED_DIR holds the reviewed hw_district_island.glb + hw_glass_bridge.glb; env PH_DIR (Poly Haven 2k jpgs:
#   large_floor_tiles_02 granite_tile_04 rectangular_paving wood_floor_deck worn_asphalt leafy_grass), SHRUB_DIR (the
#   shrub_0[234] leaf atlases, *_diff_1k.webp + alpha), BPY (Blender 4.5 python, default /tmp/bpy45/bin/python),
#   BLENDER_CMD for world_rules.
# Runs inside a claude/project-thread-4pjhwi checkout: it needs highward/hw_rules.py, specs/hw_district_island.json +
# hw_glass_bridge.json and assets/scatter_bl (grasses) from there; only fightdeck/ is on the factory branch.
set -e
H=$(cd "$(dirname "$0")" && pwd); Q=$H/../../qa; SP=$H/../specs
IN=$1; O=$2; BPY=${BPY:-/tmp/bpy45/bin/python}; mkdir -p $O/deck
for f in $H/*.py; do python3 -m py_compile $f; done
python3 $H/tex_hull.py $SP/hw_district_island.json $O/hull
python3 $H/tex_deck.py ${PH_DIR:?Poly Haven dir} $O/deck
python3 $H/tex_hedge.py ${SHRUB_DIR:?shrub atlas dir} $O/deck
python3 $H/tex_frit.py $O
nice -n 10 $BPY $H/island.py -- $IN/hw_district_island.glb $SP/hw_district_island.json $O $O/hw_district_island.glb hull,roof,deck
nice -n 10 $BPY $H/bridge.py -- $IN/hw_glass_bridge.glb $SP/hw_glass_bridge.json $O $O/hw_glass_bridge.glb
rc=0
python3 $H/gate.py $O/hw_district_island.glb $O/hw_glass_bridge.glb || rc=1
python3 $Q/glb_audit.py $O/hw_district_island.glb $O/hw_glass_bridge.glb || rc=1
for id in hw_district_island hw_glass_bridge; do
  ${BLENDER_CMD:-blender} -b -P $Q/world_rules.py -- $O/$id.world_rules.json $O/$id.glb item 2>/dev/null | grep WORLD_RULES
  grep -q '"verdict": "PASS"' <(python3 -c "import json,sys; print(json.dumps({'verdict': json.load(open(sys.argv[1]))['verdict']}))" $O/$id.world_rules.json) || rc=1
done
exit $rc
