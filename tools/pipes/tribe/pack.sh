#!/bin/bash
# Phone pack of the picked tribe people -> game/public/people/tribe/: <id>.glb (LOD0: textures 1024 webp, meshopt) and
# <id>_lod1.glb (same mesh, 512 textures) + tribe_motion.glb + manifest.json.
#   bash pack.sh PICKS.json OUT_DIR      PICKS: {"people":[{"id","src":"..._bl.glb","height","kind"}...], "motion_src":[...]}
set -e; T=$(cd "$(dirname "$0")" && pwd); OUT=$2; mkdir -p $OUT; GT=${GT:-/tmp/gt/node_modules/.bin/gltf-transform}
python3 - "$1" > /tmp/tribe_pack.txt <<'PY'
import json,sys; P=json.load(open(sys.argv[1]))
for p in P['people']: print(p['id'], p['src'], p.get('hair', '-'), p.get('hair_lod1', '-'))
PY
while read id src hair hair1; do
  t=/tmp/tribe_pack_$id; mkdir -p $t
  $GT resize $src $t/a.glb --width 1024 --height 1024 > /dev/null
  $GT webp $t/a.glb $t/b.glb --quality 84 > /dev/null
  $GT meshopt $t/b.glb $OUT/$id.glb --level high > /dev/null
  # 20 Dec: NO simplify. meshopt collapses across the image-to-3D UV seams -> speckled 'nude' textures and one spiky
  # body at 15 m (game thread phone check). Bodies are only ~40k tris; LOD1 = same mesh, 512 textures.
  $GT resize $t/a.glb $t/d.glb --width 512 --height 512 > /dev/null
  $GT webp $t/d.glb $t/e.glb --quality 80 > /dev/null
  $GT meshopt $t/e.glb $OUT/${id}_lod1.glb --level high > /dev/null
  # hair cards (hair thread: skinned to the same skeleton; alpha MASK) ride the person's bones in tribe.ts
  [ "$hair" != - ] && { $GT resize $hair $t/h.glb --width 512 --height 512 > /dev/null; $GT meshopt $t/h.glb $OUT/${id}_hair.glb --level high > /dev/null; }
  [ "$hair1" != - ] && { $GT resize $hair1 $t/h1.glb --width 256 --height 256 > /dev/null; $GT meshopt $t/h1.glb $OUT/${id}_hair_lod1.glb --level high > /dev/null; }
  echo "PACK $id $(du -k $OUT/$id.glb | cut -f1) KB lod1 $(du -k $OUT/${id}_lod1.glb | cut -f1) KB"
done < /tmp/tribe_pack.txt
BS=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('baby',{}).get('src',''))" $1)
if [ -n "$BS" ]; then $GT resize $BS /tmp/tribe_baby_a.glb --width 1024 --height 1024 > /dev/null; $GT webp /tmp/tribe_baby_a.glb /tmp/tribe_baby_b.glb --quality 84 > /dev/null
  $GT simplify /tmp/tribe_baby_b.glb /tmp/tribe_baby_c.glb --ratio 0.5 --error 0.002 > /dev/null; $GT meshopt /tmp/tribe_baby_c.glb $OUT/t_baby.glb --level high > /dev/null; echo "PACK t_baby $(du -k $OUT/t_baby.glb | cut -f1) KB"; fi
python3 - "$1" $OUT <<'PY'
import json,sys; P=json.load(open(sys.argv[1])); o=sys.argv[2]
m={'motion':'tribe_motion.glb','people':[{'id':p['id'],'file':p['id']+'.glb','lod1':p['id']+'_lod1.glb','height':p['height'],'kind':p['kind'],**({'hair':p['id']+'_hair.glb'} if p.get('hair') else {}),**({'hair_lod1':p['id']+'_hair_lod1.glb'} if p.get('hair_lod1') else {})} for p in P['people']],
   'credits':'Image-to-3D people (Z-Image-Turbo Apache-2.0, TRELLIS.2 MIT); motion CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu)'}
if P.get('baby'): m['baby']={k:v for k,v in P['baby'].items() if k!='src'}; m['baby'].setdefault('file','t_baby.glb')
if P.get('ama'): m['ama']=P['ama']   # Ama glbs come as-is from the people threads (agole ku2jai), copied in by the game
json.dump(m,open(o+'/manifest.json','w'),indent=1); print('MANIFEST', len(m['people']))
PY
