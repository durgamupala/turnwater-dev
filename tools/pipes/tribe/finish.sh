#!/bin/bash
# After people/run.sh + heads.py on a pod: graft each candidate's hi-res head and render 8-side check sheets (GPU Cycles).
#   bash finish.sh RESULTS/tribeX
R=$1; T=$(cd "$(dirname "$0")" && pwd); BL=${BL:-/workspace/blender/blender}
BPY=$(ls -d /workspace/blender/*/python/bin/python3* 2>/dev/null | head -1)
[ -n "$BPY" ] && $BPY -m pip install -q scipy pillow > /dev/null 2>&1
mkdir -p $R/sheets
for d in $R/people/*/c*; do [ -d $d ] || continue
  id=$(basename $(dirname $d)); c=${d##*/c}; b=$d/${id}_bl.glb; h=$R/people/$id/head_$c.glb
  [ -f $b ] || continue
  # only the rig-picked candidate (final/best.json) unless ALL=1
  [ -n "$ALL" ] || python3 -c "import json,sys; B=json.load(open('$R/final/best.json')); sys.exit(0 if str(B.get('$id',{}).get('cand'))=='$c' else 1)" 2>/dev/null || continue
  MOTION=$T/motion/mocap_fit.glb SPP=64 $BL -b -P $T/eight.py -- $b $R/sheets/${id}_c${c}_body.jpg Walk_Loop_cmu02_01 0.3 300 2>&1 | grep -E '^EIGHT|Error' | cut -c1-200
  if [ -f $h ]; then
    $BL -b -P $T/graft.py -- $b $h $d/${id}_head_bl.glb $d/graft.json 2>&1 | grep -E '^GRAFT|Error' | cut -c1-300
    [ -f $d/${id}_head_bl.glb ] && MOTION=$T/motion/mocap_fit.glb SPP=64 $BL -b -P $T/eight.py -- $d/${id}_head_bl.glb $R/sheets/${id}_c${c}_head.jpg Walk_Loop_cmu02_01 0.3 300 2>&1 | grep -E '^EIGHT|Error' | cut -c1-200
  fi
done
echo FINISH_DONE
