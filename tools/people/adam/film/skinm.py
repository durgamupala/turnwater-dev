import cv2,sys,numpy as np
# skinm.py IMG x0 y0 x1 y1 : Lab numbers of skin points in a box
def m(p,b=None):
    a=cv2.imread(p); a=a[b[1]:b[3],b[0]:b[2]] if b else a; L=cv2.cvtColor(a.astype('f4')/255,cv2.COLOR_BGR2LAB).reshape(-1,3); C=np.hypot(L[:,1],L[:,2]); h=np.degrees(np.arctan2(L[:,2],L[:,1])); k=(C>8)&(h>5)&(h<85)&(L[:,0]>25)&(L[:,0]<95)&(L[:,1]>4); L,C,h=L[k],C[k],h[k]
    q=lambda v:np.percentile(v,[10,50,90]).round(1).tolist(); return dict(n=int(k.sum()),L=q(L[:,0]),chroma=q(C),hue=q(h))
if __name__=='__main__':
    b=[int(x) for x in sys.argv[2:6]] or None; print(m(sys.argv[1],b))
