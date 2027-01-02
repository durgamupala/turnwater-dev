# allrun.sh "HOW SKILL SEED" ... two at a time
i=0; for a in "$@"; do set -- $a; PARTS59=${4:-$P59}; (HOW=$1 /tmp/r59.sh ${PARTS59:-all} $2 $3 3000 55 > /tmp/all_$2_$3.txt) & i=$((i+1)); [ $((i%2)) = 0 ] && wait; done; wait
