#!/bin/bash
# Per-region roughness, end to end on CPU (Blender, no GPU, no network): a test animal with dark eyes, nose, mouth line
# and dark coat markings, one material, baked albedo + roughness textures (qa/gloss_fixture.py) goes through delight
# exactly as nature/run.sh calls it for an image-to-3D animal (its env is read from run.sh), then nature/quad_rig.py,
# and qa/gloss_check.py reads the finished static glb: eyes and nose glossy, flank sheen and markings floored.
# The whole-texture floor (before 12 Dec) fails this; then the numpy unit tests (qa/gloss_regions_test.py) run.
#   BL=/workspace/blender/blender bash qa/gloss_regions_test.sh OUTDIR
set -e
Q=$(dirname $(readlink -f $0)); P=$(dirname $Q)/nature; O=$1; BL=${BL:-/workspace/blender/blender}; mkdir -p $O
$BL -b -P $Q/gloss_fixture.py -- $O/raw.glb $O/samples.json > $O/fixture.log 2>&1 || { tail -5 $O/fixture.log; exit 1; }
python3 - $P/species.json $O/species.json <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); g = dict(next(a for a in d['animals'] if a['id'] == 'wild_goat'))
g.update({'id': 'gloss_test_animal', 'name': 'gloss test animal', 'scale_to_total_m': 1.75}); d['animals'].append(g)
json.dump(d, open(sys.argv[2], 'w'))
PY
ENVS=$(grep -o 'DELIGHT_G=[^$]*\$BL -b -P \$Q/delight.py' $P/run.sh | head -1 | sed 's/\$BL.*//'); echo "delight env from run.sh: $ENVS"
env $ENVS $BL -b -P $Q/delight.py -- $O/raw.glb $O/raw_d.glb $O/delight.json > $O/delight.log 2>&1 || { tail -5 $O/delight.log; exit 1; }
QR_FPS=${QR_FPS:-30} $BL -b -P $P/quad_rig.py -- $O/species.json gloss_test_animal $O/raw_d.glb $O/fit > $O/rig.log 2>&1 || true
grep -q "^ANIMAL" $O/rig.log || { tail -8 $O/rig.log; exit 1; }; grep -h "^ANIMAL" $O/rig.log | cut -c1-200
python3 -c "import json; n=json.load(open('$O/fit/fit.json'))['fit']['notes'].get('gloss'); print('gloss notes', json.dumps(n)[:900])" || true
python3 $Q/gloss_check.py $O/fit/gloss_test_animal_static_bl.glb $O/samples.json
python3 $Q/gloss_regions_test.py
