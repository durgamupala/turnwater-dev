cd /tmp/w10; P=/tmp/env/bpy45/bin/python; rm -f flip.npy; python3 uv.py && python3 pack.py && $P posn.py | tail -2 && $P bake.py morning n0.npy 12 2048 | grep BAKED && $P bake.py morning f0.npy 12 2048 flip | grep BAKED && python3 flip.py && python3 - <<'P'
import json,numpy as np
A=json.load(open('uv.json')); c=np.load('tchart.npy'); M=np.concatenate([np.full(r['ni']//3,r['i']) for r in A['m']]); of=np.zeros(c.max()+1,int); of[c]=M; np.save('of.npy',of)
P
$P bake.py morning day.npy 64 4096 | grep "BAKED\|kept"; python3 lightpack.py day.npy light_day.png; echo ALLDONE
