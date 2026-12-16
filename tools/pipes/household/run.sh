#!/bin/bash
# Household items end to end on a pipeline pod (pod/setup.sh done; ComfyUI not needed).
#   bash run.sh RESULTS_DIR [id,id,...]
# Per item (household.json): build from real scans (make.py, low sheen written in) -> game glb (webp + meshopt) ->
# white-patch gate on its textures (qa/patches.py) -> studio + field shots (qa/prop_shot.py, UPMASK) + indoor room shot
# (household/room_shot.py, UPMASK) -> real scanned control of the same kind through the same shots -> photo bar
# (qa/photo_ref.py: CLIP typicality, image stats, realness vs real photos) -> object colour, tops, sheen
# (qa/colour_gate.py) -> looks pasted (qa/paste_gate.py on field + room) -> usable (household/use_check.py: stable,
# sit, lie, open, switch; qa/use_props.py: water held, grip, carry) -> final/verdict.json + owner sheets.
# reference photos: Open Images crops (oi:<class> alternatives in photo_query) while Commons + Openverse rate-limit every pod (12 Dec); REF_SOURCE=commons to go back
export REF_SOURCE=${REF_SOURCE:-commons}   # 13 Dec: Commons again (User-Agent names turnwater.app as contact, owner OK); oi:/oil:/met: alternatives still add photos
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; ONLY=$2
# shared pod time is scarce (p37 dies 4 h after launch): with no id list, run the ids in batch.txt (one pass that fits)
[ -z "$ONLY" ] && [ -f $P/batch.txt ] && ONLY=$(grep -v '^#' $P/batch.txt | tr -s ' \n' ',' | sed 's/,$//')
BL=$W/blender/blender; GT="$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"; TEX=$W/src/public/tex/pbr; SKY=$W/src/public/sky
mkdir -p $R/final/shots $R/final/use $R/final/photo $R/controls
python3 -c "
import json; I=json.load(open('$P/household.json'))['items']; only='$ONLY'.split(',') if '$ONLY' else None
for it in I:
  if only and it['id'] not in only: continue
  print(it['id'], it['recipe'], it.get('photo_room', it.get('room','modern')), it.get('place','floor'), it.get('density',700), ','.join(it.get('use',[])))
" > $R/items.txt
while read id rec room place dens uses; do
  echo "== $id"
  $BL -b -P $P/make.py -- $rec $id $R/final 1 $W/scan_cache 2>&1 | grep -E '^(MAKE_DONE|LOW_SPEC)|Error' | cut -c1-200 || true
  [ -f $R/final/${id}_bl.glb ] || { echo "MAKE FAIL $id"; continue; }
  $GT webp $R/final/${id}_bl.glb $R/final/${id}.w.glb --quality 82 > /dev/null && $GT meshopt $R/final/${id}.w.glb $R/final/${id}.glb --level high > /dev/null; rm -f $R/final/${id}.w.glb
  # shots
  $BL -b -P $Q/prop_shot.py -- $R/final/${id}_bl.glb $TEX $SKY $R/final/shots/${id}_studio.png late_afternoon 640 studio > $R/final/shots/${id}_studio.log 2>&1 || true
  UPMASK=1 $BL -b -P $Q/prop_shot.py -- $R/final/${id}_bl.glb $TEX $SKY $R/final/shots/${id}_field.png late_afternoon 640 > $R/final/shots/${id}_field.log 2>&1 || true
  # photo_room (household.json, 13 Dec): era items are judged where their real photos are taken: 'field' = the outdoor field shot above, else a room
  # room_env (household.json, 14 Dec): per-item framing the item's real photos use (close-up toasters, toilets photographed lid up)
  renv=$(python3 -c "import json;print(' '.join('%s=%s' % kv for kv in next(i for i in json.load(open('$P/household.json'))['items'] if i['id']=='$id').get('room_env',{}).items()))")
  # 14 Dec (hukg42 64712b9a): three views, photo_ref judges the MEDIAN: as-is, FILL x0.85, camera turned 8 deg more; _room.png = v1 for the other gates
  if [ "$room" != field ]; then
    az0=$(python3 -c "import sys;e=dict(kv.split('=') for kv in '$renv'.split() if '=' in kv);print(float(e.get('VIEW_AZ',32))+8)")
    for v in "v1" "v2 FILL_MUL=0.85" "v3 VIEW_AZ=$az0"; do set -- $v
      env $renv $2 UPMASK=1 ROOM=$room PLACE=$place SAMPLES=256 $BL -b -P $P/room_shot.py -- $R/final/${id}_bl.glb $R/final/shots/${id}_room.$1.png 720 > $R/final/shots/${id}_room.$1.log 2>&1 || true
    done
    cp $R/final/shots/${id}_room.v1.png $R/final/shots/${id}_room.png 2>/dev/null; cp $R/final/shots/${id}_room.v1.png.meta.json $R/final/shots/${id}_room.png.meta.json 2>/dev/null; cp $R/final/shots/${id}_room.v1.png.up.png $R/final/shots/${id}_room.png.up.png 2>/dev/null || true
  fi
  # in-use shot for the owner sheet (not gated): doors open / lights on, contents visible
  ust=$(python3 -c "import json;u={x.get('use') for x in json.load(open('$R/final/${id}_make.json')).get('uses',[])};print('open' if 'open' in u else ('on' if 'switch' in u else ''))" 2>/dev/null)
  [ -n "$ust" ] && USE_STATE=$ust VIEW_AZ=$([ "$ust" = open ] && echo -38 || echo 32) ROOM=$room PLACE=$place SAMPLES=256 $BL -b -P $P/room_shot.py -- $R/final/${id}_bl.glb $R/final/shots/${id}_inuse.png 720 > $R/final/shots/${id}_inuse.log 2>&1 || true
  ls $R/final/shots/${id}_*.png 2>/dev/null | tr '\n' ' '; echo
  # usable
  $BL -b -P $P/use_check.py -- $R/final/${id}_bl.glb $R/final/use/${id}_check.json 2>&1 | grep '^USE_CHECK' | cut -c1-300; [ "${PIPESTATUS[1]}" = 0 ] || echo "USE_CHECK FAIL $id (no verdict line)"
  # real-world rules (shared, qa/world_rules.py): no solid through another, rests on the floor, stays standing
  wk=$(python3 -c "import json;print(next((i.get('world_kind','item') for i in json.load(open('$P/household.json'))['items'] if i['id']=='$id'),'item'))")
  BLENDER_CMD=$BL $BL -b -P $Q/world_rules.py -- $R/final/use/${id}_world.json $R/final/${id}_bl.glb $wk 2>&1 | grep '^WORLD_RULES' | cut -c1-300; [ "${PIPESTATUS[1]}" = 0 ] || echo "WORLD_RULES FAIL $id (no verdict line)"
  case ",$uses," in *,container,*) $BL -b -P $Q/use_props.py -- $R/final/${id}_bl.glb $R/final/use/${id}_use_bl.glb container $dens $R/final/use/${id}_props.json 2>&1 | grep '^USE' | cut -c1-300 || true;; esac
  # store_vessel (15 Dec, b3 sparse rooms): a vessel filled where it stands (oak grain bin, plunge churn) holds what is
  # poured in but is never carried full, so use_props 'store' judges the hold without the one-person carry gate
  case ",$uses," in *,store_vessel,*) $BL -b -P $Q/use_props.py -- $R/final/${id}_bl.glb $R/final/use/${id}_use_bl.glb store $dens $R/final/use/${id}_props.json 2>&1 | grep '^USE' | cut -c1-300 || true;; esac
done < $R/items.txt
# controls: real scanned objects of the same kind, same shots (if a control fails, the shot is wrong, not the item)
# only the controls of the items in this run (each control costs 3 renders)
python3 - "$P/household.json" "$R/controls" "$R/items.txt" <<'PY'
import json, sys, os, urllib.request
cfg = json.load(open(sys.argv[1])); D = sys.argv[2]; UA = {'User-Agent': 'tidewright-pipeline'}
run = {l.split()[0] for l in open(sys.argv[3]) if l.strip()}
for m in sorted({p['control'] for p in cfg['items'] if p.get('control') and p['id'] in run}):
  try:
    f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + m, headers=UA), timeout=60).read())
    g = f['gltf']['1k']['gltf']; d = os.path.join(D, m); os.makedirs(d, exist_ok=True)
    def get(u, p):
      os.makedirs(os.path.dirname(p), exist_ok=True)
      if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
    get(g['url'], os.path.join(d, m + '.gltf'))
    # same KIND at the same SIZE only (12 Dec, buildings thread: WoodenChair_01 is a 2.27 m throne, modern_wooden_cabinet a
    # low sideboard): world bounds from accessor min/max through the node transforms, vs each item that uses this control
    import numpy as np
    gj = json.load(open(os.path.join(d, m + '.gltf'))); lo_, hi_ = np.full(3, 1e9), np.full(3, -1e9)
    def walk(ni, M):
      nd = gj['nodes'][ni]; T = np.eye(4)
      if 'matrix' in nd: T = np.array(nd['matrix'], float).reshape(4, 4).T
      else:
        t = nd.get('translation', [0, 0, 0]); q = nd.get('rotation', [0, 0, 0, 1]); sc = nd.get('scale', [1, 1, 1]); x, y, z, w = q
        R_ = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        T[:3, :3] = R_ * np.array(sc); T[:3, 3] = t
      M = M @ T
      if 'mesh' in nd:
        for pr in gj['meshes'][nd['mesh']]['primitives']:
          a = gj['accessors'][pr['attributes']['POSITION']]; mn, mx = a['min'], a['max']
          for cx in (mn[0], mx[0]):
            for cy in (mn[1], mx[1]):
              for cz in (mn[2], mx[2]):
                v = M @ np.array([cx, cy, cz, 1.0]); lo_[:] = np.minimum(lo_, v[:3]); hi_[:] = np.maximum(hi_, v[:3])
      for c in nd.get('children', []): walk(c, M)
    for r in gj['scenes'][gj.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    dims = hi_ - lo_; ch, cw = dims[1], max(dims[0], dims[2])   # glTF is Y-up
    bad = []
    for p in cfg['items']:
      if p.get('control') != m or p['id'] not in run: continue
      mk = os.path.join(os.path.dirname(D), 'final', p['id'] + '_make.json')
      if not os.path.exists(mk): continue
      sz = json.load(open(mk)).get('size_m'); ih, iw = sz[2], max(sz[0], sz[1])
      if not (0.6 <= ch / ih <= 1.6 and 0.6 <= cw / iw <= 1.6): bad.append('%s %.2fx%.2f vs %.2fx%.2f' % (p['id'], cw, ch, iw, ih))
    if bad:
      os.remove(os.path.join(d, m + '.gltf')); print('CONTROL_SIZE_SKIP', m, '; '.join(bad)); continue
    for rel, inc in g.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
    print('CONTROL', m, 'size %.2f x %.2f m' % (cw, ch))
  except Exception as e: print('CONTROL_FAIL', m, repr(e)[:200])
PY
for d in $R/controls/*/; do m=$(basename $d); [ -f $d/$m.gltf ] || continue
  PS_DROP_VCOL=1 $BL -b -P $Q/prop_shot.py -- $d/$m.gltf $TEX $SKY $R/final/shots/control_${m}_studio.png late_afternoon 640 studio > /dev/null 2>&1 || true
  PS_DROP_VCOL=1 UPMASK=1 $BL -b -P $Q/prop_shot.py -- $d/$m.gltf $TEX $SKY $R/final/shots/control_${m}_field.png late_afternoon 640 > /dev/null 2>&1 || true
  rp=$(python3 -c "import json;run={l.split()[0] for l in open('$R/items.txt') if l.strip()};print(next(('%s %s' % (i.get('room','modern'), i.get('place','floor')) for i in json.load(open('$P/household.json'))['items'] if i.get('control')=='$m' and i['id'] in run),'modern floor'))")
  # the control stands where its item stood: an item with a front faces out from the wall, so its control goes against the wall too (FILL stays the listed place's)
  cid=$(python3 -c "import json;run={l.split()[0] for l in open('$R/items.txt') if l.strip()};print(next((i['id'] for i in json.load(open('$P/household.json'))['items'] if i.get('control')=='$m' and i['id'] in run),''))")
  ep=$(python3 -c "import json;print(json.load(open('$R/final/shots/${cid}_room.png.meta.json')).get('place',''))" 2>/dev/null)
  [ "$ep" = wall ] && [ "${rp#* }" = floor ] && rp="${rp% *} wall" && export FILL=0.55
  for v in "v1" "v2 FILL_MUL=0.85" "v3 VIEW_AZ=40"; do set -- $v
    env $2 PS_DROP_VCOL=1 UPMASK=1 ROOM=${rp% *} PLACE=${rp#* } SAMPLES=256 $BL -b -P $P/room_shot.py -- $d/$m.gltf $R/final/shots/control_${m}_room.$1.png 720 > /dev/null 2>&1 || true
  done
  cp $R/final/shots/control_${m}_room.v1.png $R/final/shots/control_${m}_room.png 2>/dev/null; cp $R/final/shots/control_${m}_room.v1.png.up.png $R/final/shots/control_${m}_room.png.up.png 2>/dev/null || true
  unset FILL
done
# photo bar: studio / field / room shots of each item (and its control first) vs real photos of the thing
python3 - "$P/household.json" "$R" > $R/final/photo_items.json <<'EOF'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for p in cfg['items']:
  if not os.path.exists('%s/final/%s_bl.glb' % (R, p['id'])): continue
  rs = [f for f in ('%s/final/shots/%s_%s.png' % (R, p['id'], k) for k in ('studio', 'field')) if os.path.exists(f)]
  rv = [f for f in ('%s/final/shots/%s_room.v%d.png' % (R, p['id'], k) for k in (1, 2, 3)) if os.path.exists(f)]   # 3 views, median verdict
  rs += rv or [f for f in ('%s/final/shots/%s_room.png' % (R, p['id']),) if os.path.exists(f)]
  it = {'id': p['id'], 'query': p.get('photo_query', p['name']), 'n': 30, 'renders': rs, 'not': p.get('not', []), 'not_title': p.get('not_title', [])}
  # photo_ref takes one control: the room shot (real home photos are in situ; hh1 studio controls failed image stats
  # against them: 'fix the renderer first'), studio if no room shot
  ctl = '%s/final/shots/control_%s_%s.png' % (R, p.get('control', '-'), 'field' if p.get('photo_room') == 'field' else 'room')
  if not os.path.exists(ctl): ctl = '%s/final/shots/control_%s_studio.png' % (R, p.get('control', '-'))
  cv = [ctl.replace('_room.png', '_room.v%d.png' % k) for k in (1, 2, 3)] if ctl.endswith('_room.png') else []
  if p.get('control') and all(os.path.exists(c) for c in cv) and cv: it['renders'] = cv + rs; it['control'] = cv[0]
  elif p.get('control') and os.path.exists(ctl): it['renders'] = [ctl] + rs; it['control'] = ctl
  out.append(it)
print(json.dumps(out))
EOF
python3 $Q/photo_ref.py $R/final/photo_items.json $R/final/photo || true
python3 -c "import json,os;print(json.dumps([dict(id=i['id'],query=i['query'],renders=([r for r in i['renders'] if r.endswith(('_room.png', '_room.v1.png')) and '/control_' not in r] or [r for r in i['renders'] if r.endswith('_field.png') and '/control_' not in r] or [r for r in i['renders'] if r.endswith('_studio.png') and '/control_' not in r]),tops=[r for r in i['renders'] if (r.endswith('_field.png') or r.endswith(('_room.png', '_room.v1.png'))) and '/control_' not in r],top_control=next((c for c in (i.get('control','').replace('_room.v1.png','_field.png').replace('_room.png','_field.png').replace('_studio.png','_field.png'),) if c and os.path.exists(c)),None),glbs=['$R/final/%s.glb' % i['id']]) for i in json.load(open('$R/final/photo_items.json'))]))" > $R/final/colour_items.json   # 13 Dec: tops judged against the real-scan control's field shot (skylight cools real tops too); absolute ratios only without a control
python3 $Q/colour_gate.py $R/final/colour_items.json $R/final/photo/colour.json > $R/final/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/final/colour.log)"
grep -h '^COLOUR\|^TOP\|^SHEEN' $R/final/colour.log | cut -c1-220 || true
python3 $Q/paste_gate.py $R/final/shots/*_field.png $R/final/shots/*_room.png --json $R/final/photo/paste.json | cut -c1-260 || true
# white patches on every texture in the glb (qa/patches.py measure)
python3 - $R/final <<'EOF' || true
import sys, os, io, json, struct, glob
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv[0] != '-' else '.')), '..', 'qa'))
sys.path.insert(0, '/workspace/src/tools/pipes/qa'); import patches
out = {}
for g in sorted(glob.glob(sys.argv[1] + '/*_bl.glb')):
  b = open(g, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); bin_ = b[20 + jl + 8:]
  worst = 0.0
  for m in j.get('materials', []):
    t = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
    if not t: continue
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
import json, os, sys, re
R = sys.argv[1]; F = R + '/final'
def jl(p):
  try: return json.load(open(p))
  except Exception: return {}
def v_(ok): return 'PASS' if ok else 'FAIL'
ph = jl(F + '/photo/photo_ref.json'); co = jl(F + '/photo/colour.json'); pa = jl(F + '/photo/paste.json'); pt = jl(F + '/photo/patches.json')
for line in open(R + '/items.txt'):
  if not line.strip(): continue
  i = line.split()[0]; v = {'id': i}; home = '_field.png' if line.split()[2] == 'field' else '_room.png'
  v['use'] = jl(F + '/use/%s_check.json' % i).get('verdict', 'MISSING')
  v['world'] = jl(F + '/use/%s_world.json' % i).get('verdict', 'MISSING')
  pr = ph.get(i, {}) if isinstance(ph, dict) else {}
  room = [x for x in pr.get('renders', []) if isinstance(x, dict) and re.sub(r'\.v\d+(\.png)$', r'\1', str(x.get('render', ''))).endswith(home) and '/control_' not in str(x.get('render', ''))]   # 3-view median: the judged view keeps its .vN name
  v['photo'] = v_(room and all(x.get('verdict') == 'PASS' for x in room)); v['photo_detail'] = room or pr.get('verdict', 'MISSING')
  c = co.get(i, {}) if isinstance(co, dict) else {}
  rr = c.get('renders', []); v['colour'] = v_(rr and all(x.get('verdict') == 'PASS' for x in rr))
  tp = [x for x in c.get('tops', []) if re.sub(r'\.v\d+(\.png)$', r'\1', str(x.get('render', ''))).endswith(home)]
  v['top'] = v_(tp and all(x.get('verdict') in ('PASS', 'NO_TOPS') for x in tp))
  sh = c.get('sheen', []); v['sheen'] = v_(sh and all(x.get('verdict') == 'PASS' for x in sh))
  pp = [x for x in (pa if isinstance(pa, list) else []) if os.path.basename(x.get('render', '')) == i + home]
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
echo HOUSEHOLD_DONE
