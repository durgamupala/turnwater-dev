#!/bin/bash
# CPU pre-check of the pod's photo + colour gates for works items, to spend pod turns only on items that are close.
# Usage: works/precheck.sh OUTDIR id [id...]
# Needs, per id, the CPU build from the local smoke (craft -> lod -> fit_works) at $WDIR/<id>/c5/fit/<id>_bl.glb
# (WDIR default /tmp/w), a python with torch + open_clip (CLIP_PY, default /tmp/clipenv/bin/python; CLIP weights from
# huggingface.co) and a bpy python wrapped as BL ("blender -b -P script -- args" stand-in). Reference photos come
# from the pods' pushed refcaches copied into /tmp/photo_cache (sparse clone of agole hukg42
# pipes/p*/results/refcache), since Commons rate-limits this container: a query no pod has fetched gives NO_REFS.
# Same shot code and gates as invent/run.sh (weathering, rest pose, field + studio shot with the spec's photo
# settings, photo_ref, colour_gate). Differences from the pod: 1k craft textures, no delight, no control shot (read
# the control's realness from the last pod run). On the pod's own field.png it reproduces the pod's realness z.
# Photo verdict via the shared qa/precheck.sh (prints PRECHECK_PASS; queue only PASS / NO_REFS items).
set -u
O=$1; shift
P=$(cd "$(dirname "$0")/.." && pwd); Q=$P/qa; SRC=$(cd $P/../.. && pwd)
WDIR=${WDIR:-/tmp/w}; CLIP_PY=${CLIP_PY:-/tmp/clipenv/bin/python}; BL=${BL:-/tmp/blender}
mkdir -p $O
for id in "$@"; do
  d=$O/$id; mkdir -p $d/fit; S=$P/works/specs/$id.json
  src=$WDIR/$id/c5/fit/${id}_bl.glb; [ -s $src ] || { echo "PRECHECK $id NO_BUILD (run the CPU smoke first: $src)"; continue; }
  cp $src $d/fit/${id}_bl.glb
  # wear preset = spec fit.weather (default stone), the same rule as invent/run.sh on the pod (14 Dec: this read a top-level key, so most CPU checks ran unweathered)
  WX=$(python3 -c "import json,sys; w=json.load(open(sys.argv[1]))['fit'].get('weather', 'stone'); print(' '.join(w) if isinstance(w, list) else w)" $S)
  if [ -n "$WX" ]; then
    $BL -b -P $P/common/weathering.py -- $d/fit/${id}_bl.glb $d/fit/${id}_wx_bl.glb $WX > $d/weather.log 2>&1   # bpy may segfault at exit after writing: judge by the output file
    { grep -q '^WEATHER' $d/weather.log && [ -s $d/fit/${id}_wx_bl.glb ] && mv $d/fit/${id}_wx_bl.glb $d/fit/${id}_bl.glb; } || echo "PRECHECK $id WEATHER FAIL"
  fi
  python3 $P/works/rest_pose.py $d/fit/${id}_bl.glb $d/fit/${id}_bl.glb $S > $d/rest.log 2>&1 || true
  # the spec's photo settings, as invent/run.sh sets them
  # 15 Dec: also unset the previous item's photo.env keys (the motorway's FIELD_INSIDE camera leaked into the next items:
  # their field views came out as empty forest). invent/run.sh on the pod has the same leak (told the asset thread).
  for k_ in ${PREV_ENV:-}; do unset $k_; done
  unset SIDE_ON BACKPLATE CAM_ELEV GAP HANG HANG_DROP GROUND_PATCH_TEX FIELD_CONTACT FIELD_GRASS GROUND_PATCH_SCAN WATER_CUT
  eval "$(python3 - $S <<'PY'
import json, sys, re, shlex
ph = json.load(open(sys.argv[1])).get('photo', {})
for k, e in (('side_on', 'SIDE_ON'), ('backplate', 'BACKPLATE'), ('cam_elev', 'CAM_ELEV'), ('gap', 'GAP'), ('hang_drop', 'HANG_DROP')):
  if ph.get(k) not in (None, ''): print('export %s=%s' % (e, shlex.quote(str(ph[k]))))
if ph.get('hang'): print('export HANG=1')
for k, v in ph.get('env', {}).items():
  if re.fullmatch('[A-Z_]+', k): print('export %s=%s' % (k, shlex.quote(str(v))))
print('PREV_ENV=%s' % shlex.quote(' '.join(k for k in ph.get('env', {}) if re.fullmatch('[A-Z_]+', k))))
PY
)"
  RM=$(python3 -c "import json,sys; r=json.load(open(sys.argv[1])).get('photo',{}).get('room') or {}; print('%s %s' % (r.get('room','modern'), r.get('place','floor')) if r else '')" $S)
  if [ -n "$RM" ]; then   # indoor machines are photographed indoors, with the household room shot the pod uses (invent/run.sh field_shot)
    RS=$P/household/room_shot.py; [ -s $RS ] || { mkdir -p $(dirname $RS); curl -fsSL -o $RS https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-j3sr4e/tools/pipes/household/room_shot.py || rm -f $RS; }
    read rr rp <<< "$RM"; UPMASK=1 ROOM=$rr PLACE=$rp $BL -b -P $RS -- $d/fit/${id}_bl.glb $d/field.png 640 > $d/field.log 2>&1
  else UPMASK=1 $BL -b -P $Q/prop_shot.py -- $d/fit/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $d/field.png late_afternoon 640 > $d/field.log 2>&1; fi; [ -s $d/field.png ] || echo "PRECHECK $id FIELD FAIL"
  # three views (hukg42 6abfb3a5, photo_ref judges NAME.v1/.v2/.v3.png on the MEDIAN view): as qa/views.sh VIEWS=frame
  # (as-is, FILL x0.85, camera +8 deg), run here so a segfault at bpy exit after writing is not a failure. Outdoor shots only.
  if [ -z "$RM" ] && [ -s $d/field.png ] && [ "${VIEWS3:-1}" = 1 ]; then
    cp $d/field.png $d/field.v1.png; F0=${FILL:-0.86}
    FILL=$(python3 -c "print(round($F0*0.85,3))") $BL -b -P $Q/prop_shot.py -- $d/fit/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $d/field.v2.png late_afternoon 640 > $d/field.v2.log 2>&1
    if [ -n "${CAM_ELEV:-}" ]; then CAM_ELEV=$(python3 -c "print(${CAM_ELEV}+8)") $BL -b -P $Q/prop_shot.py -- $d/fit/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $d/field.v3.png late_afternoon 640 > $d/field.v3.log 2>&1
    else CAM_ELEV_ADD=8 $BL -b -P $Q/prop_shot.py -- $d/fit/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $d/field.v3.png late_afternoon 640 > $d/field.v3.log 2>&1; fi
  fi
  $BL -b -P $Q/prop_shot.py -- $d/fit/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $d/shot.png late_afternoon 640 studio > $d/shot.log 2>&1; [ -s $d/shot.png ] || echo "PRECHECK $id SHOT FAIL"
done
SPECS=$P/works/specs python3 - $O "$@" > $O/photo_items.json <<'PY'
import json, sys, os
O, ids = sys.argv[1], sys.argv[2:]; out = []
for id_ in ids:
  ph = json.load(open('%s/%s.json' % (os.environ['SPECS'], id_)))['photo']; f = '%s/%s/field.png' % (O, id_)
  if os.path.exists(f): out.append({'id': id_, 'query': ph['query'], 'n': 24, 'renders': ([f[:-4] + '.v%d.png' % k for k in (1, 2, 3)] if all(os.path.exists(f[:-4] + '.v%d.png' % k) for k in (1, 2, 3)) else [f]), **{k: ph[k] for k in ('not', 'not_title', 'subject') if k in ph}})
print(json.dumps(out))
PY
# real-scan control in the same studio shot (17 Dec: colour_gate judges any check the control also fails against it);
# cached per scan in $CTL (default /tmp/ctl_studio), fetched from Poly Haven like the pod does
CTL=${CTL:-/tmp/ctl_studio}; mkdir -p $CTL
for cs in $(for id in "$@"; do python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['photo'].get('control_scan', ''))" $P/works/specs/$id.json; done | sort -u); do
  [ -s $CTL/${cs}_shot.png ] && continue
  python3 $P/invent/polyhaven.py $cs $CTL/$cs > /dev/null 2>&1 && $BL -b -P $P/invent/ctl.py -- $CTL/$cs/$cs.gltf $CTL/${cs}_bl.glb > $CTL/$cs.log 2>&1
  [ -s $CTL/${cs}_bl.glb ] && $BL -b -P $Q/prop_shot.py -- $CTL/${cs}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $CTL/${cs}_shot.png late_afternoon 640 studio >> $CTL/$cs.log 2>&1
  [ -s $CTL/${cs}_shot.png ] || echo "PRECHECK control $cs FAIL"
done
SPECS=$P/works/specs CTL=$CTL python3 - $O "$@" > $O/colour_items.json <<'PY'
import json, sys, os
O, ids = sys.argv[1], sys.argv[2:]; out = []
for id_ in ids:
  ph = json.load(open('%s/%s.json' % (os.environ['SPECS'], id_)))['photo']; d = '%s/%s' % (O, id_)
  if os.path.exists(d + '/shot.png'): out.append({'id': id_, 'query': ph['query'], 'renders': [d + '/shot.png'], 'tops': [d + '/field.png'], 'glbs': ['%s/fit/%s_bl.glb' % (d, id_)], **({'colour_control': '%s/%s_shot.png' % (os.environ['CTL'], ph['control_scan'])} if os.path.exists('%s/%s_shot.png' % (os.environ['CTL'], ph.get('control_scan', ''))) else {})})
print(json.dumps(out))
PY
CLIP_ENV=$(dirname $(dirname $CLIP_PY)) REFCACHE_ROOT=${REFCACHE_ROOT:-/tmp/refcache_agole} bash $Q/precheck.sh $O/photo_items.json $O/photo > $O/photo_ref.log 2>&1 || echo "PRECHECK photo_ref failed: $(tail -1 $O/photo_ref.log)"
grep -hE "^PHOTO_REF|^PRECHECK_PASS" $O/photo_ref.log
REFCACHE_GLOB="${REFCACHE_ROOT:-/tmp/refcache_agole}/pipes/*/results/refcache" COMMONS_BUDGET_S=${COMMONS_BUDGET_S:-20} $CLIP_PY $Q/colour_gate.py $O/colour_items.json $O/photo/colour.json > $O/colour.log 2>&1 || echo "PRECHECK colour_gate failed: $(tail -1 $O/colour.log)"
grep -h "^COLOUR" $O/colour.log
