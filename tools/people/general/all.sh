# builds the General: bash all.sh OUT.glb (needs /home/user/adam/node and the decoded pictures of hero30.glb)
PY=${PY:-/tmp/bpyv/bin/python}; set -e; H=$(dirname $(readlink -f $0)); $PY -P $H/paint.py; cp $H/shape.mjs /home/user/adam/node/_general.mjs; cd /home/user/adam/node
node ktx1.mjs /tmp/g/head.png /tmp/g/head.ktx2 & node ktx1.mjs /tmp/g/head_n.png /tmp/g/head_n.ktx2 lin & node ktx1.mjs /tmp/g/coat.png /tmp/g/coat.ktx2 & node ktx1.mjs /tmp/g/gear.png /tmp/g/gear.ktx2 & wait
node _general.mjs /tmp/h30.glb $1; rm _general.mjs
