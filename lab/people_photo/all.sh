# all.sh : the whole figure from the parts to the game
set -e; cd /home/user/eng
P=bv/bin/python; [ "$SKIPH" ] || $P faceshapes.py head_q.npz head_m.npz >/dev/null; $P finish.py head_m.npz; $P eyes.py head_m.npz man_head.npz
$P capfit.py ${CAP:-.88 .92 .885 .012 -5}
cp man_coat0.npz man_coat.npz; $P dye.py man_coat.npz .9 ${COAT:-34 37 47} 1; $P edges.py man_coat.npz
$P gear.py man_gear.npz >/dev/null; FING=hr.npz $P pack.py fig.glb 1024 man_coat.npz man_head.npz:.72 man_gear.npz:.9 | tail -1; cd node; node build.mjs ../g/h24f.glb ../fig.glb ../$1 | tail -2; cp ../$1 /home/user/sam/game/public/foot/hero30.glb
