#!/bin/bash
# People approaches side by side on the same cast (pod; SRC = checkout of this branch, MPFB2 data cloned once).
#   bash run.sh RESULTS_DIR [--only walker,ama] [--tex 2048]
# B: MakeHuman CC0 body (T-posed, own artist weights) -> param/mh_rig.py.   C: the real scan itself (control).   D: B posed onto C, real shape + colour
# baked, own-skin fill + plain underclothes (base layer), re-rigged. Every one gets the same field shot, photo bar,
# paste gate; verdicts in RESULTS/compare.json + one sheet per character (C | B | D).
set -e; W=/workspace; H=$(cd "$(dirname "$0")" && pwd); R=$1; shift; S=${SRC:-$(cd $H/../../.. && pwd)}
ONLY=""; TEX=2048
while [ $# -gt 0 ]; do case $1 in --only) ONLY=$2; shift 2;; --tex) TEX=$2; shift 2;; *) shift;; esac; done
BL=${BLENDER:-$W/blender/blender}; PP=$(dirname $H)/people; Q=$(dirname $H)/qa
MP=${MPFB_DATA:-$W/mpfb2/src/mpfb/data}
[ -d $MP ] || git clone -q --depth 1 https://github.com/makehumancommunity/mpfb2 $W/mpfb2
mkdir -p $R
# face landmarks for the hybrid face warp (hybrid/face_lm.py): MediaPipe in its own venv + the CPU EGL libs it loads
LMV=$W/mpenv; LM_MODEL=$W/mpm/face_landmarker.task
if [ ! -x $LMV/bin/python ] || ! $LMV/bin/python -c 'import mediapipe' 2>/dev/null; then
  (command -v apt-get >/dev/null && (apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1 && apt-get install -y -q libegl1 libgles2 >/dev/null 2>&1))) || true
  python3 -m venv $LMV && $LMV/bin/pip install -q mediapipe pillow numpy >/dev/null 2>&1 || echo "LM venv failed"
fi
[ -f $LM_MODEL ] || { mkdir -p $(dirname $LM_MODEL); curl -sSLo $LM_MODEL https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task || echo "LM model failed"; }
export LM_PY=$LMV/bin/python LM_MODEL
python3 - $H/hybrid/cast.json "$ONLY" > $R/cast.txt <<'PY'
import json, sys
only = [x for x in sys.argv[2].split(',') if x]
for c in json.load(open(sys.argv[1]))['cast']:
  if only and c['id'] not in only: continue
  print(c['id'], c['scan'], c['gender'], c['age'], c['height'], c['african'], c['asian'], c['caucasian'], c['muscle'], c['weight'], c['under_rgb'])
PY
python3 -c "
import json,sys; c=json.load(open('$H/hybrid/cast.json'))['cast']; o=[x for x in '$ONLY'.split(',') if x]
json.dump({'scans':[{'id':x['scan'],'height':x['height'],'query':x['query']} for x in c if not o or x['id'] in o]}, open('$R/scans.json','w'))"
python3 $H/scan/fetch.py $R/scans.json $R/scans lod1
while read id scan g age h af as ca mu we ur; do
  d=$R/$id; mkdir -p $d/B $d/C $d/D
  echo "== $id ($scan)"
  # C: the real scan, same orientation rules
  $BL -b -P $H/scan/to_glb.py -- $R/scans/$scan $h $d/C/scan.glb 0 2>&1 | grep -E '^SCAN_GLB|Error' | cut -c1-200 || true
  # B: parametric body with the scan person's macro settings, rigged
  python3 $H/param/mh_body.py $MP $d/B/body.obj --gender $g --age-years $age --height-m $h --african $af --asian $as --caucasian $ca --muscle $mu --weight $we
  $BL -b -P $H/param/to_glb.py -- $d/B/body.obj $d/B/body.glb - 2>&1 | grep '^TO_GLB' || true
  # MakeHuman's own joints + artist weights on the game skeleton (param/mh_rig.py says why not people/rig.py)
  GPU=1 $BL -b -P $H/param/mh_rig.py -- $d/B/body.glb $d/B/body_mhw.npz $d/B/body.json $PP/assets/skeleton.glb $PP/assets/motion.glb $d/B/rig $id > $d/B/rig.log 2>&1 || echo "RIG FAIL B $id"
  grep '^MHRIG ' $d/B/rig.log | tail -1 | cut -c1-200 || true
  $BL -b -P $H/param/fix_weights.py -- $d/B/rig/${id}_bl.glb $d/B/${id}_base_bl.glb 2>&1 | grep '^FIX_WEIGHTS' || true   # thigh off the belly
  # D: pose fit onto the scan, bake, own-skin base layer, re-rig
  GPU=1 $BL -b -P $H/hybrid/fit_scan.py -- $d/B/rig/${id}_bl.glb $d/C/scan.glb $d/D/fit $id $TEX > $d/D/fit.log 2>&1 || echo "FIT FAIL $id"
  grep -E '^(FIT_DONE|FACE_WARP)' $d/D/fit.log || tail -5 $d/D/fit.log
  python3 $H/hybrid/skin_fill.py $d/D/fit/${id}_albedo.png $d/D/fit/uvparts.npz $d/D/fit/${id}_base.png --under-rgb $ur --json $d/D/fit/skin_fill.json --mesh $d/D/fit/${id}_rest.glb || true
  $BL -b -P $H/hybrid/set_tex.py -- $d/D/fit/${id}_rest.glb $d/D/fit/${id}_base.png $d/D/base.glb 2>&1 | grep '^SET_TEX' || true
  GPU=1 $BL -b -P $H/param/mh_rig.py -- $d/B/body.glb $d/B/body_mhw.npz $d/B/body.json $PP/assets/skeleton.glb $PP/assets/motion.glb $d/D/rig $id $d/D/base.glb > $d/D/rig.log 2>&1 || echo "RIG FAIL D $id"
  grep '^MHRIG ' $d/D/rig.log | tail -1 | cut -c1-200 || true
  [ -f $d/D/rig/${id}_bl.glb ] && $BL -b -P $H/param/fix_weights.py -- $d/D/rig/${id}_bl.glb $d/D/${id}_base_bl.glb 2>&1 | grep '^FIX_WEIGHTS' || true   # for the clothing pipeline
  # same field shot for all three (the scan is posed as scanned; B and D in the game's idle pose)
  for k in C:$d/C/scan.glb B:$d/B/rig/idle_posed.glb D:$d/D/rig/idle_posed.glb; do a=${k%%:*}; g=${k#*:}; [ -f $g ] || continue
    python3 $Q/low_spec.py $g > /dev/null || true
    UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} $BL -b -P $Q/prop_shot.py -- $g $S/public/tex/pbr $S/public/sky $d/field_$a.png late_afternoon 640 > $d/$a/field.log 2>&1 || echo "FIELD FAIL $id $a"
  done
done < $R/cast.txt
python3 - $H/hybrid/cast.json $R "$ONLY" > $R/photo_items.json <<'PY'
import json, sys, os
C = json.load(open(sys.argv[1]))['cast']; R = sys.argv[2]; only = [x for x in sys.argv[3].split(',') if x]; out = []
for c in C:
  if only and c['id'] not in only: continue
  fs = ['%s/%s/field_%s.png' % (R, c['id'], a) for a in 'CBD']; fs = [f for f in fs if os.path.exists(f)]
  if fs: out.append({'id': c['id'], 'query': c['query'], 'n': 30, 'renders': fs, 'control': 'field_C.png'})   # C = real scan
print(json.dumps(out))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
python3 $Q/paste_gate.py $R/*/field_*.png --json $R/photo/paste.json > $R/paste.log 2>&1 || true; grep -h '^PASTE' $R/paste.log | cut -c1-200 || true
python3 $H/compare.py $R > $R/compare.txt || true; cat $R/compare.txt
echo HUMANS_DONE
