#!/bin/bash
# all three sets of rules at once, about a minute
cd "$(dirname "$0")"; T=$(mktemp -d); for r in still hands echo; do for c in 0 1 2; do echo $r $c; done; done | xargs -P "$(nproc)" -L1 sh -c 'timeout 170 node bots.mjs $0 $1 > '$T'/$0$1' ; cat $T/still* $T/hands* $T/echo*
