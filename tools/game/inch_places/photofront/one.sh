#!/bin/bash
# bash one.sh s2 [work folder]: one more house out of the shared sheet (make.sh made it) -> game/public/inch/photofront/s2.glb and s2_shade.ktx2 (about 1.5 minutes, two at a time)
set -e; H=$(dirname "$(realpath "$0")"); W=${2:-/tmp/front}; O=$H/../../../../game/public/inch/photofront
python3 "$H/front.py" "$W/sheet.json" "$W/$1.glb" "$W/$1_ao.png" "$1.json" 2>&1 | grep -E "^(wall|faces|shade)|Error|error:" || true
python3 -c "import sys;from PIL import Image;Image.open(sys.argv[1]).convert('RGB').resize((int(sys.argv[3]),) * 2, Image.LANCZOS).save(sys.argv[2])" "$W/$1_ao.png" "$W/$1_ao3.png" ${SHADE:-384}
toktx --t2 --genmipmap --encode uastc --uastc_quality 2 --zcmp 10 --assign_oetf linear --assign_primaries none "$O/$1_shade.ktx2" "$W/$1_ao3.png"; cp "$W/$1.glb" "$O/$1.glb"; ls -la "$O/$1.glb" "$O/$1_shade.ktx2"
