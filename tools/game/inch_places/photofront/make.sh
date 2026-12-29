#!/bin/bash
# bash make.sh HOUSE.jpg WALL.jpg DOOR.jpg STONE.jpg [work folder]: photos -> game/public/inch/photofront (about 1.5 minutes). toktx must be on the PATH
set -e; H=$(dirname "$(realpath "$0")"); W=${5:-/tmp/front}; O=$H/../../../../game/public/inch/photofront; mkdir -p "$O" "$W"
python3 -I "$H/sheet.py" "$1" "$2" "$3" "$W/sheet.png" "$4"; python3 "$H/front.py" "$W/sheet.json" "$W/front.glb" "$W/ao.png" | grep -v INFO || true
toktx --t2 --genmipmap --encode uastc --uastc_quality 2 --zcmp 10 --assign_oetf srgb --assign_primaries bt709 "$O/sheet.ktx2" "$W/sheet.png"
python3 -c "import sys;from PIL import Image;Image.open(sys.argv[1]).convert('RGB').resize((512, 512), Image.BOX).save(sys.argv[2])" "$W/ao.png" "$W/ao3.png"
toktx --t2 --genmipmap --encode uastc --uastc_quality 2 --zcmp 10 --assign_oetf linear --assign_primaries none "$O/shade.ktx2" "$W/ao3.png"
python3 -c "import sys;from PIL import Image;Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2])" "$W/sheet_grain.png" "$W/grain3.png"
toktx --t2 --genmipmap --encode uastc --uastc_quality 2 --zcmp 10 --assign_oetf linear --assign_primaries none "$O/grain.ktx2" "$W/grain3.png"
cp "$W/front.glb" "$O/front.glb"; ls -la "$O"
