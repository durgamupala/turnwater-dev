# Planted-fault test for the wear gates: build items with a known fault (make.py WEAR_FAULT) and check that the gate
# meant to catch it FAILS. A fault that passes = a blind spot in the gates (fix the gate, not the test).
#   BLENDER=$PWD/bpy_run.sh bash fault_test.sh OUT [body.glb]     (CPU: ~5 min per case, 2 at a time)
P=$(cd "$(dirname "$0")" && pwd); OUT=${1:-/tmp/wear_faults}; BODY=${2:-$P/bodies/ama_base_bl.glb}
MOTION=${MOTION:-$P/bodies/game_motion_fit.glb}; BL=${BLENDER:-$P/bpy_run.sh}
# item fault gate-that-must-fail. Sinking <= ~12 mm into skin the item hides (tw.hide_skin) is accepted by design: the
# body is not drawn there, the cloth shows; deeper sinks leave the skin uncovered (not hidden) and fail poke.
CASES=${CASES:-"cotton_tee:shrink:20:poke cotton_tee:hole:cover cotton_tee:onebone:poke cotton_tee:scramble:stretch denim_jeans:shrink:25:poke hide_mantle:pinsink:10:pins hide_leggings:hole:0.09:cover cotton_tee::none denim_jeans::none"}
mkdir -p $OUT; n=0
for c in $CASES; do
  id=${c%%:*}; rest=${c#*:}; gate=${rest##*:}; f=${rest%:*}; o=$OUT/${id}_${f//:/_}; mkdir -p $o
  ( WEAR_FAULT=$f SHEET=0 $BL $P/make.py -- $BODY $P/wear.json $id $o $MOTION > $o/make.log 2>&1 ) &
  n=$((n + 1)); [ $((n % 2)) = 0 ] && wait
done; wait
fail=0
for c in $CASES; do
  id=${c%%:*}; rest=${c#*:}; gate=${rest##*:}; f=${rest%:*}; o=$OUT/${id}_${f//:/_}
  line=$(grep -h '^WEAR ' $o/make.log | tail -1)
  got=$(python3 -c "import json,sys; l=sys.argv[1]; g=json.loads(l[l.index('{'):l.index('}')+1]) if '{' in l else {}; print(','.join(k for k, v in g.items() if not v) or 'none')" "$line")
  if [ "$gate" = none ]; then ok=$([ "$got" = none ] && echo OK || echo MISS); else ok=$(echo ",$got," | grep -q ",$gate," && echo OK || echo MISS); fi
  [ $ok = OK ] || fail=1
  echo "FAULT_TEST $ok $id fault=${f:-none} expect=$gate got=$got | ${line:0:160}"
done
echo "FAULT_TEST_DONE $([ $fail = 0 ] && echo PASS || echo FAIL)"
