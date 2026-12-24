#!/bin/bash
# pack.sh LITDIR LOWDIR recipe WORK OUT : packs one building for the phone. Needs KTX (toktx), GT (folder with gltf-transform)
set -eo pipefail; H=$(cd $(dirname $0); pwd); L=$1; W=$2; N=$3; T=$4; O=$5; KTX=${KTX:-toktx}; q() { $KTX "$@" 2>&1 | head -3 | cut -c1-200; }; mkdir -p $T $O; rm -rf $T/tiles_* $T/$N.glb
export TC=${TC:-2560}; ${BPY:-python3} $H/pack.py $L $W $N $T ${TP:-896} 2>&1 | { grep -E "^MESH|^REPAINT|^LAYERS|Error|line" || true; }; [ -f $T/$N.glb ] || exit 1
n=$(ls $T/tiles_col | wc -l)
q --t2 --encode etc1s --clevel 3 --qlevel ${Q:-110} --genmipmap --layers $n --assign_oetf srgb $O/tiles_col.ktx2 $T/tiles_col/*.png &
q --t2 --encode etc1s --clevel 3 --qlevel ${QN:-90} --genmipmap --layers $n --assign_oetf linear $O/tiles_nr.ktx2 $T/tiles_nr/*.png &
q --t2 --encode etc1s --clevel 3 --qlevel ${Q:-110} --genmipmap --assign_oetf srgb $O/thing_col.ktx2 $T/thing_col.png &
q --t2 --encode etc1s --clevel 3 --qlevel ${QN:-90} --genmipmap --assign_oetf linear $O/thing_nr.ktx2 $T/thing_nr.png & wait
python3 - $T $O <<'P'
import sys,glob,os; from PIL import Image
for f in glob.glob(sys.argv[1]+'/light_*.png')+[sys.argv[1]+'/dust.png']: Image.open(f).save(sys.argv[2]+'/'+os.path.basename(f)[:-3]+'webp',quality=80 if 'dust' in f else 86,method=5)
P
cp $T/room.json $O/; (cd $GT && node_modules/.bin/gltf-transform meshopt $T/$N.glb $O/$N.glb --level medium --quantize-texcoord 14 --quantize-position 14 --quantize-normal 8) 2>&1 | tail -1; du -b $O/* | awk '{s+=$1; print} END {print s/1e6 " MB"}'
