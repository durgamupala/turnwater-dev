# finds blocks that jump and come back, or pop, while the walk goes on: python3 flick.py dir
import sys,glob,numpy as np
from PIL import Image
fs=sorted(glob.glob(sys.argv[1]+'/*.jpg')); B=16
def load(f):
    a=np.asarray(Image.open(f).convert('L'),dtype=np.int16); h,w=a.shape; return a[:h//4*4,:w//4*4].reshape(h//4,4,w//4,4).mean((1,3))
F=[load(f) for f in fs]; n=len(F); h,w=F[0].shape; R=[]
def blk(d): H,W=h//4,w//4; return np.abs(d[:H*4,:W*4]).reshape(H,4,W,4).mean((1,3))
J=[blk(F[i]-(F[i-1]+F[i+1])/2) for i in range(1,n-1)]
for i in range(2,len(J)-2):
    base=np.median([J[k] for k in range(max(0,i-6),min(len(J),i+7)) if k!=i],axis=0); e=J[i]-2.2*base-3
    for y,x in zip(*np.where(e>2.5)): R.append((round(float(e[y,x]),1),i+1,x*16,y*16))
R.sort(reverse=True); per={}
for r in R: per.setdefault(r[1],[]).append(r)
print(sys.argv[1],n,'frames, blocks',len(R)); 
for k,v in sorted(per.items(),key=lambda q:-len(q[1])*q[1][0][0])[:14]: print(' frame',k,'blocks',len(v),'worst',v[0],[(a[2],a[3]) for a in v[1:5]])
