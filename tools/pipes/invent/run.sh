#!/bin/bash
# Invention pipeline end to end on a pipeline pod (pod/setup.sh done, ComfyUI on :8188):
#   bash run.sh RESULTS_DIR [id ...]
# engine spec -> brief (brief.py) -> concept photos + image-to-3D (props/generate.py), and the engine form crafted from
# scanned materials (craft.py) -> real size + LODs (props/lod.py)
# -> becomes the engine's invention and is measured against it (fit.py) -> webp + meshopt -> CLIP fidelity (qa/score.py)
# -> standard photo shot under the captured sky (qa/prop_shot.py) -> photo bar against real photos, with a control
# (a real scanned object of the same craft through the same renderer) (qa/photo_ref.py) -> verdict.json per item.
set -eE; trap 'echo "RUN_FAIL line $LINENO: $BASH_COMMAND"' ERR; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; shift
# parse every pipeline script up front: a comment that swallows code otherwise only shows as a missing file much later
for f in $P/*.py $Q/*.py; do python3 -m py_compile $f; done
# texel density: a building-sized invention spreads one atlas over ~300 m2, so towers bake at 4k (~250 px/m)
texres() { { grep -qE '"form": "(tower|dugout|raft|cart|travois|skytram|glassbridge)"|"pipeline": "works"' $1 || python3 -c "import json,sys; sys.exit(0 if float(json.load(open('$1')).get('size') or 0) >= 6 else 1)" 2>/dev/null; } && echo 4096 || echo 2048; }   # also anything >= 6 m (station 64 m at 2k: material crops detail z -2.3)   # big things need the texels (a 4.6 m hull at 2k is 440 px/m)
GT="$W/node/bin/node $W/gt/node_modules/.bin/gltf-transform"; BL=$W/blender/blender; SRC=$W/src
# indoor things (spec photo.room {"room": "modern", "place": "table"}) are photographed where they live: household's
# room_shot.py (real room geometry + scans, table/floor/wall), fetched from the household branch when not merged here;
# their real-scan control goes through the same room (highward paper glider, 12 Dec: grass fields read z +6 too busy)
room_of() { python3 -c "import json,sys; r=json.load(open(sys.argv[1])).get('photo',{}).get('room') or {}; print('%s %s' % (r.get('room','modern'), r.get('place','table')) if r else '')" "$1" 2>/dev/null || true; }
room_py() { local f=$(dirname $P)/household/room_shot.py; [ -s $f ] || { mkdir -p $(dirname $f); curl -fsSL -o $f https://raw.githubusercontent.com/durgamupala/turnwater-dev/claude/project-thread-j3sr4e/tools/pipes/household/room_shot.py || rm -f $f; }; echo $f; }
field_shot() {   # glb out item.json [log]: room shot for photo.room items, else the outdoor prop_shot field (env set by caller)
  local rm=$(room_of "$3"); if [ -n "$rm" ]; then read rr rp <<< "$rm"; UPMASK=1 ROOM=$rr PLACE=$rp $BL -b -P $(room_py) -- "$1" "$2" 640
  else UPMASK=1 WATERLINE=$WL $BL -b -P $Q/prop_shot.py -- "$1" $SRC/public/tex/pbr $SRC/public/sky "$2" late_afternoon 640; fi; }
mkdir -p $R/props $R/final $R/shots
python3 $P/brief.py ${SPECS:-$P/specs} $R/items.json "$@"   # SPECS=tools/pipes/vehicles/specs for vehicles
mkdir -p $R/blk; python3 - "$R" > $R/blk/ids.txt <<'PY'
import json, sys, os
for it in json.load(open(sys.argv[1] + '/items.json'))['props']:
  json.dump(it, open('%s/blk/%s.json' % (sys.argv[1], it['id']), 'w')); os.makedirs('%s/props/%s' % (sys.argv[1], it['id']), exist_ok=True); print(it['id'])
PY
if [ "${PHOTO_ONLY:-0}" != 1 ]; then   # PHOTO_ONLY=1: re-judge an existing run (models, shots and crops kept)
if [ "${IMG:-1}" = 1 ]; then   # image-to-3D path (IMG=0 runs the crafted path only)
if [ -n "$BLK_GLB" ]; then   # BLK_GLB=clay|tex (13 Dec, owner: several ways per car, keep the most real): the blockout is our crafted model
  # (clay = shape only, the image model invents the surface; tex = hybrid: our materials, low DENOISE keeps our design)
  while read id; do $BL -b -P $P/craft.py -- $R/blk/$id.json $SRC/public/tex/pbr $R/blk/${id}_craft.glb 1 $(texres $R/blk/$id.json) $R/blk/${id}_craftref.png > $R/blk/${id}_craft.log 2>&1 || { echo "BLK CRAFT FAIL $id"; continue; }
    $BL -b -P $P/blk_glb.py -- $R/blk/${id}_craft.glb $R/blk/$id.png $BLK_GLB > $R/blk/$id.log 2>&1 || echo "BLOCKOUT FAIL $id"; grep BLOCKOUT $R/blk/$id.log; done < $R/blk/ids.txt
else
while read id; do $BL -b -P $P/blockout.py -- $R/blk/$id.json $R/blk/$id.png > $R/blk/$id.log 2>&1 || echo "BLOCKOUT FAIL $id"; grep BLOCKOUT $R/blk/$id.log; done < $R/blk/ids.txt
fi
python3 $P/concept.py $R/items.json $W/ComfyUI $R/props $R/blk --cands ${CANDS:-3} $([ -n "$DENOISE" ] && echo --denoise $DENOISE)
python3 $(dirname $P)/props/generate.py $R/items.json $W/ComfyUI $R/props --cands ${CANDS:-3} --skip-images
fi
# second generator: the engine's exact form built from hand-made parts with scanned wood + rawhide, baked (craft.py);
# image-to-3D flattens see-through lattices, so both paths go through the same gates and the verdict picks
while read id; do for k in $(seq 1 ${CRAFTS:-2}); do c=$((4 + k))
  $BL -b -P $P/craft.py -- $R/blk/$id.json $SRC/public/tex/pbr $R/props/$id/raw_$c.glb $k $(texres $R/blk/$id.json) $R/props/$id/concept_$c.png > $R/props/$id/craft_$c.log 2>&1 || { echo "CRAFT FAIL $id $c"; tail -3 $R/props/$id/craft_$c.log; continue; }
  grep -h CRAFT_ $R/props/$id/craft_$c.log | tail -2
done; done < $R/blk/ids.txt
python3 - "$R" > $R/todo.txt <<'PY'
import json, sys, glob, os
R = sys.argv[1]
for it in json.load(open(R + '/items.json'))['props']:
  json.dump(it, open('%s/props/%s/item.json' % (R, it['id']), 'w'), indent=1)
  for g in sorted(glob.glob('%s/props/%s/raw_*.glb' % (R, it['id']))):
    print(it['id'], g.rsplit('_', 1)[1].split('.')[0], it['size'], it['tris'])
PY
while read id c size tris; do
  d=$R/props/$id/c$c; mkdir -p $d/fit
  POSE=; grep -qE '"form": "(travois|dugout|raft|sledge|cart|plankboat|bicycle|motorcar|glider|biplane|hatchback|lightjet|bus|motorcycle|cargoship|cruiseship|steamtug|truck|coach|locomotive|packsaddle|goodsvan|carriage|roller|lifeboat|helicopter|balloon|speedboat|propplane|submersible|airliner|assembly)"|"pipeline": "works"' $R/props/$id/item.json && POSE=1   # vehicles are built standing as used
  POSE=; grep -qE '"form": "(travois|dugout|raft|sledge|cart|plankboat|bicycle|motorcar|glider|biplane|hatchback|lightjet|bus|motorcycle|cargoship|cruiseship|steamtug|truck|mobilecrane|coach|locomotive|packsaddle|goodsvan|carriage|roller|lifeboat|helicopter|balloon|speedboat|propplane|submersible|airliner|assembly)"' $R/props/$id/item.json && POSE=1   # vehicles are built standing as used
  grep -q '"forms": "highward"' $R/props/$id/item.json && POSE=1   # Highward things too (highward/forms.py)
  # crafted candidates (c5+) carry real scan albedo: no colour match to their own pale preview render (that bleached
  # the sledge grey-white, owner 11 Dec); lod.py colour-matches only image-to-3D output to its concept photo
  KEEP_POSE=$POSE $BL -b -P $SRC/tools/pipes/props/lod.py -- $R/props/$id/raw_$c.glb $d $id $size $tris $([ $c -ge 5 ] && texres $R/props/$id/item.json || echo 1024) $([ $c -ge 5 ] && echo - || echo $R/props/$id/concept_$c.png) > $d/lod.log 2>&1 || { echo "LOD FAIL $id $c"; continue; }
  # works: bake a use history into the colour atlas (common/weathering.py: crevice grime, edge wear, colour variation,
  # soot, lichen, sun-greying; owner gap sheet 12 Dec "too clean"), preset per item from spec fit.weather
  if [ $c -ge 5 ] && grep -q '"pipeline": "works"' $R/props/$id/item.json; then
    WX=$(python3 -c "import json,sys; w=json.load(open(sys.argv[1]))['fit'].get('weather', 'stone'); print(' '.join(w) if isinstance(w, list) else w)" $R/props/$id/item.json)
    $BL -b -P $(dirname $P)/common/weathering.py -- $d/$id.glb $d/$id.glb $WX > $d/weather.log 2>&1 || echo "WEATHER FAIL $id $c"
    grep -h "^WEATHER" $d/weather.log || echo "WEATHER FAIL $id $c (no report)"
  fi
  $GT webp $d/$id.glb $d/${id}_lod_bl.glb --quality 85 > /dev/null
  FIT=$P/fit_body.py; if grep -qE '"form": "(wheelset|roller)"' $R/props/$id/item.json; then FIT=$P/fit.py; fi
  if grep -qE '"form": "(travois|dugout|raft|sledge|cart|plankboat|bicycle|motorcar|glider|biplane|hatchback|lightjet|bus|motorcycle|cargoship|cruiseship|steamtug|truck|mobilecrane|coach|locomotive|packsaddle|goodsvan|carriage|roller|lifeboat|helicopter|balloon|speedboat|propplane|submersible|airliner|assembly)"' $R/props/$id/item.json || grep -q '"forms": "highward"' $R/props/$id/item.json; then FIT=$(dirname $P)/vehicles/fit_vehicle.py; fi   # Highward: + highward/physics.py inside it
  if grep -q '"pipeline": "works"' $R/props/$id/item.json; then FIT=$(dirname $P)/works/fit_works.py; fi   # infrastructure + machines: Veyra-engine works check, moving parts as nodes
  USE_JSON=$R/props/$id/raw_$c.use.json $BL -b -P $FIT -- $d/${id}_lod_bl.glb $R/props/$id/item.json $d/fit > $d/fit.log 2>&1 || { echo "FIT FAIL $id $c"; tail -5 $d/fit.log; continue; }
  # Blender exits 0 on a Python error: a missing output means the script died
  [ -s $d/fit/${id}_bl.glb ] || { echo "FIT FAIL $id $c (no output)"; grep -m1 -A3 -E "Error|Traceback" $d/fit.log || true; continue; }
  # inventions: a theory page from the engine's spec + what the build and the fit measured
  if [ -s $R/props/$id/raw_$c.assembly.json ]; then cp $R/props/$id/raw_$c.assembly.json $d/fit/assembly.json; python3 $P/theory.py $R/props/$id/item.json $d/fit/assembly.json $d/fit/fit.json $d/theory.md || echo "THEORY FAIL $id $c"; fi
  # material sanity before anything is shot or packed: metallic 0, roughness floor; crafted albedo is scan colour with no
  # baked light, so only image-to-3D candidates get their albedo delit
  # metal parts (crafted bicycle steel: craft.py bakes a metal map) keep their metalness; everything else is forced to 0
  MO=$(python3 -c "import json,sys; f=json.load(open(sys.argv[1])).get('fit',{}); print(1 if f.get('form') in ('bicycle', 'motorcar', 'glider', 'biplane', 'hatchback', 'lightjet', 'bus', 'motorcycle', 'cargoship', 'cruiseship', 'steamtug', 'truck', 'mobilecrane', 'coach', 'locomotive', 'packsaddle', 'goodsvan', 'carriage', 'roller', 'lifeboat', 'helicopter', 'balloon', 'speedboat', 'propplane', 'submersible', 'airliner') or f.get('forms') == 'highward' else 0)" $R/props/$id/item.json 2>/dev/null || echo 0)
  # bicycles/cars are photographed in profile, turned three-quarter (photo.side_on degrees)
  export SIDE_ON=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('side_on',''))" $R/props/$id/item.json 2>/dev/null || true)
  # ships are photographed where ships are (spec photo.backplate, e.g. bell_park_pier: open water from a jetty); else prop_shot's default
  BPX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('backplate',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$BPX" ]; then export BACKPLATE=$BPX; else unset BACKPLATE; fi
    unset GROUND_PATCH_TEX FIELD_CONTACT FIELD_GRASS GROUND_PATCH_SCAN WATER_CUT $PREV_ENV; PREV_ENV="$(python3 -c "import json,sys,re; e=json.load(open(sys.argv[1])).get('photo',{}).get('env',{}); print(' '.join(k for k in e if re.fullmatch('[A-Z_]+', k)))" $R/props/$id/item.json 2>/dev/null || true)"; eval "$(python3 -c "import json,sys,re,shlex; e=json.load(open(sys.argv[1])).get('photo',{}).get('env',{}); [print('export %s=%s' % (k, shlex.quote(str(v)))) for k, v in e.items() if re.fullmatch('[A-Z_]+', k)]" $R/props/$id/item.json 2>/dev/null || true)"   # spec photo.env: shot settings where the thing really stands (cars on asphalt, not a dirt patch: owner gap sheet 12 Dec); PREV_ENV unsets the last item's keys (15 Dec works: a motorway's FIELD_INSIDE emptied the next items' frames)
  CEX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('cam_elev',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$CEX" ]; then export CAM_ELEV=$CEX; else unset CAM_ELEV; fi   # big ships: ~15 deg, from a quay
  GPX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('gap',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$GPX" ]; then export GAP=$GPX; else unset GAP; fi   # bridges span a drop (photo.gap 'f0:f1')
  HGX=$(python3 -c "import json,sys; print(1 if json.load(open(sys.argv[1])).get('photo',{}).get('hang') else '')" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$HGX" ]; then export HANG=1; else unset HANG; fi; HDX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('hang_drop',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$HDX" ]; then export HANG_DROP=$HDX; else unset HANG_DROP; fi   # cabins hanging from a rope (photo.hang)
  MATID=$R/props/$id/raw_$c.matid.png METAL_OK=$MO ROUGH_MIN=$([ "$MO" = 1 ] && echo 0.0 || echo 0.45) DELIGHT_MODE=$([ $c -ge 5 ] && echo patch || echo full) $BL -b -P $Q/delight.py -- $d/fit/${id}_bl.glb $d/fit/${id}_bl.glb $d/fit/delight.json > $d/delight.log 2>&1 || echo "DELIGHT FAIL $id $c"
  # vehicles/Highward (MO=1, 13 Dec): no roughness floor. Their per-material roughness is authored (glass 0.05, lacquer 0.08);
  # the era-I floor of 0.45 frosted every car window and roof white under a bright sky (vehicles67 hatchback)
  grep -h "DELIGHT" $d/delight.log | tail -1
  # shared wear layer (12 Dec owner gap sheet: "too clean" everywhere): common/weathering.py bakes crevice grime, edge
  # wear, colour variation (soot, lichen, sun-greying by preset) into the colour texture before any shot. Opt-in per
  # spec: "weather": "PRESET k=v ..." (WEATHER=0 skips)
  WX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('weather',''))" $R/props/$id/item.json 2>/dev/null || true)
  if [ -n "$WX" ] && [ "${WEATHER:-1}" = 1 ]; then
    $BL -b -P $SRC/tools/pipes/common/weathering.py -- $d/fit/${id}_bl.glb $d/fit/${id}_wx_bl.glb $WX > $d/weather.log 2>&1 && [ -s $d/fit/${id}_wx_bl.glb ] \
      && mv $d/fit/${id}_wx_bl.glb $d/fit/${id}_bl.glb && mv -f $d/fit/${id}_wx_bl.glb.weather.json $d/fit/weather.json 2>/dev/null; grep -h '^WEATHER' $d/weather.log | tail -1 || echo "WEATHER FAIL $id $c"
  fi
  # a travois ships lying at rest, crossing on the ground (held up with nobody pulling it, it topples: world_rules
  # settle/stable 12 Dec); its used pose goes into tw.use_pose (vehicles/rest_pose.py)
  if grep -q '"form": "travois"' $R/props/$id/item.json; then $BL -b -P $SRC/tools/pipes/vehicles/rest_pose.py -- $d/fit/${id}_bl.glb $d/fit/${id}_bl.glb > $d/rest.log 2>&1 || echo "REST FAIL $id $c"; fi
  if grep -q '"form": "cart"' $R/props/$id/item.json; then $BL -b -P $SRC/tools/pipes/vehicles/rest_pose.py -- $d/fit/${id}_bl.glb $d/fit/${id}_bl.glb axle > $d/rest.log 2>&1 || echo "REST FAIL $id $c"; fi   # two wheels: parked on its shafts
  if grep -q '"pipeline": "works"' $R/props/$id/item.json; then   # machines: drive the moving parts together (wheel turns the lantern, drum winds the load), check every step part against frame and part against part, write the clips (works/rig.json) into the glb
    $BL -b -P $(dirname $P)/works/rig.py -- $d/fit/${id}_bl.glb $d/fit/${id}_bl.glb $d/fit/rig.json > $d/rig.log 2>&1 || echo "RIG FAIL $id $c"
    grep -h "^RIG" $d/rig.log | tail -1
    # hand-held machines ship set down beside their board (works/rest_pose.py, spec fit.rest); clips still key the working pose
    python3 $(dirname $P)/works/rest_pose.py $d/fit/${id}_bl.glb $d/fit/${id}_bl.glb $R/props/$id/item.json > $d/rest.log 2>&1 || echo "REST FAIL $id $c"
    grep -h "^REST_POSE" $d/rest.log | tail -3
  fi
  $GT meshopt $d/fit/${id}_bl.glb $d/fit/$id.glb --level high > /dev/null || { echo "PACK FAIL $id $c"; continue; }
  [ -f $d/movers.json ] && python3 $(dirname $P)/vehicles/panel_check.py $d/movers.json $d/fit/$id.glb $d/fit/panels.json || true   # hinged panels kept as nodes
  $BL -b -P $Q/prop_shot.py -- $d/fit/${id}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $d/shot.png late_afternoon 640 studio > $d/shot.log 2>&1 || echo "SHOT FAIL $id $c"
  # boats are photographed afloat at their empty draft (fit_vehicle's function.draft_empty_m)
  WL=$(python3 -c "import json,sys; f=json.load(open(sys.argv[1])).get('function',{}); print(f.get('draft_empty_m') or '') if f.get('how')=='floats' else print(f.get('waterline_m') or '')" $d/fit/fit.json 2>/dev/null || true)
    WC=$(python3 -c "import json,sys; f=json.load(open(sys.argv[1])).get('function',{}); print(1 if (f.get('held_l') or 0) > 10 else 0)" $d/fit/fit.json 2>/dev/null || echo 1); export WATER_CUT=$WC
  fg=$d/fit/${id}_bl.glb   # a travois is photographed at rest, crossing down (held up with nobody pulling it, it floats)
  field_shot $fg $d/field.png $R/props/$id/item.json > $d/field.log 2>&1 || echo "FIELD FAIL $id $c"
  # inventions: crops per material class, aimed at that material's part (asm/crop_targets.py), 2 each
  CT=$(python3 $P/asm/crop_targets.py $R/blk/$id.json $d/fit/assembly.json $d/crop_targets.json $R/props/$id/raw_$c.matid.json 2>/dev/null || true); export CROP_MATID=$R/props/$id/raw_$c.matid.png
  if [ -n "$CT" ]; then CROP_TARGETS=$d/crop_targets.json $BL -b -P $P/crops.py -- $d/fit/${id}_bl.glb $d/crop 2 512 > $d/crops.log 2>&1 || echo "CROPS FAIL $id $c"
  else $BL -b -P $P/crops.py -- $d/fit/${id}_bl.glb $d/crop 3 512 > $d/crops.log 2>&1 || echo "CROPS FAIL $id $c"; fi
  $BL -b -P $Q/blotch_audit.py -- $d/audit.json $d/fit/${id}_bl.glb > $d/audit.log 2>&1 || echo "AUDIT FAIL $id $c"
  echo "OK $id $c $(grep -o '"verdict": "[A-Z]*"' $d/fit/fit.json | tail -1)"
done < $R/todo.txt
elif [ "${RESHOOT:-0}" = 1 ]; then   # PHOTO_ONLY=1 RESHOOT=1: same models, new field shots + crops (e.g. another BACKPLATE)
  for d in $R/props/*/c*; do id=$(basename $(dirname $d)); [ -f $d/fit/${id}_bl.glb ] || continue; c=${d##*/c}
    WL=$(python3 -c "import json,sys; f=json.load(open(sys.argv[1])).get('function',{}); print(f.get('draft_empty_m') or '') if f.get('how')=='floats' else print(f.get('waterline_m') or '')" $d/fit/fit.json 2>/dev/null || true)
    WC=$(python3 -c "import json,sys; f=json.load(open(sys.argv[1])).get('function',{}); print(1 if (f.get('held_l') or 0) > 10 else 0)" $d/fit/fit.json 2>/dev/null || echo 1); export WATER_CUT=$WC
    fg=$d/fit/${id}_bl.glb; export SIDE_ON=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('side_on',''))" $R/props/$id/item.json 2>/dev/null || true)
    BPX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('backplate',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$BPX" ]; then export BACKPLATE=$BPX; else unset BACKPLATE; fi
    unset GROUND_PATCH_TEX FIELD_CONTACT FIELD_GRASS GROUND_PATCH_SCAN WATER_CUT $PREV_ENV; PREV_ENV="$(python3 -c "import json,sys,re; e=json.load(open(sys.argv[1])).get('photo',{}).get('env',{}); print(' '.join(k for k in e if re.fullmatch('[A-Z_]+', k)))" $R/props/$id/item.json 2>/dev/null || true)"; eval "$(python3 -c "import json,sys,re,shlex; e=json.load(open(sys.argv[1])).get('photo',{}).get('env',{}); [print('export %s=%s' % (k, shlex.quote(str(v)))) for k, v in e.items() if re.fullmatch('[A-Z_]+', k)]" $R/props/$id/item.json 2>/dev/null || true)"   # spec photo.env: shot settings where the thing really stands (cars on asphalt, not a dirt patch: owner gap sheet 12 Dec); PREV_ENV unsets the last item's keys (15 Dec works: a motorway's FIELD_INSIDE emptied the next items' frames)
    CEX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('cam_elev',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$CEX" ]; then export CAM_ELEV=$CEX; else unset CAM_ELEV; fi   # big ships: ~15 deg, from a quay
  GPX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('gap',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$GPX" ]; then export GAP=$GPX; else unset GAP; fi   # bridges span a drop (photo.gap 'f0:f1')
  HGX=$(python3 -c "import json,sys; print(1 if json.load(open(sys.argv[1])).get('photo',{}).get('hang') else '')" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$HGX" ]; then export HANG=1; else unset HANG; fi; HDX=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('photo',{}).get('hang_drop',''))" $R/props/$id/item.json 2>/dev/null || true); if [ -n "$HDX" ]; then export HANG_DROP=$HDX; else unset HANG_DROP; fi   # cabins hanging from a rope (photo.hang)
      field_shot $fg $d/field.png $R/props/$id/item.json > $d/field.log 2>&1 || echo "FIELD FAIL $id"
    CT=$(python3 $P/asm/crop_targets.py $R/blk/$id.json $d/fit/assembly.json $d/crop_targets.json $R/props/$id/raw_$c.matid.json 2>/dev/null || true); export CROP_MATID=$R/props/$id/raw_$c.matid.png
    if [ -n "$CT" ]; then rm -f $d/crop_*.png; CROP_TARGETS=$d/crop_targets.json $BL -b -P $P/crops.py -- $d/fit/${id}_bl.glb $d/crop 2 512 > $d/crops.log 2>&1 || echo "CROPS FAIL $id"
    else $BL -b -P $P/crops.py -- $d/fit/${id}_bl.glb $d/crop 3 512 > $d/crops.log 2>&1 || echo "CROPS FAIL $id"; fi
    echo "RESHOT $id $(basename $d)"
  done
fi
# controls: the real scanned objects named in the briefs, through the same shot
python3 - "$R" > $R/controls.txt <<'PY'
import json, sys
print('\n'.join(sorted({it['photo']['control_scan'] for it in json.load(open(sys.argv[1] + '/items.json'))['props']} | {e['control_scan'] for it in json.load(open(sys.argv[1] + '/items.json'))['props'] for e in (it['photo'].get('materials') or {}).values()})))
PY
while read cs; do
  python3 $P/polyhaven.py $cs $R/ctl/$cs && $BL -b -P $P/ctl.py -- $R/ctl/$cs/$cs.gltf $R/ctl/${cs}_bl.glb > $R/ctl/$cs.log 2>&1 \
    && $BL -b -P $Q/prop_shot.py -- $R/ctl/${cs}_bl.glb $SRC/public/tex/pbr $SRC/public/sky $R/ctl/${cs}_shot.png late_afternoon 640 studio >> $R/ctl/$cs.log 2>&1 \
    && { CR=$(python3 -c "import json,sys; print(next((json.dumps({'photo': it['photo']}) for it in json.load(open(sys.argv[1] + '/items.json'))['props'] if it['photo'].get('control_scan') == sys.argv[2] and it['photo'].get('room')), ''))" $R $cs 2>/dev/null || true); [ -n "$CR" ] && echo "$CR" > $R/ctl/$cs.room.json || rm -f $R/ctl/$cs.room.json; \
         WL= field_shot $R/ctl/${cs}_bl.glb $R/ctl/${cs}_field.png $R/ctl/$cs.room.json >> $R/ctl/$cs.log 2>&1; } \
    && $BL -b -P $P/crops.py -- $R/ctl/${cs}_bl.glb $R/ctl/${cs}_crop 3 512 >> $R/ctl/$cs.log 2>&1 || echo "CTL FAIL $cs"
done < $R/controls.txt
# CLIP fidelity to the concept (the props check), then the photo bar
python3 - "$R" > $R/qa_items.json <<'PY'
import json, sys, os
R = sys.argv[1]; out = []
for it in json.load(open(R + '/items.json'))['props']:
  for c in range(8):
    d = '%s/props/%s/c%d' % (R, it['id'], c)
    if os.path.exists(d + '/lod.json'):
      out.append({'id': it['id'], 'name': it['name'], 'cand': c, 'ref': '%s/props/%s/concept_%d.png' % (R, it['id'], c), 'tris': it['tris'],
                  'lod': d + '/lod.json', 'renders': [d + '/view_%s.png' % v for v in ('front', 'side', 'back', 'lod2_far')]})
print(json.dumps(out))
PY
python3 $Q/score.py $R/qa_items.json $R/qa
python3 - "$R" > $R/photo_items.json <<'PY'
import json, sys, os, glob
R = sys.argv[1]; out = []; seen = set()
for it in json.load(open(R + '/items.json'))['props']:
  # big outdoor structures are photographed where they stand: judge their field shot (and the control's) against photos
  k = os.environ.get('SHOT', 'field')   # field = real photographed backplate; realness judged relative to the control's field shot
  # inventions are never compared with known objects (owner 11 Dec 12:55): only their materials go against real photos
  if not (it['fit'].get('form') == 'assembly' or it['photo'].get('invention')): out.append({'id': it['id'], 'query': it['photo']['query'], 'n': 24, 'renders': sorted(glob.glob('%s/props/%s/c*/%s.png' % (R, it['id'], k))), **{x_: it['photo'][x_] for x_ in ('not', 'not_title', 'subject') if x_ in it['photo']}})   # look-alike captions for photo_ref's relevance gate (works 8cbc972)
  if it['fit'].get('shape_bar') == 'novel':   # every surface must read as real: crops vs close-up photos of the material
    cs0 = it['photo']['control_scan']; mats = it['photo'].get('materials') or {}
    tagged = {k: sorted(glob.glob('%s/props/%s/c*/crop_%s_*.png' % (R, it['id'], k))) for k in mats}
    for k, e in mats.items():   # each material against close-ups of THAT material (asm3: one query for every crop ranked 0)
      for qi, q_ in enumerate(e.get('queries') or [e['query']]):   # candidate reference sets: the verdict keeps the first the control passes
        if tagged[k]: out.append({'id': 'crops_%s__%s__%d' % (it['id'], k, qi), 'query': q_, 'n': 24, 'renders': tagged[k] + sorted(glob.glob('%s/ctl/%s_crop_*.png' % (R, e['control_scan']))),
                                  'control': '%s/ctl/%s_crop_0.png' % (R, e['control_scan'])})
    plain = [f for f in sorted(glob.glob('%s/props/%s/c*/crop_*.png' % (R, it['id']))) if not any(f in v for v in tagged.values())]
    if plain: out.append({'id': 'crops_' + it['id'], 'query': it['photo']['material_query'], 'n': 24,
                'renders': plain + sorted(glob.glob('%s/ctl/%s_crop_*.png' % (R, cs0))),
                'control': '%s/ctl/%s_crop_0.png' % (R, cs0)})
  cs = it['photo']['control_scan']; ck = cs + ('_field' if k == 'field' else '')
  if ck not in seen:
    seen.add(ck); out.append(dict({'id': 'control_' + ck, 'query': it['photo']['control_query'], 'n': 24, 'renders': ['%s/ctl/%s_%s.png' % (R, cs, k)], 'control': '%s/ctl/%s_%s.png' % (R, cs, k)}, **({'not': it['photo']['control_not']} if 'control_not' in it['photo'] else {})))
print(json.dumps(out))
PY
for t in 1 2 3 4; do python3 $Q/photo_ref.py $R/photo_items.json $R/photo > $R/photo_ref.log 2>&1 && break; echo "PHOTO_REF try $t failed: $(tail -1 $R/photo_ref.log)"; sleep $((t * 180)); done
grep -h "^PHOTO_REF" $R/photo_ref.log || true
# object colour vs the real objects (owner 11 Dec: the sledge passed the photo bar with grey-white wood): studio shots
python3 -c "import json,sys,glob; R=sys.argv[1]; print(json.dumps([{'id': it['id'], 'query': it['photo'].get('query') or it['photo']['material_query'], 'renders': sorted(glob.glob('%s/props/%s/c*/shot.png' % (R, it['id']))), 'tops': sorted(glob.glob('%s/props/%s/c*/field.png' % (R, it['id']))), 'glbs': sorted(glob.glob('%s/props/%s/c*/fit/%s_bl.glb' % (R, it['id'], it['id']))), 'top_control': '%s/ctl/%s_field.png' % (R, it['photo']['control_scan']), 'colour_control': '%s/ctl/%s_shot.png' % (R, it['photo']['control_scan'])} for it in json.load(open(R + '/items.json'))['props']]))" $R > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
grep -h "^COLOUR" $R/colour.log || true
# looks-pasted gate (owner 11 Dec): every candidate's field shot vs its own backplate
SRC_QA=$Q python3 - "$R" > $R/paste.log 2>&1 <<'PY' || true
import json, sys, os, glob
sys.path.insert(0, os.path.join(os.environ.get('SRC_QA', '/workspace/src/tools/pipes/qa'))); import paste_gate as pg
R = sys.argv[1]; rep = []
for it in json.load(open(R + '/items.json'))['props']:
  fx = it['fit']; water = fx.get('form') in ('dugout', 'raft', 'plankboat', 'ship') or (it.get('engine') or {}).get('kind') == 'boat'
  for f in sorted(glob.glob('%s/props/%s/c*/field.png' % (R, it['id']))):
    x = pg.check(f, 'water' if water else 'span' if (it.get('photo') or {}).get('gap') else 'air' if (it.get('photo') or {}).get('hang') or it.get('fit', {}).get('world_kind') == 'orbital' else 'ground'); rep.append(x)
    print('PASTE', x['verdict'], f, '; '.join(x.get('issues', [])))
json.dump(rep, open(R + '/photo/paste.json', 'w'), indent=1)
PY
grep -h '^PASTE' $R/paste.log | cut -c1-220 || true
# real-world rules (qa/world_rules.py, 11 Dec): nothing passes through anything, it rests on the ground, it stands
# stable; fit.world_kind picks the rules (item | container | building | orbital = free fall, solids only)
# the item's own uses/features/contents (fit.item_type, uses, features, contents) into the glb root tw for use_gate
SRC_QA=$Q python3 - "$R" <<'PY' || true
import json, sys, os, glob
R = sys.argv[1]; sys.path.insert(0, os.environ['SRC_QA']); import tw_meta
for it in json.load(open(R + '/items.json'))['props']:
  f_ = it.get('fit', {}); meta = {k: f_[k] for k in ('uses', 'features', 'contents') if f_.get(k)}
  if not meta: continue
  meta['type'] = f_.get('item_type') or it['id']
  for g in glob.glob('%s/props/%s/c*/fit/%s_bl.glb' % (R, it['id'], it['id'])): tw_meta.write(g, meta); print('TW_META', it['id'], meta['type'])
PY
for g_ in $R/props/*/c*/fit/*_bl.glb; do
  [ -f "$g_" ] || continue; id_=$(basename "$g_" _bl.glb)
  wk=$(python3 -c "import json,sys;its={i['id']:i for i in json.load(open(sys.argv[1]))['props']};print(its.get(sys.argv[2],{}).get('fit',{}).get('world_kind','item'))" $R/items.json $id_)
  BLENDER_CMD=$BL timeout 1800 $BL -b -P $Q/world_rules.py -- $(dirname "$g_")/world.json "$g_" $wk > $(dirname "$g_")/world.log 2>&1 || true
  grep -h '^WORLD_RULES' $(dirname "$g_")/world.log | cut -c1-220; [ "${PIPESTATUS[0]}" = 0 ] || echo "WORLD_RULES ERROR $g_"
done
# verdict per item: best candidate that passes the fit, the fidelity check and the photo bar (and whose control passes).
# Crafted candidates (c >= 5) are built from the engine geometry itself, so their design check is the fit gate, not CLIP
# similarity to an image-path concept (kept in the row for the record).
SRC_QA=$Q python3 - "$R" <<'PY'
import json, sys, os, shutil
R = sys.argv[1]; paste = json.load(open(R + '/photo/paste.json')) if os.path.exists(R + '/photo/paste.json') else []; col = json.load(open(R + '/photo/colour.json')) if os.path.exists(R + '/photo/colour.json') else {}; qa = json.load(open(R + '/qa/qa.json')); ph = json.load(open(R + '/photo/photo_ref.json')) if os.path.exists(R + '/photo/photo_ref.json') else {}
out = {}
for it in json.load(open(R + '/items.json'))['props']:
  k = os.environ.get('SHOT', 'field')
  ctl = ph.get('control_' + it['photo']['control_scan'] + ('_field' if k == 'field' else ''), {}); rows = []
  for q in [x for x in qa if x['id'] == it['id']]:
    c = q['cand']; d = '%s/props/%s/c%d' % (R, it['id'], c)
    fit = json.load(open(d + '/fit/fit.json'))['fit'] if os.path.exists(d + '/fit/fit.json') else {'verdict': 'MISSING', 'issues': ['no fit']}
    pr = next((x for x in ph.get(it['id'], {}).get('renders', []) if x['render'] == d + '/' + k + '.png'), {'verdict': 'MISSING', 'issues': ['no photo check']})
    novel = it['fit'].get('shape_bar') == 'novel'
    inv = it['fit'].get('form') == 'assembly' or it['photo'].get('invention')
    if inv: pr = {'verdict': 'PASS', 'issues': [], 'p_photo': None}   # no object likeness for inventions: the material crops carry the photo gate
    pis = [i for i in pr.get('issues', []) if not (novel and 'less typical' in i)]
    # realness is judged against the real-subject control through the same renderer (photo_ref's own rule): even a
    # real scanned ladder reads -4.05 here, so an asset within 0.5 of it is as photo-like as this renderer allows
    # (v38: plank boat -4.47 failed the absolute -4.0 bar while the real-scan control sat at -4.05)
    c0r = (ctl.get('renders') or [{}])[0].get('p_photo') if ctl.get('verdict') == 'PASS' else None
    if c0r is not None and pr.get('p_photo') is not None:
      pis = [i for i in pis if not i.startswith('reads as a 3D render')]
      if pr['p_photo'] < c0r - 0.5: pis.append('reads more like a render than the real-subject control (realness z %+.1f vs %+.1f)' % (pr['p_photo'], c0r))
    # per material class: the first candidate reference set whose real-scan control ranks as real (>= 0.3); none -> say so
    crops = [x for x in ph.get('crops_' + it['id'], {}).get('renders', []) if x['render'].startswith(d + '/crop_')]; refbad = []
    for k_ in sorted({kk.split('__')[1] for kk in ph if kk.startswith('crops_%s__' % it['id'])}):
      cands = sorted([kk for kk in ph if kk.startswith('crops_%s__%s' % (it['id'], k_))], key=lambda kk: int(kk.rsplit('__', 1)[1]) if kk.count('__') > 1 else -1)
      ok_ = next((kk for kk in cands if [x for x in ph[kk].get('renders', []) if '/ctl/' in x['render']] and min(x.get('clip_rank') or 0 for x in ph[kk]['renders'] if '/ctl/' in x['render']) >= 0.3), None)
      if ok_ is None: refbad.append(k_); continue
      crops += [x for x in ph[ok_].get('renders', []) if x['render'].startswith(d + '/crop_')]
    cro = [{'render': os.path.basename(x['render']), 'rank': x.get('clip_rank'), 'z': x.get('stat_z')} for x in crops]
    cis = ['material crop %s: rank %.2f' % (x['render'], x['rank'] or 0) for x in cro if (x['rank'] or 0) < 0.3] + \
          ['material crop %s: %s z %.1f' % (x['render'], k_, v_) for x in cro for k_, v_ in (x['z'] or {}).items() if abs(v_) > 1.5]
    if novel and not cro: cis.append('material crops missing')
    cis += ['material %s: no real-photo set that its real-scan control passes (references not judgeable)' % k_ for k_ in refbad]
    rg = json.load(open(d + '/fit/rig.json')) if os.path.exists(d + '/fit/rig.json') else None   # works machines: the rig step's gates
    issues = ['fit: ' + i for i in fit.get('issues', [])] + (['rig: ' + i for i in rg.get('issues', [])] if rg else []) + (['fidelity/realism: ' + q['verdict']] if q['verdict'] != 'PASS' and c < 5 else []) + ['photo: ' + i for i in pis] + (cis if novel else [])
    cr = next((x for x in col.get(it['id'], {}).get('renders', []) if x['render'] == d + '/shot.png'), None)
    issues += ['colour: ' + i for i in (cr or {}).get('issues', [])]
    tp = next((x for x in col.get(it['id'], {}).get('tops', []) if x['render'] == d + '/field.png'), None)
    issues += ['colour (top surfaces): ' + i for i in (tp or {}).get('issues', [])]
    if tp is None: issues.append('colour: top surfaces not checked (no UPMASK render)')
    pg = next((x for x in paste if x['render'] == d + '/field.png'), None)
    issues += ['looks pasted: ' + i for i in (pg or {}).get('issues', [])]
    if pg is None or pg.get('verdict') in ('NO_MASK', 'NO_OBJECT'): issues.append('looks-pasted check not run (%s)' % ((pg or {}).get('verdict') or 'missing'))
    sh = next((x for x in col.get(it['id'], {}).get('sheen', []) if x['glb'] == '%s/fit/%s_bl.glb' % (d, it['id'])), None)
    issues += ['sheen: ' + i for i in (sh or {}).get('issues', [])]
    if cr is None or cr.get('verdict') == 'NO_OBJECT': issues.append('colour: not checked (%s)' % (col.get(it['id'], {}).get('verdict') or 'no studio shot'))
    if ctl.get('verdict') != 'PASS': issues.append('control (%s) fails the photo bar: renderer to fix first' % it['photo']['control_scan'])
    # the one item checklist (ITEM_CHECKLIST.md): every shared gate + uses/features/contents/no brands via qa/use_gate.py
    dl = json.load(open(d + '/fit/delight.json')) if os.path.exists(d + '/fit/delight.json') else None
    dls = dl if isinstance(dl, list) else (dl or {}).get('images', []) if isinstance(dl, dict) else []
    gates = {'photo': 'PASS' if pr.get('verdict') == 'PASS' or (pr.get('verdict') and not pis) else 'FAIL' if pr.get('verdict') else None,
             'colour': (cr or {}).get('verdict'), 'top': (tp or {}).get('verdict'), 'sheen': (sh or {}).get('verdict') if sh else None,
             'paste': (pg or {}).get('verdict'), 'patches': (dl.get('verdict') if isinstance(dl, dict) and dl.get('verdict') else 'PASS' if all((x.get('blotch_after', 0) < 0.01 and x.get('patches_after', 0) < 0.01) for x in dls) else 'FAIL') if dl is not None else None,
             'use': fit.get('verdict'),
             'world': (json.load(open(d + '/fit/world.json')).get('verdict') if os.path.exists(d + '/fit/world.json') else None)}
    mj_ = '%s/props/%s/raw_%d.motion.json' % (R, it['id'], c)   # 60 fps motion check of the moving parts (vehicles/motion_check.py, in craft)
    if os.path.exists(mj_): mo_ = json.load(open(mj_)); gates['motion'] = mo_['verdict']; issues += ['motion: ' + i for i in mo_.get('issues', [])]
    pj_ = '%s/props/%s/c%d/fit/panels.json' % (R, it['id'], c)   # opening panels survived packing (vehicles/panel_check.py)
    if os.path.exists(pj_): pa_ = json.load(open(pj_)); gates['panels'] = pa_['verdict']; issues += ['panels: ' + i for i in pa_.get('issues', [])]
    if gates['world'] not in (None, 'PASS'): issues += ['world %s: %s' % (k_, '; '.join(r_.get('issues', [])) or r_['verdict']) for k_, r_ in json.load(open(d + '/fit/world.json')).get('rules', {}).items() if r_.get('verdict') != 'PASS']
    if inv:
      gates['photo'] = 'PASS' if cro and not cis else 'FAIL'   # materials vs real close-up photos
      asm_ = json.load(open(d + '/fit/assembly.json')) if os.path.exists(d + '/fit/assembly.json') else None
      gates['build'] = (asm_ or {}).get('verdict') or 'FAIL'
      if not os.path.exists(d + '/theory.md'): issues.append('theory page missing')
    ug = None
    try:
      sys.path.insert(0, os.environ.get('SRC_QA', '')); import use_gate
      glb_ = '%s/fit/%s_bl.glb' % (d, it['id'])
      if os.path.exists(glb_): ug = use_gate.check(glb_, None, gates); json.dump(ug, open(d + '/use_gate.json', 'w'), indent=1)
    except Exception as e_: ug = {'verdict': 'FAIL', 'fails': ['use_gate error: %s' % e_]}
    if ug is None: issues.append('item checklist (use_gate) not run')
    else: issues += ['checklist: ' + f_ for f_ in ug['fails'] if not f_.startswith('gate ')]
    rows.append({'cand': c, 'path': 'craft' if c >= 5 else 'image-to-3D', 'gates': gates, 'use_gate': (ug or {}).get('verdict'), 'shape_bar': it['fit'].get('shape_bar'), 'material_crops': cro if novel else [], 'fit': fit.get('verdict'), 'fidelity': q.get('fidelity'), 'realism': q.get('realism'), 'photo_rank': pr.get('clip_rank'), 'issues': issues, 'verdict': 'PASS' if not issues else 'FIX'})
  rows.sort(key=lambda r: (r['verdict'] != 'PASS', len(r['issues']), -(r['fidelity'] or 0)))
  out[it['id']] = {'best': rows[0] if rows else None, 'all': rows, 'control': ctl.get('verdict')}
  if rows:
    b = rows[0]['cand']; d = '%s/props/%s/c%d' % (R, it['id'], b)
    for f in ('fit/%s.glb' % it['id'], 'fit/%s_bl.glb' % it['id'], 'fit/fit.json', 'shot.png', 'field.png', 'theory.md', 'fit/assembly.json', 'fit/rig.json'):
      if os.path.exists(d + '/' + f): shutil.copy(d + '/' + f, R + '/final/' + os.path.basename(f))
for k, v in out.items():   # white-patch audit of the chosen candidate (albedo blotch, gloss, metal shares)
  if v['best']:
    d = '%s/props/%s/c%d' % (R, k, v['best']['cand'])
    if os.path.exists(d + '/audit.json'): v['audit'] = json.load(open(d + '/audit.json'))
    if os.path.exists(d + '/fit/delight.json'): v['delight'] = json.load(open(d + '/fit/delight.json'))
json.dump(out, open(R + '/final/verdict.json', 'w'), indent=1)
print('VERDICT', json.dumps({k: (v['best'] or {}).get('verdict') for k, v in out.items()}), 'controls', {k: v['control'] for k, v in out.items()})
PY
echo INVENT_DONE
