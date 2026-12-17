#!/bin/bash
# People approaches side by side on the same cast (pod; SRC = checkout of this branch, MPFB2 data cloned once).
#   bash run.sh RESULTS_DIR [--only walker,ama] [--tex 2048]
# B: MakeHuman CC0 body (T-posed, own artist weights) -> param/mh_rig.py.   C: the real scan itself (control).   D: B posed onto C, real shape + colour
# baked, own-skin fill + plain underclothes (base layer), re-rigged. Every one gets the same field shot, photo bar,
# paste gate; verdicts in RESULTS/compare.json + one sheet per character (C | B | D).
set -e; trap 'echo "RUN_FAIL line $LINENO rc=$?"' ERR; W=/workspace; H=$(cd "$(dirname "$0")" && pwd); R=$1; shift; S=${SRC:-$(cd $H/../../.. && pwd)}
export REF_SOURCE=${REF_SOURCE:-openimages}   # 12 Dec: Commons + Openverse blocked from pods; Open Images V7 crops via oi: classes in the queries (titles still go through photo_not)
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
POSE_MODEL=$W/mpm/pose_landmarker_full.task
[ -f $POSE_MODEL ] || curl -sSLo $POSE_MODEL https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task || echo "POSE model failed"
# Blender's own Python needs Pillow (hair/cards.py, groom.py, mh_rig.py; humans3c: ModuleNotFoundError PIL on the pod)
$BL -b --python-exit-code 1 --python-expr "import PIL" >/dev/null 2>&1 || { BPY=$(ls -d $(dirname $BL)/*/python/bin/python3* 2>/dev/null | head -1); [ -n "$BPY" ] && { $BPY -m ensurepip -q >/dev/null 2>&1 || true; $BPY -m pip install -q pillow >/dev/null 2>&1 || echo "BLENDER_PIL pip rc=$?"; }; $BL -b --python-exit-code 1 --python-expr "import PIL" >/dev/null 2>&1 && echo "BLENDER_PIL installed" || echo "BLENDER_PIL missing"; }
python3 -c "import accelerate" >/dev/null 2>&1 || { pip install -q accelerate >/dev/null 2>&1 && echo "ACCELERATE installed" || echo "ACCELERATE missing"; }   # qa/defects.py VLM (humans3f: device_map needs it)
export LM_PY=$LMV/bin/python LM_MODEL
python3 - $H/hybrid/cast.json "$ONLY" > $R/cast.txt <<'PY'
import json, sys
only = [x for x in sys.argv[2].split(',') if x]
for c in json.load(open(sys.argv[1]))['cast']:
  if only and c['id'] not in only: continue
  print(c['id'], ','.join([c['scan']] + c.get('scan_alt', [])), c['gender'], c['age'], c['height'], c['african'], c['asian'], c['caucasian'], c['muscle'], c['weight'], c['under_rgb'], int(bool(c.get('donor'))))
PY
python3 -c "
import json,sys; c=json.load(open('$H/hybrid/cast.json'))['cast']; o=[x for x in '$ONLY'.split(',') if x]
json.dump({'scans':[{'id':x['scan'],'height':x['height'],'query':x['query']} for x in c if not o or x['id'] in o]}, open('$R/scans.json','w'))"
# three views per field shot (shared photo_ref judges NAME.v1/.v2/.v3 on the MEDIAN view, hukg42 6abfb3a5: one framing
# moved scores 1-3 z): v1 = the field shot itself, v2 tighter (FILL x0.85), v3 camera 8 deg higher; control C the same
views3(){ local g=$1 o=${2%.png}; cp $2 $o.v1.png
  UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} FILL=0.731 $BL -b -P $Q/prop_shot.py -- $g $S/public/tex/pbr $S/public/sky $o.v2.png late_afternoon 640 > /dev/null 2>&1 || true
  UPMASK=1 CAM_ELEV=$(( ${PEOPLE_ELEV:-6} + 8 )) $BL -b -P $Q/prop_shot.py -- $g $S/public/tex/pbr $S/public/sky $o.v3.png late_afternoon 640 > /dev/null 2>&1 || true; }
while read id scan g age h af as ca mu we ur dn_; do
  d=$R/$id; mkdir -p $d/B $d/C $d/D
  echo "== $id ($scan)"
  # C: the real scan, same orientation rules; first candidate that passes the pose gate (standing, arms down, hands off the face)
  pick=""; for sc_ in ${scan//,/ }; do
    python3 -c "import json;json.dump({'scans':[{'id':'$sc_','height':$h,'query':''}]},open('$R/scan_one.json','w'))"
    python3 $H/scan/fetch.py $R/scan_one.json $R/scans lod1 2>&1 | grep -E '^FETCH|Error' | cut -c1-200 || true
    $BL -b -P $H/scan/to_glb.py -- $R/scans/$sc_ $h $d/C/scan.glb 0 2>&1 | grep -E '^SCAN_GLB|Error' | cut -c1-200 || true
    [ -f $d/C/scan.glb ] || continue
    GPU=1 $BL -b -P $H/scan/pose_shot.py -- $d/C/scan.glb $d/C/pose_$sc_.png 2>&1 | grep -E '^POSE_SHOT|Error' || true
    if $LM_PY $H/scan/pose_gate.py $POSE_MODEL $d/C/pose_$sc_.png $d/C/pose_$sc_.json 2>/dev/null | grep '^POSE_GATE' | cut -c1-300; then
      grep -q '"verdict": "PASS"' $d/C/pose_$sc_.json 2>/dev/null && { pick=$sc_; break; }; fi
    rm -f $d/C/scan.glb
  done
  [ -n "$pick" ] || { echo "SCAN_PICK none passed the pose gate for $id: D skipped"; }
  scan=$pick; echo "SCAN_PICK $id $scan"
  # B: parametric body with the scan person's macro settings, rigged
  python3 $H/param/mh_body.py $MP $d/B/body.obj --gender $g --age-years $age --height-m $h --african $af --asian $as --caucasian $ca --muscle $mu --weight $we
  $BL -b -P $H/param/to_glb.py -- $d/B/body.obj $d/B/body.glb - 2>&1 | grep '^TO_GLB' || true
  # MakeHuman's own joints + artist weights on the game skeleton (param/mh_rig.py says why not people/rig.py)
  GPU=1 $BL -b -P $H/param/mh_rig.py -- $d/B/body.glb $d/B/body_mhw.npz $d/B/body.json $PP/assets/skeleton.glb $PP/assets/motion.glb $d/B/rig $id > $d/B/rig.log 2>&1 || echo "RIG FAIL B $id"
  grep '^MHRIG ' $d/B/rig.log | tail -1 | cut -c1-200 || true
  $BL -b -P $H/param/fix_weights.py -- $d/B/rig/${id}_bl.glb $d/B/${id}_base_bl.glb 2>&1 | grep '^FIX_WEIGHTS' || true   # thigh off the belly
  [ -f $d/B/${id}_base_bl.glb ] && { python3 $H/qa/rig_check.py $d/B/${id}_base_bl.glb --json $d/B/rig_check.json --quiet || echo "RIG CHECK FIX B $id (see $d/B/rig_check.json)"; }   # qa/rig_check.py: game semantics
  # B skin: ancestry tone + brows/lips (param/b_albedo.py), fitted underclothes cut in 3D (+ top band for women and girls 10+),
  # pores/roughness (cloth gets weave). Replaces the flat-colour B base layer for the clothing pipeline.
  if [ -f $d/B/${id}_base_bl.glb ] && [ "$dn_" != 1 ]; then
    top=$(python3 -c "print('--top' if $g < 0.5 and $age >= 10 else '')")
    $BL -b -P $H/param/b_parts.py -- $d/B/${id}_base_bl.glb $d/B/uvparts.npz 2>&1 | grep '^B_PARTS' || true
    python3 $H/param/b_albedo.py $d/B/${id}_base_bl.glb $d/B/alb.png --size $TEX --african $af --asian $as --caucasian $ca --age $age | cut -c1-200 || true
    python3 $H/hybrid/skin_fill.py $d/B/alb.png $d/B/uvparts.npz $d/B/skin.png --mesh $d/B/${id}_base_bl.glb --under-rgb $ur $top | cut -c1-250 || true
    # real skin detail on the built face, blended from >= 2 scan bakes on the same UVs (param/face_detail.py; 13 Dec owner:
    # "lot to improve on people"): donors = this run's D bakes of OTHER people, else the committed blend
    dn=$(ls $R/*/D/fit/*_base.png 2>/dev/null | grep -v "/$id/" | head -4 | tr '\n' ' '); fdd=""; [ $(echo $dn | wc -w) -ge 2 ] || { dn=""; fdd="--detail $H/param/face_detail_maps"; }
    [ -f $d/B/skin.png ] && python3 $H/param/face_detail.py $d/B/skin.png $d/B/uvparts.npz $d/B/skin.png $dn $fdd 2>&1 | grep -E '^FACE_DETAIL|Error' | cut -c1-200 || true
    [ -f $d/B/skin.png ] && { python3 $H/hybrid/skin_mottle.py $d/B/skin.png $d/B/skin.png --under $d/B/skin_under.png $([ -f $d/B/skin_parts.png ] && echo --parts $d/B/skin_parts.png) 2>&1 | grep -E '^SKIN_MOTTLE|Error' || true; }
    [ -f $d/B/skin.png ] && { python3 $H/param/nails.py $d/B/skin.png $d/B/skin.png 2>&1 | grep -E '^NAILS|Error' || true; }   # finger/toenails (MH UV mask, 13 Dec)
    [ -f $d/B/skin.png ] && { python3 $H/param/palms.py $d/B/skin.png $d/B/skin.png 2>&1 | grep -E '^PALMS|Error' || true; }   # lighter palms/soles (13 Dec)
    [ -f $d/B/skin.png ] && { python3 $H/param/joint_dark.py $d/B/skin.png $d/B/skin.png 2>&1 | grep -E '^JOINT_DARK|Error' || true; }   # knuckles/elbows/knees (13 Dec)
    ht=""; [ -f $d/B/alb_height.png ] && ht="--height $d/B/alb_height.png"; python3 $H/hybrid/skin_detail.py $d/B/skin_parts.png $d/B/sd --size $TEX --under $d/B/skin_under.png $ht | cut -c1-200 || true
    [ -f $d/B/skin.png ] && $BL -b -P $H/hybrid/set_tex.py -- $d/B/${id}_base_bl.glb $d/B/skin.png $d/B/tex.glb $d/B/sd_n.png $d/B/sd_r.png 2>&1 | grep '^SET_TEX' || true
    [ -f $d/B/tex.glb ] && python3 $H/qa/rig_check.py $d/B/tex.glb --quiet >/dev/null && mv $d/B/tex.glb $d/B/${id}_base_bl.glb && echo "B_SKIN $id"
  fi
  # hair cards on the MakeHuman topology (fits B and D), from the cast's hair entry
  hargs=$(python3 -c "import json;c=[x for x in json.load(open('$H/hybrid/cast.json'))['cast'] if x['id']=='$id'][0]['hair'];print('--style',c['style'],'--rgb',c['rgb'],'--grey',c.get('grey',0),*(['--length',str(c['length'])] if 'length' in c else []),*(['--beard',str(c['beard'])] if 'beard' in c else []))")
  HS=cards.py; case "$hargs" in *"--style braid"*|*"--style loose"*) HS=groom.py;; esac   # groomed looks from people.json (hair/groom.py)
  [ "$dn_" = 1 ] || $BL -b -P $H/hair/$HS -- $d/B/${id}_base_bl.glb $d/hair_B $id $hargs 2>&1 | grep -E '^(HAIR|GROOM)|Error' | cut -c1-250 || true
  # hair never inside the body, every frame of every game clip (hair/solids.py)
  [ -f $d/hair_B/${id}_hair_bl.glb ] && [ "$dn_" != 1 ] && { $BL -b -P $H/hair/solids.py -- $d/B/${id}_base_bl.glb $d/hair_B/${id}_hair_bl.glb $H/motion/game_motion_fit.glb $d/hair_B/solids.json 2>&1 | grep -E '^HAIR_SOLIDS|Error' | cut -c1-300 || true; }
  # D: pose fit onto the scan, bake, own-skin base layer, re-rig
  # body keypoints read from the scan (16 Dec: without them the ICP swung Ama's left calf 18 cm off and lost her arms)
  $BL -b -P $H/scan/kp_shot.py -- $d/C/scan.glb $d/C/kp > /dev/null 2>&1 && $LM_PY $H/scan/kp_lm.py $POSE_MODEL $d/C/kp 2>/dev/null | grep '^KP_LM' || echo "KP FAIL $id"
  KP=$d/C/kp GPU=1 $BL -b -P $H/hybrid/fit_scan.py -- $d/B/rig/${id}_bl.glb $d/C/scan.glb $d/D/fit $id $TEX > $d/D/fit.log 2>&1 || echo "FIT FAIL $id"
  grep -E '^(FIT_DONE|FACE_WARP)' $d/D/fit.log || tail -5 $d/D/fit.log
  python3 $H/hybrid/skin_fill.py $d/D/fit/${id}_albedo.png $d/D/fit/uvparts.npz $d/D/fit/${id}_base.png --under-rgb $ur --json $d/D/fit/skin_fill.json --mesh $d/D/fit/${id}_rest.glb $(python3 -c "print('--top' if $g < 0.5 and $age >= 10 else '')") || true   # top band as on B (12 Dec: D women had none)
  python3 $H/hybrid/skin_mottle.py $d/D/fit/${id}_base.png $d/D/fit/${id}_base.png --under $d/D/fit/${id}_base_under.png --parts $d/D/fit/${id}_base_parts.png 2>&1 | grep -E '^SKIN_MOTTLE|Error' || true   # even tone read CG (CPU pre-check 13 Dec)
  python3 $H/param/nails.py $d/D/fit/${id}_base.png $d/D/fit/${id}_base.png 2>&1 | grep -E '^NAILS|Error' || true   # bare tips read as skin mittens up close (13 Dec)
  python3 $H/param/palms.py $d/D/fit/${id}_base.png $d/D/fit/${id}_base.png 2>&1 | grep -E '^PALMS|Error' || true   # palm/back was 1.0 (13 Dec)
  python3 $H/param/joint_dark.py $d/D/fit/${id}_base.png $d/D/fit/${id}_base.png 2>&1 | grep -E '^JOINT_DARK|Error' || true
  # skin micro-relief + regional gloss (owner review 12 Dec: waxy skin), on the MakeHuman UVs (hybrid/skin_detail.py)
  python3 $H/hybrid/skin_detail.py $d/D/fit/${id}_base_parts.png $d/D/fit/${id}_sd --size $TEX --albedo $d/D/fit/${id}_base.png --under $d/D/fit/${id}_base_under.png 2>&1 | grep -E '^SKIN_DETAIL|Error' || true
  sd=""; [ -f $d/D/fit/${id}_sd_n.png ] && sd="$d/D/fit/${id}_sd_n.png $d/D/fit/${id}_sd_r.png"
  $BL -b -P $H/hybrid/set_tex.py -- $d/D/fit/${id}_rest.glb $d/D/fit/${id}_base.png $d/D/base.glb $sd 2>&1 | grep '^SET_TEX' || true
  GPU=1 $BL -b -P $H/param/mh_rig.py -- $d/B/body.glb $d/B/body_mhw.npz $d/B/body.json $PP/assets/skeleton.glb $PP/assets/motion.glb $d/D/rig $id $d/D/base.glb > $d/D/rig.log 2>&1 || echo "RIG FAIL D $id"
  grep '^MHRIG ' $d/D/rig.log | tail -1 | cut -c1-200 || true
  [ -f $d/D/rig/${id}_bl.glb ] && $BL -b -P $H/param/fix_weights.py -- $d/D/rig/${id}_bl.glb $d/D/${id}_base_bl.glb 2>&1 | grep '^FIX_WEIGHTS' || true   # for the clothing pipeline
  [ -f $d/D/${id}_base_bl.glb ] && { python3 $H/qa/rig_check.py $d/D/${id}_base_bl.glb --json $d/D/rig_check.json --quiet || echo "RIG CHECK FIX D $id (see $d/D/rig_check.json)"; }
  hargsD=$(python3 -c "import json;x=[x for x in json.load(open('$H/hybrid/cast.json'))['cast'] if x['id']=='$id'][0];c=x.get('hair_D',x['hair']);print('--style',c['style'],'--rgb',c['rgb'],'--grey',c.get('grey',0),*(['--length',str(c['length'])] if 'length' in c else []),*(['--beard',str(c['beard'])] if 'beard' in c else []))")
  HSD=cards.py; case "$hargsD" in *"--style braid"*|*"--style loose"*|*"--style curls"*) HSD=groom.py;; esac   # D wears the scan person's own hair (cast hair_D)
  case "$hargsD" in *"--style scan"*) HSD=scan_hair.py; hargsD="";; esac   # the scan person's own hair + headband (13 Dec), on spring chains
  case "$hargsD" in *"--style cards"*) HSD=curl_cards.py; hargsD="";; esac   # natural curls on alpha cards + woven band, outline from the scan hair (16 Dec)
  [ "$dn_" = 1 ] && { echo "DONOR $id: D bake only (face-skin donor for Track G)"; continue; }   # donors: no hair, shots, dress
  [ -f $d/D/${id}_base_bl.glb ] && { if [ "$HSD" = scan_hair.py ]; then $BL -b -P $H/hair/scan_hair.py -- $d/D/${id}_base_bl.glb $d/C/scan.glb $d/hair_D $id 2>&1 | grep -E '^SCAN_HAIR|Error' | cut -c1-250 || true
    elif [ "$HSD" = curl_cards.py ]; then   # scan hair aligned to the D head = the outline guide; curl_cards rebuilds the chains + tw_springs
      $BL -b -P $H/hair/scan_hair.py -- $d/D/${id}_base_bl.glb $d/C/scan.glb $d/hair_D/shell $id 2>&1 | grep -E '^SCAN_HAIR|Error' | cut -c1-250 || true
      [ -f $d/hair_D/shell/${id}_hair_bl.glb ] && $BL -b -P $H/hair/with_hair.py -- $d/D/${id}_base_bl.glb $d/hair_D/shell/${id}_hair_bl.glb $d/hair_D/shell/${id}_fig_bl.glb 2>&1 | grep -E '^WITH_HAIR|Error' || true
      [ -f $d/hair_D/shell/${id}_fig_bl.glb ] && $BL -b -P $H/hair/curl_cards.py -- $d/hair_D/shell/${id}_fig_bl.glb $d/hair_D $id 2>&1 | grep -E '^CURL_CARDS|Error' | cut -c1-300 || true
    else $BL -b -P $H/hair/$HSD -- $d/D/${id}_base_bl.glb $d/hair_D $id $hargsD 2>&1 | grep -E '^(HAIR|GROOM)|Error' | cut -c1-250 || true; fi
    $BL -b -P $H/hair/solids.py -- $d/D/${id}_base_bl.glb $d/hair_D/${id}_hair_bl.glb $H/motion/game_motion_fit.glb $d/hair_D/solids.json 2>&1 | grep -E '^HAIR_SOLIDS|Error' | cut -c1-300 || true
    # spring hair (owner 13 Dec: hair must move in the air): bake the chains through the main clips + gates (hair/springs.py)
    grep -q tw_springs $d/hair_D/${id}_hair_bl.glb && { $BL -b -P $H/hair/springs.py -- $d/D/${id}_base_bl.glb $d/hair_D/${id}_hair_bl.glb $H/motion/game_motion_fit.glb $d/hair_D/springs 2>&1 | grep -E '^SPRINGS|Error' | cut -c1-300 || true; }; }   # D scalp differs (scan shape)
  # field/photo-bar pose WITH skin textures and hair (12 Dec: mh_rig's idle_posed.glb is untextured and bald)
  for a in B D; do [ -f $d/$a/${id}_base_bl.glb ] || continue
    $BL -b -P $H/param/pose_idle.py -- $d/$a/${id}_base_bl.glb $H/motion/game_motion_fit.glb $d/$a/idle_tex.glb $(ls $d/hair_$a/${id}_hair_bl.glb 2>/dev/null || true) 2>&1 | grep -E '^POSE_IDLE|Error' || true; done
  # same field shot for all three (the scan is posed as scanned; B and D in the game's idle pose)
  ib=$d/B/idle_tex.glb; [ -f $ib ] || ib=$d/B/rig/idle_posed.glb; id_=$d/D/idle_tex.glb; [ -f $id_ ] || id_=$d/D/rig/idle_posed.glb
  for k in C:$d/C/scan.glb B:$ib D:$id_; do a=${k%%:*}; g=${k#*:}; [ -f $g ] || continue
    python3 $Q/low_spec.py $g > /dev/null || true
    UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} $BL -b -P $Q/prop_shot.py -- $g $S/public/tex/pbr $S/public/sky $d/field_$a.png late_afternoon 640 > $d/$a/field.log 2>&1 || echo "FIELD FAIL $id $a"
    [ -f $d/field_$a.png ] && views3 $g $d/field_$a.png
  done
done < $R/cast.txt
# head-and-shoulders shots for the hair/face bar: C (real scan) is the control, B and D wear the hair cards
while read id scan g age h af as ca mu we ur dn_; do d=$R/$id; [ "$dn_" = 1 ] && continue
  $BL -b -P $H/hair/head_shot.py -- $d/head_C.png $d/C/scan.glb 2>&1 | grep -E '^HEAD_SHOT|Error' || true
  for k in B:$d/B/${id}_base_bl.glb D:$d/D/${id}_base_bl.glb; do a=${k%%:*}; g=${k#*:}; [ -f $g ] && [ -f $d/hair_$a/${id}_hair_bl.glb ] || continue
    $BL -b -P $H/hair/head_shot.py -- $d/head_$a.png $g $d/hair_$a/${id}_hair_bl.glb 2>&1 | grep -E '^HEAD_SHOT|Error' || true; done
done < $R/cast.txt
python3 - $H/hybrid/cast.json $R "$ONLY" > $R/photo_items_head.json <<'PY'
import json, sys, os
J = json.load(open(sys.argv[1])); C = J['cast']; NOT = {k: v for k, v in J.get('photo_not', {}).items() if not k.startswith('_')}; R = sys.argv[2]; only = [x for x in sys.argv[3].split(',') if x]; out = []
for c in C:
  if only and c['id'] not in only: continue
  fs = ['%s/%s/head_%s.png' % (R, c['id'], a) for a in 'CBD']; fs = [f for f in fs if os.path.exists(f)]
  if fs: out.append({'id': c['id'] + '_head', 'query': c['hair']['hair_query'], 'n': 30, 'renders': fs, 'control': 'head_C.png', **NOT})
print(json.dumps(out))
PY
python3 $Q/photo_ref.py $R/photo_items_head.json $R/photo_head || true
# dressed D (clothing pipeline, wear/dress_shot.sh: tee, jeans, trainers): the base layer is underwear, the photo refs are
# clothed people, so the bar is fair only dressed (13 Dec: bare B/D realness -9 vs scan control -3)
for id in $(python3 -c "import json;print(' '.join(c['id'] for c in json.load(open('$H/hybrid/cast.json'))['cast'] if not c.get('donor') and (not '$ONLY' or c['id'] in '$ONLY'.split(','))))"); do d=$R/$id
  [ -f $d/D/${id}_base_bl.glb ] || continue
  DB=$d/D/${id}_base_bl.glb   # dressed shot with the person's hair (13 Dec: dressed D was bald)
  [ -f $d/hair_D/${id}_hair_bl.glb ] && $BL -b -P $H/hair/with_hair.py -- $DB $d/hair_D/${id}_hair_bl.glb $d/D/${id}_hair_body_bl.glb 2>&1 | grep -E '^WITH_HAIR|Error' || true
  [ -f $d/D/${id}_hair_body_bl.glb ] && DB=$d/D/${id}_hair_body_bl.glb
  BLENDER="$BL -b -P" bash $S/tools/pipes/wear/dress_shot.sh $DB $id $d/dress 2>&1 | grep -E '^(DRESS|WEAR )' | cut -c1-200 || true
  [ -f $d/dress/$id/dressed_field.png ] && cp $d/dress/$id/dressed_field.png $d/field_Dd.png
done
# Track G (13 Dec): GNM Head v3 (Apache-2.0) fitted to the D head, original face shape, D skin, real eyes; hair kept
GNPZ=${GNM_NPZ:-$W/gnm/gnm_head.npz}
[ -f $GNPZ ] || { mkdir -p $(dirname $GNPZ); curl -sL -o $GNPZ https://huggingface.co/google/gnm-v3/resolve/main/v3_0/gnm_head.npz || rm -f $GNPZ; }
for id in $(python3 -c "import json;print(' '.join(c['id'] for c in json.load(open('$H/hybrid/cast.json'))['cast'] if c.get('donor') or not '$ONLY' or c['id'] in '$ONLY'.split(',')))"); do d=$R/$id
  [ -f $GNPZ ] && [ -f $d/D/${id}_base_bl.glb ] && [ ! -f $d/G/${id}_gnm_head.glb ] && { $BL -b -P $H/hybrid/gnm_head.py -- $GNPZ $d/D/${id}_base_bl.glb $d/G $id --tex $TEX 2>&1 | grep -E '^GNM_HEAD|Error' | cut -c1-300 || true; }
done
# original face skin (consent): person's broad tone x the log-mean detail of OTHER people of the same sex (GNM UVs line up)
python3 -c "
import json; c=json.load(open('$H/hybrid/cast.json'))['cast']
for x in c: print(x['id'], int(bool(x.get('donor'))), x['gender'])" > $R/gnm_people.txt
while read id dn_ g_; do d=$R/$id; [ "$dn_" = 1 ] && continue; [ -f $d/G/${id}_gnm_skin.png ] || continue
  dons=$(awk -v me=$id -v g=$g_ '$1!=me && (($3<0.5)==(g<0.5)) {print $1}' $R/gnm_people.txt | while read o; do ls $R/$o/G/${o}_gnm_skin.png 2>/dev/null; done | tr '\n' ' ')
  xd=""; [ "$(python3 -c "print(int($g_ >= 0.5))")" = 1 ] && xd=$(awk -v me=$id '$1!=me && $3<0.5 {print $1}' $R/gnm_people.txt | while read o; do ls $R/$o/G/${o}_gnm_skin.png 2>/dev/null; done | paste -sd, -)
  # men: women's skin may vote on the UPPER face (brows/eyes/nose; tone-weighted) - HSRD has one deep-skinned man (14 Dec)
  [ $(echo $dons | wc -w) -ge 2 ] && { python3 $H/hybrid/gnm_skin_mix.py $d/G/${id}_gnm_skin.png $d/G/${id}_mix_skin.png $dons ${xd:+--cross $xd} 2>&1 | grep -E '^SKIN_MIX|Error' | cut -c1-300 || true; } || echo "SKIN_MIX $id: fewer than 2 same-sex donors, face skin stays the scan person's"
done < $R/gnm_people.txt
for id in $(python3 -c "import json;print(' '.join(c['id'] for c in json.load(open('$H/hybrid/cast.json'))['cast'] if not c.get('donor') and (not '$ONLY' or c['id'] in '$ONLY'.split(','))))"); do d=$R/$id
  [ -f $GNPZ ] && [ -f $d/D/${id}_base_bl.glb ] || continue
  [ -f $d/G/${id}_gnm_head.glb ] || continue
  $BL -b -P $H/hybrid/gnm_attach.py -- $d/D/${id}_base_bl.glb $d/G/${id}_gnm_head.glb $d/G/${id}_G_bl.glb $(ls $d/hair_D/${id}_hair_bl.glb 2>/dev/null || true) 2>&1 | grep -E '^GNM_ATTACH|Error' || true
  [ -f $d/G/${id}_G_bl.glb ] || continue
  [ -f $d/G/${id}_mix_skin.png ] && $BL -b -P $H/hybrid/gnm_swap_tex.py -- $d/G/${id}_G_bl.glb $d/G/${id}_mix_skin.png $d/G/${id}_G_bl.glb 2>&1 | grep -E '^SWAP|Error' || true
  $BL -b -P $H/hair/head_shot.py -- $d/head_G.png $d/G/${id}_G_bl.glb 2>&1 | grep -E '^HEAD_SHOT|Error' || true
  $BL -b -P $H/param/pose_idle.py -- $d/G/${id}_G_bl.glb $H/motion/game_motion_fit.glb $d/G/idle_tex.glb 2>&1 | grep -E '^POSE_IDLE|Error' || true
  GD=$d/G/${id}_G_dress_bl.glb; [ -f $GD ] || GD=$d/G/${id}_G_bl.glb   # hair decimated copy when the hair outnumbers the body
  BLENDER="$BL -b -P" bash $S/tools/pipes/wear/dress_shot.sh $GD $id $d/dressG 2>&1 | grep -E '^(DRESS|WEAR )' | cut -c1-200 || true
  [ -f $d/dressG/$id/dressed_field.png ] && cp $d/dressG/$id/dressed_field.png $d/field_Gd.png
  [ -f $d/G/idle_tex.glb ] && { UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} $BL -b -P $Q/prop_shot.py -- $d/G/idle_tex.glb $S/public/tex/pbr $S/public/sky $d/field_G.png late_afternoon 640 > $d/G/field.log 2>&1 || echo "FIELD FAIL $id G"; }
  [ -f $d/field_G.png ] && views3 $d/G/idle_tex.glb $d/field_G.png
  # W (15 Dec): the scanned person's own clothes as a garment shell with the scan's real folds (fit_scan relief mesh) over
  # the G figure, natural talking idle (mocap); ama 3-view field -8.8 bare -> -7.5
  CL=$d/D/fit/${id}_base_cloth.png; RL=$d/D/fit/${id}_relief.glb
  if [ -f $CL ]; then
    # Duet 15 Dec A/B flags (all off by default): WEAR_HEM / WEAR_SHOULDER act inside scan_wear (env). ANAT_RELIEF sculpts
    # knee/ankle/elbow/collarbone relief into the bare G body first (clean MakeHuman topology; on the dressed body the
    # push folded small faces over), and the garment is then built on it
    GW=$d/G/${id}_G_bl.glb
    # BODY_HAIR (16 Dec, owner: body hair on men, "not all men", light on some women): per-person amount from cast.json
    # 'body_hair' (0..1); unset -> men get a seeded spread 0-0.9 (some little or none), women none. BODY_HAIR=0 skips all.
    if [ "${BODY_HAIR-1}" != 0 ] && [ -f $GW ]; then
      read bh_amt bh_seed <<< "$(python3 -c "
import json,zlib; c=next(x for x in json.load(open('$H/hybrid/cast.json'))['cast'] if x['id']=='$id'); s=zlib.crc32(b'body_hair:$id')%997
a=c.get('body_hair'); a=(round([0.0,0.15,0.35,0.55,0.75,0.9][(s//7)%6],2) if int(c.get('gender',1))==1 else 0.0) if a is None else float(a)
print(a, s)")"
      [ "${bh_amt:-0}" != 0.0 ] && { AMOUNT=$bh_amt SEED=$bh_seed $BL -b -P $H/param/body_hair.py -- $GW $GW 2>&1 | grep -E '^BODY_HAIR|Error' | cut -c1-200 || true; }
    fi
    # 16 Dec: Duet's Ama flag set is ON by default for ama (stance build, checked ama_w refs: -5.66 without, -4.42 with,
    # -4.43 after the bilinear fill fix). Only checked on ama: other people keep them off until A/B'd. NOFLAGS=1 = old path;
    # a single flag can still be turned off with FLAG= (empty).
    # Close-up check (16 Dec): CLOTH_LAYER made a torn flap over her waistband, CLOTH_TORSO_FIELD dark side bands on the top,
    # SKIRT_FLARE is for tunics: all three off for her (field -4.80, noise vs -4.43, but clean at close range).
    # CLOTH_LAYER back on after its fixes (cut at the waist by nearer colour, push outward, refill, underlap kept 3 mm inside):
    # a real top hem over the shorts, clean close up and on 8 sides; field -5.33 vs -4.80 without (within ~2x noise).
    AFL="ANAT_RELIEF FEET_SANDAL SKIN_REAL HAIR_BREAK CLOTH_ENDS_SKIP CLOTH_CHEST_CM $(for f in FIT LAYER CHEST_SMOOTH MOTION CLEAN_ENDS HEM_FOLD FOLDS FOLDS_BIG TORSO_FOLDS TORSO_FIELD BUILD WEAR SKIRT_FLARE; do echo -n "CLOTH_$f "; done)"
    [ -n "$_AFSET" ] && { unset $_AFSET; _AFSET=; }   # flags this block set for the previous person do not leak to the next
    if [ "$id" = ama ] && [ -z "$NOFLAGS" ]; then
      _AFSET=$(for v in $AFL; do [ -z "${!v+x}" ] && echo -n "$v "; done)
      export ANAT_RELIEF=${ANAT_RELIEF-1} FEET_SANDAL=${FEET_SANDAL-1} SKIN_REAL=${SKIN_REAL-1} HAIR_BREAK=${HAIR_BREAK-1}
      # CLOTH_FIT off for her (16 Dec): its ease hangs the fitted tee straight from the bust apex (tent, the nipple
      # point stays the front-most spot); without it the top hugs under the bust like her scanned tee (side view)
      for f in LAYER CHEST_SMOOTH MOTION CLEAN_ENDS HEM_FOLD FOLDS FOLDS_BIG TORSO_FOLDS BUILD WEAR; do v=CLOTH_$f; export $v="${!v-1}"; done
      export CLOTH_ENDS_SKIP=${CLOTH_ENDS_SKIP-arm} CLOTH_CHEST_CM=${CLOTH_CHEST_CM-3}
    fi
    # BODY_VOLUME + BUST_SUPPORT (16 Dec, owner: "breast sagging", "butt", "proper sized back"; on for ama, =0 skips):
    # trunk pushed out to her own scan less 3 mm of clothing, then the bust shaped as one round lifted mound (the bare
    # MakeHuman bust is a small cone with a nipple point): volume at the apex, paraboloid dome, nipple relaxed, lift.
    _BV=$BODY_VOL; [ "$id" = ama ] && [ -z "$NOFLAGS" ] && _BV=${BODY_VOL-1}
    if [ -n "$_BV" ] && [ "$_BV" != 0 ] && [ -f $d/D/fit/fit.json ] && [ -f $d/C/scan.glb ]; then
      VOL_CLOTH_MM=${VOL_CLOTH_MM-3} $BL -b -P $H/hybrid/body_volume.py -- $GW $d/D/fit/fit.json $d/C/scan.glb $d/G/${id}_G_vol_bl.glb 2>&1 | grep -E '^BODY_VOLUME|Error' | cut -c1-250 || true
      [ -f $d/G/${id}_G_vol_bl.glb ] && GW=$d/G/${id}_G_vol_bl.glb
      BUST_NIPPLE_CM=${BUST_NIPPLE_CM-2.5} BUST_DOME_CM=${BUST_DOME_CM-12} BUST_FWD_CM=${BUST_FWD_CM-2} BUST_LIFT_CM=${BUST_LIFT_CM-0.6} $BL -b -P $H/hybrid/bust_support.py -- $GW $d/G/${id}_G_bust_bl.glb 2>&1 | grep -E '^BUST_SUPPORT|Error' | cut -c1-250 || true
      [ -f $d/G/${id}_G_bust_bl.glb ] && GW=$d/G/${id}_G_bust_bl.glb
    fi
    [ -n "$ANAT_RELIEF" ] && { $BL -b -P $H/hybrid/anat_relief.py -- $GW $d/G/${id}_G_anat_bl.glb 2>&1 | grep -E '^ANAT_RELIEF|Error' | cut -c1-250 || true; [ -f $d/G/${id}_G_anat_bl.glb ] && GW=$d/G/${id}_G_anat_bl.glb; }
    # 15 Dec A/B on Ama (checked ama_w refs, 3-view median): base -4.22, WEAR_HEM -3.89 (cleaner edges) -> HEM on by default;
    # WEAR_SHOULDER -4.71, ANAT_RELIEF -4.56, HAND_RELAX -4.28 = noise or worse -> stay off (set WEAR_HEM= to turn hem off)
    WEAR_HEM=${WEAR_HEM-1} WEAR_SHOULDER=${WEAR_SHOULDER-1} $BL -b -P $H/hybrid/scan_wear.py -- $GW $d/D/fit/${id}_albedo.png $CL $d/G/${id}_W_bl.glb $([ -f $RL ] && echo --relief $RL) 2>&1 | grep -E '^SCAN_WEAR|Error' | cut -c1-250 || true
    # CLOTH_FIT / CLOTH_FOLDS / CLOTH_BUILD / CLOTH_WEAR (Duet 15 Dec, part 5, each off by default): the scan_wear shell
    # made to read as cloth: gravity fit and stiffness, drape/compression/tension folds, seams, hems, stitching and a weave
    # at real scale, fading, pilling, sweat and dirt where they come from, loose threads (hybrid/cloth_real.py)
    [ -n "$CLOTH_FIT$CLOTH_FOLDS$CLOTH_BUILD$CLOTH_WEAR$CLOTH_LAYER$CLOTH_FOLDS_BIG$CLOTH_CHEST_SMOOTH$CLOTH_MOTION$CLOTH_CLEAN_ENDS$CLOTH_ARMPIT$CLOTH_TORSO_FOLDS$CLOTH_HEM_FOLD$CLOTH_TORSO_FIELD$CLOTH_BELT_CLEAN$CLOTH_BLOUSE$CLOTH_SKIRT_FLARE$CLOTH_BELT_LEATHER$CLOTH_BUCKLE$CLOTH_TUNIC_LONG$CLOTH_TUNIC_HEM_LEVEL$CLOTH_BUCKLE_SWAY" ] && [ -f $d/G/${id}_W_bl.glb ] && { $BL -b -P $H/hybrid/cloth_real.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^CLOTH_REAL|Error' | cut -c1-400 || true; }
    # CLOTH_FABRIC (16 Dec, owner: clothes "look like broken pixels", "nipple throwing out"): the shell keeps the scan's
    # folds but wears clean baked fabric (cotton top, light-wash denim) instead of the patchy scan bake, spans the bust,
    # smooths hem loops and the skin cut under them, drops cloth_threads flakes, adds 1.2 mm thickness. On for ama
    # (CLOTH_FABRIC= to turn off); others off until checked close up. Env knobs in hybrid/cloth_fabric.py.
    _CF=$CLOTH_FABRIC; [ "$id" = ama ] && [ -z "$NOFLAGS" ] && _CF=${CLOTH_FABRIC-1}
    # FABRIC_INSEAM cuts the scan_wear fin between the legs (eye-checked 8 sides on ama): on with the fabric for ama.
    _FI=$FABRIC_INSEAM; [ "$id" = ama ] && [ -z "$NOFLAGS" ] && _FI=${FABRIC_INSEAM-1}
    # FABRIC_DENIM (clothes thread, 16 Dec): twill, waistband, loops, fly, pockets, yoke, seams, fading on her shorts
    _FD=$FABRIC_DENIM; [ "$id" = ama ] && [ -z "$NOFLAGS" ] && _FD=${FABRIC_DENIM-1}
    # FABRIC_NECK_HEM (16 Dec): frill cut back + clean band over the neckline (no dark base layer showing in the gaps)
    _FN=$FABRIC_NECK_HEM; [ "$id" = ama ] && [ -z "$NOFLAGS" ] && _FN=${FABRIC_NECK_HEM-1}
    [ -n "$_CF" ] && [ -f $d/G/${id}_W_bl.glb ] && { FABRIC_INSEAM=$_FI FABRIC_DENIM=$_FD FABRIC_NECK_HEM=$_FN $BL -b -P $H/hybrid/cloth_fabric.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^CLOTH_FABRIC|Error' | cut -c1-400 || true; }
    # FEET_SANDAL: plaited-fibre sandals laid on this body's feet; SKIN_REAL: body-driven skin colour and sheen (joints,
    # palms and soles, warm thin parts, sheen break-up) on the W body's albedo and roughness maps
    [ -n "$FEET_SANDAL" ] && [ -f $d/G/${id}_W_bl.glb ] && { $BL -b -P $H/hybrid/sandal.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^SANDAL|Error' | cut -c1-250 || true; }
    [ -n "$SKIN_REAL" ] && [ -f $d/G/${id}_W_bl.glb ] && { $BL -b -P $H/hybrid/skin_real.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^SKIN_REAL|Error' | cut -c1-250 || true; }
    # HAND_REAL (16 Dec, owner: fingers, palms, backs, wrists 'very cm detailed', real nails, polish on some women):
    # creases, knuckle wrinkles, palm lines, tendons, veins, wrist creases, nail plate/cuticle/half-moon/free edge at
    # HAND_TEX (4096) on the hand area; polish/dye per person from cast.json "nails". Runs after SKIN_REAL (it reads its
    # maps). Opt-in until the people thread has eye-checked it: HAND_REAL=1; review with qa/hand_shots.py.
    _HR=$HAND_REAL; [ "$id" = ama ] && [ -z "$NOFLAGS" ] && _HR=${HAND_REAL-1}   # 16 Dec: on for ama after round 3 eye-check
    [ -n "$_HR" ] && [ "$_HR" != 0 ] && [ -f $d/G/${id}_W_bl.glb ] && { $BL -b -P $H/hybrid/hand_real.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb --id $id 2>&1 | grep -E '^HAND_REAL|Error' | cut -c1-300 || true; }
    # FACE_TONE (Duet 16 Dec): GNM face skin toward the scan face's own tone, contrast and warmth (hybrid/face_tone.py)
    [ -n "$FACE_TONE" ] && [ -f $d/G/${id}_W_bl.glb ] && [ -f $d/D/${id}_base_bl.glb ] && { $BL -b -P $H/hybrid/face_tone.py -- $d/G/${id}_W_bl.glb $d/D/${id}_base_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^FACE_TONE|Error' | cut -c1-300 || true; }
    # HAIR_BREAK: strand cards in clumps, strands, flyaways and a soft hairline over the scan's solid hair shell, shell
    # made matte, so the hair reads as hair and not a helmet (colour from the hair's own texture). Never on card hair (curl_cards).
    [ -n "$HAIR_BREAK" ] && [ -f $d/G/${id}_W_bl.glb ] && ! grep -qs curl_cards $d/hair_D/hair.json && { $BL -b -P $H/hair/hair_break.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^HAIR_BREAK|Error' | cut -c1-250 || true; }
    # NECK_CLEAN (16 Dec, owner: "neck is still mess"): head/body join on G figures: Taubin-smoothed neck (nape creases,
    # throat ridges) and the head skin toned to the body at the join (no colour step under the jaw). NECK_CLEAN=0 skips.
    [ "${NECK_CLEAN-1}" != 0 ] && [ -f $d/G/${id}_W_bl.glb ] && { $BL -b -P $H/hybrid/neck_clean.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^NECK_CLEAN|Error' | cut -c1-300 || true; }
    # HAIR_RINGLETS (Duet 16 Dec): tight curls as ringlet clumps over the scan shell (shell kept as the dark under-layer;
    # replaces HAIR_BREAK cards when both are on). Off by default; HAIR_RINGLETS_N / _SIDES / _PER_TURN set the density.
    [ -n "$HAIR_RINGLETS" ] && [ -f $d/G/${id}_W_bl.glb ] && { $BL -b -P $H/hair/ringlets.py -- $d/G/${id}_W_bl.glb $d/G/${id}_W_bl.glb 2>&1 | grep -E '^HAIR_RINGLETS|Error' | cut -c1-250 || true; }
    # Duet 15 Dec A/B flags (all off by default): HAND_RELAX re-keys the relaxed hand of the talking idle
    MOTW=$H/motion/mocap_fit.glb
    [ -n "$HAND_RELAX" ] && { $BL -b -P $H/motion/hands.py -- $H/motion/mocap_fit.glb $R/mocap_fit_handrelax.glb 2>&1 | grep -E '^HANDS|Error' | cut -c1-250 || true; [ -f $R/mocap_fit_handrelax.glb ] && MOTW=$R/mocap_fit_handrelax.glb; }
    # ARM_CLEAR (Duet 15 Dec, part 8): the clips' upper arms turned out per frame just enough to clear this figure's
    # closed body (GW, before the clothes); for the game, run it once with every cast body so one clip fits them all
    [ -n "$ARM_CLEAR" ] && { $BL -b -P $H/motion/arm_clear.py -- $MOTW $d/G/mocap_armclear.glb $GW 2>&1 | grep -E '^ARM_CLEAR|Error' | cut -c1-250 || true; [ -f $d/G/mocap_armclear.glb ] && MOTW=$d/G/mocap_armclear.glb; }
    # POSE_WEIGHT (env, read by pose_idle.py): weight on one leg, feet planted
    [ -f $d/G/${id}_W_bl.glb ] && POSE_CLIP=Idle_Talk_Loop_cmu18_08 POSE_FRAC=0.5 $BL -b -P $H/param/pose_idle.py -- $d/G/${id}_W_bl.glb $MOTW $d/G/idle_W.glb 2>&1 | grep -E '^POSE_IDLE|Error' || true
    # STANCE_SCAN="walker elder" (Duet 16 Dec): these people stand in their own scanned stance (POSE_SCAN, fit_scan KP=)
    # instead of the talking idle, as Ama's stance build; the head pitch is measured, not set by eye: the figure is posed
    # level, rendered side-on (kp_shot), MediaPipe reads ear -> nose on it and on the scan's own side render, and the
    # difference becomes HEAD_PITCH_DEG (scan/head_pitch.py). POSE_HAND_RELAX rides along through the env.
    if [[ " $STANCE_SCAN " == *" $id "* ]] && [ -f $d/G/${id}_W_bl.glb ] && [ -f $d/D/fit/fit.json ]; then
      POSE_SCAN=$d/D/fit/fit.json HEAD_PITCH_DEG=0 $BL -b -P $H/param/pose_idle.py -- $d/G/${id}_W_bl.glb $MOTW $d/G/stance0.glb 2>&1 | grep -E '^POSE_|Error' || true
      hp=0
      if [ -f $d/G/stance0.glb ] && [ -f $d/C/kp/kp_lm.json ]; then
        $BL -b -P $H/scan/kp_shot.py -- $d/G/stance0.glb $d/G/kp_stance > /dev/null 2>&1 && $LM_PY $H/scan/kp_lm.py $POSE_MODEL $d/G/kp_stance 2>/dev/null | grep '^KP_LM'
        hp=$(python3 $H/scan/head_pitch.py $d/C/kp/kp_lm.json $d/G/kp_stance/kp_lm.json | tee /dev/stderr | awk '/^HEAD_PITCH/{print $2}'); hp=${hp:-0}
      fi
      POSE_SCAN=$d/D/fit/fit.json HEAD_PITCH_DEG=$hp $BL -b -P $H/param/pose_idle.py -- $d/G/${id}_W_bl.glb $MOTW $d/G/idle_W_stance.glb 2>&1 | grep -E '^POSE_|Error' || true
      [ -f $d/G/idle_W_stance.glb ] && mv $d/G/idle_W_stance.glb $d/G/idle_W.glb && echo "STANCE_SCAN $id head_pitch $hp"
    fi
    [ -f $d/G/idle_W.glb ] && { UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} $BL -b -P $Q/prop_shot.py -- $d/G/idle_W.glb $S/public/tex/pbr $S/public/sky $d/field_W.png late_afternoon 640 > $d/G/fieldW.log 2>&1 || echo "FIELD FAIL $id W"; }
    [ -f $d/field_W.png ] && views3 $d/G/idle_W.glb $d/field_W.png
  fi
done
[ -f $GNPZ ] && python3 $Q/photo_ref.py <(python3 -c "
import json,os,sys; J=json.load(open('$H/hybrid/cast.json')); NOT={k:v for k,v in J.get('photo_not',{}).items() if not k.startswith('_')}; o=[]
for c in J['cast']:
  fs=[f for f in ['$R/%s/head_%s.png'%(c['id'],a) for a in 'CDG'] if os.path.exists(f)]
  if len(fs)>1: o.append({'id':c['id']+'_headG','query':c['hair']['hair_query'],'n':30,'renders':fs,'control':'head_C.png',**NOT})
print(json.dumps(o))") $R/photo_headG 2>&1 | tail -5 || true
# crowd bodies (13 Dec): adult parametric B types get a GNM head too, seeded identity (fit to the B head, mix 0.3),
# face skin = the B skin's tone x same-sex donors' detail (face+ears mask only). Children/teen keep their B heads.
# --only skips the crowd unless it names 'types' (17 Dec: pod jobs time out at 1 h, so each person is its own line)
for f in $H/bodies/types/*_base_bl.glb; do [ -f $GNPZ ] || break; [ -n "$ONLY" ] && [[ ",$ONLY," != *",types,"* ]] && break; t=$(basename $f _base_bl.glb)
  case $t in child*|teen*) continue;; esac
  case $t in *f) g_=0;; *) g_=1;; esac; o=$R/types_G/$t; mkdir -p $o
  $BL -b -P $H/hybrid/gnm_head.py -- $GNPZ $f $o $t --mix 0.3 --seed $(( $(printf %s $t | cksum | cut -d' ' -f1) % 997 )) --tex $TEX 2>&1 | grep -E '^GNM_HEAD|Error' | cut -c1-300 || true
  [ -f $o/${t}_gnm_head.glb ] || continue
  dons=$(awk -v g=$g_ '(($3<0.5)==(g<0.5)) {print $1}' $R/gnm_people.txt | while read x; do ls $R/$x/G/${x}_gnm_skin.png 2>/dev/null; done | tr '\n' ' ')
  [ $(echo $dons | wc -w) -ge 2 ] && python3 $H/hybrid/gnm_skin_mix.py $o/${t}_gnm_skin.png $o/${t}_mix_skin.png $dons 2>&1 | grep -E '^SKIN_MIX|Error' | cut -c1-300
  $BL -b -P $H/hybrid/gnm_attach.py -- $f $o/${t}_gnm_head.glb $o/${t}_G_bl.glb 2>&1 | grep -E '^GNM_ATTACH|Error' || true
  [ -f $o/${t}_mix_skin.png ] && [ -f $o/${t}_G_bl.glb ] && $BL -b -P $H/hybrid/gnm_swap_tex.py -- $o/${t}_G_bl.glb $o/${t}_mix_skin.png $o/${t}_G_bl.glb 2>&1 | grep -E '^SWAP|Error' || true
  [ -f $o/${t}_G_bl.glb ] && $BL -b -P $H/hair/head_shot.py -- $o/head_G.png $o/${t}_G_bl.glb 2>&1 | grep -E '^HEAD_SHOT|Error' || true
done
# visual defects (VLM checklist: hands, faces, helmet hair, floating bits...) on the head shots and field shots
while read id scan g age h af as ca mu we ur dn_; do d=$R/$id; [ "$dn_" = 1 ] && continue
  fs=$(ls $d/head_B.png $d/head_D.png $d/field_B.png $d/field_D.png 2>/dev/null || true)
  [ -n "$fs" ] && { python3 $Q/defects.py $d/defects.json person "$(python3 -c "import json;print([c for c in json.load(open('$H/hybrid/cast.json'))['cast'] if c['id']=='$id'][0]['hair']['hair_query'].split('|')[0].strip())")" $fs 2>&1 | grep -E '^DEFECT|Error' | cut -c1-250 || true; }
done < $R/cast.txt
python3 - $H/hybrid/cast.json $R "$ONLY" > $R/photo_items.json <<'PY'
import json, sys, os
J = json.load(open(sys.argv[1])); C = J['cast']; NOT = {k: v for k, v in J.get('photo_not', {}).items() if not k.startswith('_')}; R = sys.argv[2]; only = [x for x in sys.argv[3].split(',') if x]; out = []
for c in C:
  if only and c['id'] not in only: continue
  fs = []
  for a in ('C', 'B', 'D', 'Dd', 'G', 'Gd', 'W'):
    b = '%s/%s/field_%s' % (R, c['id'], a); vs = [b + '.v%d.png' % i for i in (1, 2, 3) if os.path.exists(b + '.v%d.png' % i)]
    fs += vs if len(vs) == 3 else ([b + '.png'] if os.path.exists(b + '.png') else [])
  ctl = 'field_C.v1.png' if any(f.endswith('field_C.v1.png') for f in fs) else 'field_C.png'
  if fs: out.append({'id': c['id'], 'query': c['query'], 'n': 30, 'renders': fs, 'control': ctl, **NOT})   # C = real scan
print(json.dumps(out))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
python3 $Q/paste_gate.py $R/*/field_*.png --json $R/photo/paste.json > $R/paste.log 2>&1 || true; grep -h '^PASTE' $R/paste.log | cut -c1-200 || true
python3 $H/compare.py $R > $R/compare.txt || true; cat $R/compare.txt
echo HUMANS_DONE
