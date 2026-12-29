#!/bin/bash
# Builds the public copy twice (T: feedback to the stand-in, R: the real one) and runs the whole gate on it: bash run.sh WORKDIR [PER_SCENE.json]
# Every scene in PER_SCENE.json is played to its end by its robot, three at a time. Seven scenes: about 4 minutes on 4 cores
set -e; PER=$(realpath "${2:-$(dirname "$0")/per_scene.json}"); W=$(realpath -m "$1"); cd "$(dirname "$0")/../.."; mkdir -p $W/g; rm -rf $W/T $W/R $W/*.txt; export NODE_PATH=$(npm root -g)
python3 lab/launch/build.py $W/T $PER --feedback http://127.0.0.1:5410/_tell | head -1; python3 lab/launch/build.py $W/R $PER --feedback "$(cat lab/launch/feedback_server/address.txt)" | cut -c1-400
P=(); for k in 0:T 1:R 2:R; do node lab/launch/serve.cjs $W/${k#*:} 541${k%:*} & P+=($!); done; trap 'kill ${P[@]}' EXIT; sleep 1; set +e
g() { timeout ${4:-280} node lab/launch/gate.cjs $1 http://127.0.0.1:$2/inch/ $W/g $3 > $W/$1$3.txt 2>&1 || echo "NOT PASSED $1 $3" >> $W/$1$3.txt; }; export -f g; export W
(echo "words 5410"; echo "again 5412"; echo "first 5411"; echo "fell 5410 ; g storm 5410"; python3 -c "import json;[print('all 5411',s) for s in json.load(open('$PER'))['_order']]") > $W/jobs; N=$(($(wc -l < $W/jobs) + 1))
xargs -P 3 -I{} bash -c 'g {}' < $W/jobs
grep -h "" $W/*.txt | grep -v "feedback $\|front $" | grep -v "^PASSED\|no errors $"; echo; [ $(grep -l "^PASSED" $W/*.txt | wc -l) = $N ] && ! grep -q "NOT PASSED\|^FAIL" $W/*.txt && echo "WHOLE GATE PASSED ($N of $N)" || echo "GATE NOT PASSED: $(grep -l "^PASSED" $W/*.txt | wc -l) of $N"
