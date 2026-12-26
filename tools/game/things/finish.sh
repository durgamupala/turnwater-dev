#!/bin/bash
# finish.sh <folder with out.glb, out_col.png, out_nor.png> <out> <game/public/foot/things> : pictures squeezed for the graphics chip, numbers squeezed for the way
set -e; K=${TOKTX:-toktx}; D=$1; N=$2; O=$3; mkdir -p "$O"
$K --t2 --encode etc1s --clevel 4 --qlevel ${Q:-200} --genmipmap --assign_oetf srgb "$O/${N}_col.ktx2" "$D/${N}_col.png" & 
$K --t2 --encode uastc ${SMALL:+--resize 1024x1024} --uastc_quality 2 --uastc_rdo_l 3 --zcmp 18 --genmipmap --assign_oetf linear --assign_primaries none "$O/${N}_nor.ktx2" "$D/${N}_nor.png" & wait
${GLTFT:-npx gltf-transform} meshopt "$D/$N.glb" "$O/$N.glb" --level medium | tail -1; ls -la "$O"
