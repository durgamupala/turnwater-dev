import numpy as np,cv2
b=np.load('/tmp/ht_base.npz'); part=b['part']; T=part.shape[0]; H=tuple(b['H']); P=b['P']; print(T,P.min(0),P.max(0))
def img(v): o=np.zeros((T,T),'f4'); o[H]=v; return o
ss=lambda x,a,c:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(c-a),0,1))
a=cv2.imread('h_col_before_mend.png').astype('f4'); a=cv2.resize(a,(T,T)); L=a@np.array([.114,.587,.299],'f4'); him=cv2.GaussianBlur(1-ss(L,52,85),(0,0),5*T/2048)
# hair at the temples and before the ears, down to the middle of the ear: |x| tells it from the brows
m=img(((np.abs(P[:,0])>.058)&(P[:,2]>.0)&(P[:,2]<.105)&(P[:,1]>1.590)&(part[H]<=2)).astype('f4')); m=cv2.GaussianBlur(m,(0,0),2)
hm=np.load('hair_map.npy'); n=np.maximum(hm,cv2.resize(him*m,(1024,1024),interpolation=cv2.INTER_AREA)); print((n-hm>.3).sum(),(hm>.3).sum()); np.save('/tmp/hm_new.npy',n); cv2.imwrite('/tmp/hm.jpg',np.hstack([hm*255,n*255]))
