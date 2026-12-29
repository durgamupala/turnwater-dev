#!/bin/bash
# From the source as it lies here to a tested copy: bash fresh.sh WORKDIR [more]   (more = the whole story, else S1 to S7). Lists the files of every scene anew, builds, runs the whole gate. Whole story: about 20 minutes on 4 cores
set -e; cd "$(dirname "$0")/../.."; W=$(realpath -m "$1"); mkdir -p $W; export NODE_PATH=$(npm root -g); PORT=$((5400 + RANDOM % 9 + 40))
(cd game && exec npx vite --port $PORT --strictPort) > $W/vite.log 2>&1 & V=$!; trap 'pkill -P $V; kill $V' EXIT; sleep 5
node lab/launch/perscene.cjs "http://127.0.0.1:$PORT/inch.html?try" $W/per_scene.json $2 | grep -v " files " || { echo "a scene did not load"; exit 1; }
pkill -P $V || true; bash lab/launch/run.sh $W $W/per_scene.json
