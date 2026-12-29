# restart.sh PORTS…: closes my own studios and opens new ones, waits until ready
cd "$(dirname "$(readlink -f "$0")")"; export NODE_PATH=$(npm root -g) SPOT=${SPOT-26,-0.6,1.5708}; for p in "$@"; do k=$(pgrep -f "^node studio.cjs $p"); [ -n "$k" ] && kill -9 $k; done; sleep 1
for p in "$@"; do setsid nohup node studio.cjs $p > st/$p.log 2>&1 < /dev/null & done; for i in $(seq 60); do sleep 1.5; n=0; for p in "$@"; do grep -q ready st/$p.log && n=$((n+1)); done; [ $n = $# ] && break; done; echo up $n
