# build.sh OUT.glb : Victor from Adam's finished parts. Needs /home/user/adam (tools/people/adam unpacked), /home/user/face/head.pkl and, for the light and dark of the age lines only, the invented portrait people_faces_28dec/portraits/bram_p2.jpg in $WK
set -e; export WK=${WK:-/tmp/victor/}; H=$(cd "$(dirname "$0")" && pwd); /tmp/bpyv/bin/python $H/suit.py $WK/fig.glb $WK/nodes.json; cp $H/victor_*.mjs /home/user/adam/node/; cd /home/user/adam/node
WHO=adam JOIN=1 LIGHT=1 node victor_build.mjs ../base.glb $WK/fig.glb $1 $WK/nodes.json; RENAME=1 node victor_tone.mjs $1; node slim.mjs $1
