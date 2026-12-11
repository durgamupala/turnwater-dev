#!/bin/bash
# One full round on the pod: two routes per cue (our synthesis; built from real recordings), both judged by the same
# gates against the held-out real recordings + CLAP, the better kept (pick.py), sheet, export, item cue check.
# usage: bash run_pod.sh ROUND   (refs from $R/refs and build material from $SHIP, made by refs_pod.py)
set -x; S=tools/pipes/sound; O=$R/$1; mkdir -p $O
python3 $S/synth.py $S/cues.json $O/synth
python3 $S/real_build.py $S/cues.json $R/refs $O/real
LOOP_MODE=single python3 $S/real_build.py $S/cues.json $R/refs $O/real1 $(python3 -c "import json;print(' '.join(c['id'] for c in json.load(open('$S/cues.json'))['cues'] if c['kind']=='loop'))")
for v in synth real real1; do
  python3 $S/gates.py $S/cues.json $O/$v $R/refs/ref_feats.json
  python3 $S/clap_score.py $S/cues.json $O/$v $R/refs
done
python3 $S/pick.py $S/cues.json $O/final $O/synth $O/real $O/real1
python3 $S/sheet.py $S/cues.json $O/final $R/refs $O/sheet.jpg || true
python3 $S/export.py $S/cues.json $O/final $O/final/export --all
python3 $S/cue_check.py $O/final/export/manifest.json || true
find $O -name "*.wav" -delete   # oggs in export/ are enough for listening; synth wavs are rebuilt locally from the same seeds
python3 $S/listen.py $S/cues.json $O/final/export $R/refs $O/listen.html || true
