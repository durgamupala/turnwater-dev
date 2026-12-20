#!/bin/bash
# People pipeline end to end on the GPU machine (ComfyUI on :8188, pod/setup.sh done).
#   bash run.sh RESULTS_DIR [--only id,id] [--cands N] [--model pixal3d|trellis2]
# concept photo in T-pose (Z-Image, CLIP + real-photo gate) -> image-to-3D -> rig.py (fit the game's 65-joint
# skeleton, voxel-proxy heat weights, deformation gates on the game's own motion clips) -> webp + meshopt
# -> photo bar (idle pose vs real reenactment photos) -> best PASSing candidate to final/.
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); R=$1; shift
GT="$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"
mkdir -p $R/people $R/final
PHOTO_ONLY=0; if [ "$1" = "--photo-only" ]; then PHOTO_ONLY=1; shift; elif [ "$1" = "--rig-only" ]; then shift; else python3 $(dirname $P)/props/generate.py ${PEOPLE_JSON:-$P/people.json} $W/ComfyUI $R/people --faces 80000 "$@"; fi
python3 - "${PEOPLE_JSON:-$P/people.json}" "$R" > $R/items.txt <<'PY'
import json, sys, glob
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]
for p in cfg['props']:
  for g in sorted(glob.glob('%s/people/%s/raw_*.glb' % (R, p['id']))):
    print(p['id'], g.rsplit('_', 1)[1].split('.')[0], p['height'])
PY
while read id c h; do
  [ $PHOTO_ONLY = 1 ] && continue   # --photo-only: rigs kept, only the outdoor shots + photo bar again
  d=$R/people/$id/c$c; mkdir -p $d
  # baked light out of the generated albedo + material sanity (no metal, roughness floor) + blotch gate, before rigging
  src=$R/people/$id/raw_$c.glb
  # people photos (people11/12) read contrast z -1.8..-2.1 against real ones: the default shading compression (G 0.55)
  # flattened skin/hide; people keep more of it
  if DELIGHT_G=${PEOPLE_DELIGHT_G:-0.8} $W/blender/blender -b -P $(dirname $P)/qa/delight.py -- $src $d/raw_d.glb $d/delight.json 2>&1 | grep '^DELIGHT' | cut -c1-200; then
    [ -s $d/raw_d.glb ] && src=$d/raw_d.glb; fi
  # garment blend search: same body rigged at three blend strengths, the gates pick (PASS first, then fewest fails,
  # then lowest worst stretch)
  # rig search: garment blend x skirt helper joints (thigh-driven, 10 Dec); the gates pick
  for v in ${RIG_VARIANTS:-1.0:0 0.3:0 1.0:1 0.3:1}; do gb=${v%:*}; sb=${v#*:}; o=$d/gb${gb}_s$sb; mkdir -p $o
    SKIRT_BONES=$sb GARMENT_BLEND=$gb GPU=1 $W/blender/blender -b -P $P/rig.py -- $src $P/assets/skeleton.glb $P/assets/motion.glb $o $id $h 30000 > $o/blender.log 2>&1 || echo "RIG FAIL $id $c $v"
    grep '^RIG ' $o/blender.log || true
  done
  python3 - $d $id <<'PY'
import json, sys, os, glob, shutil
d, i = sys.argv[1:3]; best = None
for g in glob.glob(d + '/gb*/rig.json'):
  r = json.load(open(g)); fails = sum(1 for v in r['gates'].values() if not v)
  key = (fails, max(m['stretch_p995'] for m in r['motion'].values()) + 3 * max(m['poke'] for m in r['motion'].values()) + 0.3 * max(0, max(m['garment_stretch_p98'] for m in r['motion'].values()) - 3))
  if best is None or key < best[0]: best = (key, os.path.dirname(g))
if best:
  for f in glob.glob(best[1] + '/*'): shutil.copy(f, d)
  print('RIG_PICK', i, os.path.basename(best[1]), best[0])
PY
  $GT webp $d/${id}_bl.glb $d/$id.w.glb --quality 82 > /dev/null && $GT meshopt $d/$id.w.glb $d/$id.glb --level high > /dev/null && rm -f $d/$id.w.glb
  python3 $(dirname $P)/qa/low_spec.py $d/*.glb | tail -1   # dry hide/cloth: low sheen written into every export
  python3 -c "
from PIL import Image; import glob,sys
fs=sorted(glob.glob('$d/pose_*.png')); fs=[f for f in fs if 'rest' in f]+[f for f in fs if 'rest' not in f]
ims=[Image.open(f).convert('RGBA') for f in fs]; w,h=ims[0].size; s=Image.new('RGB',(w*len(ims),h),(128,128,128))
[s.paste(im,(i*w,0),im) for i,im in enumerate(ims)]; s.save('$d/rig_sheet.jpg',quality=88)" || true
done < $R/items.txt
if [ -z "$SKIP_PHOTO" ]; then   # SKIP_PHOTO=1: rig + eye-check sheets only (tribe launch run, 20 Dec)
# photo bar: the idle pose (after leg collision) shot outdoors on the real backplate like a photo of a person, not the
# grey-room rig render (people9: every candidate luma z -3.3 on the rig render)
SRC=$(cd $P/../../.. && pwd)
for g in $R/people/*/c*/idle_posed.glb; do [ -f "$g" ] || continue
  python3 $(dirname $P)/qa/low_spec.py $g > /dev/null
  UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $g $SRC/public/tex/pbr $SRC/public/sky $(dirname $g)/field.png late_afternoon 640 > $(dirname $g)/field.log 2>&1 || echo "FIELD FAIL $g"
done
python3 - "${PEOPLE_JSON:-$P/people.json}" "$R" > $R/photo_items.json <<'PY'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for p in cfg['props']:
  for c in range(8):
    f = '%s/people/%s/c%d/field.png' % (R, p['id'], c)
    if not os.path.exists(f): f = '%s/people/%s/c%d/pose_Idle_Loop.png' % (R, p['id'], c)
    if os.path.exists(f): out.append({'id': '%s_c%d' % (p['id'], c), 'query': p['photo_query'], 'n': 30, 'renders': [f]})
print(json.dumps(out))
PY
python3 $(dirname $P)/qa/photo_ref.py $R/photo_items.json $R/photo || true
# shared colour gates (qa/colour_gate.py): sunlit tops (head, shoulders) vs sides in the field shot + sheen of the
# exported materials; object colour vs the real photos is unreliable on a busy field shot, so renders are not passed
python3 -c "import json,sys; S=json.load(open(sys.argv[1])); [s.update(tops=s['renders'], glbs=[s['renders'][0].replace('field.png','idle_posed.glb')], renders=[]) for s in S]; print(json.dumps(S))" $R/photo_items.json > $R/colour_items.json
python3 $(dirname $P)/qa/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1; grep -hE '^(COLOUR|SHEEN)' $R/colour.log || true
python3 $(dirname $P)/qa/paste_gate.py $R/people/*/c*/field.png --json $R/photo/paste.json > $R/paste.log 2>&1; grep -h '^PASTE' $R/paste.log | cut -c1-220 || true   # feet planted, not pasted
fi
python3 - "${PEOPLE_JSON:-$P/people.json}" "$R" <<'PY'
import json, sys, os, shutil
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]
ph = {}
try:
  for k, r in json.load(open(R + '/photo/photo_ref.json')).items():
    x = (r.get('renders') or [{}])[0]; ph[k] = {'verdict': r.get('verdict'), 'rank': x.get('clip_rank', 0)}
except Exception as e: print('no photo results', e)
best = {}
for p in cfg['props']:
  for c in range(8):
    d = '%s/people/%s/c%d' % (R, p['id'], c)
    if not os.path.exists(d + '/rig.json'): continue
    rg = json.load(open(d + '/rig.json')); pr = ph.get('%s_c%d' % (p['id'], c), {})
    key = (rg['verdict'] == 'PASS', pr.get('verdict') == 'PASS', pr.get('rank', 0) or 0)
    if p['id'] not in best or key > best[p['id']][0]: best[p['id']] = (key, c, rg['verdict'], pr.get('verdict'))
for i, (k, c, rv, pv) in best.items():
  d = '%s/people/%s/c%d' % (R, i, c)
  for f in ('%s.glb' % i, '%s_bl.glb' % i, 'rig_sheet.jpg', 'rig.json'):
    if os.path.exists(d + '/' + f): shutil.copy(d + '/' + f, '%s/final/%s' % (R, f if f.startswith(i) else i + '_' + f))
json.dump({i: {'cand': c, 'rig': rv, 'photo': pv} for i, (k, c, rv, pv) in best.items()}, open(R + '/final/best.json', 'w'), indent=1)
print('BEST', json.dumps({i: (c, rv, pv) for i, (k, c, rv, pv) in best.items()}))
PY
echo PEOPLE_DONE
