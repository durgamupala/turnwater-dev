cd /home/user/maia; export SS=2; (WHO=3 bash look.sh f 700 500 look:.4:0:.42:1.2 >/dev/null)& (WHO=3 FEEL=joy bash look.sh g 700 500 look:.9:0:.42:1.2 >/dev/null)& (WHO=3 FEEL=joy bash look.sh h 700 500 look:.9:45:.6:1.2 >/dev/null)& (WHO=3 FEEL=warm bash look.sh i 700 500 look:.9:-20:.6:1.2 >/dev/null)& wait; /tmp/bpyv/bin/python -c "
import cv2
R=lambda n:cv2.resize(cv2.imread(f'/tmp/L_{n}.jpg'),(1000,714))
cv2.imwrite('/tmp/z2.jpg',cv2.vconcat([cv2.hconcat([R('f'),R('g')]),cv2.hconcat([R('h'),R('i')])]))"
