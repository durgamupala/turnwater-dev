import sys,numpy as np; from glb import read
V,N,uv,F,g=read(sys.argv[1]); s=float(sys.argv[2]); V=V*s; V[:,1]-=V[:,1].min(); print(V.min(0),V.max(0),{k:len(v) for k,v in g.items()})
for y in np.arange(V[:,1].max()-.01,0,-.05):
    q=V[abs(V[:,1]-y)<.006]; x=np.sort(q[:,0]); 
    if len(x)<5: continue
    gaps=np.where(np.diff(x)>.012)[0]; seg=np.split(x,gaps+1)
    print('%.2f'%y,[(round(a[0],3),round(a[-1],3),'z',q[(q[:,0]>=a[0])&(q[:,0]<=a[-1])][:,2].min().round(3),q[(q[:,0]>=a[0])&(q[:,0]<=a[-1])][:,2].max().round(3)) for a in seg if len(a)>8])
