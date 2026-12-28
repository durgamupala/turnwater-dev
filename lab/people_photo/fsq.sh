bv/bin/python faceshapes.py head_q.npz head_m.npz rest,blink_L+blink_R,mouth_open,smile,pucker,worry || exit 1
one(){ bv/bin/python pack.py /tmp/fs_$1.glb 2048 /tmp/fs_$1.npz >/dev/null; AT=.0,1.675,.1,.14 bv/bin/python look.py /tmp/fs_$1.jpg /tmp/fs_$1.glb 0,35 1 >/dev/null 2>&1; }
one blink_L+blink_R
bash z.sh blink_L+blink_R
