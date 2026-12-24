#!/bin/bash
# paints the way up the clock tower: needs env.sh and r/climb.blend, r/stair.blend from tower_way.py; then pack.py <r> climb
cd /tmp/lab/out/c_models; . ./env.sh; O="w=780 h=1688 spp=20"; Q="w=390 h=844 spp=1 exr=1"; IN="blend=stair hdr=qwantani_moonrise_puresky/qwantani_moonrise_puresky_2k.hdr sky=.0 sun=0 ex=.8"; TO="blend=climb $NIGHT hide=SHIPS,OURMEN"
sh(){ [ -n "$ONLY" ] && [[ " $ONLY " != *" ${1#out=} "* && " $ONLY " != *" $(echo ${1#out=} | sed s/_z//) "* ]] && return; timeout 1500 $PY $D/shoot.py "$@" 2>&1 | grep -E "DONE|rror"; }
one(){ sh out=$1 $O ${@:2}; sh out=$1_z $Q ${@:2}; }
one t0 $TO eye=-141.5,417,12.6,5,7,62; one t1 $TO eye=-142.7,424,12.55,7,8,62; one t2 $TO eye=-143.7,430.6,12.5,4,6,62; one t3 $TO eye=-144.1,434.3,12.5,1,1,62
one s0 $IN eye=0,.2,1.75,0,22,62; one s1 $IN eye=0,2.4,2.85,0,20,62; one s2 $IN eye=0,4.5,6.2,0,5,62; one s3 $IN eye=0,5.9,7.6,0,-7,62
one top $TO eye=-144.314,437.68,36.25,165,-5,62; echo ALLDONE
