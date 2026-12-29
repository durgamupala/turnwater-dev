#!/bin/bash
# bash make.sh <piece> [rays]: build, light, pack and squeeze one place piece (lane, yard, workshop, bridge ...) into game/public/inch. Needs the photos and tools named in walkstreet/README.md and WORK/mean.json (walkstreet/layers.py)
set -e; cd "$(dirname "$0")"; W=../walkstreet; OUT=../../../game/public/inch; mkdir -p $OUT; n=inch_$1
[ -n "$KEEP" ] || python3 $1.py; [ -n "$BAKED" ] || python3 bake.py $n ${2:-32}
python3 $W/pack.py $n $OUT; python3 $W/lamps.py $OUT $n; MESHOPT=$(cd ../../../game && pwd)/index.html node $W/squeeze.mjs $OUT/$n.glb; ls -la $OUT/$n*
