#!/bin/bash
# Which room-shot settings make REAL scanned household objects read as photos? (hh8b: real-scan controls in the room
# scored realness -5.5..-6, so the room, not the items, held 17 of 18 items under the photo bar.)
#   bash room_lab.sh OUT_DIR     (on a pipeline pod: /workspace/blender, scan cache, qa/photo_ref.py with CLIP)
# 12 Dec (hhlab4): detail lab. Real scans sat at detail z -0.6..-1.8 in this room: try camera sharpening / no lens
# softening / deeper focus. Defaults already WARM 0.06 + 50 mm (hhlab3x).
# Renders Poly Haven controls (+ two of our items) under each variant, scores all with photo_ref, prints LAB lines
# sorted by mean control realness. Pick the best variant as room_shot.py's default only if it also keeps paste PASS.
export REF_SOURCE=${REF_SOURCE:-openimages}
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; O=$1; BL=$W/blender/blender
mkdir -p $O/controls $O/items $O/shots
# control -> (household item it stands for, room, place)
CTL="WoodenChair_01:dining_chair sofa_02:sofa modern_wooden_cabinet:wardrobe electric_stove:stove vintage_wooden_drawer_01:plank_chest"
OURS="tv fridge"
VARS="base| sharp05|SHARPEN=0.5 sharp10|SHARPEN=1.0 crisp|CAM_SOFT=0;SHARPEN=0.6 crisp_f8|CAM_SOFT=0;SHARPEN=0.6;FSTOP=8"
python3 - "$O/controls" $(for c in $CTL; do echo ${c%%:*}; done) <<'PY'
import json, sys, os, urllib.request
D = sys.argv[1]; UA = {'User-Agent': 'tidewright-pipeline'}
for m in sys.argv[2:]:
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
for id in $OURS; do
  rec=$(python3 -c "import json;print(next(i['recipe'] for i in json.load(open('$P/household.json'))['items'] if i['id']=='$id'))")
  $BL -b -P $P/make.py -- $rec $id $O/items 1 $W/scan_cache 2>&1 | grep -E '^MAKE_DONE' | cut -c1-120 || true
done
rp() { python3 -c "import json;i=next(i for i in json.load(open('$P/household.json'))['items'] if i['id']=='$1');print(i.get('room','modern'), i.get('place','floor'))"; }
q() { python3 -c "import json;i=next(i for i in json.load(open('$P/household.json'))['items'] if i['id']=='$1');print(json.dumps({'query':i.get('photo_query',i['name']),'not':i.get('not',[]),'not_title':i.get('not_title',[])}))"; }
items='['
jobs=""; for c in $CTL; do jobs="$jobs ${c%%:*}:${c#*:}:$O/controls/${c%%:*}/${c%%:*}.gltf"; done
for id in $OURS; do jobs="$jobs $id:$id:$O/items/${id}_bl.glb"; done
for j in $jobs; do n=${j%%:*}; r=${j#*:}; it=${r%%:*}; g=${r#*:}
  [ -f $g ] || { echo "LAB_SKIP $n"; continue; }
  set -- $(rp $it); room=$1; place=$2; rs=''
  for v in $VARS; do vn=${v%%|*}; e=${v#*|}
    env $(echo $e | tr ';' ' ') UPMASK=1 ROOM=$room PLACE=$place SAMPLES=256 SCAN_CACHE=$W/scan_cache $BL -b -P $P/room_shot.py -- $g $O/shots/${n}_$vn.png 720 > $O/shots/${n}_$vn.log 2>&1 || echo "LAB_RENDER_FAIL $n $vn"
    [ -f $O/shots/${n}_$vn.png ] && rs="$rs\"$O/shots/${n}_$vn.png\","
  done
  items="$items$(q $it | python3 -c "import json,sys;d=json.load(sys.stdin);d.update(id='$n',n=30,renders=[${rs%,}]);print(json.dumps(d))"),"
done
echo "${items%,}]" > $O/items.json
python3 $Q/photo_ref.py $O/items.json $O/photo || true
for f in $O/shots/*.png; do python3 $Q/paste_gate.py $f 2>/dev/null | grep -E '^PASTE' | cut -c1-160; done || true
python3 - $O/photo/photo_ref.json <<'PY'
import json, sys, collections
r = json.load(open(sys.argv[1])); by = collections.defaultdict(list)
for k, x in r.items():
  for v in x.get('renders', []):
    vn = v['render'].rsplit('/', 1)[-1][len(k) + 1:-4]; z = v.get('realness_z')
    print('LAB', k, vn, 'realness_z', z, 'rank', v.get('clip_rank'), {a: b for a, b in v.get('stat_z', {}).items() if abs(b) > 1.0})
    if z is not None: by[vn].append(z)
for vn, zs in sorted(by.items(), key=lambda t: -sum(t[1]) / len(t[1])): print('LAB_MEAN', vn, round(sum(zs) / len(zs), 2), len(zs))
PY
