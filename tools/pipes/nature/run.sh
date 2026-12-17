#!/bin/bash
# Living nature pipeline (plants + animals) on a pipeline pod (pod/setup.sh done; ComfyUI on :8188 for image animals):
#   bash run.sh RESULTS_DIR [id ...]          (ids from nature/species.json; none = all)
# plants : Poly Haven scan WITH its leaf cut-outs (phfetch.py) -> one plant of a set (pick.py) -> game budget
#          (scatter/cards.py for trees, scatter/prep.py for herbs) -> plant.py (fruit, uses, yields, stages, wind, use check)
# animals: real scan, or concept photo + TRELLIS.2 (props/generate.py, standing pose, legs visible) -> delight ->
#          quad_rig.py (anatomy, skeleton, weights, gait + behaviour clips, rig gates)
# both   : low sheen -> meshopt -> studio + field shots (real backplate where the thing lives) -> photo bar vs real
#          photos with a real-scan control through the same renderer -> colour, top, sheen, paste, patches -> use_gate
#          (ITEM_CHECKLIST.md) -> final/verdict.json
set -eE; trap 'echo "RUN_FAIL line $LINENO: $BASH_COMMAND"' ERR
export REF_SOURCE=${REF_SOURCE:-commons}   # 13 Dec: Commons answers again with a named contact (hukg42); species photos from Commons + oi:<Class> Open Images alternatives
W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; shift; IDS="$*"
for f in $P/*.py $Q/*.py; do python3 -m py_compile $f; done
n1=$(grep -c "<<'PY'$" $0); n2=$(grep -c '^PY$' $0); [ $n1 = $n2 ] || { echo "HEREDOC MISMATCH $n1 $n2"; exit 1; }
BL=${BL:-$W/blender/blender}; GT=${GT:-"$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"}; SRCP=$(dirname $(dirname $P)); SRCP=$(dirname $SRCP)
TEX=$SRCP/public/tex/pbr; SKY=$SRCP/public/sky; PH=$R/ph; mkdir -p $R/items $R/final $R/photo $PH
python3 - "$P/species.json" "$R" $IDS <<'PY'
import json, sys, os
d = json.load(open(sys.argv[1])); R = sys.argv[2]; ids = sys.argv[3:]
items = [dict(x, _cls='plant') for x in d['plants']] + [dict(x, _cls='animal') for x in d['animals']]
items = [x for x in items if not ids or x['id'] in ids]
json.dump(items, open(R + '/items.json', 'w'), indent=1)
for plan, style in (('quad', d['animal_style']), ('fish', d['fish_style']), ('bird', d['bird_style'])):   # one concept style per body plan
  gen = [{'id': a['id'], 'name': a['name'], 'size': a.get('scale_to_total_m', 1.0), 'tris': 40000, 'prompt': a['src']['prompt'], 'avoid': a['src'].get('avoid', []),
          'photo_query': a['photo']['query'].split('|')[0].strip()} for a in items if a['_cls'] == 'animal' and a['src'].get('gen') == 'image' and a.get('plan', 'quad') == plan]
  json.dump({'style': style, 'props': gen}, open(R + '/gen_%s.json' % plan, 'w'), indent=1)
open(R + '/todo.txt', 'w').write('\n'.join('%s %s %s' % (x['_cls'], x['id'], x['src'].get('scan') or 'image') for x in items) + '\n')
open(R + '/controls.txt', 'w').write('\n'.join(sorted({x['photo']['control_scan'] for x in items if x['photo'].get('control_scan')})) + '\n')   # no control_scan = no real scan of this species: fixed photo bar
print('ITEMS', len(items))
PY
J() { python3 -c "import json,sys; x=next(i for i in json.load(open('$R/items.json')) if i['id']=='$1'); v=eval('x'+sys.argv[1]); print('' if v is None else v)" "$2" 2>/dev/null || true; }
# image animals: concept photos (Z-Image, CLIP + real-photo typicality) -> TRELLIS.2 meshes
for gp in quad fish bird; do
  if grep -q '"props":\[{' <(tr -d '\n ' < $R/gen_$gp.json) && [ "${NOGEN:-0}" != 1 ]; then
    python3 $(dirname $P)/props/generate.py $R/gen_$gp.json $W/ComfyUI $R/gen --model ${MODEL3D:-trellis2} --cands ${CANDS:-2} --faces 80000 || echo "GEN FAIL $gp"
    # keep the concept photos with the results (13 Dec: dog/cat came out statue-like and the concepts were not pushed)
    python3 -c "
import glob, os, sys
from PIL import Image
for f in glob.glob('$R/gen/*/concept_*.png'):
  o = f[:-4] + '_small.jpg'
  if not os.path.exists(o): Image.open(f).convert('RGB').resize((384, 384)).save(o, quality=85)
" 2>/dev/null || true
  fi
done
while read cls id scan; do
  [ -z "$id" ] && continue; mkdir -p $R/items/$id
  TR_=$(J $id "['src'].get('tex_res', '1k')"); [ -z "$TR_" ] && TR_=1k; SD_=$PH/$scan; [ "$TR_" != 1k ] && SD_=$PH/${scan}_$TR_   # 13 Dec: close deadwood shots read soft at 1k (detail z -2)
  if [ "$scan" != image ] && [ "$scan" != None ]; then python3 $P/phfetch.py $scan $SD_ $TR_ > $R/items/$id/fetch.log 2>&1 || { echo "FETCH FAIL $id"; continue; }; fi
  if [ $cls = plant ]; then
    d=$R/items/$id/c0; mkdir -p $d; src=$SD_/$scan.gltf; obj=$(J $id "['src'].get('object')")
    F_=$(J $id "['fruit']['scan']"); [ -n "$F_" ] && python3 $P/phfetch.py $F_ $PH/$F_ 1k > /dev/null 2>&1
    if [ -n "$obj" ]; then env $(J $id ".get('src',{}).get('env',{})" | python3 -c "import sys,ast; d=ast.literal_eval(sys.stdin.read().strip() or '{}'); print(' '.join('%s=%s' % kv for kv in d.items()))") $BL -b -P $P/pick.py -- $src $d/pick.glb $obj > $d/pick.log 2>&1; src=$d/pick.glb; fi
    tris=$(J $id "['src']['tris']"); split=$(J $id "['src'].get('split', 0)")
    if [ "$(J $id "['src']['path']")" = grow ]; then   # grown form + photographed leaf sprigs (leafgen.py on the GPU)
      [ "$(J $id "['src'].get('leaf')")" = draw ] && [ ! -s $d/leaf/${id}_atlas.png ] && { python3 $P/leafdraw.py $P/species.json $id $d/leaf > $d/leaf.log 2>&1 || echo "LEAFDRAW FAIL $id"; grep -h "^LEAFDRAW" $d/leaf.log || true; }   # simple narrow leaves: drawn on CPU
      [ -s $d/leaf/${id}_atlas.png ] || { python3 $P/leafgen.py $P/species.json $id $d/leaf $W/ComfyUI > $d/leaf.log 2>&1 || echo "LEAFGEN FAIL $id"; grep -h "^LEAFGEN" $d/leaf.log || true; }
      # bark scan not among the game's committed materials (oak, birch): fetch it like materials/fetch.py does
      bk=$(J $id "['grow']['bark']"); BT=$TEX
      if [ ! -f $TEX/${bk}_d.webp ]; then echo "{\"materials\": [{\"id\": \"$bk\"}]}" > $d/bark.json; python3 $(dirname $P)/materials/fetch.py $d/bark.json $R/tex 1024 > $d/bark.log 2>&1 || echo "BARK FAIL $id $bk"; BT=$R/tex; fi
      $BL -b -P $P/grow.py -- $P/species.json $id $d/leaf/${id}_atlas.png $BT $d/base.glb > $d/base.log 2>&1 || echo "GROW FAIL $id"; grep -h "^GROW" $d/base.log | cut -c1-300 || true
    elif [ "$(J $id "['src']['path']")" = crop ]; then   # field patch from photographed stalks, real sowing density
      [ -s $d/leaf/${id}_atlas.png ] || { python3 $P/leafgen.py $P/species.json $id $d/leaf $W/ComfyUI > $d/leaf.log 2>&1 || echo "LEAFGEN FAIL $id"; grep -h "^LEAFGEN" $d/leaf.log || true; }
      $BL -b -P $P/crop.py -- $P/species.json $id $d/leaf/${id}_atlas.png $d/base.glb > $d/base.log 2>&1 || echo "CROP FAIL $id"; grep -h "^CROP" $d/base.log | cut -c1-300 || true
      # the photo is of a field, not of one tile: a 7 m patch with a thinned margin, built the same way, for shots only
      PATCH=10 FEATHER=1.5 $BL -b -P $P/crop.py -- $P/species.json $id $d/leaf/${id}_atlas.png $d/base_shot.glb > $d/base_shot.log 2>&1 \
        && $BL -b -P $P/plant.py -- $P/species.json $id $d/base_shot.glb $PH $d/shotfit > $d/shotfit.log 2>&1 || echo "CROP SHOT FAIL $id"
    elif [ "$(J $id "['src']['path']")" = cards ]; then env $(J $id ".get('src',{}).get('env',{})" | python3 -c "import sys,ast; d=ast.literal_eval(sys.stdin.read().strip() or '{}'); print(' '.join('%s=%s' % kv for kv in d.items()))") $BL -b -P $(dirname $P)/scatter/cards.py -- $src $d/base.glb $tris $id > $d/base.log 2>&1 || echo "CARDS FAIL $id"
    else $BL -b -P $(dirname $P)/scatter/prep.py -- $src $d/base.glb $tris $id $split > $d/base.log 2>&1 || echo "PREP FAIL $id"; fi
    $BL -b -P $P/plant.py -- $P/species.json $id $d/base.glb $PH $d/fit > $d/build.log 2>&1 || true
    grep -h "^PLANT" $d/build.log || { echo "PLANT FAIL $id"; tail -3 $d/build.log; }
  else
    if [ "$scan" = image ]; then cands=$(ls $R/gen/$id/raw_*.glb 2>/dev/null || true); else cands=$SD_/$scan.gltf; fi
    # STATIC_FROM=<old results dir>: re-rig the rest-pose meshes an earlier pod already generated and delit (no GPU
    # generation; image-to-3D raw glbs are never pushed, the static rest meshes are)
    if [ -n "${STATIC_FROM:-}" ] && ls $STATIC_FROM/items/$id/c*/fit/${id}_static_bl.glb > /dev/null 2>&1; then
      mkdir -p $R/static/$id; for f in $STATIC_FROM/items/$id/c*/fit/${id}_static_bl.glb; do c=$(basename $(dirname $(dirname $f))); cp $f $R/static/$id/raw_$c.glb; done
      cands=$(ls $R/static/$id/raw_*.glb); scan=static; fi
    k=0; for raw in $cands; do d=$R/items/$id/c$k; mkdir -p $d/fit; k=$((k + 1)); src=$raw
      if [ "$scan" = image ]; then   # image-to-3D albedo carries the concept photo's light (people lesson: G 0.8 keeps contrast)
        DELIGHT_G=0.8 ROUGH_DEFER=1 $BL -b -P $Q/delight.py -- $raw $d/raw_d.glb $d/delight_raw.json > $d/delight_raw.log 2>&1 && [ -s $d/raw_d.glb ] && src=$d/raw_d.glb; fi
      # roughness is NOT floored here: the rig floors it per region (eyes, nose, lips keep their gloss; qa/gloss_regions.py)
      # scans: white-patch repair before rigging (delight can't round-trip a skinned, animated glb)
      # static re-rig: the mesh was delit by the earlier run; carry its patch report (white-patch gate) over
      if [ "$scan" = static ]; then cp $STATIC_FROM/items/$id/c$((k - 1))/delight_raw.json $d/delight_raw.json 2>/dev/null || cp $STATIC_FROM/items/$id/c0/delight_raw.json $d/delight_raw.json 2>/dev/null || true; fi
      if [ "$scan" != image ] && [ "$scan" != static ]; then ROUGH_DEFER=1 DELIGHT_MODE=patch $BL -b -P $Q/delight.py -- $raw $d/raw_d.glb $d/delight_raw.json > $d/delight_raw.log 2>&1 && [ -s $d/raw_d.glb ] && src=$d/raw_d.glb; fi
      RIG=quad_rig.py; PLAN=$(J $id "['plan']"); [ "$PLAN" = fish ] && RIG=fish_rig.py; [ "$PLAN" = bird ] && RIG=bird_rig.py
      QR_STATIC=$([ "$scan" = static ] && echo 1 || echo 0) $BL -b -P $P/$RIG -- $P/species.json $id $src $d/fit > $d/build.log 2>&1 || true
      if grep -q -E "^(ANIMAL|FISH|BIRD)" $d/build.log; then grep -h -E "^(ANIMAL|FISH|BIRD)" $d/build.log | cut -c1-300; else echo "RIG FAIL $id $k"; grep -m3 -E "Error|line [0-9]+" $d/build.log || true; fi   # a pipe's status is cut's: the old '|| RIG FAIL' never ran (lint_pipes)
    done
  fi
  for d in $R/items/$id/c*; do g=$d/fit/${id}_bl.glb; [ -s $g ] || continue
    if [ $cls = animal ]; then g=$d/fit/${id}_static_bl.glb; cp $d/delight_raw.json $d/fit/delight.json 2>/dev/null || true   # shots + texture gates on the rest-pose mesh
    else DELIGHT_MODE=patch $BL -b -P $Q/delight.py -- $g $g $d/fit/delight.json > $d/delight.log 2>&1 || echo "DELIGHT FAIL $id"; fi
    if [ -s $d/shotfit/${id}_bl.glb ]; then   # crops: photographed as a field (same atlas, same patch repair)
      DELIGHT_MODE=patch $BL -b -P $Q/delight.py -- $d/shotfit/${id}_bl.glb $d/shotfit/${id}_bl.glb $d/shotfit/delight.json > /dev/null 2>&1; g=$d/shotfit/${id}_bl.glb; fi
    $GT meshopt $d/fit/${id}_bl.glb $d/fit/$id.glb --level high > /dev/null 2>&1 || echo "PACK FAIL $id"
    export BACKPLATE=$(J $id "['photo']['backplate']") CAM_ELEV=$(J $id "['photo']['cam_elev']") GROUND_PATCH=$(J $id "['photo'].get('ground_patch', 1)")
    # habitat ground: arid species get desert ground under them and stones (not moss) as contact cover
    unset GROUND_PATCH_TEX FIELD_CONTACT_SET FIELD_CONTACT; gt_=$(J $id "['photo'].get('ground_tex')"); cs_=$(J $id "['photo'].get('contact_set')"); fc_=$(J $id "['photo'].get('contact')")
    [ -n "$fc_" ] && export FIELD_CONTACT=$fc_   # birds: 0 (13 Dec p63: contact grass clumps hid the rooster's and mallard's feet like a staged tuft)
    [ -n "$gt_" ] && export GROUND_PATCH_TEX=$gt_; [ -n "$cs_" ] && export FIELD_CONTACT_SET=$cs_   # animals: 0 (the patch edge read as a dark ring round the deer, owner gap sheet 12 Dec)
    $BL -b -P $Q/prop_shot.py -- $g $TEX $SKY $d/shot.png late_afternoon 640 studio > $d/shot.log 2>&1 || echo "SHOT FAIL $id"
    fi_=$(J $id "['photo'].get('field_inside', 0)")   # crops: camera stands inside the field (13 Dec p62: a field patch shot from outside read as a carpet tile, -10)
    rt_=$([ $cls = animal ] && echo 0 || echo 1)   # plants stand on stems: grounding judged on contact points (qa/prop_shot ROOTED)
    ROOTED=$rt_ FIELD_INSIDE=$fi_ UPMASK=1 $BL -b -P $Q/prop_shot.py -- $g $TEX $SKY $d/field.png late_afternoon 640 > $d/field.log 2>&1 || echo "FIELD FAIL $id"
    $BL -b -P $Q/blotch_audit.py -- $d/audit.json $g > $d/audit.log 2>&1 || echo "AUDIT FAIL $id"
    echo "OK $id $(basename $d) $(grep -o '"verdict": "[A-Z]*"' $d/fit/fit.json | head -1)"
  done
done < $R/todo.txt
# controls: real scans through the same shots (plants: the untouched scan itself; animals: a real scanned animal)
mkdir -p $R/ctl
[ "${CTL:-1}" = 1 ] && while read cs; do [ -z "$cs" ] && continue
  python3 $P/phfetch.py $cs $PH/$cs 1k > /dev/null 2>&1; BP=$(python3 -c "import json; print(next(i['photo']['backplate'] for i in json.load(open('$R/items.json')) if i['photo'].get('control_scan')=='$cs'))")
  CE=$(python3 -c "import json; print(next(i['photo']['cam_elev'] for i in json.load(open('$R/items.json')) if i['photo'].get('control_scan')=='$cs'))")
  export GROUND_PATCH=$(python3 -c "import json; print(next(i['photo'].get('ground_patch', 1) for i in json.load(open('$R/items.json')) if i['photo'].get('control_scan')=='$cs'))")
  unset GROUND_PATCH_TEX FIELD_CONTACT_SET FIELD_CONTACT   # the control gets its species' habitat ground too
  gt_=$(python3 -c "import json; print(next(i['photo'].get('ground_tex') or '' for i in json.load(open('$R/items.json')) if i['photo'].get('control_scan')=='$cs'))"); [ -n "$gt_" ] && export GROUND_PATCH_TEX=$gt_
  cs_=$(python3 -c "import json; print(next(i['photo'].get('contact_set') or '' for i in json.load(open('$R/items.json')) if i['photo'].get('control_scan')=='$cs'))"); [ -n "$cs_" ] && export FIELD_CONTACT_SET=$cs_
  $BL -b -P $(dirname $P)/invent/ctl.py -- $PH/$cs/$cs.gltf $R/ctl/${cs}_bl.glb > $R/ctl/$cs.log 2>&1 \
    && BACKPLATE=$BP CAM_ELEV=$CE $BL -b -P $Q/prop_shot.py -- $R/ctl/${cs}_bl.glb $TEX $SKY $R/ctl/${cs}_shot.png late_afternoon 640 studio >> $R/ctl/$cs.log 2>&1 \
    && BACKPLATE=$BP CAM_ELEV=$CE UPMASK=1 $BL -b -P $Q/prop_shot.py -- $R/ctl/${cs}_bl.glb $TEX $SKY $R/ctl/${cs}_field.png late_afternoon 640 >> $R/ctl/$cs.log 2>&1 || echo "CTL FAIL $cs"
done < $R/controls.txt
python3 - "$R" > $R/photo_items.json <<'PY'
import json, sys, glob
R = sys.argv[1]; out = []; seen = set()
for it in json.load(open(R + '/items.json')):
  ph = it['photo']; k = 'shot' if ph.get('shot') == 'studio' else 'field'   # fish are photographed as specimens, not lying on a forest floor
  out.append({'id': it['id'], 'query': ph['query'], 'n': 24, 'not_title': ph.get('not_title', []), 'need_title': ph.get('need_title', []), 'not': ph.get('not', []), 'renders': sorted(glob.glob('%s/items/%s/c*/%s.png' % (R, it['id'], k)))})
  cs = ph.get('control_scan')
  if cs and cs not in seen:
    seen.add(cs); out.append({'id': 'control_' + cs, 'query': ph.get('control_query', ph['query']), 'n': 24, 'not_title': ph.get('not_title', []), 'not': ph.get('not', []), 'renders': ['%s/ctl/%s_field.png' % (R, cs)], 'control': '%s/ctl/%s_field.png' % (R, cs)})
print(json.dumps(out))
PY
[ "${PHOTO:-1}" = 1 ] && for t in 1 2 3; do python3 $Q/photo_ref.py $R/photo_items.json $R/photo > $R/photo_ref.log 2>&1 && break; echo "PHOTO_REF try $t: $(tail -1 $R/photo_ref.log)"; sleep $((t * 120)); done
grep -h "^PHOTO_REF" $R/photo_ref.log || true
python3 -c "import json,sys,glob; R=sys.argv[1]; print(json.dumps([{'id': it['id'], 'query': it['photo']['query'], 'renders': sorted(glob.glob('%s/items/%s/c*/shot.png' % (R, it['id']))), 'tops': sorted(glob.glob('%s/items/%s/c*/field.png' % (R, it['id']))), 'glbs': sorted(glob.glob('%s/items/%s/c*/fit/%s_bl.glb' % (R, it['id'], it['id']))), 'top_control': ('%s/ctl/%s_field.png' % (R, it['photo']['control_scan'])) if it['photo'].get('control_scan') else None} for it in json.load(open(R + '/items.json'))]))" $R > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
# real-world rules (shared qa/world_rules.py, owner 11 Dec): no solid through another in any clip frame (legs through
# legs, body into the ground when lying), rests on the ground, stands. Animals = skinned figure with all their clips.
for g in $R/items/*/c*/fit/*_bl.glb; do
  case $g in *_static_bl.glb) continue;; esac
  [ -s "$g" ] || continue   # no glb built: the unmatched glob made d='items/*/c*' (p42: 'ambiguous redirect', 12 Dec)
  d=$(dirname $(dirname $g)); id=$(basename $g _bl.glb); k=item; [ "$(J $id "['kind']")" = animal ] && k=figure
  # the exported animal played the way the game plays it (skin, weights, clips, feet, hinges, behaviour; animal_check.py)
  if [ $k = figure ] && [ "$(J $id "['plan']")" != fish ] && [ "$(J $id "['plan']")" != bird ]; then
    python3 $P/animal_check.py $g $d/animal_check.json > $d/animal_check.log 2>&1 || echo "ANIMAL_CHECK ERROR $id"; cut -c1-300 $d/animal_check.log; fi
  BLENDER_CMD=$BL timeout 2400 $BL -b -P $Q/world_rules.py -- $d/world.json $g $k > $d/world.log 2>&1 || echo "WORLD_RULES ERROR $id"
  grep -h "^WORLD_RULES" $d/world.log | cut -c1-300 || true
  python3 $Q/glb_audit.py $g --json $d/glb_audit.json > $d/glb_audit.log 2>&1 || echo "GLB_AUDIT FAIL $id $(basename $d)"   # shared material audit (spec, sheen, metal, rough, albedo)
done
SRC_QA=$Q python3 - "$R" <<'PY'
import json, sys, os, glob, shutil
sys.path.insert(0, os.environ['SRC_QA']); import paste_gate as pg, use_gate
R = sys.argv[1]; J = lambda p: json.load(open(p)) if os.path.exists(p) else {}
GA = lambda d: next(iter(J(d + '/glb_audit.json').values()), {})   # glb_audit.json is keyed by glb path
ph = J(R + '/photo/photo_ref.json'); col = J(R + '/photo/colour.json'); out = {}
for it in json.load(open(R + '/items.json')):
  i = it['id']; ctl = ph.get('control_' + str(it['photo'].get('control_scan')), {}); c0r = (ctl.get('renders') or [{}])[0].get('p_photo') if ctl.get('verdict') == 'PASS' else None; rows = []
  for d in sorted(glob.glob('%s/items/%s/c*' % (R, i))):
    g = '%s/fit/%s_bl.glb' % (d, i)
    if not os.path.exists(g): continue
    fit = J(d + '/fit/fit.json').get('fit', {'verdict': 'MISSING', 'issues': ['no build']})
    k_ = 'shot' if it['photo'].get('shot') == 'studio' else 'field'
    pr = next((x for x in ph.get(i, {}).get('renders', []) if x['render'] == '%s/%s.png' % (d, k_)), {'verdict': 'MISSING', 'issues': ['no photo check']})
    pis = list(pr.get('issues', []))
    if c0r is not None and pr.get('p_photo') is not None:   # realness relative to the real-scan control (LESSONS 11 Dec)
      pis = [x for x in pis if not x.startswith('reads as a 3D render')]
      if pr['p_photo'] < c0r - 0.5: pis.append('reads more like a render than the real-scan control (%+.1f vs %+.1f)' % (pr['p_photo'], c0r))
    cr = next((x for x in col.get(i, {}).get('renders', []) if x['render'] == d + '/shot.png'), None)
    tp = next((x for x in col.get(i, {}).get('tops', []) if x['render'] == d + '/field.png'), None)
    sh = next((x for x in col.get(i, {}).get('sheen', []) if x['glb'] == g), None)
    if it.get('plan') == 'fish': pa = {'verdict': 'PASS', 'issues': [], 'note': 'n/a: lives in open water, never rests on a surface'}
    else: pa = pg.check(d + '/field.png', 'ground') if os.path.exists(d + '/field.png.up.png') else {'verdict': 'MISSING', 'issues': ['no mask']}
    dl = J(d + '/fit/delight.json'); dls = dl if isinstance(dl, list) else dl.get('images', []) if isinstance(dl, dict) else []
    gates = {'photo': 'PASS' if pr.get('verdict') and not pis else 'FAIL', 'colour': (cr or {}).get('verdict'), 'top': (tp or {}).get('verdict'), 'sheen': (sh or {}).get('verdict'),
             'paste': pa.get('verdict'), 'patches': (dl.get('verdict') if isinstance(dl, dict) and dl.get('verdict') else 'PASS' if all(x.get('blotch_after', 0) < 0.01 and x.get('patches_after', 0) < 0.01 for x in dls) else 'FAIL') if dl else None,
             'use': fit.get('verdict'), 'world': J(d + '/world.json').get('verdict'), 'audit': GA(d).get('verdict'), 'played': J(d + '/animal_check.json').get('verdict')}
    wr = J(d + '/world.json').get('rules', {})
    ug = use_gate.check(g, None, gates); json.dump(ug, open(d + '/use_gate.json', 'w'), indent=1)
    issues = ['build: ' + x for x in fit.get('issues', [])] + ['photo: ' + x for x in pis] + ['colour: ' + x for x in (cr or {}).get('issues', [])] + \
             ['top: ' + x for x in (tp or {}).get('issues', [])] + ['pasted: ' + x for x in pa.get('issues', [])] + ['world %s: %s' % (k, '; '.join(v.get('issues', [])) or str(v.get('worst', ''))[:200]) for k, v in wr.items() if v.get('verdict') == 'FAIL'] + ['checklist: ' + x for x in ug['fails'] if not x.startswith('gate ')] + \
             ['material: %s %s' % (x.get('rule'), x.get('msg')) for x in (GA(d).get('issues') or []) if x.get('sev') == 'FAIL'] + \
             ['played %s: %s' % (k, v) for k, v in (J(d + '/animal_check.json').get('reasons') or {}).items()]
    if it['photo'].get('control_scan') and ctl.get('verdict') != 'PASS': issues.append('control %s fails the photo bar: fix the shot first' % it['photo']['control_scan'])
    rows.append({'cand': os.path.basename(d), 'gates': gates, 'use_gate': ug['verdict'], 'photo_rank': pr.get('clip_rank'), 'realness': pr.get('p_photo'), 'issues': issues, 'verdict': 'PASS' if not issues and ug['verdict'] == 'PASS' else 'FIX'})
  rows.sort(key=lambda r: (r['verdict'] != 'PASS', len(r['issues'])))
  out[i] = {'best': rows[0] if rows else None, 'all': rows, 'control': ctl.get('verdict')}
  if rows:
    d = '%s/items/%s/%s' % (R, i, rows[0]['cand'])
    for f, nm in (('fit/%s.glb' % i, i + '.glb'), ('fit/fit.json', i + '_fit.json'), ('shot.png', i + '_shot.png'), ('field.png', i + '_field.png'), ('fit/poses.png', i + '_poses.png')):
      if os.path.exists(d + '/' + f): shutil.copy(d + '/' + f, R + '/final/' + nm)
json.dump(out, open(R + '/final/verdict.json', 'w'), indent=1)
print('VERDICT', json.dumps({k: (v['best'] or {}).get('verdict') for k, v in out.items()}), 'controls', {k: v['control'] for k, v in out.items()})
PY
echo NATURE_DONE
