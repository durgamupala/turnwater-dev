cd /tmp/checks; export NODE_PATH=$(npm root -g)
for a in "$@"; do IFS=: read s f t <<< "$a"; d=/tmp/pd/L_$s; rm -rf $d; mkdir -p $d; timeout 170 node check_win.cjs page "http://127.0.0.1:5231/inch.html?try&more" contact --scenes $s --from $f --to $t --out $d > $d/log 2>&1 & done; wait
for a in "$@"; do s=${a%%:*}; echo "-- $s"; grep "FAULT\|fine" /tmp/pd/L_$s/log | cut -c1-140 | head -${N:-12}; done
