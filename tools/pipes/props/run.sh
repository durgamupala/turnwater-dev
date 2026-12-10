#!/bin/bash
# Props pipeline end to end on the GPU machine. Needs pod/setup.sh done and ComfyUI running on :8188.
#   bash run.sh RESULTS_DIR [--only id,id] [--cands N] [--model pixal3d|trellis2]
# For every prop: concept photo -> 3D (generate.py) -> real size + LOD0/1/2 + renders (lod.py, Blender)
# -> webp textures + meshopt (gltf-transform) -> CLIP quality check (qa/score.py) -> best candidate to final/.
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); R=$1; shift
GT="$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"
mkdir -p $R/props $R/final
if [ "$1" = "--lod-only" ]; then shift; LODONLY=1; else python3 $P/generate.py $P/props.json $W/ComfyUI $R/props "$@"; fi
python3 - "$P/props.json" "$R" > $R/items.txt <<'EOF'
import json, sys, os, glob
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]
for p in cfg['props']:
  for g in sorted(glob.glob('%s/props/%s/raw_*.glb' % (R, p['id']))):
    c = g.rsplit('_', 1)[1].split('.')[0]
    print(p['id'], c, p['size'], p['tris'], 2048 if p['size'] > 3 else 1024)
EOF
while read id c size tris tex; do
  d=$R/props/$id/c$c; mkdir -p $d
  $W/blender/blender -b -P $P/lod.py -- $R/props/$id/raw_$c.glb $d $id $size $tris $tex $R/props/$id/concept_$c.png > $d/blender.log 2>&1 || { echo "LOD FAIL $id $c"; tail -5 $d/blender.log; continue; }
  $GT webp $d/$id.glb $d/${id}_bl.glb --quality 80 > /dev/null && $GT meshopt $d/${id}_bl.glb $d/$id.glb --level high > /dev/null
  echo "LOD OK $id $c $(du -k $d/$id.glb | cut -f1)KB"
done < $R/items.txt
python3 - "$P/props.json" "$R" > $R/qa_items.json <<'EOF'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for p in cfg['props']:
  for c in range(8):
    d = '%s/props/%s/c%d' % (R, p['id'], c)
    if not os.path.exists(d + '/lod.json'): continue
    out.append({'id': p['id'], 'name': p['name'], 'cand': c, 'ref': '%s/props/%s/concept_%d.png' % (R, p['id'], c), 'tris': p['tris'],
                'lod': d + '/lod.json', 'renders': [d + '/view_%s.png' % v for v in ('front', 'side', 'back', 'lod2_far')]})
print(json.dumps(out))
EOF
python3 $(dirname $P)/qa/score.py $R/qa_items.json $R/qa
python3 - "$R" <<'EOF'
import json, sys, shutil, os
R = sys.argv[1]; best = {}
for r in json.load(open(R + '/qa/qa.json')):
  if r['id'] not in best or r['score'] > best[r['id']]['score']: best[r['id']] = r
for i, r in best.items():
  shutil.copy('%s/props/%s/c%d/%s.glb' % (R, i, r['cand'], i), '%s/final/%s.glb' % (R, i))
  shutil.copy('%s/props/%s/c%d/%s_bl.glb' % (R, i, r['cand'], i), '%s/final/%s_bl.glb' % (R, i))
  shutil.copy('%s/qa/qa_%s_%d.jpg' % (R, i, r['cand']), '%s/final/qa_%s.jpg' % (R, i))
json.dump(best, open(R + '/final/best.json', 'w'), indent=1)
print('BEST', json.dumps({k: (v['cand'], v['fidelity'], v['realism'], v['verdict']) for k, v in best.items()}))
EOF
[ -n "$LODONLY" ] && touch $R/final/pass2 && [ -f $R/final/pass2.seen ] && touch $R/final/pass2b; [ -n "$LODONLY" ] && touch $R/final/pass2.seen
# photo bar on the finalists: studio shot (how real objects are photographed for reference) + in-situ shot,
# both scored against real photos of the thing; result lands in final/photo/photo_ref.json
mkdir -p $R/final/shots
for g in $R/final/*_bl.glb; do [ -f "$g" ] || continue; id=$(basename $g _bl.glb)
  $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/${id}_studio.png late_afternoon 640 studio > /dev/null 2>&1
  $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/${id}_field.png late_afternoon 640 > /dev/null 2>&1
done
python3 - "$P/props.json" "$R" > $R/final/photo_items.json <<'EOF'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]
print(json.dumps([{'id': p['id'], 'query': p.get('photo_query', p['name']), 'n': 30,
  'renders': [f for f in ('%s/final/shots/%s_studio.png' % (R, p['id']), '%s/final/shots/%s_field.png' % (R, p['id'])) if os.path.exists(f)]}
  for p in cfg['props'] if os.path.exists('%s/final/%s_bl.glb' % (R, p['id']))]))
EOF
python3 $(dirname $P)/qa/photo_ref.py $R/final/photo_items.json $R/final/photo || true
# usability: what each item is for, measured and checked (water held, grip, seat, one-person carry)
mkdir -p $R/final/use
python3 -c "import json;[print(p['id'],p.get('use','none'),p.get('density',1000)) for p in json.load(open('$P/props.json'))['props']]" | while read id use dens; do
  [ -f $R/final/${id}_bl.glb ] || continue
  case $use in container|grip|sit|carry) ;; *) continue;; esac
  $W/blender/blender -b -P $(dirname $P)/qa/use_props.py -- $R/final/${id}_bl.glb $R/final/use/${id}_use_bl.glb $use $dens $R/final/use/${id}.json 2>&1 | grep '^USE' || echo "USE FAIL $id"
done
echo PROPS_DONE
