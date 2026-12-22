#!/bin/bash
# close.sh NAME : 4 regions x 4 sides close sheet -> /tmp/jd/r/NAME_close.jpg
N=$1; cd /home/user/turnwater-dev/tools/pipes/humans/gpu; mkdir -p /tmp/jd/r/${N}_c
jobs_=()
for reg in "neck 0.55 0.2" "torso 1.0 0.45" "hands 1.1 0.78" "legs 1.4 1.25"; do set -- $reg
  for y in 0 90 180 270; do
    GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/jd/$N.blend /tmp/jd/r/${N}_c/$1_$y.png $((y-26)) $2 50 $3 32 >/dev/null 2>&1 &
    while [ $(jobs -r | wc -l) -ge 4 ]; do sleep 2; done
  done; done; wait
/workspace/mpenv/bin/python -c "
from PIL import Image
R=['neck','torso','hands','legs']; Y=[0,90,180,270]
ims=[[Image.open('/tmp/jd/r/${N}_c/%s_%d.png'%(r,y)).convert('RGB') for y in Y] for r in R]
w,h=ims[0][0].size; c=Image.new('RGB',(w*4,h*4))
for i,row in enumerate(ims):
  for j,im in enumerate(row): c.paste(im,(j*w,i*h))
c.save('/tmp/jd/r/${N}_close.jpg',quality=88)"
echo CLOSE_DONE
