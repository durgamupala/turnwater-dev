cd /home/user/maia; export SS=2 WHO=3; (bash look.sh n1 1000 1000 look:.4:0:.72:1.21 >/dev/null)& (bash look.sh n3 1000 1000 look:.4:-90:.6:1.18 >/dev/null)&  (bash look.sh n4 1000 1000 look:.4:180:1.0:1.14 >/dev/null)& (bash look.sh n5 1000 1000 look:.4:-40:.5:1.14 >/dev/null)& wait
/tmp/bpyv/bin/python -c "
import cv2; q=lambda f:cv2.resize(cv2.imread(f),(1000,1000)); P='ph/pics/'
cv2.imwrite('/tmp/side.jpg',cv2.vconcat([cv2.hconcat([q(P+'close_side.png'),q('/tmp/L_n3.jpg')]),cv2.hconcat([q('/tmp/L_n4.jpg'),q('/tmp/L_n5.jpg')])]))"
