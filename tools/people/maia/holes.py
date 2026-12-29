# holes.py NAME… : small places where the pink background shows through her (pictures from HOLES=1 look.sh NAME …); marks them in /tmp/holes.jpg
import cv2,sys,glob,numpy as np
out=[]
for n in sys.argv[1:]:
    for f in sorted(glob.glob(f'/tmp/L_{n}/*.jpg')):
        a=cv2.imread(f).astype(int); m=((a[...,2]-a[...,1]>70)&(a[...,0]-a[...,1]>60)).astype('u1'); k,lb,st,c=cv2.connectedComponentsWithStats(m,connectivity=8); s=[(int(c[i][0]),int(c[i][1]),int(st[i,4])) for i in range(1,k) if st[i,4]<400]; b=a.astype('u1').copy()
        for x,y,_ in s: cv2.circle(b,(x,y),14,(0,255,255),2)
        out.append(b); print(n,f[-9:-4],len(s),s[:12])
h=max(o.shape[0] for o in out); cv2.imwrite('/tmp/holes.jpg',cv2.hconcat(out),[1,90])
