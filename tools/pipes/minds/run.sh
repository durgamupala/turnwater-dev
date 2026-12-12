#!/bin/bash
# minds pipeline, one pass: World Clock inventions (or hand designs) -> physics gate -> 3D -> shared gates.
#   tools/pipes/minds/run.sh WORLD.json|DESIGN_DIR OUT_DIR
# Env: BLENDER (default: blender; or a python with the bpy module), PREVIEW=1 for a quick CPU look per item,
#      ALL=1 to take every invention (default: thinking machines, signals, networks, records, optics, wire).
# Per item in OUT_DIR/<id>/: design.json, gate.json (physics), <id>.glb, preview.png, verdict.json (shared gates so far).
# Field shots, real-photo material bar and colour/paste gates run on the shared pod (queue line `minds-...`).
set -u
H=$(cd "$(dirname "$0")" && pwd); Q=$H/../qa; IN=$1; OUT=$2; mkdir -p $OUT/designs
BL=${BLENDER:-$([ -x /workspace/blender/blender ] && echo /workspace/blender/blender || echo blender)}
# the pod's Blender ships its own python without Pillow (minds7a on p48, 12 Dec: every build stopped at 'No module named PIL')
BP=$(ls -d /workspace/blender/*/python/bin/python3* 2>/dev/null | head -1)
if [ -n "$BP" ] && ! $BP -c 'import PIL' 2>/dev/null; then $BP -m ensurepip -q 2>/dev/null; $BP -m pip install -q pillow numpy; fi
for s in $H/*.py; do python3 -m py_compile $s || { echo "PY_COMPILE_FAIL $s"; exit 1; }; done
if [ -f "$IN" ]; then python3 $H/from_engine.py $IN $OUT/designs ${ALL:+--all}; else cp $IN/*.json $OUT/designs/; fi
pass=0; fail=0
for f in $OUT/designs/*.json; do
  id=$(basename $f .json); case $id in *thinking_machine) continue;; esac
  d=$OUT/$id; mkdir -p $d; cp $f $d/design.json
  python3 $H/physics_gate.py $d/design.json --json $d/gate.json | tee $d/gate.log
  if ! grep -q '"verdict": "PASS"' $d/gate.json; then fail=$((fail+1)); continue; fi
  if [[ "$BL" == *python* ]]; then RUN="$BL $H/build.py"; else RUN="$BL -b -P $H/build.py --"; fi
  $RUN $d/design.json $d/$id.glb --gate $d/gate.json ${PREVIEW:+--preview $d/preview.png} > $d/build.log 2>&1
  grep -q BUILD_OK $d/build.log || { echo "BUILD_FAIL $id $(grep -m1 -i 'error\|fail' $d/build.log)"; fail=$((fail+1)); continue; }
  python3 $Q/glb_fix.py $d/$id.glb $d/$id.glb > $d/glb_fix.log 2>&1   # shared material-word repairs (qa/material_words.json)
  # real-world rules (qa/world_rules.py): nothing inside anything, rests on the ground, stable; vessels also hold water
  WK=item; grep -q '"holds_L"' $d/design.json && WK=container
  if [[ "$BL" == *python* ]]; then WB=$H/bpy_blender.sh; else WB=$BL; fi
  BLENDER_CMD=$WB BPY_PYTHON=$BL $WB -b -P $Q/world_rules.py -- $d/world.json $d/$id.glb $WK > $d/world.log 2>&1
  grep '^WORLD_RULES' $d/world.log || echo "WORLD_RULES ERROR $id"
  python3 - $d $id $Q <<'PY'
import sys, os, json, glob
d, i, q = sys.argv[1:4]; sys.path.insert(0, q); sys.path.insert(0, os.path.dirname(q.rstrip('/')) + '/minds')
import colour_gate as cg, patches as pt, use_gate as ug, albedo_gate as ag, glb_audit as ga
g = os.path.join(d, i + '.glb')
sh = cg.sheen_check(g) if hasattr(cg, 'sheen_check') else None
texs = glob.glob(os.path.join(d, 'tex', '*_d.png')); worst = max([pt.measure_file(t)[1] for t in texs] or [0.0])
v = {'physics': json.load(open(os.path.join(d, 'gate.json')))['verdict'],
     'sheen': (sh or {}).get('verdict') if isinstance(sh, dict) else ('PASS' if sh in (True, 'PASS') else sh),
     'patches': 'PASS' if worst <= pt.PATCH_MAX else 'FAIL', 'use': json.load(open(os.path.join(d, 'gate.json')))['verdict'],
     'photo': None, 'colour': None, 'top': None, 'paste': None}
wj = os.path.join(d, 'world.json'); v['world'] = json.load(open(wj)).get('verdict') if os.path.exists(wj) else 'ERROR'
v['albedo'], v['albedo_detail'] = ag.check(g)   # every texture as shipped (the patches gate sees only graded tex/*_d.png)
v['audit'], v['audit_detail'] = ga.audit(g)       # the shared sweep (qa/glb_audit.py): spec, metal, roughness, albedo, dark bakes
r = ug.check(g, 'invention', v); ok = v['albedo'] == 'PASS' and v['audit'] == 'PASS'
v['use_gate'] = r['verdict'] if ok else 'FAIL'; v['use_gate_fails'] = r['fails'] + [k for k in ('albedo', 'audit') if v[k] != 'PASS']
json.dump(v, open(os.path.join(d, 'verdict.json'), 'w'), indent=1)
print('VERDICT', i, json.dumps({k: v[k] for k in ('physics', 'sheen', 'patches', 'albedo', 'audit', 'world', 'use_gate')}))
PY
  pass=$((pass+1))
done
echo "MINDS done: $pass built, $fail stopped at the physics gate or build"
