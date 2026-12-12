#!/bin/bash
# Generic shot lab on real-scan controls: IDS=a,b MODE=studio|"" VARS="name|ENV;ENV ..." bash shot_lab.sh OUT_DIR
F=0; trap 'F=$((F+1)); echo "STEP_FAILED line $LINENO"' ERR   # lint S7: a failed step must not end in a clean DONE (pod would log rc=0)
IDS=${IDS:-planter_pot_clay,wicker_basket_01,boulder_01}; MODE=${MODE:-}
W=/workspace; Q=$(cd "$(dirname "$0")" && pwd); O=$1; mkdir -p $O/controls
B=$W/blender/blender; [ -x $B ] || B=blender
python3 - $O/controls $IDS <<'PY'
import json, os, sys, urllib.request
D = sys.argv[1]; UA = {'User-Agent': 'turnwater-pipes/1.0'}
for m in sys.argv[2].split(","):
  try:
    f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + m, headers=UA), timeout=60).read())
    g = f['gltf']['1k']['gltf']; d = os.path.join(D, m); os.makedirs(d, exist_ok=True)
    def get(u, p):
      os.makedirs(os.path.dirname(p), exist_ok=True)
      if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
    get(g['url'], os.path.join(d, m + '.gltf'))
    for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
    print('CONTROL', m)
  except Exception as e: print('CONTROL_FAIL', m, repr(e)[:200])
PY
declare -A QRY=([planter_pot_clay]='neolithic pottery vessel' [wicker_basket_01]='woven basket' [boulder_01]='boulder' [dead_tree_trunk_02]='fallen tree trunk')
VARS=${VARS:-"base|X=1 highcon|FIELD_LOOK=AgX_-_High_Contrast elev30|CAM_ELEV=30 fill95|FILL=0.95 sun80|SUN_OFF_DEG=80 forest|BACKPLATE=forest_grove meter36|METER=0.36"}
items='['
for id in ${IDS//,/ }; do
  g=$O/controls/$id/$id.gltf; [ -f $g ] || continue; rs=''
  for v in $VARS; do n=${v%%|*}; e=${v#*|}
    env $(echo $e | tr ';' ' ') HDRI_CACHE=$W/hdri $B -b -P $Q/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $O/${id}_$n.png late_afternoon 640 $MODE > $O/${id}_$n.log 2>&1
    rs="$rs\"$O/${id}_$n.png\","
  done
  items="$items{\"id\": \"$id\", \"query\": \"${QRY[$id]}\", \"n\": 30, \"renders\": [${rs%,}]},"
done
echo "${items%,}]" > $O/items.json
python3 $Q/photo_ref.py $O/items.json $O/photo
python3 - $O/photo/photo_ref.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
for k, x in r.items():
  for v in x.get('renders', []): print('LAB', k, v['render'].split('/')[-1], 'realness_z', v.get('realness_z'), 'rank', v['clip_rank'], {a: b for a, b in v['stat_z'].items()}, v['verdict'])
PY
trap - ERR; if [ $F = 0 ]; then echo SHOT_LAB_DONE; else echo SHOT_LAB_DONE "with $F failed step(s)"; exit 1; fi
