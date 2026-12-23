#!/bin/bash
# cams.sh PREFIX < lines "x y z  lx ly lz fov roll" : one small picture each, then a sheet
i=0; L=""; while read -r a b c l m n f r; do i=$((i+1)); curl -s "localhost:5302/eval?out=$1_$i" -d "cam.position.set($a,$b,$c);cam.up.set(0,1,0);cam.lookAt($l,$m,$n);cam.rotateZ($r);cam.fov=$f;cam.updateProjectionMatrix();cam.updateMatrixWorld();view.crowd.update(cam,0);" ; L="$L /tmp/lab/out/c_art/w/$1_$i.png"; done
python3 -c "
import sys;from PIL import Image
f=sys.argv[2:];n=len(f);w,h=390,844;s=Image.new('RGB',(w*min(n,5),h*((n+4)//5)))
for i,p in enumerate(f): s.paste(Image.open(p).convert('RGB').resize((w,h),1),((i%5)*w,(i//5)*h))
s.save(sys.argv[1],quality=88)" /tmp/lab/out/c_art/w/$1.jpg $L
