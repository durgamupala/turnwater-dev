#!/bin/bash
# pics.sh NAME 'step js|seconds' ... : pictures of mission 21; M(mill, upstream, away from river, height, yaw, pitch) puts you there. In pairs, at most two runs at once from outside.
n=$1; shift; node -e '
const l=process.argv.slice(1).map((s,i)=>{const k=s.lastIndexOf("|");let j=s.slice(0,k);if(!i)j="window.M=(i,a,b,h,y,p)=>{const q=m21.at(i,a,b);at(q[0],m21.my(i)+h,q[1],y,p||0)};document.querySelector(\"#hud,.hud\")&&(document.querySelector(\"#hud,.hud\").style.display=\"none\");"+j;return [j,+s.slice(k+1)]});require("fs").writeFileSync("/tmp/pic_'$n'.json",JSON.stringify(l))' "$@"
W=${W:-640} H=${H:-400} COLS=${COLS:-2} Q="&m=21&seed=3" timeout 115 node lab/first/see.cjs /tmp/mi_$n.png /tmp/pic_$n.json > /tmp/mi_$n.txt 2>&1; tail -n 6 /tmp/mi_$n.txt | cut -c1-300
