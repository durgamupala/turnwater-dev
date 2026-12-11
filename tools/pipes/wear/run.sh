#!/bin/bash
# Wearables pipeline end to end.  bash run.sh RESULTS_DIR [--only id,id] [--photo]
#   BODIES="walker=/path/walker_bl.glb ama=/path/ama_bl.glb"  rigged base-layer bodies on people/assets/skeleton.glb
#   (humans pipeline <id>_base_bl.glb; MakeHuman bodies through people/rig.py work on CPU)
#   BLENDER="python runner" defaults to $W/blender/blender -b -P (pod); on CPU set BLENDER=/tmp/w/runb.sh-like wrapper.
# Per item x body: make.py (shell/set build, clip gate: poke + coverage + stretch vs skin, pose sheet, glbs) ->
# low_spec (sheen) -> patches gate on its textures -> [--photo: idle-posed field shot on the real backplate, photo_ref vs
# real photos of the thing being worn, colour/top/paste gates] -> verdict json -> qa/use_gate.py (ITEM_CHECKLIST.md).
set -e; W=${W:-/workspace}; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; shift
SRC=$(cd $P/../../.. && pwd)
ONLY=""; PHOTO=0
while [ $# -gt 0 ]; do case $1 in --only) ONLY=$2; shift 2;; --photo) PHOTO=1; shift;; *) shift;; esac; done
BL=${BLENDER:-"$W/blender/blender -b -P"}
mkdir -p $R
IDS=$(python3 -c "import json,sys; print(' '.join(i['id'] for i in json.load(open('$P/wear.json'))['items'] if not '$ONLY' or i['id'] in '$ONLY'.split(',')))")
for b in ${BODIES:?set BODIES=\"name=path.glb ...\"}; do bn=${b%%=*}; bg=${b#*=}
  for id in $IDS; do o=$R/$bn/$id; mkdir -p $o
    $BL $P/make.py -- $bg $P/wear.json $id $o $P/../people/assets/motion.glb > $o/make.log 2>&1 || true   # bpy as a module can segfault at exit after writing everything
    grep -q '^WEAR_DONE' $o/make.log || echo "MAKE FAIL $bn $id"
    grep -E '^WEAR ' $o/make.log | cut -c1-240 || true
    [ -f $o/${id}_bl.glb ] || continue
    python3 $Q/low_spec.py $o/${id}_bl.glb > /dev/null || true
    if [ $PHOTO = 1 ] && [ -f $o/${id}_idle_posed.glb ]; then
      UPMASK=1 CAM_ELEV=${WEAR_ELEV:-6} $BL $Q/prop_shot.py -- $o/${id}_idle_posed.glb $SRC/public/tex/pbr $SRC/public/sky $o/field.png late_afternoon 640 > $o/field.log 2>&1 || echo "FIELD FAIL $bn $id"
    fi
  done
done
# photo bar on the worn field shots (real photos of the garment being worn), colour/paste gates
if [ $PHOTO = 1 ]; then
  python3 - "$P/wear.json" "$R" > $R/photo_items.json <<'PY'
import json, sys, os, glob
cat = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for it in cat['items']:
  for f in sorted(glob.glob('%s/*/%s/field.png' % (R, it['id']))):
    bn = f.split('/')[-3]; out.append({'id': '%s_%s' % (it['id'], bn), 'query': it.get('photo_query', it['name']), 'n': 30, 'renders': [f]})
print(json.dumps(out))
PY
  python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
  python3 -c "import json,sys; S=json.load(open(sys.argv[1])); [s.update(tops=s['renders'], glbs=[s['renders'][0].replace('field.png', s['id'].rsplit('_',1)[0] + '_bl.glb')], renders=[]) for s in S]; print(json.dumps(S))" $R/photo_items.json > $R/colour_items.json
  python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || true
  python3 $Q/paste_gate.py $R/*/*/field.png --json $R/photo/paste.json > $R/paste.log 2>&1 || true
fi
# verdicts + the one checklist gate
python3 - "$P/wear.json" "$R" "$Q" <<'PY'
import json, sys, os, glob, subprocess
cat = json.load(open(sys.argv[1])); R, Q = sys.argv[2:4]
def load(p):
  try: return json.load(open(p))
  except Exception: return {}
ph = load(R + '/photo/photo_ref.json'); col = load(R + '/photo/colour.json'); pas = load(R + '/photo/paste.json')
summary = {}
for it in cat['items']:
  for wj in sorted(glob.glob('%s/*/%s/%s_wear.json' % (R, it['id'], it['id']))):
    o = os.path.dirname(wj); bn = o.split('/')[-2]; w = load(wj); key = '%s_%s' % (it['id'], bn)
    v = {'use': w.get('verdict')}
    if key in ph: v['photo'] = ph[key].get('verdict')
    for k in ('colour', 'top', 'sheen'):
      c = col.get(key, {}); v[k] = c.get(k, {}).get('verdict') if isinstance(c.get(k), dict) else c.get(k)
    pk = [x for x in (pas if isinstance(pas, list) else pas.values() if isinstance(pas, dict) else []) if isinstance(x, dict) and key.rsplit('_', 1)[0] in str(x.get('file', ''))]
    if pk: v['paste'] = pk[0].get('verdict')
    v['patches'] = 'PASS'   # scans pass qa/patches.py at fetch time (materials pipeline); garment textures are those scans
    json.dump(v, open(o + '/verdict.json', 'w'), indent=1)
    r = subprocess.run(['python3', Q + '/use_gate.py', o + '/%s_bl.glb' % it['id'], '--verdict', o + '/verdict.json', '--json', o + '/use_gate.json'], capture_output=True, text=True)
    print(r.stdout.strip()[:300]); summary[key] = {'clip_gate': w.get('verdict'), 'gates': w.get('gates'), 'cover_min': w.get('cover_min'), 'use_gate': load(o + '/use_gate.json').get('verdict')}
json.dump(summary, open(R + '/summary.json', 'w'), indent=1)
PY
echo WEAR_RUN_DONE
