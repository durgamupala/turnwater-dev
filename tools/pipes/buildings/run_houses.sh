#!/bin/bash
# Enterable buildings, every era (plan.py -> house.py): build -> building_gate (walk every storey, stairs, door swings,
# daylight, headroom, item slots) -> outside field shot (qa/prop_shot.py, eye height, doors open) + interior shots
# (interior_shot.py, daylight through the building's own windows) -> photo bar vs real photos of the same kind of
# building, outside and inside (qa/photo_ref.py) -> colour/top/sheen (colour_gate), paste_gate, patches, blotch audit ->
# verdict -> use_gate (ITEM_CHECKLIST.md). final/ holds only buildings whose use_gate passes.
#   bash run_houses.sh RESULTS_DIR "ID ID ..." [SEEDS]
# env: TEXRES (default 2k), BLD_BP (backplate HDRI for outside shots), IN_ROOMS (interiors per building, default 2), WORKS + WORKS_MAP (works-thread machines as items: kind=id,...), DEV (devices branch checkout for DEV_KINDS)
export REF_SOURCE=${REF_SOURCE:-commons}   # 13 Dec: Commons with the turnwater.app contact (owner OK) for text alternatives, Open Images for oi:/oil: ones
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; IDS=${2:-"e2_stone_cottage e3_timber_shophouse e4_brick_terrace e5_family_house e6_apartment_block"}; N=${3:-1}
B=${BLENDER:-$W/blender/blender}; mkdir -p $R/final $R/shots $R/verdict; export B BLENDER_CMD=$B
[ -x "$B" ] || { echo "NO_BLENDER $B (pod setup not finished?) - nothing built"; exit 3; }   # bld15 on p42 ran before setup installed Blender and reported rc=0 (12 Dec)
$B -b --python-expr "import sys; sys.path.insert(0, '$Q'); import cycles_gpu; cycles_gpu.use_gpu()" 2>/dev/null | grep '^CYCLES_DEVICE' | tee /dev/stderr | grep -qv 'CYCLES_DEVICE CPU' || [ "${ALLOW_CPU:-0}" = 1 ] || { echo "NO_GPU: Cycles would render on CPU (12 Dec: hours at 0% GPU) - set ALLOW_CPU=1 to force"; exit 5; }
export TEXRES=${TEXRES:-2k}
# shared weathering layer (common/weathering.py via weather.py: wear on doors, posts, joinery, chimneys, hearths);
# WEATHER_LAYER=0 skips it. The gates below judge the weathered glb.
wx() { [ "${WEATHER_LAYER:-1}" = 1 ] || return 0; rm -f ${1%.glb}_wx.glb; $B -b -P $P/weather.py -- $1 ${1%.glb}_wx.glb > ${1%.glb}_wx.log 2>&1 || true
  if grep -q '^WEATHER_DONE' ${1%.glb}_wx.log && [ -s ${1%.glb}_wx.glb ]; then mv ${1%.glb}_wx.glb $1; mv ${1%.glb}_wx.glb.weather.json ${1%.glb}.weather.json 2>/dev/null || true; grep '^WEATHER_DONE' ${1%.glb}_wx.log | cut -c1-160; else echo "WEATHER FAIL $1 (unweathered glb kept)"; fi; }
IT=${ITEMS_DIR:-$R/items}; todo=""   # 17 Dec: pods share one furniture cache across jobs (ITEMS_DIR) so one-type lines fit the 1 h cap
for id in $IDS; do for s in $(seq 1 $N); do
  g=$R/${id}_$s.glb
  $B -b -P $P/house.py -- $P/buildings.json $id $g $R/tex $s > $R/${id}_$s.log 2>&1 || { echo "HOUSE FAIL $id $s"; tail -3 $R/${id}_$s.log; continue; }
  grep HOUSE_DONE $R/${id}_$s.log | cut -c1-200
  wx $g
  $B -b -P $Q/building_gate.py -- $g $R/${id}_$s.gate.json $R/${id}_${s}_map > $R/${id}_${s}_gate.log 2>&1 || true
  grep '^BUILDING_GATE' $R/${id}_${s}_gate.log | sed "s/^/$id $s /" || true
  bp=${BLD_BP:-$(python3 -c "import json;print(next(b for b in json.load(open('$P/buildings.json'))['buildings'] if b['id']=='$id').get('photo',{}).get('backplate','epping_forest_01'))")}
  pe=$(python3 -c "import json;print(next(b for b in json.load(open('$P/buildings.json'))['buildings'] if b['id']=='$id').get('photo',{}).get('env',''))")   # per-type shot settings (lawn ground patch for gardens)
  row=$(python3 -c "import json;print(next(b for b in json.load(open('$P/buildings.json'))['buildings'] if b['id']=='$id').get('photo',{}).get('row',''))")
  if [ -n "$row" ]; then   # 16 Dec: row-built types are photographed in their row on a street (every checked terrace ref is); photo scene only
    $B -b -P $P/street.py -- $g $R/${id}_${s}_street.glb $R/tex $row > $R/${id}_${s}_street.log 2>&1 || true
    grep -q STREET_DONE $R/${id}_${s}_street.log && env SINK=${HOUSE_SINK:-0.255} $pe BACKPLATE=$bp METER=${HOUSE_METER:-0.55} GROUND=leafy_grass UPMASK=1 FRONT_TURN=40 FILL=0.45 $B -b -P $Q/prop_shot.py -- $R/${id}_${s}_street.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/${id}_${s}_street.png late_afternoon 960 > $R/shots/${id}_${s}_street.log 2>&1 || true
    rm -f $R/${id}_${s}_street.glb
  fi
  env SINK=${HOUSE_SINK:-0.255} $pe BACKPLATE=$bp METER=${HOUSE_METER:-0.55} GROUND=leafy_grass UPMASK=1 FRONT_TURN=${FRONT_TURN:-25} $B -b -P $Q/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $R/shots/${id}_${s}_field.png late_afternoon 960 > $R/shots/${id}_${s}_field.log 2>&1 || true
  gi=$g
  if [ -n "$HH" ]; then   # furnish with household-pipeline items (built on CPU from the household branch, cached per kind)
    mkdir -p $IT
    for k in $(python3 -c "import json;print(' '.join(sorted({s['kind'] for s in json.load(open('$R/${id}_$s.plan.json'))['slots']})))"); do
      for wm in ${WORKS_MAP//,/ }; do [ "${wm%%=*}" = "$k" ] && [ -f "$WORKS/${wm#*=}_bl.glb" ] && cp "$WORKS/${wm#*=}_bl.glb" $IT/${k}_bl.glb || true; done   # works-thread machines (forge, kick wheel, press): WORKS dir of unoptimised *_bl.glb, WORKS_MAP kind=id,...
      case " ${DEV_KINDS:-ink_brayer patient_monitor departures_board desktop_computer launch_console} " in *" $k "*) [ -n "$DEV" ] && [ ! -f $IT/${k}_bl.glb ] && { $B -b -P $DEV/tools/pipes/devices/make.py -- $k $k $IT 1 > $IT/$k.log 2>&1 || true; } ;; esac   # devices-thread items (DEV = devices branch checkout)
      [ -f $IT/${k}_bl.glb ] || [ -f $IT/$k.skip ] || { rec=$k; for rm in ${RECIPE_MAP:-hearth=fire_ring}; do [ "${rm%%=*}" = "$k" ] && rec=${rm#*=}; done; todo="$todo $rec:$k"; }   # set -e: the last command of an || list is NOT exempt; an unknown recipe (under_stair_store) killed bld17
    done
    # 18 Dec: household builds (weather bake ~3 min each) ran one by one = most of a 1.5 h pod job; build ITEM_JOBS at once
    for rk in $todo; do echo $rk; done | xargs -r -P ${ITEM_JOBS:-4} -I{} bash -c 'rk={}; rec=${rk%%:*}; k=${rk#*:}; LABELS=$0/lbl $1 -b -P $2/tools/pipes/household/make.py -- $rec $k $0 1 > $0/$k.log 2>&1; [ -f $0/${k}_bl.glb ] || touch $0/$k.skip' $IT "$B" $HH || true
    todo=""
    $B -b -P $P/furnish.py -- $g $IT $R/${id}_${s}_furnished.glb > $R/${id}_${s}_furnish.log 2>&1 && gi=$R/${id}_${s}_furnished.glb
    grep '^FURNISH' $R/${id}_${s}_furnish.log | sed "s/^/$id $s /" || true
  fi
  VIEWS=${IN_VIEWS:-3} ROOMS=${IN_ROOMS:-2} $B -b -P $P/interior_shot.py -- $gi $R/shots/${id}_${s}_in 960 > $R/shots/${id}_${s}_in.log 2>&1 || true
  grep '^INTERIOR_SHOT' $R/shots/${id}_${s}_in.log | cut -c1-200 || true
  if [ -n "$HH" ] && [ "$gi" != "$g" ] && [ "${IN_CONTROL:-1}" != 0 ] && [ -f $R/shots/${id}_${s}_in_interiors.json ]; then   # fair bar: the same rooms with real-scan furniture (Poly Haven CC0), same camera
    $B -b -P $P/control_swap.py -- $gi $R/${id}_${s}_ctrl.glb $HH/tools/pipes/household/household.json $R/ph_models > $R/${id}_${s}_ctrl.log 2>&1 || true
    grep '^CONTROL_SWAP' $R/${id}_${s}_ctrl.log | sed "s/^/$id $s /" || true
    [ -f $R/${id}_${s}_ctrl.glb ] && { VIEWS=${IN_VIEWS:-3} CAM_FROM=$R/shots/${id}_${s}_in_interiors.json ROOMS=${IN_ROOMS:-2} $B -b -P $P/interior_shot.py -- $R/${id}_${s}_ctrl.glb $R/shots/${id}_${s}_ctrl 960 > $R/shots/${id}_${s}_ctrl.log 2>&1 || true; }
  fi
done; done
# 18 Dec: RENDER_ONLY=1 = the pod does only GPU work (build, weather bake, furnish, shots, controls) and pushes shots;
# scoring (photo_ref, colour, paste, world rules, coincident, audits) runs on CPU from the pushed results (~1 h of a pod job)
if [ "${RENDER_ONLY:-0}" = 1 ]; then rm -f $R/*_furnished.glb $R/*_ctrl.glb $R/*_street.glb; echo "RENDER_ONLY_DONE $IDS"; exit 0; fi
python3 - $R $P/buildings.json "$IDS" $N > $R/photo_items.json <<'PY'
import json, sys, os, glob, re
R, S, IDS, N = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3].split(), int(sys.argv[4])
by = {b['id']: b for b in S['buildings']}; out = []
# 12 Dec: Commons + Openverse refuse the pods; Open Images alternatives (shared photo_ref): 'oi:' = boxes of that class,
# 'oil:' = whole photos with that human-verified image label (rooms have no box class)
def oi_out(id):
  for k, a in (('lighthouse', 'oi:Lighthouse | oil:Lighthouse'), ('temple', 'oil:Temple | oi:Building'), ('skyscraper', 'oi:Skyscraper | oi:Tower block'), ('office_block', 'oi:Office building | oi:Tower block'), ('castle', 'oi:Castle | oil:Castle'), ('keep', 'oi:Castle | oil:Castle'), ('factory', 'oil:Factory | oi:Building'),
               ('airport', 'oil:Airport | oi:Building'), ('office_tower', 'oi:Office building | oi:Skyscraper'), ('highward', 'oi:Skyscraper | oi:Office building'), ('tower', 'oi:Tower | oi:Building'),
               ('flat', 'oi:Building | oi:Office building'), ('cottage', 'oil:Cottage | oi:House'), ('hut', 'oil:Hut | oi:House'), ('shrine', 'oi:Building | oil:Cottage')):
    if k in id: return a
  return 'oi:House | oi:Building'
# 17 Dec: eye-checked reference sets (qa/ref_checks.json, templates in buildings/refs/subjects.json): same query + filters as
# the audit, so photo_ref drops the eye-dropped photos and reports refs_checked. Types/rooms without a checked set keep the old query.
SUBJ = json.load(open(os.path.join(os.path.dirname(sys.argv[2]), 'refs', 'subjects.json')))
def chk(rid): return dict(SUBJ[rid], ref_id=rid) if rid in SUBJ else None
def room_ref(id, typ):
  era = int(id[1]) if id[:1] == 'e' and id[1:2].isdigit() else 0
  if typ == 'living': return chk('room_living_oil')
  if typ == 'kitchen' and era >= 5: return chk('room_kitchen')   # checked kitchen refs are modern fitted kitchens: wrong era before V
  if typ == 'main' and era <= 2: return chk('room_era2_farm')
  if typ == 'store' and era <= 3: return chk('room_era2_store')
  return None
OIL_IN = {'living': 'oil:Living room', 'kitchen': 'oil:Kitchen', 'bed': 'oil:Bedroom', 'bath': 'oil:Bathroom', 'ward': 'oil:Hospital', 'main': 'oil:Living room | oil:Kitchen'}
def q_(q, alt): return q if 'oi:' in q or 'oil:' in q else q + ' | ' + alt
X_OUT = {'not': ['the inside of a room', 'a scale model', 'a drawing or map', 'a painting'], 'not_title': ['interior', 'inside', 'modell', 'model ', '.png', 'map', 'plan']}
X_IN = {'not': ['the outside of a house', 'a scale model', 'a drawing or plan', 'a painting', 'a furniture store showroom', 'an architectural 3D visualization', 'a close-up of one piece of furniture'], 'not_title': ['exterior', 'facade', 'modell', '.png', 'plan']}
for id in IDS:
  ph = by[id].get('photo', {})
  for s in range(1, N + 1):
    f = '%s/shots/%s_%d_field.png' % (R, id, s)
    oref = chk(ph.get('out_ref', ''))
    if os.path.exists(f): out.append(dict({'id': '%s_%d_out' % (id, s), 'query': q_(ph.get('out', by[id]['type']), oi_out(id)), 'n': 30, **X_OUT}, **(oref or {}), renders=[f]))
    fs = '%s/shots/%s_%d_street.png' % (R, id, s)   # row types: the same house in its row on a street (16 Dec)
    if os.path.exists(fs): out.append(dict({'id': '%s_%d_street' % (id, s), 'query': q_(ph.get('out', by[id]['type']), oi_out(id)), 'n': 30, **X_OUT}, **(oref or {}), renders=[fs]))
    # VIEWS (IN_VIEWS, default 3): ROOM.v1..v3.png are views of one room; photo_ref judges the median view (hukg42 6abfb3a5)
    grp = {}
    for f_ in sorted(glob.glob('%s/shots/%s_%d_in_f*.png' % (R, id, s))): grp.setdefault(re.sub(r'\.v\d+\.png$', '.png', f_), []).append(f_)
    try: rt = {re.sub(r'\.v\d+\.png$', '.png', os.path.basename(d['render'])): d['type'] for d in json.load(open('%s/shots/%s_%d_in_interiors.json' % (R, id, s)))}
    except Exception: rt = {}
    for k, r in enumerate(sorted(grp)):   # one item per room: each room has its own real-scan control (same room, same cameras), listed first
      vs = grp[r]; cs = [v.replace('_%d_in_f' % s, '_%d_ctrl_f' % s) for v in vs]; cs = [c for c in cs if os.path.exists(c)]
      it = {'id': '%s_%d_in%d' % (id, s, k), 'query': q_(ph.get('in', by[id]['type'] + ' interior'), OIL_IN.get(rt.get(os.path.basename(r)), 'oil:Room | oil:Interior design')), 'n': 30, **X_IN, 'renders': vs}
      rr = room_ref(id, rt.get(os.path.basename(r)))
      if rr: it.update(rr)
      if cs: it.update(renders=cs + vs, control=cs[0])
      out.append(it)
print(json.dumps(out))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
python3 -c "import json;print(json.dumps([dict(id=i['id'],query=i['query'],n=30,renders=i['renders'],tops=i['renders'] if i['id'].endswith('_out') else [],glbs=['$R/'+i['id'].rsplit('_',1)[0]+'.glb']) for i in json.load(open('$R/photo_items.json'))]))" > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
grep -h '^COLOUR' $R/colour.log || true
python3 $Q/paste_gate.py $R/shots/*_field.png --json $R/photo/paste.json | cut -c1-260 || true
python3 $Q/patches.py $R/tex/*Diffuse*.jpg > $R/patches.log 2>&1 || true
for g in $R/*_[0-9].glb; do $B -b -P $Q/blotch_audit.py -- ${g%.glb}.audit.json $g 2>&1 | grep -E '^AUDIT|FAIL' | cut -c1-200 || true; done
python3 - "$R" "$Q" <<'PY'
import json, sys, os, glob, subprocess
R, Q = sys.argv[1], sys.argv[2]
def J(p):
  try: return json.load(open(p))
  except Exception: return None
ph = J(R + '/photo/photo_ref.json') or {}; co = J(R + '/photo/colour.json') or {}; pa = {os.path.basename(r['render']): r for r in (J(R + '/photo/paste.json') or [])}
pl = open(R + '/patches.log').read() if os.path.exists(R + '/patches.log') else ''
patches = 'PASS' if 'PATCHES' in pl and ' FIX' not in pl else ('FAIL' if 'PATCHES' in pl else None)
for g in sorted(glob.glob(R + '/*_[0-9].glb')):
  i = os.path.basename(g)[:-4]; v = {}
  po = (ph.get(i + '_out') or {}).get('renders', [])
  pi = [r for k, x in ph.items() if k.startswith(i + '_in') for r in x.get('renders', []) if '_ctrl_' not in os.path.basename(r.get('render', ''))]   # rooms judged vs their control; the control's own verdict is not ours
  v['in_control'] = [{'render': os.path.basename(r.get('render', '')), 'p_photo': r.get('p_photo'), 'clip_sim': r.get('clip_sim')} for k, x in ph.items() if k.startswith(i + '_in') for r in x.get('renders', []) if '_ctrl_' in os.path.basename(r.get('render', ''))]
  v['photo'] = 'PASS' if po and pi and all(r.get('verdict') == 'PASS' for r in po + pi) else ('FAIL' if po or pi else None)
  v['photo_detail'] = {'out': [r.get('verdict') for r in po], 'in': [r.get('verdict') for r in pi]}
  c = co.get(i + '_out') or {}; rs = c.get('renders', []); v['colour'] = 'PASS' if rs and all(r.get('verdict') == 'PASS' for r in rs) else ('FAIL' if rs else None)
  tp = c.get('tops', []); v['top'] = 'PASS' if tp and all(t.get('verdict') in ('PASS', 'NO_TOPS') for t in tp) else ('FAIL' if tp else None)
  sh = c.get('sheen', []); v['sheen'] = 'PASS' if sh and all(x.get('verdict') == 'PASS' for x in sh) else ('FAIL' if sh else None)
  pr = pa.get(i + '_field.png'); v['paste'] = pr.get('verdict') if pr else None
  v['patches'] = patches
  u = J(R + '/' + i + '.gate.json'); v['use'] = u.get('verdict') if isinstance(u, dict) else None
  wj = '%s/verdict/%s.world.json' % (R, i); subprocess.run([os.environ.get('B', 'blender'), '-b', '-P', Q + '/world_rules.py', '--', wj, g, 'building'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # real-world rules (owner 11 Dec)
  wr = J(wj); v['world'] = wr.get('verdict') if isinstance(wr, dict) else None
  cj = '%s/verdict/%s.coincident.json' % (R, i); subprocess.run([os.environ.get('B', 'blender'), '-b', '-P', Q + '/coincident.py', '--', g, cj], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)   # black-square check (report)
  cc = J(cj); v['coincident_pairs'] = cc.get('pairs') if isinstance(cc, dict) else None
  au = J(R + '/' + i + '.audit.json'); v['audit'] = 'PASS' if isinstance(au, list) and all(x.get('ok', True) for x in au) else ('FAIL' if au else None)
  json.dump(v, open('%s/verdict/%s.json' % (R, i), 'w'), indent=1)
  subprocess.run(['python3', Q + '/use_gate.py', g, '--type', 'building', '--verdict', '%s/verdict/%s.json' % (R, i), '--json', '%s/verdict/%s.use_gate.json' % (R, i)])
  ug = J('%s/verdict/%s.use_gate.json' % (R, i)) or {}
  if ug.get('verdict') == 'PASS' or ug.get('pass'): os.system('cp %s %s/final/' % (g, R))
  print('VERDICT', i, json.dumps(v))
PY
echo HOUSES_DONE
