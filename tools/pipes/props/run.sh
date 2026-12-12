#!/bin/bash
# Props pipeline end to end on the GPU machine. Needs pod/setup.sh done and ComfyUI running on :8188.
#   bash run.sh RESULTS_DIR [--only id,id] [--cands N] [--model pixal3d|trellis2]
# For every prop: concept photo -> 3D (generate.py) -> real size + LOD0/1/2 + renders (lod.py, Blender)
# -> webp textures + meshopt (gltf-transform) -> CLIP quality check (qa/score.py) -> best candidate to final/.
F=0; trap 'F=$((F+1)); echo "STEP_FAILED line $LINENO"' ERR   # lint S7: a failed step must not end in a clean DONE (pod would log rc=0)
BP0=$BACKPLATE; set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); R=$1; shift
GT="$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"
mkdir -p $R/props $R/final
# --shots-only: final/*_bl.glb already there (e.g. copied from a finished pod's results): photo bar + use checks only
if [ "$1" = "--shots-only" ]; then SHOTSONLY=1; fi
# ONLY=quern,hand_axe: lab runs on a few items (others and their controls skipped)
want() { [ -z "$ONLY" ] || echo ",$ONLY," | grep -q ",$1,"; }
if [ -z "$SHOTSONLY" ]; then
if [ "$1" = "--lod-only" ]; then shift; LODONLY=1; else python3 $P/generate.py $P/props.json $W/ComfyUI $R/props "$@"; fi
python3 - "$P/props.json" "$R" > $R/items.txt <<'EOF'
import json, sys, os, glob
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]
for p in cfg['props']:
  for g in sorted(glob.glob('%s/props/%s/raw_*.glb' % (R, p['id']))):
    c = g.rsplit('_', 1)[1].split('.')[0]
    print(p['id'], c, p['size'], p['tris'], 2048 if p['size'] > 3 else 1024, 1 if p.get('anchored') else 0)
EOF
while read id c size tris tex anch; do
  d=$R/props/$id/c$c; mkdir -p $d
  ANCHORED=$anch $W/blender/blender -b -P $P/lod.py -- $R/props/$id/raw_$c.glb $d $id $size $tris $tex $R/props/$id/concept_$c.png > $d/blender.log 2>&1 || { echo "LOD FAIL $id $c"; tail -5 $d/blender.log; continue; }
  $GT webp $d/$id.glb $d/${id}_bl.glb --quality 80 > /dev/null && $GT meshopt $d/${id}_bl.glb $d/$id.glb --level high > /dev/null
  echo "LOD OK $id $c $(du -k $d/$id.glb | cut -f1)KB"
done < $R/items.txt
python3 - "$P/props.json" "$R" > $R/qa_items.json <<'EOF'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for p in cfg['props']:
  for c in range(8):
    d = '%s/props/%s/c%d' % (R, p['id'], c)
    if not os.path.exists(d + '/lod.json'): continue
    out.append({'id': p['id'], 'name': p['name'], 'cand': c, 'ref': '%s/props/%s/concept_%d.png' % (R, p['id'], c), 'tris': p['tris'],
                'lod': d + '/lod.json', 'renders': [d + '/view_%s.png' % v for v in ('front', 'side', 'back', 'lod2_far')]})
print(json.dumps(out))
EOF
python3 $(dirname $P)/qa/score.py $R/qa_items.json $R/qa
python3 - "$R" <<'EOF'
import json, sys, shutil, os
R = sys.argv[1]; best = {}
for r in json.load(open(R + '/qa/qa.json')):
  if r['id'] not in best or r['score'] > best[r['id']]['score']: best[r['id']] = r
for i, r in best.items():
  shutil.copy('%s/props/%s/c%d/%s.glb' % (R, i, r['cand'], i), '%s/final/%s.glb' % (R, i))
  shutil.copy('%s/props/%s/c%d/%s_bl.glb' % (R, i, r['cand'], i), '%s/final/%s_bl.glb' % (R, i))
  shutil.copy('%s/qa/qa_%s_%d.jpg' % (R, i, r['cand']), '%s/final/qa_%s.jpg' % (R, i))
json.dump(best, open(R + '/final/best.json', 'w'), indent=1)
print('BEST', json.dumps({k: (v['cand'], v['fidelity'], v['realism'], v['verdict']) for k, v in best.items()}))
EOF
[ -n "$LODONLY" ] && touch $R/final/pass2 && [ -f $R/final/pass2.seen ] && touch $R/final/pass2b; [ -n "$LODONLY" ] && touch $R/final/pass2.seen
fi
# natural things made of many natural pieces: built from real scans (props/assemble.py), replacing image-to-3D output
# (10 Dec: image-to-3D firewood/hearth read as 3D renders beside real photos). props.json "gen": "assemble:RECIPE"
python3 -c "import json;[print(p['id'],p['gen'].split(':')[1],p.get('tris',12000)) for p in json.load(open('$P/props.json'))['props'] if p.get('gen','').startswith('assemble:') and (not '$ONLY' or p['id'] in '$ONLY'.split(','))]" | while read id rec tris; do
  rm -f $R/final/${id}_bl.glb $R/final/${id}.glb   # a failed build must not leave the OLD model to be judged (qlab7/8 11 Dec: a crash shipped era1v5's quern twice)
  for s in 1 2 3; do
    mkdir -p $R/assembled; TRIS=$((tris * 2)) $W/blender/blender -b -P $P/assemble.py -- $rec ${id} $R/assembled/s$s $s /workspace/scan_cache > $R/assembled/${id}_s$s.log 2>&1
    grep '^ASSEMBLE' $R/assembled/${id}_s$s.log | cut -c1-200; grep -q '^ASSEMBLE_DONE' $R/assembled/${id}_s$s.log || { echo "ASSEMBLE FAIL $id $s"; grep -A4 Traceback $R/assembled/${id}_s$s.log | tail -n 5; }
  done
  [ -f $R/assembled/s1/${id}_bl.glb ] || continue
  cp $R/assembled/s1/${id}_bl.glb $R/final/${id}_bl.glb
  $GT webp $R/final/${id}_bl.glb $R/final/${id}.w.glb --quality 82 > /dev/null && $GT meshopt $R/final/${id}.w.glb $R/final/${id}.glb --level high > /dev/null; rm -f $R/final/${id}.w.glb
done
# shared wear layer (12 Dec owner gap sheet: quern too clean, pot plastic-even): common/weathering.py bakes crevice grime,
# edge wear, colour variation, soot / lichen into each LOD0's colour texture. props.json "weather": "PRESET k=v ..." ; WEATHER=0 skips
[ "${WEATHER:-1}" = 1 ] && python3 -c "import json;[print(p['id'],p['weather']) for p in json.load(open('$P/props.json'))['props'] if p.get('weather') and (not '$ONLY' or p['id'] in '$ONLY'.split(','))]" | while read id wx; do
  [ -f $R/final/${id}_bl.glb ] || continue
  $W/blender/blender -b -P $(dirname $P)/common/weathering.py -- $R/final/${id}_bl.glb $R/final/${id}_wx_bl.glb $wx 2>&1 | grep '^WEATHER' && [ -s $R/final/${id}_wx_bl.glb ] || { echo "WEATHER FAIL $id"; continue; }
  mv $R/final/${id}_wx_bl.glb $R/final/${id}_bl.glb; mv -f $R/final/${id}_wx_bl.glb.weather.json $R/final/${id}.weather.json 2>/dev/null
  $GT webp $R/final/${id}_bl.glb $R/final/${id}.w.glb --quality 82 > /dev/null && $GT meshopt $R/final/${id}.w.glb $R/final/${id}.glb --level high > /dev/null; rm -f $R/final/${id}.w.glb
done
# containers: open end found by rays, flipped if mouth-down, mouth cut if image-to-3D capped it (props/hollow.py);
# the game glb is rebuilt from the fixed _bl
python3 -c "import json;[print(p['id']) for p in json.load(open('$P/props.json'))['props'] if p.get('use')=='container']" | while read id; do
  [ -f $R/final/${id}_bl.glb ] || continue
  $W/blender/blender -b -P $P/hollow.py -- $R/final/${id}_bl.glb $R/final/${id}_h_bl.glb 2>&1 | grep '^HOLLOW' || { echo "HOLLOW FAIL $id"; continue; }
  mv $R/final/${id}_h_bl.glb $R/final/${id}_bl.glb
  $GT webp $R/final/${id}_bl.glb $R/final/${id}.w.glb --quality 82 > /dev/null && $GT meshopt $R/final/${id}.w.glb $R/final/${id}.glb --level high > /dev/null; rm -f $R/final/${id}.w.glb
done
# baked light out of every generated albedo (white glare patches, owner 10 Dec) + blotch gate (qa/delight.py)
mkdir -p $R/final/delight
for g in $R/final/*_bl.glb; do [ -f "$g" ] || continue; id=$(basename $g _bl.glb); case $id in *_use) continue;; esac; want $id || continue
  $W/blender/blender -b -P $(dirname $P)/qa/delight.py -- $g $R/final/${id}_d_bl.glb $R/final/delight/$id.json 2>&1 | grep '^DELIGHT' | cut -c1-200; [ "${PIPESTATUS[1]}" = 0 ] || { echo "DELIGHT FAIL $id"; continue; }   # grep's status, not cut's (lint_pipes E4)
  [ -f $R/final/${id}_d_bl.glb ] && mv $R/final/${id}_d_bl.glb $g
  $GT webp $g $R/final/${id}.w.glb --quality 82 > /dev/null && $GT meshopt $R/final/${id}.w.glb $R/final/${id}.glb --level high > /dev/null; rm -f $R/final/${id}.w.glb
done
# low sheen written into every final glb (qa/low_spec.py: dry natural materials get KHR specular 0.3, owner 11 Dec)
python3 $(dirname $P)/qa/low_spec.py $R/final/*.glb | cut -c1-120
# photo bar on the finalists: studio shot (how real objects are photographed for reference) + in-situ shot,
# both scored against real photos of the thing; result lands in final/photo/photo_ref.json
mkdir -p $R/final/shots
for g in $R/final/*_bl.glb; do [ -f "$g" ] || continue; id=$(basename $g _bl.glb); want $id || continue
  $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/${id}_studio.png late_afternoon 640 studio > /dev/null 2>&1
  ev=$(python3 -c "import json;print(next((str(p.get('field_elev','')) for p in json.load(open('$P/props.json'))['props'] if p['id']=='$id'),''))")   # props.json field_elev: things photographed from above (querns, hearths)
  bp=$(python3 -c "import json;print(next((p.get('backplate','') for p in json.load(open('$P/props.json'))['props'] if p['id']=='$id'),''))")   # props.json backplate: where the thing is really found (flint on a stony shore, not orange leaf litter)
  bp=${bp:-$BP0}; if [ -n "$bp" ]; then export BACKPLATE=$bp; else unset BACKPLATE; fi
  se=$(python3 -c "import json;print(next((p.get('shot_env','') for p in json.load(open('$P/props.json'))['props'] if p['id']=='$id'),''))")   # e.g. GROUND_PATCH=0 where the backplate ground reads better than a graded scan
  if [ -n "$ev" ]; then env $se UPMASK=1 CAM_ELEV=$ev $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/${id}_field.png late_afternoon 640 > /dev/null 2>&1
  else env $se UPMASK=1 $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/${id}_field.png late_afternoon 640 > /dev/null 2>&1; fi
done
# controls: a REAL scanned object of the same kind (Poly Haven CC0) through the same shot. If the control fails the
# image-stat checks, the shot/renderer is off, not the asset (10 Dec: every prop read low-contrast vs museum photos)
mkdir -p $R/controls
python3 - "$P/props.json" "$R/controls" <<'PY'
import json, sys, os, urllib.request
cfg = json.load(open(sys.argv[1])); D = sys.argv[2]; UA = {'User-Agent': 'tidewright-pipeline'}
for m in sorted({p['control'] for p in cfg['props'] if p.get('control') and (not os.environ.get('ONLY') or p['id'] in os.environ['ONLY'].split(','))}):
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
  $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $d/$m.gltf $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/control_${m}_studio.png late_afternoon 640 studio > /dev/null 2>&1 || true
  # big outdoor subjects (logs, boulders, fire rings) are photographed where they lie: their control is the field shot
  bp=$(python3 -c "import json;print(next((p.get('backplate','') for p in json.load(open('$P/props.json'))['props'] if p.get('control')=='$m'),''))")   # the control is shot where its item is
  bp=${bp:-$BP0}; if [ -n "$bp" ]; then export BACKPLATE=$bp; else unset BACKPLATE; fi
  se=$(python3 -c "import json;print(next((p.get('shot_env','') for p in json.load(open('$P/props.json'))['props'] if p.get('control')=='$m'),''))")
  env $se UPMASK=1 $W/blender/blender -b -P $(dirname $P)/qa/prop_shot.py -- $d/$m.gltf $W/src/public/tex/pbr $W/src/public/sky $R/final/shots/control_${m}_field.png late_afternoon 640 > /dev/null 2>&1 || true
done
python3 - "$P/props.json" "$R" > $R/final/photo_items.json <<'EOF'
import json, sys, os
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]
out = []
for p in cfg['props']:
  if os.environ.get('ONLY') and p['id'] not in os.environ['ONLY'].split(','): continue
  if not os.path.exists('%s/final/%s_bl.glb' % (R, p['id'])): continue
  rs = [f for f in ('%s/final/shots/%s_studio.png' % (R, p['id']), '%s/final/shots/%s_field.png' % (R, p['id'])) if os.path.exists(f)]
  it = {'id': p['id'], 'query': p.get('photo_query', p['name']), 'n': 30, 'renders': rs}
  for k_ in ('not', 'not_title'):
    if p.get('photo_' + k_): it[k_] = p['photo_' + k_]   # per-item reference filters (museum shots on white, junk titles)
  ctl = '%s/final/shots/control_%s_%s.png' % (R, p.get('control', '-'), p.get('shot', 'studio'))
  if p.get('control') and os.path.exists(ctl): it['renders'] = [ctl] + rs; it['control'] = ctl
  out.append(it)
print(json.dumps(out))
EOF
python3 $(dirname $P)/qa/photo_ref.py $R/final/photo_items.json $R/final/photo || true
# object colour (build thread's invent/colour_gate.py): the item's own pixels vs the objects in real photos; catches
# bleached/pale items that whole-frame stats miss (owner 11 Dec: pale quern, white sledge)
python3 -c "import json,os;print(json.dumps([dict(id=i['id'],query=i['query'],renders=[r for r in i['renders'] if r.endswith('_studio.png') and '/control_' not in r],tops=[r for r in i['renders'] if r.endswith('_field.png') and '/control_' not in r],glbs=['$R/final/%s.glb' % i['id']],**({'top_control': i['control'].replace('_studio.png','_field.png')} if i.get('control') and os.path.exists(i['control'].replace('_studio.png','_field.png')) else {})) for i in json.load(open('$R/final/photo_items.json'))]))" > $R/final/colour_items.json
python3 $(dirname $P)/qa/colour_gate.py $R/final/colour_items.json $R/final/photo/colour.json > $R/final/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/final/colour.log)"
# "pasted" gate (qa/paste_gate.py, owner 11 Dec "objects look placed or pasted"): contact darkening, focus vs the ground
# beside the base, grain, shade cast, broken base edge; on every field shot incl. controls (needs UPMASK renders)
python3 $(dirname $P)/qa/paste_gate.py $R/final/shots/*_field.png --json $R/final/photo/paste.json | cut -c1-260 || true
grep -h '^COLOUR' $R/final/colour.log | cut -c1-200 || true
# usability: what each item is for, measured and checked (water held, grip, seat, one-person carry)
mkdir -p $R/final/use
python3 -c "import json;[print(p['id'],p.get('use_check',p.get('use','none')),p.get('density',1000)) for p in json.load(open('$P/props.json'))['props'] if (not '$ONLY' or p['id'] in '$ONLY'.split(','))]" | while read id use dens; do
  [ -f $R/final/${id}_bl.glb ] || continue
  $W/blender/blender -b -P $(dirname $P)/qa/use_props.py -- $R/final/${id}_bl.glb $R/final/use/${id}_use_bl.glb $use $dens $R/final/use/${id}.json 2>&1 | grep '^USE' || echo "USE FAIL $id"
done
# real-world rules (qa/world_rules.py, owner 11 Dec): solids never inside solids, rests on the ground, stable, holds water
mkdir -p $R/final/world
python3 -c "import json;[print(p['id'],p.get('use_check',p.get('use','none'))) for p in json.load(open('$P/props.json'))['props'] if (not '$ONLY' or p['id'] in '$ONLY'.split(','))]" | while read id use; do
  [ -f $R/final/${id}_bl.glb ] || continue
  case $use in container|bag|store) k=container;; *) k=item;; esac
  ss=''; case $(python3 -c "import json;print([p.get('gen','') for p in json.load(open('$P/props.json'))['props'] if p['id']=='$id'][0])") in assemble:branch_pile|assemble:stone_ring) [ -f $R/assembled/s1/${id}_bl.glb ] && ss=$R/assembled/s1/${id}_bl.glb;; esac   # piles: judge stacking on the pre-join pieces
  WR_CONTAIN_USE=$use WR_STACK_SRC=$ss BLENDER_CMD=$W/blender/blender $W/blender/blender -b -P $(dirname $P)/qa/world_rules.py -- $R/final/world/${id}.json $R/final/${id}_bl.glb $k 2>&1 | grep '^WORLD_RULES' || echo "WORLD_RULES ERROR $id"
done
# ONE checklist (tools/pipes/ITEM_CHECKLIST.md): own uses + contents into the glb root tw, then every shared gate's
# result per item into final/verdict/<id>.json and qa/use_gate.py as the last word (only USE_GATE PASS is shown)
mkdir -p $R/final/verdict
python3 - "$P/props.json" "$R" "$(dirname $P)/qa" <<'EOF'
import json, sys, os, subprocess
cfg = json.load(open(sys.argv[1])); R = sys.argv[2]; Q = sys.argv[3]; sys.path.insert(0, Q); import tw_meta
def J(p):
  try: return json.load(open(p))
  except Exception: return None
ph = J(R + '/final/photo/photo_ref.json') or {}; co = J(R + '/final/photo/colour.json') or {}; pa = {os.path.basename(r['render']): r for r in (J(R + '/final/photo/paste.json') or [])}
for p in cfg['props']:
  i = p['id']
  if os.environ.get('ONLY') and i not in os.environ['ONLY'].split(','): continue
  if not os.path.exists('%s/final/%s.glb' % (R, i)): continue
  meta = {k: p[k] for k in ('type', 'uses', 'contents') if k in p}
  for g in ('%s/final/%s.glb' % (R, i), '%s/final/%s_bl.glb' % (R, i)):
    if os.path.exists(g) and meta: tw_meta.write(g, meta)
  v = {}
  fr = [r for r in (ph.get(i) or {}).get('renders', []) if r['render'].endswith('/%s_field.png' % i)]
  v['photo'] = fr[0].get('verdict') if fr else None
  c = co.get(i) or {}
  rs = [r for r in c.get('renders', []) if '/control_' not in r['render']]; v['colour'] = 'PASS' if rs and all(r.get('verdict') == 'PASS' for r in rs) else ('FAIL' if rs else None)
  tp = [t for t in c.get('tops', []) if '/control_' not in t['render']]; v['top'] = 'PASS' if tp and all(t.get('verdict') in ('PASS', 'NO_TOPS') for t in tp) else ('FAIL' if tp else None)
  sh = c.get('sheen', []); v['sheen'] = 'PASS' if sh and all(x.get('verdict') == 'PASS' for x in sh) else ('FAIL' if sh else None)
  pr = pa.get('%s_field.png' % i); v['paste'] = pr.get('verdict') if pr else None
  dl = J('%s/final/delight/%s.json' % (R, i)); ims = dl.get('images', []) if isinstance(dl, dict) else (dl or [])
  v['patches'] = (dl.get('verdict') if isinstance(dl, dict) and dl.get('verdict') else ('PASS' if ims and all(x.get('patches_after', 1) <= 0.005 for x in ims) else None))
  u = J('%s/final/use/%s.json' % (R, i)); v['use'] = (u.get('verdict') if isinstance(u, dict) else None)
  w_ = J('%s/final/world/%s.json' % (R, i)); v['world'] = (w_.get('verdict') if isinstance(w_, dict) else None)
  json.dump(v, open('%s/final/verdict/%s.json' % (R, i), 'w'), indent=1)
  subprocess.run(['python3', Q + '/use_gate.py', '%s/final/%s.glb' % (R, i), '--type', p.get('type', '_default'), '--verdict', '%s/final/verdict/%s.json' % (R, i), '--json', '%s/final/verdict/%s.use_gate.json' % (R, i)])
EOF
trap - ERR; if [ $F = 0 ]; then echo PROPS_DONE; else echo PROPS_DONE "with $F failed step(s)"; exit 1; fi
