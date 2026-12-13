#!/bin/bash
# CPU pre-check before a pod turn (13 Dec, coordinator: queue only items whose CPU photo check says PASS or NO_REFS).
# Builds the designs with the CPU bpy python (run.sh), then runs the SAME pod_gates.sh (same prop_shot field/studio
# shots, crops, real-scan controls, colour/top/paste) with photo_ref swapped for qa/precheck.sh (CLIP on CPU, refs from
# every pod's pushed refcache). Prints MINDS_PRECHECK <id> <photo> <colour> <top> <paste>; queue the PASS/NO_REFS ones.
#   bash tools/pipes/minds/cpu_precheck.sh DESIGN_DIR OUT_DIR [id ...]
# Env: BPY_PYTHON (default /tmp/bpyenv/bin/python), CLIP_ENV (default /tmp/clipenv), WEATHER=0 for speed (pod builds are
# weathered: weathered tops/luma differ a little; big boards take > 30 min weathered on CPU).
set -u
H=$(cd "$(dirname "$0")" && pwd); D=$1; O=$2; shift 2
export BPY_PYTHON=${BPY_PYTHON:-/tmp/bpyenv/bin/python} CLIP_ENV=${CLIP_ENV:-/tmp/clipenv}
IN=$O.in; rm -rf $IN; mkdir -p $IN
if [ $# -gt 0 ]; then for i in "$@"; do cp $D/$i.json $IN/; done; else cp $D/*.json $IN/; fi
BLENDER=$BPY_PYTHON bash $H/run.sh $IN $O || exit 1
$CLIP_ENV/bin/python -c 'import torch, open_clip' 2>/dev/null || bash $H/../qa/precheck.sh /dev/null /tmp/_pc >/dev/null 2>&1   # installs the CLIP env
RC=${REFCACHE_ROOT:-/tmp/refcache_agole}
PATH=$CLIP_ENV/bin:$PATH PRECHECK=1 REFCACHE_GLOB="$RC/pipes/*/results/refcache" BLENDER=$H/bpy_blender.sh bash $H/pod_gates.sh $O | tee $O/precheck.log
python3 - $O <<'PY'
import json, glob, os, sys
for vf in sorted(glob.glob(sys.argv[1] + '/*/verdict.json')):
  v = json.load(open(vf)); print('MINDS_PRECHECK', os.path.basename(os.path.dirname(vf)), *(('%s=%s' % (k, v.get(k))) for k in ('photo', 'colour', 'top', 'paste')))
PY
