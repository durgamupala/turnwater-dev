#!/bin/bash
# Approach A (image-to-3D) on the modern cast, side by side with B/C/D (owner 13 Dec: several people approaches,
# keep what reads most real beside photos). people/ belongs to the build thread: run a copy with our people file.
#   bash run_a.sh RESULTS_DIR [people/run.sh args, e.g. --cands 4 --model trellis2]
set -e; H=$(cd "$(dirname "$0")/.." && pwd); PP=$(dirname $H)/people; A=$(dirname $H)/people_a
rm -rf $A; cp -r $PP $A; cp $H/imgto3d/people_modern.json $A/people.json
bash $A/run.sh "$@"
