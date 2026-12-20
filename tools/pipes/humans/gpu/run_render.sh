#!/bin/bash
# Pod job: GPU check renders of run_hair.sh's blend at SPP (512) samples, denoiser off: 8 sides + face, mid and
# close-ups of top, legs and feet; one contact sheet.   bash run_render.sh HAIRDIR
set -u; G=$(cd $(dirname $0); pwd); B=${BLENDER:-/workspace/blender/blender}; R=${1:-/workspace/results/amahair}; S=${SPP:-512}
BL=$R/ama.blend; [ -f $BL ] || { echo "FAIL no blend"; exit 1; }; O=$R/renders; mkdir -p $O
sh() { echo "== $1 $(date -u +%T)"; SHOT_SCALE=${SCALE:-1.5} $B -b -P $G/shot.py -- $BL $O/$1.png $2 $3 $4 $5 $S 2>&1 | grep -E '^GPU|Error|no gpu'; }
for k in 0 1 2 3 4 5 6 7; do sh side$k $(( -26 + 45 * k )) 3.4 50 0.85; done
sh face -26 0.9 85 0.16; sh face_l 19 0.9 85 0.16; sh mid -26 2.6 50 0.55
sh top -26 1.3 50 0.45; sh top_back 154 1.3 50 0.45; sh legs -26 1.7 50 1.05; sh feet -26 1.2 50 1.45; sh feet_side 64 1.2 50 1.45
python3 - $O <<'PY'
import sys, glob, os
from PIL import Image
O = sys.argv[1]; s = [Image.open(os.path.join(O, 'side%d.png' % k)).convert('RGB') for k in range(8) if os.path.exists(os.path.join(O, 'side%d.png' % k))]
if s:
  w, h = s[0].size; cw = int(w * 4 / 7); x0 = (w - cw) // 2; sh = Image.new('RGB', (cw * len(s), h))
  for i, im in enumerate(s): sh.paste(im.crop((x0, 0, x0 + cw, h)), (i * cw, 0))
  sh.resize((sh.width // 2, sh.height // 2)).save(os.path.join(O, 'sheet_8sides.jpg'), quality=90)
c = [Image.open(os.path.join(O, n + '.png')).convert('RGB') for n in ('face', 'face_l', 'mid', 'top', 'top_back', 'legs', 'feet', 'feet_side') if os.path.exists(os.path.join(O, n + '.png'))]
if c:
  w, h = c[0].size; sh = Image.new('RGB', (w * 4, h * ((len(c) + 3) // 4)))
  for i, im in enumerate(c): sh.paste(im, ((i % 4) * w, (i // 4) * h))
  sh.resize((sh.width // 2, sh.height // 2)).save(os.path.join(O, 'sheet_close.jpg'), quality=90)
for p in glob.glob(os.path.join(O, '*.png')): Image.open(p).convert('RGB').save(p[:-4] + '.jpg', quality=93); os.remove(p)
print('RENDER_OK')
PY
