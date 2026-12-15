#!/bin/bash
# CPU photo pre-check for Highward items (13 Dec, coordinator: queue only items the shared CPU pre-check passes).
# Uses the local CPU build (craft -> lod -> fit, as /tmp/hw/local.sh or tests/build_items.sh leave it), applies the
# spec's weathering, shoots the SAME field/room shot invent/run.sh shoots on a pod (same env from the spec's photo
# block), then runs qa/precheck.sh on it.
#   BUILT=DIR bash highward/precheck.sh OUT_DIR ID [ID ...]     (DIR/<id>/c5/fit/<id>_bl.glb; default /tmp/hw/run)
# Prints PRECHECK_PASS <ids>. A CPU pass is a pre-check, not the verdict.
set -e
H=$(cd "$(dirname "$0")" && pwd); P=$(dirname $H); SRC=$(dirname $(dirname $P)); Q=$P/qa
OUT=$1; shift; BUILT=${BUILT:-/tmp/hw/run}; mkdir -p $OUT
BL=${BLENDER_CMD:-blender}
RS=$P/household/room_shot.py; [ -s $RS ] || { RS=$OUT/_hh/household/room_shot.py; mkdir -p $(dirname $RS); ln -sfn $Q $OUT/_hh/qa; [ -s $RS ] || curl -fsSL -o $RS https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-j3sr4e/tools/pipes/household/room_shot.py; }   # room_shot imports ../qa
for id in "$@"; do
  S=$H/specs/$id.json; g=$BUILT/$id/c5/fit/${id}_bl.glb
  [ -s $g ] || { echo "PRECHECK no CPU build for $id ($g)"; continue; }
  cp $g $OUT/${id}_bl.glb
  WX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('weather',''))" $S)
  if [ -n "$WX" ]; then $BL -b -P $P/common/weathering.py -- $OUT/${id}_bl.glb $OUT/${id}_wx.glb $WX > $OUT/$id.weather.log 2>&1 && [ -s $OUT/${id}_wx.glb ] && mv $OUT/${id}_wx.glb $OUT/${id}_bl.glb || echo "PRECHECK weather failed $id (unweathered shot)"; fi
  ( eval "$(python3 - $S <<'PY'
import json, sys, re, shlex
ph = json.load(open(sys.argv[1])).get('photo', {})
env = {'SIDE_ON': ph.get('side_on', ''), 'BACKPLATE': ph.get('backplate', ''), 'CAM_ELEV': ph.get('cam_elev', ''), 'GAP': ph.get('gap', ''),
       'HANG': '1' if ph.get('hang') else '', 'HANG_DROP': ph.get('hang_drop', '')}
env.update({k: v for k, v in (ph.get('env') or {}).items() if re.fullmatch('[A-Z_]+', k)})
for k, v in env.items():
  print(('export %s=%s' % (k, shlex.quote(str(v)))) if v != '' else 'unset %s' % k)
r = ph.get('room') or {}
print('ROOM_=%s; PLACE_=%s' % (shlex.quote(r.get('room', 'modern')) if r else "''", shlex.quote(r.get('place', 'table')) if r else "''"))
PY
)"
    if [ -n "$ROOM_" ]; then UPMASK=1 ROOM=$ROOM_ PLACE=$PLACE_ $BL -b -P $RS -- $OUT/${id}_bl.glb $OUT/${id}_field.png 640
    elif [ -n "${VIEWS3:-}" ]; then UPMASK=1 bash $Q/views.sh $OUT/${id}_bl.glb $OUT/${id}_field.png $SRC/public/tex/pbr $SRC/public/sky late_afternoon 640 && cp $OUT/${id}_field.v1.png $OUT/${id}_field.png   # VIEWS3=1: three views, judged on the median (shared photo_ref, 14 Dec); BLENDER_PY = python with bpy
    else UPMASK=1 $BL -b -P $Q/prop_shot.py -- $OUT/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $OUT/${id}_field.png late_afternoon 640; fi ) > $OUT/$id.field.log 2>&1 || true
  [ -s $OUT/${id}_field.png ] || { echo "PRECHECK shot failed $id: $(tail -2 $OUT/$id.field.log)"; continue; }
done
HWSPECS=$H/specs python3 - $OUT "$@" > $OUT/subjects.json <<'PY'
import json, sys, os
out, ids = sys.argv[1], sys.argv[2:]; L = []
for i in ids:
  f = os.path.join(out, i + '_field.png')
  if not os.path.exists(f): continue
  ph = json.load(open(os.path.join(os.environ.get('HWSPECS'), i + '.json'))).get('photo', {})
  vs = [os.path.join(out, i + '_field.v%d.png' % k) for k in (1, 2, 3)]
  L.append(dict({'id': i, 'query': ph['query'], 'n': 24, 'renders': vs if all(os.path.exists(v) for v in vs) else [f]}, **{k: ph[k] for k in ('subject', 'not') if k in ph}))
print(json.dumps(L))
PY
bash $Q/precheck.sh $OUT/subjects.json $OUT/photo
