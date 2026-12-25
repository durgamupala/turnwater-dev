#!/bin/bash
# The first street fought forward, all of it, in the folder where the scene parts lie (needs way.json there: ../way.sh). About two hours on four cores; what is drawn already is skipped.
cd "${BK:-/home/user/bk}"; D=${DST:-/tmp/lab/c_art/game/public/next/plate}
P=${P:-way}; # P=up: the road up to the mill (way_up.json, from ../way.sh way_up.json mill); P=qu: the quay (way_qu.json, quay); both without the walk out of the kitchen
L="p=street way=way.json az=158 el=33 sun=9 sc=1,.87,.68 bagc=.53,.50,.46 hdr=kloofendal_48d_partly_cloudy_puresky env=1.3 wet=.58 wr=.14 esat=.55 D=.0024 aw=.7,.5,.3 ac=.42,.48,.55 ex=1.0 smoke=1 near=1 in=70 ey=7"
case $P in up) W0=mill;; qu) W0=quay;; esac; [ $P = way ] || L="p=$W0 way=way_$P.json $(sed -n 's/^'$W0') a="\(.*\)";;/\1/p' pre.sh) ey=7"; [ $P = qu ] && L="$L el=31" # over the bridge, so that the last fight stands in the sun
stand() { [ -e out_$1_sky.exr ] || v/bin/python st.py o=$1 $L ez=$2 ly=$3 lz=$4 "${@:5}" sky=1 spp=48 > /tmp/st_$1.log 2>&1; v/bin/python pack.py $1 $D $1; }
one() { if [ $1 = tall ]; then S="fov=42 asp=.55 h=2048"; F="asp=.55 h=960 spp=14"; e=""; l=4.1; W=""; V=40; X=36; else S="fov=27 asp=2.35 h=896"; F="fov=27 asp=2.35 h=560 spp=14"; e=_w; l=2.9; W="w=1"; V=27; X=27; fi
  stand ${P}0$e -23 2.4 0 $S; stand ${P}1$e -3 2.4 20 $S; stand ${P}2$e 17 $l 40 $S
  v/bin/python st.py o=$([ $P = way ] || echo $P)run$e $L ez=-23 ly=2.4 lz=0 $F fov=$V $W run=1,2 > /tmp/$P.run$e.log 2>&1
  [ $P = way ] && v/bin/python st.py o=out$e $L ez=-23 ly=2.4 lz=0 $F fov=$X walk=all > /tmp/walk$e.log 2>&1; echo done $1; }
for k in ${*:-tall wide}; do one $k; done
