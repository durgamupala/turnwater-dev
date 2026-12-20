#!/bin/bash
# Pod job: pose the hide-clothed Ama (newest of ama_hideB/A from run_hide.sh, else the CPU hide rig) in the mocap
# idle and grow NF (150k) fibre strands on her scan hair (CPU runs out of memory above ~80k).   bash run_hair.sh OUTDIR
set -u; G=$(cd $(dirname $0); pwd); H=$G/..; B=${BLENDER:-/workspace/blender/blender}; IN=${AMA_IN:-/workspace/ama_in}; R=${1:-/workspace/results/amahair}
mkdir -p $R; bash $G/fetch_in.sh $IN || exit 1
HD=${HIDE_DIR:-/workspace/results/amahide}; RIG=$IN/ama_hide0.glb
for c in $HD/ama_hideB.glb $HD/ama_hideA.glb; do [ -f $c ] && { RIG=$c; break; }; done
echo "rig $RIG"; cp $RIG $R/ama_rig_used.glb
cd $H && POSE_CLIP=${CLIP:-Idle_Talk_Loop_cmu18_08} POSE_FRAC=${FRAC:-0.25} $B -b -P param/pose_idle.py -- $RIG motion/mocap_fit.glb $R/ama_it.glb 2>&1 | grep -E 'POSE_IDLE|Error'
cd $H/hair && /usr/bin/time -v $B -b -P scan_fibres.py -- $R/ama_it.glb $R/ama.blend --rig $RIG --n ${NF:-150000} --curl 0.005 --facew 0.38 2>&1 | grep -E '"strands"|Error|Maximum resident'
[ -f $R/ama.blend ] && echo HAIR_OK
