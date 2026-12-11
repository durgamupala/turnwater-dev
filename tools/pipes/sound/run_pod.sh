#!/bin/bash
# One full round on the pod: synth every cue, build real-recording cues, gates vs the real bar, CLAP, sheet, export.
# usage: bash run_pod.sh ROUND   (refs from $R/refs, made once by refs_pod.py)
set -x; S=tools/pipes/sound; O=$R/$1; mkdir -p $O
python3 $S/synth.py $S/cues.json $O
python3 $S/real_build.py $S/cues.json $R/refs $O
python3 $S/gates.py $S/cues.json $O $R/refs/ref_feats.json
python3 $S/clap_score.py $S/cues.json $O $R/refs
python3 $S/sheet.py $S/cues.json $O $R/refs $O/sheet.jpg || true
python3 $S/export.py $S/cues.json $O $O/export --all
python3 $S/cue_check.py $O/export/manifest.json || true
find $O -name "*.wav" -delete   # oggs in export/ are enough for listening; wavs are rebuilt locally from the same seeds
