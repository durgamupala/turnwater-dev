import sys; sys.path.insert(0,'/tmp/lab/out/b_scans/tmp/py')
import cv2,numpy as np
D,out,*ks=sys.argv[1:]; rows=[]
for k in ks:
    a=cv2.imread(f'{D}/scan_{k}.png'); a=cv2.resize(a,(1920,320),interpolation=cv2.INTER_AREA); cv2.putText(a,k,(5,18),0,.6,(0,255,255),1); rows.append(a)
cv2.imwrite(out,np.vstack(rows))
