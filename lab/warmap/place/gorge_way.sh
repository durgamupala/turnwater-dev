#!/bin/bash
# paints the way along the gorge: needs env.sh (Python with Blender, light) and r/way.blend from gorge_way.py; then pack.py <r> way
cd /tmp/lab/out/c_models; . ./env.sh; P="blend=way w=780 h=1688 spp=20"; Q="blend=way w=390 h=844 spp=1 exr=1"
sh(){ timeout 1500 $PY $D/shoot.py "$@" 2>&1 | grep -E "DONE|rror"; }
B2="eye=91,751,0,-50,-5,60 agl=4.4 $DAY"
eye=("64,713,0,-36,-4,60 agl=2.8" "70.75,722.5,0,-38,-5,60 agl=2.8" "77.5,732,0,-42,-6,60 agl=3" "84.25,741.5,0,-46,-6,60 agl=3.4")
sh out=b2_full $P $B2 hide=TRAIN,OURMEN; sh out=b2_broken $P $B2 hide=TRAIN,OURMEN,MID; sh out=b2_mid $P $B2 hide=TRAIN,OURMEN layer=MID; sh out=b2_z $Q $B2 hide=TRAIN,OURMEN,MID
for i in 0 1 2 3; do sh out=w$i $P eye=${eye[$i]} $DAY hide=TRAIN,OURMEN; sh out=w${i}_z $Q eye=${eye[$i]} $DAY hide=TRAIN,OURMEN; done; echo ALLDONE
