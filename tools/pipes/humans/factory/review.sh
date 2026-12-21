#!/bin/bash
# review.sh GLB ID TAG : renders the reviewer's evidence into project files factory/verdicts/ID/
#   TAG_far6m.jpg  8 sides at 6 m, phone portrait pixels, 35 mm (the launch bar)
#   TAG_close.jpg  hands+wrists L/R, neck+jaw, torso seams, legs+feet, 8 sides each
# Game idle clip (Idle_Talk, rotation-only, no finger tracks: as the game binds it). Meshopt glbs are decoded first.
set -e; H=$(dirname $(readlink -f $0)); B=${BLENDER:-blender}; F=/mnt/project-files/turnwater/people/factory/verdicts/$2; mkdir -p $F
G=$1; if grep -q EXT_meshopt_compression <(head -c 4000 $G); then gltf-transform copy $G /tmp/rv_$2.glb >/dev/null; G=/tmp/rv_$2.glb; fi
export MOTION=${MOTION:-$H/../../tribe/motion/mocap_fit.glb} NOFINGERS=1 ROTONLY=1 SPP=${SPP:-32}
$B -b -P $H/far.py -- $G $F/$3_far6m.jpg Idle_Talk 0.3 | grep FAR
[ "${FAR_ONLY:-0}" = 1 ] || $B -b -P $H/closeup.py -- $G $F/$3_close.jpg Idle_Talk 0.3 320 | grep -i close
echo REVIEW_READY $F/$3_*.jpg
