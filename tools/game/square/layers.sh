W=${W:-1240}; H=${H:-1880}; SPP=${SPP:-40}; O=${O:-L}; mkdir -p $O
one(){ n=$1; [ -n "$ONLY" ] && ! [[ " $ONLY " == *" $n "* ]] && return; st=$2; shift 2; python3 scene.py out=$O/$n state=$st w=$W h=$H spp=$SPP lights=eve,dawn "$@" 2>&1 | grep -E "Error|line [0-9]"; echo "$n $(date +%T)"; }
