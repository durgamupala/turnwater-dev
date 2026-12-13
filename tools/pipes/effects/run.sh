#!/bin/bash
# Effects pipeline on the shared pod (or CPU with QUICK=1):
#   bash effects/run.sh OUT_DIR [id ...]
# real footage -> bake (own solver, CUDA) -> atlas + game gates -> judge vs real clips -> verdict.json + sheet.jpg
R=$1; shift; IDS="$*"; P=$(dirname $(readlink -f $0)); S=$P/effects.json; mkdir -p $R
command -v ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg > /dev/null) || true
python3 -c "import open_clip" 2>/dev/null || pip install -q open_clip_torch
python3 -c "import scipy" 2>/dev/null || pip install -q scipy   # p42 image came without it (fx9 crashed)
[ -z "$IDS" ] && IDS=$(python3 -c "import json;print(' '.join(e['id'] for e in json.load(open('$S'))['effects'] if e.get('real')))")
python3 $P/ref_footage.py $S $R/real $IDS 2>&1 | tail -40 || true   # non-fatal: judge runs on the refs it has (and says when too few)
rc=0   # a crashed step fails the job (pod logs rc) but the other effects still run
for id in $IDS; do
  mk=$(python3 -c "import json;e=[e for e in json.load(open('$S'))['effects'] if e['id']=='$id'][0];print(e.get('maker','gas'))")
  case $mk in
    gas) python3 $P/bake_gas.py $S $id $R/$id ${QUICK:+--quick} 2>&1 | grep -E 'EXPOSURE|BAKE_DONE|Error|Traceback' ;;
    *) python3 $P/make_$mk.py $S $id $R/$id ${QUICK:+--quick} 2>&1 | tail -5 ;;
  esac
  python3 $P/atlas.py $R/$id --loop ${LOOP:-12} || { echo "ATLAS_FAIL $id"; rc=1; }
  python3 $P/judge.py $S $id $R/$id $R/real || { echo "JUDGE_FAIL $id"; rc=1; }
  rm -rf $R/$id/flip $R/$id/ctx   # atlas holds the frames; keeps the pushed results small
done
echo EFFECTS_RUN_DONE rc=$rc
exit $rc
