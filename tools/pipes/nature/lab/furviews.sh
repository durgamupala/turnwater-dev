#!/bin/bash
# Fibre-fur HD views of every candidate of some animals (qwdmja 20 Dec: judge real eyes/face/fur by eye on 8 sides).
#   bash furviews.sh RESULTS_DIR OUT_DIR ids...      (RESULTS_DIR = a nature run.sh results dir with items/ID/cK/fit/ID_static_bl.glb)
# Env: RES (1024), SIDES ("0 45 90 135 180 225 270 315"), BL (blender), FUR settings come from species.json <id>.fur.
set -u
R=$1; O=$2; shift 2
P=$(cd "$(dirname "$0")/.." && pwd); Q=$P/../qa; F=$P/../fibres/fur.py; SRCP=$(cd $P/../../.. && pwd)
BL=${BL:-blender}; RES=${RES:-1024}; SIDES=${SIDES:-"0 45 90 135 180 225 270 315"}
TEX=$SRCP/public/tex/pbr; SKY=$SRCP/public/sky; mkdir -p $O
for id in "$@"; do
  FUR=$(python3 -c "import json,sys;A=json.load(open('$P/species.json'))['animals'];a=next(x for x in A if x['id']=='$id');import os;f=a.get('fur',{});f.update(json.loads(os.environ.get('FUR_X','{}')));print(json.dumps(f))")
  HOOK=$F; echo "$FUR" | grep -q '"off": true' && HOOK=   # species fur.off: plain scan coat, no fibres
  for g in $R/items/$id/c*/fit/${id}_static_bl.glb; do [ -s $g ] || continue
    c=$(basename $(dirname $(dirname $g)))
    for s in $SIDES; do
      out=$O/${id}_${c}_s$s.png; [ -s $out ] && continue
      FIELD_CONTACT=0 PS_HOOK=$HOOK FUR="$FUR" SIDE_ON=$s BACKPLATE=hausdorf_meadow CAM_ELEV=10 GROUND_PATCH=0 $BL -b -P $Q/prop_shot.py -- $g $TEX $SKY $out late_afternoon $RES > $out.log 2>&1 || echo "FURVIEW FAIL $id $c $s"
    done
    hd=$O/${id}_${c}_hd.png   # one 2048 px three-quarter view: crop it to judge eyes, face and fur close up
    [ -s $hd ] || FIELD_CONTACT=0 PS_HOOK=$HOOK FUR="$FUR" SIDE_ON=30 BACKPLATE=hausdorf_meadow CAM_ELEV=10 GROUND_PATCH=0 $BL -b -P $Q/prop_shot.py -- $g $TEX $SKY $hd late_afternoon ${RES_HD:-2048} > $hd.log 2>&1 || echo "FURVIEW HD FAIL $id $c"
    python3 - $O ${id}_${c} <<'PY' || true
import sys, glob
from PIL import Image
o, k = sys.argv[1], sys.argv[2]
fs = sorted([f for f in glob.glob('%s/%s_s*.png' % (o, k)) if f.rsplit('_s', 1)[1][:-4].isdigit()], key=lambda f: int(f.rsplit('_s', 1)[1][:-4]))
if fs:
  ims = [Image.open(f).convert('RGB').resize((480, 480)) for f in fs]; W = Image.new('RGB', (480 * 4, 480 * ((len(ims) + 3) // 4)))
  for i, im in enumerate(ims): W.paste(im, ((i % 4) * 480, (i // 4) * 480))
  W.save('%s/%s_sheet.jpg' % (o, k), quality=88)
PY
  done
done
echo FURVIEWS_DONE
