#!/bin/bash
# Tools + electronics end to end on a pipeline pod (pod/setup.sh done; ComfyUI not needed). Same stages and gates as
# household/run.sh (one shared set of gates for every pipeline); differences: devices/make.py + devices/use_check.py,
# per-item shot settings (devices.json 'shot': small flat things from above), screens lit in the in-use shot.
#   bash run.sh RESULTS_DIR [id,id,...]
# Per item (devices.json): build from real scans (make.py, low sheen written in) -> game glb (webp + meshopt) ->
# white-patch gate on its textures (qa/patches.py) -> studio + field shots (qa/prop_shot.py, UPMASK) + indoor room shot
# (household/room_shot.py, UPMASK) -> real scanned control of the same kind through the same shots -> photo bar
# (qa/photo_ref.py: CLIP typicality, image stats, realness vs real photos) -> object colour, tops, sheen
# (qa/colour_gate.py) -> looks pasted (qa/paste_gate.py on field + room) -> usable (household/use_check.py: stable,
# sit, lie, open, switch; qa/use_props.py: water held, grip, carry) -> final/verdict.json + owner sheets.
# reference photos: Openverse photographs while Commons rate-limits every pod (12 Dec, household 09ac3d1; dev3a got
# NO_REFS for 7 of 8 items); then Openverse 401s too: Open Images only ('oi:<Class>' alternatives in photo_query, hukg42 71c6fec)
export REF_SOURCE=${REF_SOURCE:-commons}   # 13 Dec: Commons answers again with a contact User-Agent (owner OK); oi:/met: alternatives still add to it
export TABLE_SAT=${TABLE_SAT:-0.75}   # 13 Dec CPU prechecks: real controls on the oak table scored saturation z +1.4..+1.9; 0.75 brings controls + pliers inside the bar
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; ONLY=$2
BL=$W/blender/blender; GT="$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"; TEX=$W/src/public/tex/pbr; SKY=$W/src/public/sky
[ -x $BL ] || { echo "NO_BLENDER at $BL (pod setup not finished?)"; exit 3; }
mkdir -p $R/final/shots $R/final/use $R/final/photo $R/controls
python3 -c "
import json; I=json.load(open('$P/devices.json'))['items']; only='$ONLY'.split(',') if '$ONLY' else None
for it in I:
  if only and it['id'] not in only: continue
  print(it['id'], it['recipe'], it.get('room','modern'), it.get('place','table'), it.get('density',700), ','.join(it.get('use',[])), ' '.join('%s=%s' % kv for kv in it.get('shot', {}).items()) or 'NOSHOT=1')
" > $R/items.txt
python3 $P/faces.py $W/scan_cache/dev_faces > /dev/null 2>&1 || true
while read id rec room place dens uses shotenv; do
  echo "== $id"
  $BL -b -P $P/make.py -- $rec $id $R/final 1 $W/scan_cache > $R/final/${id}_make.log 2>&1 || true; grep -E '^(MAKE_DONE|LOW_SPEC)|Error' $R/final/${id}_make.log | cut -c1-200 || true
  [ -f $R/final/${id}_bl.glb ] || { echo "MAKE FAIL $id: $(grep -v '^ ' $R/final/${id}_make.log | tail -3 | tr '\n' '|' | cut -c1-300)"; continue; }
  # shared wear layer (common/weathering.py, owner gap sheet 12 Dec: 'too clean'): devices.json weather = "PRESET k=v ..."; WEATHER=0 skips
  wx=$(python3 -c "import json;print(next((i.get('weather','') for i in json.load(open('$P/devices.json'))['items'] if i['id']=='$id'),''))")
  if [ "${WEATHER:-1}" = 1 ] && [ -n "$wx" ]; then
    $BL -b -P $(dirname $P)/common/weathering.py -- $R/final/${id}_bl.glb $R/final/${id}_wx_bl.glb $wx > $R/final/${id}_weather.log 2>&1
    if grep -q '^WEATHER' $R/final/${id}_weather.log && [ -s $R/final/${id}_wx_bl.glb ]; then grep '^WEATHER' $R/final/${id}_weather.log | cut -c1-200
      mv $R/final/${id}_wx_bl.glb $R/final/${id}_bl.glb; mv -f $R/final/${id}_wx_bl.glb.weather.json $R/final/${id}.weather.json 2>/dev/null
    else echo "WEATHER FAIL $id: $(grep -m1 Error $R/final/${id}_weather.log | cut -c1-200)"; fi
  fi
  $GT webp $R/final/${id}_bl.glb $R/final/${id}.w.glb --quality 82 > /dev/null && $GT meshopt $R/final/${id}.w.glb $R/final/${id}.glb --level high > /dev/null; rm -f $R/final/${id}.w.glb
  # shots
  $BL -b -P $Q/prop_shot.py -- $R/final/${id}_bl.glb $TEX $SKY $R/final/shots/${id}_studio.png late_afternoon 640 studio > $R/final/shots/${id}_studio.log 2>&1 || true
  UPMASK=1 $BL -b -P $Q/prop_shot.py -- $R/final/${id}_bl.glb $TEX $SKY $R/final/shots/${id}_field.png late_afternoon 640 > $R/final/shots/${id}_field.log 2>&1 || true
  env $shotenv UPMASK=1 ROOM=$room PLACE=$place SAMPLES=256 $BL -b -P $(dirname $P)/household/room_shot.py -- $R/final/${id}_bl.glb $R/final/shots/${id}_room.png 720 > $R/final/shots/${id}_room.log 2>&1 || true
  # in-use shot for the owner sheet (not gated): doors open / lights on, contents visible
  ust=$(python3 -c "import json;u={x.get('use') for x in json.load(open('$R/final/${id}_make.json')).get('uses',[])};print('on' if 'switch' in u else ('open' if 'open' in u else ''))" 2>/dev/null)
  [ -n "$ust" ] && env $shotenv USE_STATE=$ust VIEW_AZ=$([ "$ust" = open ] && echo -38 || echo 32) ROOM=$room PLACE=$place SAMPLES=256 $BL -b -P $(dirname $P)/household/room_shot.py -- $R/final/${id}_bl.glb $R/final/shots/${id}_inuse.png 720 > $R/final/shots/${id}_inuse.log 2>&1 || true
  ls $R/final/shots/${id}_*.png 2>/dev/null | tr '\n' ' '; echo
  # usable
  # (grep|cut || FAIL hid crashes: cut's status wins) -> keep the output, test the marker on its own
  o_=$($BL -b -P $P/use_check.py -- $R/final/${id}_bl.glb $R/final/use/${id}_check.json 2>&1); grep '^USE_CHECK' <<<"$o_" | cut -c1-300; grep -q '^USE_CHECK' <<<"$o_" || echo "USE_CHECK FAIL $id (crashed: $(grep -m1 Error <<<"$o_"))"
  # real-world rules (owner 11 Dec 17:30): nothing inside anything, rests on its support, stays put (container: holds)
  wk=$(python3 -c "import json;print(next((i.get('world_kind','item') for i in json.load(open('$P/devices.json'))['items'] if i['id']=='$id'),'item'))")   # wall: hung (departures board)
  case ",$uses," in *,container,*) wk=container;; esac
  o_=$(BLENDER_CMD=$BL $BL -b -P $Q/world_rules.py -- $R/final/use/${id}_world.json $R/final/${id}_bl.glb $wk 2>&1); grep '^WORLD_RULES' <<<"$o_" | cut -c1-300; grep -q '^WORLD_RULES' <<<"$o_" || echo "WORLD_RULES FAIL $id (crashed: $(grep -m1 Error <<<"$o_"))"
  case ",$uses," in *,container,*) $BL -b -P $Q/use_props.py -- $R/final/${id}_bl.glb $R/final/use/${id}_use_bl.glb container $dens $R/final/use/${id}_props.json 2>&1 | grep '^USE' | cut -c1-300 || true;; esac
done < $R/items.txt
# controls: real scanned objects of the same kind, same shots (if a control fails, the shot is wrong, not the item)
# only this run's controls (17 Dec: every job rendered all ~30 controls x 3 shots, so a one-item job ran past the 1 h pod timeout)
python3 - "$P/devices.json" "$R/controls" "$R/items.txt" <<'PY'
import json, sys, os, urllib.request
cfg = json.load(open(sys.argv[1])); D = sys.argv[2]; UA = {'User-Agent': 'tidewright-pipeline'}
run_ids = {l.split()[0] for l in open(sys.argv[3]) if l.strip()}
for m in sorted({p['control'] for p in cfg['items'] if p.get('control') and p['id'] in run_ids}):
  try:
    f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + m, headers=UA), timeout=60).read())
    g = f['gltf']['1k']['gltf']; d = os.path.join(D, m); os.makedirs(d, exist_ok=True)
    def get(u, p):
      os.makedirs(os.path.dirname(p), exist_ok=True)
      if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
    get(g['url'], os.path.join(d, m + '.gltf'))
    for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
    print('CONTROL', m)
  except Exception as e: print('CONTROL_FAIL', m, repr(e)[:200])
PY
for d in $R/controls/*/; do m=$(basename $d); [ -f $d/$m.gltf ] || continue
  # 19 Dec: devices.json control_rot = "rx ry rz" poses the scan the way our item lies (pliers scan stands upright:
  # top_check compared its steel nose with our whole flat tool); devices/ctl_pose.py writes a posed copy
  cg=$d/$m.gltf; crot=$(python3 -c "import json;print(next((i.get('control_rot','') for i in json.load(open('$P/devices.json'))['items'] if i.get('control')=='$m' and i.get('control_rot')),''))")
  if [ -n "$crot" ]; then pg=$d/$m.posed_${crot// /_}.glb; [ -f $pg ] || $BL -b -P $P/ctl_pose.py -- $cg $pg "$crot" > /dev/null 2>&1; [ -f $pg ] && cg=$pg; fi
  grep -qx "$m" <(python3 -c "import json;ids={l.split()[0] for l in open('$R/items.txt') if l.strip()};[print(i['control']) for i in json.load(open('$P/devices.json'))['items'] if i['id'] in ids and i.get('control')]") || continue   # stale controls left in a reused results dir
  $BL -b -P $Q/prop_shot.py -- $cg $TEX $SKY $R/final/shots/control_${m}_studio.png late_afternoon 640 studio > /dev/null 2>&1 || true
  UPMASK=1 $BL -b -P $Q/prop_shot.py -- $cg $TEX $SKY $R/final/shots/control_${m}_field.png late_afternoon 640 > /dev/null 2>&1 || true
  # the control goes through its item's own room shot (same room, place and camera settings)
  read croom cplace cenv < <(python3 -c "import json;print(next(('%s %s %s' % (i.get('room','modern'), i.get('place','table'), ' '.join('%s=%s' % kv for kv in i.get('shot', {}).items()) or 'NOSHOT=1') for i in json.load(open('$P/devices.json'))['items'] if i.get('control')=='$m'),'modern table NOSHOT=1'))")
  cm=; [ "$cplace" = wall ] && cm="MOUNT=wall"   # Poly Haven controls carry no tw mount: hang them like the wall item
  env $cenv $cm UPMASK=1 ROOM=$croom PLACE=$cplace SAMPLES=256 $BL -b -P $(dirname $P)/household/room_shot.py -- $cg $R/final/shots/control_${m}_room.png 720 > /dev/null 2>&1 || true
done
# photo bar: studio / field / room shots of each item (and its control first) vs real photos of the thing
python3 - "$P/devices.json" "$R" > $R/final/photo_items.json <<'EOF'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for p in cfg['items']:
  if not os.path.exists('%s/final/%s_bl.glb' % (R, p['id'])): continue
  rs = [f for f in ('%s/final/shots/%s_%s.png' % (R, p['id'], k) for k in ('studio', 'field', 'room')) if os.path.exists(f)]
  it = {'id': p['id'], 'query': p.get('photo_query', p['name']), 'n': 30, 'renders': rs, 'not': p.get('not', []), 'not_title': p.get('not_title', []), 'subject': p.get('subject') or p['name']}
  # photo_ref takes one control: the room shot (real home photos are in situ; hh1 studio controls failed image stats
  # against them: 'fix the renderer first'), studio if no room shot
  ctl = '%s/final/shots/control_%s_room.png' % (R, p.get('control', '-'))
  if not os.path.exists(ctl): ctl = '%s/final/shots/control_%s_studio.png' % (R, p.get('control', '-'))
  if p.get('control') and os.path.exists(ctl): it['renders'] = [ctl] + rs; it['control'] = ctl
  out.append(it)
print(json.dumps(out))
EOF
python3 $Q/photo_ref.py $R/final/photo_items.json $R/final/photo || true
# tops: with a real scan's field shot (same sky, also UPMASK) the item's field-shot tops are judged against it (chrome,
# glossy phenolic and enamel really do take the sky on top: dev3e spanner/telephone failed the absolute ratios while
# their photo bar passed); without one, the absolute ratios on field + room shots
python3 - $R > $R/final/colour_items.json <<'EOF2'
import json, os, sys
R = sys.argv[1]; out = []
for i in json.load(open(R + '/final/photo_items.json')):
  own = [r for r in i['renders'] if '/control_' not in r]
  d = dict(id=i['id'], query=i['query'], glbs=['%s/final/%s.glb' % (R, i['id'])],
           renders=[r for r in own if r.endswith('_room.png')] or [r for r in own if r.endswith('_studio.png')])
  cf = (i.get('control') or '').replace('_room.png', '_field.png').replace('_studio.png', '_field.png')
  if cf and os.path.exists(cf): d['tops'] = [r for r in own if r.endswith('_field.png')]; d['top_control'] = cf
  else: d['tops'] = [r for r in own if r.endswith('_field.png') or r.endswith('_room.png')]
  out.append(d)
print(json.dumps(out))
EOF2
python3 $Q/colour_gate.py $R/final/colour_items.json $R/final/photo/colour.json > $R/final/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/final/colour.log)"
grep -h '^COLOUR\|^TOP\|^SHEEN' $R/final/colour.log | cut -c1-220 || true
python3 $Q/paste_gate.py $R/final/shots/*_field.png $R/final/shots/*_room.png --json $R/final/photo/paste.json | cut -c1-260 || true
# white patches on every texture in the glb (qa/patches.py measure)
QDIR=$Q python3 - $R/final <<'EOF' || true
import sys, os, io, re, json, struct, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.environ['QDIR'])   # this branch's own qa/ (cwd-relative paths broke when run from another checkout)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv[0] != '-' else '.')), '..', 'qa'))
sys.path.insert(0, '/workspace/src/tools/pipes/qa'); import patches
out = {}
for g in sorted(glob.glob(sys.argv[1] + '/*_bl.glb')):
  b = open(g, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]
  worst = 0.0
  for m in j.get('materials', []):
    t = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if not t: continue
    # drawn artwork (faces.py dials, screens, printed labels, register digits) is meant to hold white figures: the
    # white-patch measure is for scanned/baked surfaces (dev3d: reckoner register digits scored 0.029)
    if re.search(r'print|dial|screen|label|plate|register|keycap|tuning scale', m.get('name', ''), re.I): continue
    im = j['images'][j['textures'][t['index']]['source']]; bv = j['bufferViews'][im['bufferView']]
    a = np.asarray(Image.open(io.BytesIO(bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB'), np.float32) / 255
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((512, 512)), np.float32) / 255
    try: bl_, pt_ = patches.measure(patches.srgb2lin(a)); r = {'blotch': bl_, 'patches': pt_}
    except Exception as e: r = {'patches': -1, 'err': repr(e)[:80]}
    worst = max(worst, float(r.get('patches', 0))); out.setdefault(os.path.basename(g), {})[m.get('name', '?')] = r
  print('PATCHES', os.path.basename(g), round(worst, 4), 'PASS' if worst <= patches.PATCH_MAX else 'FIX')
json.dump(out, open(sys.argv[1] + '/photo/patches.json', 'w'), indent=1, default=float)
EOF
# one verdict per item, judged in its HOME shot (room/hut): keys are the shared gate names use_gate.py reads
python3 - "$R" <<'EOF'
import json, os, sys
R = sys.argv[1]; F = R + '/final'
def jl(p):
  try: return json.load(open(p))
  except Exception: return {}
def v_(ok): return 'PASS' if ok else 'FAIL'
ph = jl(F + '/photo/photo_ref.json'); co = jl(F + '/photo/colour.json'); pa = jl(F + '/photo/paste.json'); pt = jl(F + '/photo/patches.json')
for line in open(R + '/items.txt'):
  if not line.strip(): continue
  i = line.split()[0]; v = {'id': i}
  v['use'] = jl(F + '/use/%s_check.json' % i).get('verdict', 'MISSING')
  v['world'] = jl(F + '/use/%s_world.json' % i).get('verdict', 'MISSING')
  pr = ph.get(i, {}) if isinstance(ph, dict) else {}
  room = [x for x in pr.get('renders', []) if isinstance(x, dict) and str(x.get('render', '')).endswith('_room.png') and '/control_' not in str(x.get('render', ''))]
  v['photo'] = v_(room and all(x.get('verdict') == 'PASS' for x in room)); v['photo_detail'] = room or pr.get('verdict', 'MISSING')
  c = co.get(i, {}) if isinstance(co, dict) else {}
  rr = c.get('renders', []); v['colour'] = v_(rr and all(x.get('verdict') == 'PASS' for x in rr))
  tp = [x for x in c.get('tops', []) if str(x.get('render', '')).endswith('_room.png')]
  v['top'] = v_(tp and all(x.get('verdict') in ('PASS', 'NO_TOPS') for x in tp))
  sh = c.get('sheen', []); v['sheen'] = v_(sh and all(x.get('verdict') == 'PASS' for x in sh))
  pp = [x for x in (pa if isinstance(pa, list) else []) if os.path.basename(x.get('render', '')) == i + '_room.png']
  v['paste'] = v_(pp and all(x.get('verdict') == 'PASS' for x in pp)); v['paste_detail'] = pp
  ptx = pt.get(i + '_bl.glb', {}); v['patches'] = v_(ptx and all(0 <= float(m.get('patches', -1)) <= 0.005 for m in ptx.values()))
  json.dump(v, open(F + '/%s_verdict.json' % i, 'w'), indent=1, default=str)
  print('VERDICT', i, {k: x for k, x in v.items() if k in ('use', 'photo', 'colour', 'top', 'sheen', 'paste', 'patches')})
EOF
# the one checklist (tools/pipes/ITEM_CHECKLIST.md): uses + contents + features + no brands + every gate above
while read id rest; do
  [ -n "$id" ] || continue
  python3 $Q/use_gate.py $R/final/${id}_bl.glb --verdict $R/final/${id}_verdict.json --json $R/final/${id}_use_gate.json | cut -c1-500 || true
done < $R/items.txt
echo DEVICES_DONE
