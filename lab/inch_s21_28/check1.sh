#!/bin/bash
# check1.sh SCENE : own built copy, then the contact check; at most two run at once
export NODE_PATH=$(npm root -g); S=$1; P=$((5300 + $(echo $S | tr -dc 0-9) % 700)); D=/tmp/built_$S
cd /home/user/turnwater-dev/game && npx vite build --config /tmp/vite21.config.mjs --outDir $D --emptyOutDir >/dev/null 2>&1 || { echo build failed; exit 1; }
node /tmp/serveN.cjs $D $P >/dev/null 2>&1 & W=$!; trap "kill $W" EXIT
exec 8>/tmp/slot1 9>/tmp/slot2; until flock -n 8 || flock -n 9; do sleep 1; done
mkdir -p /tmp/f/$S; cd /tmp/checks; timeout 420 node check.cjs page "http://127.0.0.1:$P/inch.html?try&more" contact --scenes $S --out /tmp/f/$S 2>&1 | cut -c1-200 | tee /tmp/f/$S.txt
