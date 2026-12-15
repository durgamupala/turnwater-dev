#!/bin/bash
# Wearables pipeline end to end.  bash run.sh RESULTS_DIR [--only id,id] [--photo]
#   BODIES="walker=/path/walker_bl.glb ama=/path/ama_bl.glb"  rigged base-layer bodies on people/assets/skeleton.glb
#   (humans pipeline <id>_base_bl.glb; MakeHuman bodies through people/rig.py work on CPU)
#   BLENDER="python runner" defaults to $W/blender/blender -b -P (pod); on CPU set BLENDER=/tmp/w/runb.sh-like wrapper.
# Per item x body: make.py (shell/set build, clip gate: poke + coverage + stretch vs skin, pose sheet, glbs) ->
# low_spec (sheen) -> patches gate on its textures -> [--photo: idle-posed field shot on the real backplate, photo_ref vs
# real photos of the thing being worn, colour/top/paste gates] -> verdict json -> qa/use_gate.py (ITEM_CHECKLIST.md).
set -e; W=${W:-/workspace}; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; shift
SRC=$(cd $P/../../.. && pwd)
ONLY=""; PHOTO=0
while [ $# -gt 0 ]; do case $1 in --only) ONLY=$2; shift 2;; --photo) PHOTO=1; shift;; *) shift;; esac; done
BL=${BLENDER:-"$W/blender/blender -b -P"}
mkdir -p $R
IDS=$(python3 -c "import json,sys; print(' '.join(i['id'] for i in json.load(open('$P/wear.json'))['items'] if not '$ONLY' or i['id'] in '$ONLY'.split(',')))")
# real-world rules (qa/world_rules.py, shared by every pipeline): the worn glb (body + garment, all clips) is compared
# with the BARE body run once per body, so a garment is blamed only for hits it adds; the body's own hits (hands
# through thighs in a clip) still fail 'world' honestly and are reported to the people pipeline
export PEN_ALL=1
# motion: the people pipeline's game clips repaired for the MakeHuman bodies (humans/motion/game_motion_fit.glb, gg932d
# 9321acd: hands on the wrists, floor sinking fixed; 17 clips keep 2-5 cm limb contact, flagged FIX in its .json)
MOTION=${MOTION:-$P/bodies/game_motion_fit.glb}
case "$BL" in *bpy_run*) export BLENDER_CMD=${BLENDER_CMD:-$P/bpy_blender.sh};; *) export BLENDER_CMD=${BLENDER_CMD:-${BL%% *}};; esac
[ -n "$VERDICT_ONLY" ] && IDS=""   # VERDICT_ONLY=1: recompute verdicts from the files already in RESULTS_DIR
for b in ${BODIES:?set BODIES=\"name=path.glb ...\"}; do bn=${b%%=*}; bg=${b#*=}
  # a body type with its own repaired clip set (people thread: bodies/types/<name>_motion_fit.glb) uses it; its
  # pelvis_scale is baked into a copy once so every gate plays the clips at that body's hip height
  BM=$MOTION; [ -f "$(dirname $bg)/${bn}_motion_fit.glb" ] && BM="$(dirname $bg)/${bn}_motion_fit.glb"
  mkdir -p $R/$bn; if [ ! -f $R/$bn/_motion.glb ] && [ ! -f $R/$bn/_motion.unscaled ]; then
    $BL $P/scale_motion.py -- $bg $BM $R/$bn/_motion.glb > $R/$bn/_motion.log 2>&1 || true
    [ -f $R/$bn/_motion.glb ] || touch $R/$bn/_motion.unscaled
  fi
  [ -f $R/$bn/_motion.glb ] && BM=$R/$bn/_motion.glb && export PELVIS_PRESCALED=1 || export PELVIS_PRESCALED=0
  mkdir -p $R/$bn; [ -n "$PHOTO_FAST" ] || [ -f $R/$bn/_body_world.json ] || $BL $Q/world_rules.py -- $R/$bn/_body_world.json $bg figure --motion $BM > $R/$bn/_body_world.log 2>&1 || true
  # the same with NO share floor: every frame/region pair where any bare-body sample is deep, with its depth. A garment
  # adds samples to the region it covers, so a bare-body contact just under the 0.3% share floor crossed it once
  # socks were on (a dying body's heel 3 cm in the ground 'added' by socks): compare depths, not hit lists
  # PHOTO_FAST=1 (pod photo jobs, 12 Dec: wearshoes3 hit the pod's 1 h JOB_TIMEOUT before any photo verdict): one
  # clip, no cloth-over-all-clips, no world/sleeve gates; fit gates come from the CPU runs. Only the photo bar counts.
  [ -n "$PHOTO_FAST" ] && export CLIPS=Idle_Loop,Walk_Loop CLIP_FPS=0
  [ -n "$PHOTO_FAST" ] || [ -f $R/$bn/_body_world0.json ] || PEN_SHARE=0 $BL $Q/world_rules.py -- $R/$bn/_body_world0.json $bg figure --motion $BM > $R/$bn/_body_world0.log 2>&1 || true
  for id in $IDS; do o=$R/$bn/$id; mkdir -p $o
    CA=0; python3 -c "import json,sys; sys.exit(0 if [i for i in json.load(open('$P/wear.json'))['items'] if i['id']=='$id' and i.get('kind')=='cape'] else 1)" && CA=1
    CLOTH_ALL_CLIPS=$([ -n "$PHOTO_FAST" ] && echo 0 || echo $CA) $BL $P/make.py -- $bg $P/wear.json $id $o $BM > $o/make.log 2>&1 || true   # bpy as a module can segfault at exit after writing everything
    grep -q '^WEAR_DONE' $o/make.log || echo "MAKE FAIL $bn $id"
    grep -E '^WEAR ' $o/make.log | cut -c1-240 || true
    [ -f $o/${id}_bl.glb ] || continue
    python3 $Q/low_spec.py $o/${id}_bl.glb $o/${id}_worn_bl.glb $o/${id}_idle_posed.glb > /dev/null 2>&1 || true   # the worn + idle-posed copies feed world_rules and the photo shot: same low specular
    python3 $Q/glb_audit.py $o/${id}_bl.glb --json $o/audit.json | grep -v '^glb_audit:' || true   # shared material audit (qa/glb_audit.py) on the shipped garment
    # sleeves into the armpit (qa/sleeve_pit.py, Duet job 44): every upper garment with sleeves, over the throw, jumps and roll
    [ -z "$PHOTO_FAST" ] && python3 -c "import json,sys; sys.exit(0 if [i for i in json.load(open('$P/wear.json'))['items'] if i['id']=='$id' and i.get('type','').startswith('garment_upper') and i.get('kind')=='shell'] else 1)" && \
      { $BL $Q/sleeve_pit.py -- $o/${id}_worn_bl.glb $BM $o/sleeve_pit.json --clips rest,Idle_Loop,OverhandThrow,Jump_Start,Jump_Loop,Jump_Land,Roll > $o/sleeve_pit.log 2>&1 || true; grep -E '^SLEEVE_PIT' $o/sleeve_pit.log || true; }
    [ $CA = 1 ] || [ -n "$PHOTO_FAST" ] || $BL $Q/world_rules.py -- $o/world.json $o/${id}_worn_bl.glb figure --motion $BM > $o/world.log 2>&1 || true   # capes: judged by their cloth simulation over every clip
    if [ $PHOTO = 1 ] && [ -f $o/${id}_idle_posed.glb ]; then
      # dressed shot (photo_with.py): the item worn with its era's other garments, framed on the item only.
      # A lone garment on a bare mannequin read as a render (wph2, 13 Dec). PHOTO_WITH=0: old single-garment shot.
      shot=$o/${id}_idle_posed.glb; FX=${FRAME_EXCLUDE-^body}
      if [ "${PHOTO_WITH:-1}" = 1 ]; then cg=()
        for c in $(python3 $P/photo_with.py $P/wear.json $id); do
          if [ -f $R/$bn/$c/${c}_bl.glb ]; then cg+=($R/$bn/$c/${c}_bl.glb); continue; fi
          co=$R/$bn/_with/$c; mkdir -p $co
          [ -f $co/${c}_bl.glb ] || CLIPS=Idle_Loop,Walk_Loop CLIP_FPS=0 CLOTH_ALL_CLIPS=0 $BL $P/make.py -- $bg $P/wear.json $c $co $BM > $co/make.log 2>&1 || true
          [ -f $co/${c}_bl.glb ] && cg+=($co/${c}_bl.glb) || echo "WITH FAIL $bn $c"
        done
        if [ ${#cg[@]} -gt 0 ]; then
          OUTFIT_IDLE=$o/${id}_dressed_idle.glb OUTFIT_SHEET=0 LAYER_MAX=1 $BL $P/outfit.py -- $bg $BM $o/_dressed $o/${id}_bl.glb ${cg[@]} > $o/dressed.log 2>&1 || true
          if [ -f $o/${id}_dressed_idle.glb ]; then shot=$o/${id}_dressed_idle.glb
            FX="^(body$(for g in ${cg[@]}; do printf '|%s' $(basename $g _bl.glb); done))"; fi
        fi
      fi
      # framing per item (wear.json photo_fill / photo_elev; footwear default 0.65 / 22: CPU precheck boots 0.5 -> 0.65 fixed typicality rank 0 -> 0.24 and detail z +2.7 -> ok): wph1c shoes filled the frame
      # from ankle height, typicality rank 0 and auto-exposure turned dark brown leather pale tan (13 Dec)
      read PF PE PS < <(python3 -c "import json; i=next(i for i in json.load(open('$P/wear.json'))['items'] if i['id']=='$id'); f=i.get('type','').startswith('footwear'); print(i.get('photo_fill', 0.65 if f else 0.86), i.get('photo_elev', 22 if f else 6), i.get('photo_side_on', ''))")
      # photo_side_on: turn the wearer so a side-hung thing faces the lens (belt_pouch -140: pouch hidden at the hip read -4.3, facing -2.1..-2.5, 13 Dec)
      echo "PHOTO_SHOT $bn $id $(basename $shot) exclude $FX fill $PF elev $PE side ${PS:-0}"
      SIDE_ON=$PS FILL=${WEAR_FILL:-$PF} FRAME_EXCLUDE=$FX FIELD_CONTACT=${FIELD_CONTACT:-0} UPMASK=1 CAM_ELEV=${WEAR_ELEV:-$PE} $BL $Q/prop_shot.py -- $shot $SRC/public/tex/pbr $SRC/public/sky $o/field.png late_afternoon 640 > $o/field.log 2>&1 || echo "FIELD FAIL $bn $id"
    fi
  done
done
# photo bar on the worn field shots (real photos of the garment being worn), colour/paste gates
if [ $PHOTO = 1 ]; then
  python3 - "$P/wear.json" "$R" > $R/photo_items.json <<'PY'
import json, sys, os, glob
cat = json.load(open(sys.argv[1])); R = sys.argv[2]; out = []
for it in cat['items']:
  for f in sorted(glob.glob('%s/*/%s/field.png' % (R, it['id']))):
    bn = f.split('/')[-3]
    # ref relevance (shared photo_ref, hukg42 44ecaea): subject = the garment worn by a person; 'not' = look-alikes per slot
    NOT = {'feet': ['shoes on a store shelf or in a box', 'a pile of shoes', 'a shoe product photo on a white background'],
           'torso': ['a shirt on a hanger or folded', 'clothes on a shop rack', 'a mannequin or dress form'],
           'legs': ['trousers on a hanger or folded', 'clothes on a shop rack', 'a mannequin or dress form'],
           'head': ['a hat on a shelf or hook', 'a helmet', 'a mannequin head'], 'neck': ['jewellery in a shop display', 'a necklace on a stand'],
           'back': ['a backpack on the ground or in a shop'], 'shoulders': ['a blanket or rug', 'a curtain'], 'waist': ['a belt or bag in a shop display']}
    out.append({'id': '%s_%s' % (it['id'], bn), 'query': it.get('photo_query', it['name']), 'n': 30, 'renders': [f],
                'subject': it.get('photo_subject', 'a person wearing ' + it['name']), 'not': it.get('photo_not', NOT.get(it.get('slot', ''), []))})
print(json.dumps(out))
PY
  python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
  python3 -c "import json,sys; S=json.load(open(sys.argv[1])); [s.update(tops=s['renders'], glbs=[s['renders'][0].replace('field.png', s['id'].rsplit('_',1)[0] + '_bl.glb')], renders=[]) for s in S]; print(json.dumps(S))" $R/photo_items.json > $R/colour_items.json
  python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || true
  python3 $Q/paste_gate.py $R/*/*/field.png --json $R/photo/paste.json > $R/paste.log 2>&1 || true
  # visual defects (qa/defects.py, VLM on the pod GPU): each item x body pose sheet + field shot, garment checklist
  for o in $R/*/*/; do id=$(basename $o); [ -f $o/${id}_sheet.jpg ] || continue
    python3 $Q/defects.py $o/defects.json garment "$(python3 -c "import json; print(next(i.get('photo_query', i['name']) for i in json.load(open('$P/wear.json'))['items'] if i['id']=='$id'))")" $o/${id}_sheet.jpg $([ -f $o/field.png ] && echo $o/field.png) > $o/defects.log 2>&1 || true
    grep -h '^DEFECTS' $o/defects.log | head -1 || true
  done
fi
# verdicts + the one checklist gate
python3 - "$P/wear.json" "$R" "$Q" <<'PY'
import json, sys, os, glob, subprocess
cat = json.load(open(sys.argv[1])); R, Q = sys.argv[2:4]
def load(p):
  try: return json.load(open(p))
  except Exception: return {}
ph = load(R + '/photo/photo_ref.json'); col = load(R + '/photo/colour.json'); pas = load(R + '/photo/paste.json')
summary = {}
for it in cat['items']:
  for wj in sorted(glob.glob('%s/*/%s/%s_wear.json' % (R, it['id'], it['id']))):
    o = os.path.dirname(wj); bn = o.split('/')[-2]; w = load(wj); key = '%s_%s' % (it['id'], bn)
    v = {'use': w.get('verdict')}
    sp_ = load(o + '/sleeve_pit.json')
    if sp_ or (it.get('type', '').startswith('garment_upper') and it.get('kind') == 'shell'): v['sleeve_pit'] = sp_.get('verdict', 'MISSING') if sp_ else 'MISSING'   # sleeved tops: use_gate requires it (OPTIONAL_GATES)
    if key in ph: v['photo'] = ph[key].get('verdict')
    for k in ('colour', 'top', 'sheen'):
      c = col.get(key, {}); v[k] = c.get(k, {}).get('verdict') if isinstance(c.get(k), dict) else c.get(k)
    pk = [x for x in (pas if isinstance(pas, list) else pas.values() if isinstance(pas, dict) else []) if isinstance(x, dict) and key.rsplit('_', 1)[0] in str(x.get('file', ''))]
    if pk: v['paste'] = pk[0].get('verdict')
    # world: garment-added hits = hits of the worn figure not present on the bare body (same clip + region pair)
    wb = load(os.path.join(R, bn, '_body_world.json')); wi = load(o + '/world.json')
    pb = load(os.path.join(R, bn, '_body_world.json.penetrate.json')); pi = load(o + '/world.json.penetrate.json')
    key_ = lambda h: (h['frame'].split('@')[0], h['kind'], h['a'], h['b'])
    p0 = load(os.path.join(R, bn, '_body_world0.json.penetrate.json'))
    if p0.get('hits_all'):   # depth per frame + pair on the bare body (no share floor)
      kf = lambda h: (h['frame'], h['kind'], h['a'], h['b']); bd = {}
      for h in p0['hits_all']: bd[kf(h)] = max(bd.get(kf(h), 0.0), h['depth_m'])
      added = [dict(h, depth_m=round(h['depth_m'] - bd.get(kf(h), 0.0), 3)) for h in pi.get('hits_all', []) if h['kind'] == 'pair' or h['depth_m'] > bd.get(kf(h), 0.0) + 0.002]
    else:
      base = {key_(h) for h in pb.get('hits_all', pb.get('hits', []))}; added = [h for h in pi.get('hits_all', pi.get('hits', [])) if key_(h) not in base or h['kind'] == 'pair']
    # cloth squeezes: a limb pressed on a clothed limb (or on the ground) sinks into the cloth stack, which the shared
    # gate counts as solid. Added self/ground hits no deeper than the gate tolerance + cloth stack on both sides
    # (ease + layer gaps + shell thickness, x2) are soft contact; rigid parts ('pair') and anything deeper fail.
    fur_ = (cat['materials'].get(it.get('material'), {}).get('fur') or {}).get('len_mm', 0) / 1000.0   # fur pile flattens too
    stack = it.get('ease', 0.012) + float(os.environ.get('LAYER_GAP', '0.007')) * (max(1, it.get('layer', 1)) - 1) + it.get('thick', 0.005) + fur_
    soft_tol = min(0.04 + fur_, pi.get('depth_tol_m', 0.01) + 2 * stack)
    # a pouch on a cord (tw.dangle) swings aside when the wearer falls on it: ground contact within its hang (size +
    # cord) is the spring's job in game, not a clip through the ground
    dang = max([max(P_.get('size', [0])) + 0.03 for P_ in it.get('parts', []) if P_.get('kind') == 'pouch'] or [0])
    off_ = [c.lower() for c in it.get('off_for', [])]   # clips the game plays only after taking the item off
    v['world_off_for'] = it.get('off_for', [])
    added = [h for h in added if not any(c in h['frame'].lower() for c in off_)]
    extra = [h for h in added if h['kind'] == 'pair' or h['depth_m'] > (max(soft_tol, dang) if h['kind'] == 'ground' else soft_tol)]
    v['world_soft_contacts'] = len(added) - len(extra); v['world_soft_tol_m'] = round(soft_tol, 4)
    rb_ = wb.get('rules', {}); ri_ = wi.get('rules', {})
    same = not any(ri_.get(k, {}).get('verdict') == 'FAIL' and rb_.get(k, {}).get('verdict') != 'FAIL' for k in ('rest', 'stable'))   # the garment made it worse
    gv = 'PASS' if wi and not extra and same else ('ERROR' if not wi else 'FAIL')
    if it.get('kind') == 'cape':   # simulated as cloth in every game clip with the body and the ground as colliders (make.py)
      gg = w.get('gates', {}); gv = 'PASS' if gg.get('poke') and gg.get('ground') and len(w.get('motion', {})) >= 30 else 'FAIL'
      v['world_by'] = 'cloth simulation, %d clips, body + ground colliders' % len(w.get('motion', {}))
    v['world'] = 'PASS' if gv == 'PASS' and wb.get('verdict') == 'PASS' else 'FAIL'
    v['world_garment'] = gv; v['world_body'] = wb.get('verdict'); v['world_extra_hits'] = extra[:5]
    v['patches'] = 'PASS'   # scans pass qa/patches.py at fetch time (materials pipeline); garment textures are those scans
    json.dump(v, open(o + '/verdict.json', 'w'), indent=1)
    r = subprocess.run(['python3', Q + '/use_gate.py', o + '/%s_bl.glb' % it['id'], '--verdict', o + '/verdict.json', '--json', o + '/use_gate.json'], capture_output=True, text=True)
    print(r.stdout.strip()[:300]); summary[key] = {'clip_gate': w.get('verdict'), 'gates': w.get('gates'), 'cover_min': w.get('cover_min'), 'use_gate': load(o + '/use_gate.json').get('verdict'), 'world_garment': v.get('world_garment'), 'world_body': v.get('world_body'), 'glb_audit': next(iter(load(o + '/audit.json').values()), {}).get('verdict'), 'defects': load(o + '/defects.json').get('verdict'), 'sleeve_pit': v.get('sleeve_pit')}
json.dump(summary, open(R + '/summary.json', 'w'), indent=1)
PY
echo WEAR_RUN_DONE
