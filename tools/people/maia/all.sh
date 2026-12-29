rm -f /tmp/maia_f.glb; cd /home/user/maia; [ -n "$HEAD" ] && bash head.sh >/tmp/head.log 2>&1; T=60 bash go.sh 2>&1 | grep "glb\|rror\|Trace" | cut -c1-300; [ -f /tmp/maia_f.glb ] || exit 1; bash beside.sh
export SS=2; (WHO=3 bash look.sh f 700 500 look:.4:0:.42:1.2 >/dev/null)& (WHO=3 FEEL=joy bash look.sh g 700 500 look:.9:0:.42:1.2 >/dev/null)& wait; /tmp/bpyv/bin/python -c "
import cv2
cv2.imwrite('/tmp/z2.jpg',cv2.hconcat([cv2.resize(cv2.imread(f'/tmp/L_{n}.jpg'),(1000,714)) for n in 'fg']))"
