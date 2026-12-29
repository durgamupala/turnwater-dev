# pair.sh : her two face photographs over the drawn face, brought to the same size by the marks -> /tmp/pair.jpg
cd /home/user/maia; export SS=2 WHO=3; (bash look.sh n1 1000 1000 look:.4:0:.72:1.24 >/dev/null)& (FEEL=joy bash look.sh n2 1000 1000 look:.9:0:.72:1.24 >/dev/null)& wait
/tmp/mpv/bin/python - <<'P' 2>&1 | grep "Err"
import sys; sys.path.insert(0,'rc'); import lm,cv2,numpy as np
o=[]
for f in('/home/user/maia/ph/pics/close_2.png','/tmp/L_n1.jpg','/home/user/maia/ph/pics/close_smile.png','/tmp/L_n2.jpg'):
    q=lm.face(f)[:468,:2]; e=(q[33]+q[263])/2; s=330/np.linalg.norm(q[33]-q[263]); o.append(cv2.warpAffine(cv2.imread(f),np.array([[s,0,500-s*e[0]],[0,s,380-s*e[1]]]),(1000,900),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE))
cv2.imwrite('/tmp/pair.jpg',cv2.vconcat([cv2.hconcat(o[:2]),cv2.hconcat(o[2:])]))
P
for a in "n1 close_2" "n2 close_smile"; do set -- $a; /tmp/mpv/bin/python likeness.py /tmp/L_$1.jpg ph/pics/$2.png 2>&1 | grep "eye [RL]\|mean\|lips open"; done
