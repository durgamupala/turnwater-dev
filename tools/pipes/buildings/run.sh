#!/bin/bash
# Buildings pipeline (era I roundhouse) on the pod: build N seeds -> usability gate (qa/usable.py) -> exterior shot
# -> photo bar vs real reconstructed roundhouses -> final/ (only seeds that pass usability)
#   bash run.sh RESULTS_DIR [N_SEEDS]
export REF_SOURCE=${REF_SOURCE:-commons}   # 13 Dec: Commons with the turnwater.app contact (owner OK) for text alternatives, Open Images for oi:/oil: ones
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; N=${2:-3}
B=$W/blender/blender; mkdir -p $R/final $R/shots; export B BLENDER_CMD=$B
[ -x "$B" ] || { echo "NO_BLENDER $B - nothing built"; exit 3; }
$B -b --python-expr "import sys; sys.path.insert(0, '$Q'); import cycles_gpu; cycles_gpu.use_gpu()" 2>/dev/null | grep '^CYCLES_DEVICE' | tee /dev/stderr | grep -qv 'CYCLES_DEVICE CPU' || [ "${ALLOW_CPU:-0}" = 1 ] || { echo "NO_GPU: Cycles would render on CPU (12 Dec: hours at 0% GPU) - set ALLOW_CPU=1 to force"; exit 5; }
# shared weathering layer (common/weathering.py via weather.py: wear on doors, posts, joinery, chimneys, hearths);
# WEATHER_LAYER=0 skips it. The gates below judge the weathered glb.
wx() { [ "${WEATHER_LAYER:-1}" = 1 ] || return 0; rm -f ${1%.glb}_wx.glb; $B -b -P $P/weather.py -- $1 ${1%.glb}_wx.glb > ${1%.glb}_wx.log 2>&1 || true
  if grep -q '^WEATHER_DONE' ${1%.glb}_wx.log && [ -s ${1%.glb}_wx.glb ]; then mv ${1%.glb}_wx.glb $1; mv ${1%.glb}_wx.glb.weather.json ${1%.glb}.weather.json 2>/dev/null || true; grep '^WEATHER_DONE' ${1%.glb}_wx.log | cut -c1-160; else echo "WEATHER FAIL $1 (unweathered glb kept)"; fi; }
for s in $(seq 1 $N); do
  $B -b -P $P/hut.py -- $R/hut_$s.glb $R/tex $s 6.$((s+3)) > $R/hut_$s.log 2>&1 || { echo "HUT FAIL $s"; continue; }
  wx $R/hut_$s.glb
  python3 $Q/low_spec.py $R/hut_$s.glb
  $B -b -P $Q/usable.py -- $R/hut_$s.glb $R/hut_$s.usable.json $R/hut_${s}_map.png > $R/hut_${s}_usable.log 2>&1 || true
  grep '^USABLE' $R/hut_${s}_usable.log || true
  env ${HUT_FIELD:-FIELD_GRASS=grass_medium_01,grass_medium_02 FIELD_EDGE=3500 FIELD_GRASS_N=${HUT_GRASS_N:-1500} FIELD_DRY=${HUT_DRY:-0.6}} FRONT_TURN=${HUT_TURN:-3} BACKPLATE=${HUT_BP:-epping_forest_01} GROUND=leafy_grass UPMASK=1 $B -b -P $Q/prop_shot.py -- $R/hut_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/hut_${s}_field.png late_afternoon 720 > $R/shots/hut_${s}_field.log 2>&1 || true
done
# longhouses (door in the east gable; seeds vary length/width), hide tents (door flap on a slanted pole) and rock
# shelter camps (cliff overhang closed by a wattle windbreak; seeds vary the mouth width)
for s in $(seq 1 $N); do
  for k in long tent rock; do
    if [ $k = long ]; then $B -b -P $P/longhouse.py -- $R/long_$s.glb $R/tex $s $((12 + 3 * s)) 6.$((s + 1)) > $R/long_$s.log 2>&1 || { echo "LONG FAIL $s"; continue; }
    elif [ $k = rock ]; then $B -b -P $P/rock_shelter.py -- $R/rock_$s.glb $R/tex $s $(python3 -c "print('%.1f' % (7.6 + 0.6 * $s))") > $R/rock_$s.log 2>&1 || { echo "ROCK FAIL $s"; continue; }
    else $B -b -P $P/tent.py -- $R/tent_$s.glb $R/tex $s $(python3 -c "print(2.6 + 0.4 * $s)") > $R/tent_$s.log 2>&1 || { echo "TENT FAIL $s"; continue; }; fi
    wx $R/${k}_$s.glb
    python3 $Q/low_spec.py $R/${k}_$s.glb
    $B -b -P $Q/usable.py -- $R/${k}_$s.glb $R/${k}_$s.usable.json $R/${k}_${s}_map.png > $R/${k}_${s}_usable.log 2>&1 || true
    grep '^USABLE' $R/${k}_${s}_usable.log || true
    env ${BLD_BP:+BACKPLATE=$BLD_BP} GROUND=leafy_grass UPMASK=1 $B -b -P $Q/prop_shot.py -- $R/${k}_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/${k}_${s}_field.png late_afternoon 720 > $R/shots/${k}_${s}_field.log 2>&1 || true
  done
done
P_DIR=$P python3 - $R $N > $R/photo_items.json <<'PY'
import json, sys, os
R, N = sys.argv[1], int(sys.argv[2])
# our shots are outside views: 9 of 29 roundhouse refs were interiors (11 Dec), which dragged the centroid to dark rooms
X = {'not': ['the dark inside of a hut or house', 'a scale model', 'a standing stone'], 'not_title': ['interior', 'inside', 'sleeping area', 'modell', 'model ', '.png']}
SUBJ = json.load(open(os.environ['P_DIR'] + '/refs/subjects.json'))
def chk(rid): return dict(SUBJ[rid], ref_id=rid)   # 17 Dec: eye-checked ref sets (qa/ref_checks.json)
print(json.dumps([{'id': 'roundhouse_%d' % s, 'query': 'iron age roundhouse | oil:Hut | oil:Thatching', 'n': 30, **X, **chk('ext_era1_hut'),
  'renders': ['%s/shots/hut_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/hut_%d_field.png' % (R, s))]
  + [{'id': 'longhouse_%d' % s, 'query': 'reconstructed neolithic longhouse | oil:Hut | oil:Thatching | oil:Log cabin', 'n': 30, **X, **chk('ext_era1_longhouse'),
  'renders': ['%s/shots/long_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/long_%d_field.png' % (R, s))]
  + [{'id': 'hide_tent_%d' % s, 'query': 'skin tent | hide tent | lavvu | reindeer skin tent | oi:Tent | oil:Yurt', 'n': 30, **X,
  'renders': ['%s/shots/tent_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/tent_%d_field.png' % (R, s))]
  + [{'id': 'rock_shelter_camp_%d' % s, 'query': 'prehistoric rock shelter | abri sous roche | rock overhang shelter | rock shelter camp | oil:Cave', 'n': 30, **X,
  'renders': ['%s/shots/rock_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/rock_%d_field.png' % (R, s))]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
# owner 11 Dec ("good check for all"): the building's own colour vs real photos, and sunlit tops (roof) vs its sides
python3 -c "import json,os;print(json.dumps([dict(id=i['id'],query=i['query'],n=30,renders=i['renders'],tops=i['renders'],glbs=['$R/%s.glb' % os.path.basename(i['renders'][0]).replace('_field.png','')]) for i in json.load(open('$R/photo_items.json'))]))" > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
grep -h '^COLOUR' $R/colour.log || true
python3 $Q/paste_gate.py $R/shots/*_field.png --json $R/photo/paste.json | cut -c1-260 || true
# ONE checklist (tools/pipes/ITEM_CHECKLIST.md): uses/contents in root tw, every gate per building -> verdict, use_gate last
mkdir -p $R/verdict
python3 $Q/patches.py $R/tex/*_d.jpg > $R/patches.log 2>&1 || true
python3 - "$R" "$Q" <<'EOF'
import json, sys, os, glob, subprocess
R, Q = sys.argv[1], sys.argv[2]; sys.path.insert(0, Q); import tw_meta
def J(p):
  try: return json.load(open(p))
  except Exception: return None
ph = J(R + '/photo/photo_ref.json') or {}; co = J(R + '/photo/colour.json') or {}; pa = {os.path.basename(r['render']): r for r in (J(R + '/photo/paste.json') or [])}
pl = open(R + '/patches.log').read() if os.path.exists(R + '/patches.log') else ''
patches = 'PASS' if 'PATCHES' in pl and ' FIX' not in pl else ('FAIL' if 'PATCHES' in pl else None)
META = {'hut': {'type': 'building', 'uses': ['open', 'enter', 'sit', 'lie', 'cook'], 'contents': [{'id': 'hearth', 'kind': 'tool', 'name': 'hearth', 'uses': ['cook']}, {'id': 'bed', 'kind': 'tool', 'name': 'fleece bed', 'uses': ['lie', 'sit']}]},
        'long': {'type': 'building', 'uses': ['open', 'enter', 'sit', 'lie', 'cook'], 'contents': [{'id': 'hearth', 'kind': 'tool', 'name': 'hearth', 'uses': ['cook']}, {'id': 'bed', 'kind': 'tool', 'name': 'fleece bed', 'uses': ['lie', 'sit']}]},
        'tent': {'type': 'building', 'uses': ['open', 'enter', 'lie'], 'contents': [{'id': 'bed', 'kind': 'tool', 'name': 'hide bedding', 'uses': ['lie', 'sit']}]},
        'rock': {'type': 'building', 'uses': ['open', 'enter', 'sit', 'lie', 'cook', 'store'], 'contents': [{'id': 'hearth', 'kind': 'tool', 'name': 'hearth', 'uses': ['cook']}, {'id': 'bed', 'kind': 'tool', 'name': 'bracken bed under hides', 'uses': ['lie', 'sit']}, {'id': 'store', 'kind': 'container', 'name': 'water skins and a stone-lidded cache', 'uses': ['store']}]}}
NAME = {'hut': 'roundhouse', 'long': 'longhouse', 'tent': 'hide_tent', 'rock': 'rock_shelter_camp'}
for g in sorted(glob.glob(R + '/*_[0-9].glb')):
  k, s = os.path.basename(g)[:-4].rsplit('_', 1); i = '%s_%s' % (NAME.get(k, k), s)
  tw_meta.write(g, META.get(k, {'type': 'building'}))
  v = {}; f = '%s_%s_field.png' % (k, s)
  fr = [r for r in (ph.get(i) or {}).get('renders', []) if r['render'].endswith('/' + f)]; v['photo'] = fr[0].get('verdict') if fr else None
  c = co.get(i) or {}; rs = c.get('renders', []); v['colour'] = 'PASS' if rs and all(r.get('verdict') == 'PASS' for r in rs) else ('FAIL' if rs else None)
  tp = c.get('tops', []); v['top'] = 'PASS' if tp and all(t.get('verdict') in ('PASS', 'NO_TOPS') for t in tp) else ('FAIL' if tp else None)
  sh = c.get('sheen', []); v['sheen'] = 'PASS' if sh and all(x.get('verdict') == 'PASS' for x in sh) else ('FAIL' if sh else None)
  pr = pa.get(f); v['paste'] = pr.get('verdict') if pr else None
  v['patches'] = patches
  u = J('%s/%s_%s.usable.json' % (R, k, s)); v['use'] = u.get('verdict') if isinstance(u, dict) else None
  wj = '%s/verdict/%s.world.json' % (R, i); subprocess.run([os.environ.get('B', 'blender'), '-b', '-P', Q + '/world_rules.py', '--', wj, g, 'building'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # real-world rules (owner 11 Dec)
  wr = J(wj); v['world'] = wr.get('verdict') if isinstance(wr, dict) else None
  json.dump(v, open('%s/verdict/%s.json' % (R, i), 'w'), indent=1)
  subprocess.run(['python3', Q + '/use_gate.py', g, '--type', 'building', '--verdict', '%s/verdict/%s.json' % (R, i), '--json', '%s/verdict/%s.use_gate.json' % (R, i)])
EOF
# white-patch / gloss / metal audit on every building's materials (qa/blotch_audit.py); final needs usable + audit
for s in $(seq 1 $N); do for k in hut long tent rock; do [ -f $R/${k}_$s.glb ] || continue
  $B -b -P $Q/blotch_audit.py -- $R/${k}_$s.audit.json $R/${k}_$s.glb 2>&1 | grep -E '^AUDIT|FAIL' | cut -c1-240 | sed "s/^/${k}_$s /" || true
  ok=$(python3 -c "import json;print(int(all(x.get('ok',True) for x in json.load(open('$R/${k}_$s.audit.json')))))" 2>/dev/null || echo 0)
  grep -q '"verdict": "PASS"' $R/${k}_$s.usable.json 2>/dev/null && [ "$ok" = 1 ] && cp $R/${k}_$s.glb $R/final/ || true
done; done
# game copies keep the door + use nodes (pack.py checks every node with extras survives; props lod.py joined them, 12 Dec)
[ -x /workspace/gt/node_modules/.bin/gltf-transform ] && export GT="${GT:-/workspace/node/bin/node /workspace/gt/node_modules/.bin/gltf-transform}"
mkdir -p $R/final/pack; for g in $R/final/*.glb; do [ -f "$g" ] && python3 $P/pack.py $g $R/final/pack/$(basename $g) | cut -c1-240 || true; done
echo BUILDINGS_DONE
