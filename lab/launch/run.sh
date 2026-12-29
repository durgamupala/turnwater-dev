#!/bin/bash
# Builds the public copy twice (T: feedback to the stand-in, R: the real one) and runs the whole gate on it: bash run.sh WORKDIR. About 4 minutes on 4 cores
set -e; cd "$(dirname "$0")/../.."; W=$1; mkdir -p $W/g; rm -rf $W/T $W/R $W/*.txt; export NODE_PATH=$(npm root -g)
python3 lab/launch/build.py $W/T lab/launch/per_scene.json --feedback http://127.0.0.1:5410/_tell | head -1; python3 lab/launch/build.py $W/R lab/launch/per_scene.json --feedback "$(cat lab/launch/feedback_server/address.txt)" | head -1
P=(); for k in 0:T 1:R 2:R; do node lab/launch/serve.cjs $W/${k#*:} 541${k%:*} & P+=($!); done; trap 'kill ${P[@]}' EXIT; sleep 1; set +e
g() { timeout 280 node lab/launch/gate.cjs $1 http://127.0.0.1:$2/inch/ $W/g $3 > $W/$1$3.txt 2>&1 || echo "NOT PASSED $1 $3" >> $W/$1$3.txt; }
(g words 5410; g fell 5410; g storm 5410) & L1=$!; (g all 5411 S1,S2; g all 5411 S7; g again 5412) & L2=$!; (g all 5411 S3,S4; g all 5411 S5,S6; g first 5411) & L3=$!; wait $L1 $L2 $L3
grep -h "" $W/*.txt | grep -v "feedback $\|front $"; echo; [ $(grep -l "^PASSED" $W/*.txt | wc -l) = 9 ] && ! grep -q "NOT PASSED\|^FAIL" $W/*.txt && echo "WHOLE GATE PASSED" || echo "GATE NOT PASSED"
