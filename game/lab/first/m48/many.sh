#!/bin/bash
# many.sh SKILL SEED part part ... : up to three parts at once, results in /tmp/o48_PART_SKILL_SEED.txt
sk=$1; sd=$2; shift 2
for p in "$@"; do ONE=${ONE-1} SAY=1 TRACE=$TRACE MS=${MS:-45000} timeout ${LIM:-115} node $(dirname $0)/play.cjs $sk $sd p_48_$p > /tmp/o48_${p}_${sk}_$sd.txt 2>&1 & done; wait
for p in "$@"; do echo "== $p"; tail -${N:-5} /tmp/o48_${p}_${sk}_$sd.txt | cut -c1-${C:-700}; done
