# go59.sh good|bad SEED parts... : two pages at most, each group of parts separate
w=$1; s=$2; shift 2; i=0; for p in "$@"; do (POS=${POS:-0} /tmp/r59.sh $p $w $s ${SEC:-500} 110 > /tmp/b_${p:5:5}_${w}_$s.txt) & i=$((i+1)); [ $((i%2)) = 0 ] && wait; done; wait; for p in "$@"; do tail -${N:-14} /tmp/b_${p:5:5}_${w}_$s.txt | cut -c1-${C:-260}; done
