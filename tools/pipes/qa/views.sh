#!/bin/bash
# views.sh GLB OUT.png [prop_shot extra args: TEX SKY TIME RES (studio)] : three views of one subject for photo_ref's
# median-of-views verdict (14 Dec, wear + props: one framing or turn moved the same asset 1-3 realness z points).
# Writes OUT.v1.png OUT.v2.png OUT.v3.png (OUT without .png). List all three in the subject's renders (and the
# control's three); photo_ref judges each group on its MEDIAN view. Render the control the same way.
#   VIEWS=frame (default): as-is, FILL x0.85, CAM_ELEV +8
#   VIEWS=turn           : as-is, subject turned +120 deg, +240 deg (props: round things look different all round;
#                          adds to an existing SIDE_ON)
# Runs the three renders one after another (three Blenders at once ran a 16 GB container out of memory).
set -e
Q=$(cd "$(dirname "$0")" && pwd); G=$1; O=${2%.png}; shift 2
TEX=${1:-public/tex/pbr}; SKY=${2:-public/sky}; T=${3:-late_afternoon}; RES=${4:-640}; ST=${5:-}
PY=${BLENDER_PY:-/tmp/bpyenv/bin/python}
FILL0=${FILL:-0.86}; ELEV0=${CAM_ELEV:-}
shot(){ n=$1; shift; env "$@" $PY $Q/prop_shot.py -- $G $TEX $SKY $O.$n.png $T $RES $ST > $O.$n.log 2>&1 || grep -q PROP_SHOT_DONE $O.$n.log || {   # bpy segfaults at exit after a good render (flb540 15 Dec)
 echo "VIEWS shot $n failed: $O.$n.log"; tail -3 $O.$n.log; exit 1; }; }
shot v1
if [ "${VIEWS:-frame}" = turn ]; then
  b=${SIDE_ON:-}; shot v2 SIDE_ON=$(( ${b:-0} + 120 )); shot v3 SIDE_ON=$(( ${b:-0} + 240 ))
else
  shot v2 FILL=$(python3 -c "print(round($FILL0*0.85,3))")
  if [ -n "$ELEV0" ]; then shot v3 CAM_ELEV=$(python3 -c "print($ELEV0+8)"); else shot v3 CAM_ELEV_ADD=8; fi
fi
echo "VIEWS $O.v1.png $O.v2.png $O.v3.png"
