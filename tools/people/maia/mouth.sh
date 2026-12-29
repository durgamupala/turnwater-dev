# mouth.sh : her mouth close, laughing (/tmp/M1.jpg) and speaking (/tmp/M2.jpg), from both sides, half from the side and the front
cd /home/user/maia; V(){ n=$1; shift; (SS=2 AIM=.09 bash look.sh $n 700 700 "$@">/dev/null); }; H=1.18; A="look:.9:-90:.24:$H look:.9:-62:.24:$H look:.9:-30:.24:$H"; B="look:.9:0:.24:$H look:.9:45:.24:$H look:.9:90:.24:$H"
FEEL=joy V u1 $A & FEEL=joy V u2 $B & FEEL=talk,1 V u3 $A & wait; FEEL=talk,.6 V u4 $B
/tmp/mpv/bin/python -c "
import cv2,numpy as np
r=lambda n:cv2.imread(f'/tmp/L_{n}.jpg')
cv2.imwrite('/tmp/M1.jpg',np.vstack([r('u1'),r('u2')])); cv2.imwrite('/tmp/M2.jpg',np.vstack([r('u3'),r('u4')]))"
