#!/bin/bash
# hutlab1/2: neither 8 shot variants nor 6 model variants move roundhouse realness (-10.5..-11.3) while the longhouse
# with the same shot and scans reads -4.7. Is it the reference set? Same renders, other honest queries.
#   bash hut_lab3.sh LAB2_DIR OUT_DIR
F=0; trap 'F=$((F+1)); echo "STEP_FAILED line $LINENO"' ERR   # lint S7: a failed step must not end in a clean DONE (pod would log rc=0)
W=/workspace; Q=$(cd "$(dirname "$0")" && pwd)/../qa; L=$1; O=$2; mkdir -p $O
R="\"$L/shot_base.png\", \"$L/shot_clean.png\""
echo "[" > $O/items.json; first=1
for q in "thatched roundhouse" "reconstructed roundhouse" "thatched hut" "roundhouse reconstruction museum" "celtic roundhouse"; do
  id=$(echo $q | tr ' ' '_'); [ $first = 1 ] || echo "," >> $O/items.json; first=0
  echo "{\"id\": \"$id\", \"query\": \"$q\", \"n\": 30, \"renders\": [$R]}" >> $O/items.json
done
echo "]" >> $O/items.json
python3 $Q/photo_ref.py $O/items.json $O/photo
python3 - $O/photo/photo_ref.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
for k, x in r.items():
  for v in x.get('renders', []): print('LAB', k, x.get('photos'), v['render'].split('/')[-1], 'realness_z', v.get('realness_z'), 'rank', v['clip_rank'], v['verdict'])
PY
trap - ERR; if [ $F = 0 ]; then echo HUT_LAB_DONE; else echo HUT_LAB_DONE "with $F failed step(s)"; exit 1; fi
