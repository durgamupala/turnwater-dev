#!/bin/bash
# One pod job for a few minds designs: build (run.sh) then the pod gates, small enough to finish inside the pod's
# JOB_TIMEOUT (1 h; minds8b built 20 items and timed out in the photo step, 12 Dec).
#   bash tools/pipes/minds/pod_job.sh NAME DESIGN_DIR id1 id2 ...    (results in /workspace/results/NAME)
set -u
H=$(cd "$(dirname "$0")" && pwd); N=$1; D=$2; shift 2
IN=/workspace/in_$N; rm -rf $IN; mkdir -p $IN
for i in "$@"; do cp $D/$i.json $IN/ || echo "POD_JOB no design $i"; done
bash $H/run.sh $IN /workspace/results/$N && bash $H/pod_gates.sh /workspace/results/$N
