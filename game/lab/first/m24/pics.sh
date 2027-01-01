#!/bin/bash
# pics.sh NAME 'step js|seconds' ... : pictures of mission 24 (at(x,y,z,yaw,pitch) with x from X=2000). At most two runs at once.
n=$1; shift; node -e '
const l=process.argv.slice(1).map((s,i)=>{const k=s.lastIndexOf("|");let j=s.slice(0,k);if(!i)j="window.A=(x,y,z,w,p)=>at(2000+x,y,z,w,p||0);window.Q=m24.Q;if(!window.HUD){const c=[...document.querySelectorAll(\"canvas\")].sort((a,b)=>b.width-a.width)[0];const s=document.createElement(\"style\");s.textContent=\"body *{visibility:hidden} canvas{visibility:visible!important}\";document.head.append(s);}"+j;return [j,+s.slice(k+1)]});require("fs").writeFileSync("/tmp/pic_'$n'.json",JSON.stringify(l))' "$@"
W=${W:-640} H=${H:-400} COLS=${COLS:-2} Q="&m=24&seed=3" timeout 115 node lab/first/see.cjs /tmp/v_$n.png /tmp/pic_$n.json > /tmp/v_$n.txt 2>&1; tail -n 7 /tmp/v_$n.txt | cut -c1-300
