#!/bin/bash
# Era II market stalls on the pod (stall.py), N seeds (widths 2.6..), wares = household items built from HH (household branch worktree)
# -> world rules -> field shot -> photo bar vs real market stalls -> colour/top/sheen -> paste ->
# patches -> blotch audit -> use_gate last -> final/ (only seeds that pass world rules and the audit) -> packed copies
#   bash run_stall.sh RESULTS_DIR [N_SEEDS]
# Modelled on run_stones.sh; 'use' = the stall's own check (headroom, counter, trader room, awning cover).
export REF_SOURCE=${REF_SOURCE:-openverse}   # 12 Dec night: Commons 429s pods for hours; Openverse fallback (photo_ref 3a80f0b)
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; N=${2:-3}
B=$W/blender/blender; mkdir -p $R/final $R/shots $R/verdict; export B BLENDER_CMD=$B
[ -x "$B" ] || { echo "NO_BLENDER $B - nothing built"; exit 3; }
$B -b --python-expr "import sys; sys.path.insert(0, '$Q'); import cycles_gpu; cycles_gpu.use_gpu()" 2>/dev/null | grep '^CYCLES_DEVICE' | tee /dev/stderr | grep -qv 'CYCLES_DEVICE CPU' || [ "${ALLOW_CPU:-0}" = 1 ] || { echo "NO_GPU: Cycles would render on CPU (12 Dec: hours at 0% GPU) - set ALLOW_CPU=1 to force"; exit 5; }
mkdir -p $R/items
if [ -n "$HH" ]; then for k in carved_bowl water_jar carved_ladle; do [ -f $R/items/${k}_bl.glb ] || $B -b -P $HH/tools/pipes/household/make.py -- $k $k $R/items 1 > $R/items/$k.log 2>&1 || true; done; fi
for s in $(seq 1 $N); do for m in stall; do
  WARES=$R/items $B -b -P $P/stall.py -- $R/${m}_$s.glb $R/tex $s $(python3 -c "print(2.2 + 0.4 * $s)") > $R/${m}_$s.log 2>&1 || true
  grep -q '^STALL_DONE' $R/${m}_$s.log || { echo "STALL FAIL $m $s (see log)"; continue; }
  grep '^STALL_CHECK' $R/${m}_$s.log | cut -c1-240
  $B -b -P $Q/world_rules.py -- $R/verdict/${m}_$s.world.json $R/${m}_$s.glb item 2>&1 | grep '^WORLD_RULES' | cut -c1-300 || true
  env GROUND=leafy_grass UPMASK=1 BACKPLATE=${STALL_BP:-cobblestone_parish_road} FRONT_TURN=${FRONT_TURN:-25} $B -b -P $Q/prop_shot.py -- $R/${m}_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/${m}_${s}_field.png late_afternoon 720 > $R/shots/${m}_${s}_field.log 2>&1 || true
done; done
python3 - $R $N > $R/photo_items.json <<'PY'
import json, sys, os
R, N = sys.argv[1], int(sys.argv[2])
X = {'not': ['a scale model', 'a drawing or diagram', 'a modern sculpture'], 'not_title': ['model', 'diagram', 'plan', '.png', 'svg']}
Q_ = {'stall': 'medieval market stall | historic market stall reenactment | wooden market stall awning'}
print(json.dumps([{'id': '%s_%d' % (m, s), 'query': Q_[m], 'n': 30, **X, 'renders': ['%s/shots/%s_%d_field.png' % (R, m, s)]}
  for m in Q_ for s in range(1, N + 1) if os.path.exists('%s/shots/%s_%d_field.png' % (R, m, s))]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
python3 -c "import json;print(json.dumps([dict(id=i['id'],query=i['query'],n=30,renders=i['renders'],tops=i['renders'],glbs=['$R/'+i['id']+'.glb']) for i in json.load(open('$R/photo_items.json'))]))" > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
grep -h '^COLOUR' $R/colour.log || true
python3 $Q/paste_gate.py $R/shots/*_field.png --json $R/photo/paste.json | cut -c1-260 || true
python3 $Q/patches.py $R/tex/*_d.jpg > $R/patches.log 2>&1 || true
python3 - "$R" "$Q" <<'EOF'
import json, sys, os, glob, subprocess
R, Q = sys.argv[1], sys.argv[2]
def J(p):
  try: return json.load(open(p))
  except Exception: return None
ph = J(R + '/photo/photo_ref.json') or {}; co = J(R + '/photo/colour.json') or {}; pa = {os.path.basename(r['render']): r for r in (J(R + '/photo/paste.json') or [])}
pl = open(R + '/patches.log').read() if os.path.exists(R + '/patches.log') else ''
patches = 'PASS' if 'PATCHES' in pl and ' FIX' not in pl else ('FAIL' if 'PATCHES' in pl else None)
for g in sorted(glob.glob(R + '/*_[0-9].glb')):
  i = os.path.basename(g)[:-4]; f = i + '_field.png'; v = {}
  fr = [r for r in (ph.get(i) or {}).get('renders', []) if r['render'].endswith('/' + f)]; v['photo'] = fr[0].get('verdict') if fr else None
  c = co.get(i) or {}; rs = c.get('renders', []); v['colour'] = 'PASS' if rs and all(r.get('verdict') == 'PASS' for r in rs) else ('FAIL' if rs else None)
  tp = c.get('tops', []); v['top'] = 'PASS' if tp and all(t.get('verdict') in ('PASS', 'NO_TOPS') for t in tp) else ('FAIL' if tp else None)
  sh = c.get('sheen', []); v['sheen'] = 'PASS' if sh and all(x.get('verdict') == 'PASS' for x in sh) else ('FAIL' if sh else None)
  pr = pa.get(f); v['paste'] = pr.get('verdict') if pr else None
  v['patches'] = patches
  wr = J('%s/verdict/%s.world.json' % (R, i)) or {}; v['world'] = wr.get('verdict')
  import struct; b_ = open(g, 'rb').read(); n_ = struct.unpack_from('<I', b_, 12)[0]; J_ = json.loads(b_[20:20 + n_])
  st_ = next((json.loads(nd['extras']['tw']).get('stall_check', {}) for nd in J_['nodes'] if 'stall_check' in nd.get('extras', {}).get('tw', '')), {}); v['use'] = st_.get('verdict')   # trade/place/sit: the stall's own check
  json.dump(v, open('%s/verdict/%s.json' % (R, i), 'w'), indent=1)
  subprocess.run(['python3', Q + '/use_gate.py', g, '--verdict', '%s/verdict/%s.json' % (R, i), '--json', '%s/verdict/%s.use_gate.json' % (R, i)])
EOF
for s in $(seq 1 $N); do for m in stall; do [ -f $R/${m}_$s.glb ] || continue
  $B -b -P $Q/blotch_audit.py -- $R/${m}_$s.audit.json $R/${m}_$s.glb 2>&1 | grep -E '^AUDIT|FAIL' | cut -c1-240 | sed "s/^/${m}_$s /" || true
  ok=$(python3 -c "import json;print(int(all(x.get('ok',True) for x in json.load(open('$R/${m}_$s.audit.json')))))" 2>/dev/null || echo 0)
  grep -q '"verdict": "PASS"' $R/verdict/${m}_$s.world.json 2>/dev/null && [ "$ok" = 1 ] && cp $R/${m}_$s.glb $R/final/ || true
done; done
[ -x /workspace/gt/node_modules/.bin/gltf-transform ] && export GT="${GT:-/workspace/node/bin/node /workspace/gt/node_modules/.bin/gltf-transform}"
mkdir -p $R/final/pack; for g in $R/final/*.glb; do [ -f "$g" ] && python3 $P/pack.py $g $R/final/pack/$(basename $g) | cut -c1-240 || true; done
echo STALL_RUN_DONE
