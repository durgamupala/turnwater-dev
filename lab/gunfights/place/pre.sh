cd /home/user/bk; export V="D=.0035 ex=.9"; C="h=${H:-844} spp=${SPP:-20}"
case $1 in
street) a="az=${AZ:-146} el=33 sun=9 sc=1,.87,.68 bagc=.60,.56,.48 hdr=kloofendal_48d_partly_cloudy_puresky env=1.3 wet=.5 D=.0024 aw=.7,.5,.3 ac=.42,.48,.55 ex=1.0 smoke=1 near=1";; # the walk out of the door: the same with walk=all in=70, then walk_pack.py
town) a="ey=24 ez=-43 ly=0 lz=11 az=38 el=34 hdr=kloppenheim_06_puresky env=1.0 wet=.9 D=.0022 aw=1.1,.75,.42 ac=.40,.47,.55 sun=8 sc=1,.78,.54";;
door) a="az=12 el=15 hdr=industrial_sunset_puresky env=.6 sun=9 sc=1,.52,.25 wet=.5 aw=1.5,.7,.3 ac=.28,.28,.38 D=.0019 ex=1.05";;
village) a="az=20 el=30 hdr=kloppenheim_06_puresky env=1.0 wet=.74 D=.0021 aw=.75,.55,.36 ac=.38,.47,.58 ex=.93";;
mill) a="az=-24 el=40 hdr=sunflowers_puresky env=1.4 sc=1,.84,.64 wet=1.2 sun=8 D=.0021 aw=.6,.5,.38 ac=.36,.47,.62 ex=.95";;
quay) a="az=-16 el=17 hdr=evening_road_01_puresky env=.6 sc=1,.6,.3 aw=1.7,.85,.36 D=.0019 ac=.36,.36,.44";;
yard) a="az=-30 el=40 hdr=evening_road_01_puresky env=.09 sun=1.1 sc=.5,.68,1 lamp=2600 wet=.5 ac=.045,.062,.105 aw=.10,.12,.17 D=.006 ex=1.25";;
camp) a="az=30 el=12 hdr=evening_road_01_puresky env=.34 sun=2.6 sc=1,.5,.3 lamp=900 wet=.85 ac=.065,.075,.125 aw=.45,.2,.12 D=.0045 ex=.92";;
esac
a="ey=7 ez=-23 ly=2.4 $a"
p=$1; shift; pp=$p; [ $p = door ] && pp=street
if [ -n "$BAKE" ]; then bash bake.sh $p $BAKE p=$pp $a "$@" 2>&1 | tail -3; exit; fi
bash go.sh $p p=$pp $C $a "$@" 2>&1 | grep -v -e EXR -e Draco | tail -${T:-5}
town_w) a="ey=24 ez=-43 ly=0 lz=37 lx=-17 az=38 el=34 hdr=kloppenheim_06_puresky env=1.0 wet=.9 D=.0022 aw=1.1,.75,.42 ac=.40,.47,.55 sun=8 sc=1,.78,.54";;
