#!/bin/bash
# pp.sh NAME t... : small frames side by side with B first
N=$1; shift; L=""; for t in "$@"; do curl -s "localhost:5303/eval?out=${N}_$t" -d "P.draw($t)" | grep -v "GL Driver" ; L="$L /tmp/lab/out/proof/work/${N}_$t.png"; done
python3 -I -c "
import sys;from PIL import Image
f=['/tmp/lab/out/c_models/B.png']+sys.argv[2:];h=1100;w=508
s=Image.new('RGB',(w*len(f),h))
for i,p in enumerate(f): s.paste(Image.open(p).convert('RGB').resize((w,h),1),(i*w,0))
s.save(sys.argv[1],quality=92)" /tmp/lab/out/proof/work/$N.jpg $L
