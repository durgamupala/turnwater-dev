#!/bin/bash
# Same SEED, same build (batch 3, 15 Dec): run one assemble.py recipe N times in separate processes and compare the
# ASSEMBLE_HASH each prints (sha1 of every exported mesh's vertices at 0.01 mm). Exit 1 if any build differs.
#   bash repeat.sh RECIPE ID SEED [N=3] [OUT=/tmp/repeat_ID]
#   BLENDER=/path/blender (default blender) or BPY_PYTHON=/tmp/bpyenv/bin/python (pip bpy, no Blender install);
#   ASSEMBLE_OFFLINE=1 for CPU boxes without Poly Haven (stand-in scans/textures, still a fair repeat test)
#   ASSEMBLE=other_copy.py to test a variant (it must sit in props/: it reads ../common and ../qa)
P=$(cd "$(dirname "$0")" && pwd); A=${ASSEMBLE:-$P/assemble.py}; REC=$1; ID=$2; S=$3; N=${4:-3}; O=${5:-/tmp/repeat_$ID}
[ -n "$REC" ] && [ -n "$ID" ] && [ -n "$S" ] || { echo "usage: repeat.sh RECIPE ID SEED [N] [OUT]"; exit 2; }
rm -rf "$O"; mkdir -p "$O"
for i in $(seq 1 "$N"); do
  { if [ -n "$BPY_PYTHON" ]; then (cd "$O" && "$BPY_PYTHON" "$A" -- "$REC" "$ID" "$O/r$i" "$S" "$O/cache$i" > "$O/r$i.log" 2>&1)
  else (cd "$O" && "${BLENDER:-blender}" -b -P "$A" -- "$REC" "$ID" "$O/r$i" "$S" "$O/cache$i" > "$O/r$i.log" 2>&1); fi; } 2>/dev/null &
done
wait   # pip bpy can segfault on exit after a finished build: judge by the log, not the exit code
H=$(for i in $(seq 1 "$N"); do grep -h '^ASSEMBLE_HASH' "$O/r$i.log" | awk '{print $4}'; done)
G=$(echo "$H" | grep -c .); U=$(echo "$H" | sort -u | grep -c .)
echo "REPEAT $ID seed $S: $G/$N builds, $U distinct hash(es): $(echo $H)"
[ "$G" = "$N" ] && [ "$U" = 1 ] && { echo "REPEAT PASS $ID"; exit 0; }
for i in $(seq 1 "$N"); do grep -q '^ASSEMBLE_HASH' "$O/r$i.log" || { echo "build $i failed:"; grep -A4 Traceback "$O/r$i.log" | tail -n 5; }; done
echo "REPEAT FAIL $ID"; exit 1
