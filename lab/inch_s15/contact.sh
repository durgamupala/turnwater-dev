export NODE_PATH=$(npm root -g); cd /tmp/checks
r(){ for s in "$@"; do timeout 1000 node check.cjs page "http://127.0.0.1:5302/inch.html?try&more" contact --scenes $s --out /tmp/chk/$s > /tmp/chk/$s.txt 2>&1; echo "exit $?" >> /tmp/chk/$s.txt; done; }
rm -f /tmp/chk/done; r S16 S20 S18 & r S15 S19 & wait; echo done > /tmp/chk/done
