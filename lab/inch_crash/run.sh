#!/bin/bash
# The chain in short pieces at the same time, only the lines that count: bash run.sh URL [before each: GC=1 = what is really still held, without waste not yet cleared away]
D=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d); for c in ${PARTS:-S1,S2 S3,S4 S5,S6,S7}; do timeout ${SEC:-115} node $D/chain.cjs "$1" $c > $T/$c 2>&1 & done; wait; cat $T/* | grep -E "highest|after|SAYS|ERR|STOPPED|asked" | sort -s -k1,1 | uniq -c | cut -c1-190
