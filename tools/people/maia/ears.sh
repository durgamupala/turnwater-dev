# ears.sh : her ears, nape and profile, close (/tmp/E.jpg)
cd /home/user/maia; V(){ n=$1; shift; (SS=2 AIM=.0 bash look.sh $n 900 900 "$@">/dev/null); }; V e1 look:.4:-90:.3:1.2 look:.4:-130:.3:1.2 & V e2 look:.4:90:.3:1.2 look:.4:130:.3:1.2 & (SS=2 AIM=.05 bash look.sh e3 900 900 look:.4:-90:.42:1.22 look:.4:180:.42:1.22 >/dev/null) &  wait; /tmp/mpv/bin/python - e1 e2 e3 <<'P'
import cv2,sys,numpy as np
cv2.imwrite('/tmp/E.jpg',np.vstack([cv2.imread(f'/tmp/L_{n}.jpg') for n in sys.argv[1:]]))
P
