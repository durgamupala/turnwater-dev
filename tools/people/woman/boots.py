# boots.py : the sculpted boot stood flat, sized, put on both feet -> boots.npz (V N uv F for the left, mirrored for the right in bind.py)
import numpy as np,cv2,json; from scipy.spatial import ConvexHull; nr=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
s=np.load('s_boot.npz'); V=s['V'].astype(float); F=s['F']; h=ConvexHull(V); eq=h.equations; ar=h.area; tr=V[h.simplices]; A=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)/2
best=max(range(len(eq)),key=lambda i:A[(eq[:,:3]@eq[i,:3]>.9995)&(np.abs(eq[:,3]-eq[i,3])<.004)].sum()-9*(eq[i,1]>-.3)); up=-nr(eq[best,:3]); print('sole faces',eq[best,:3].round(3),'area',A[(eq[:,:3]@eq[best,:3]>.9995)].sum().round(4))
H=V@up; H-=H.min(); low=V[H<.05]; P=low-up*(low@up)[:,None]; c=P.mean(0); w,U=np.linalg.eigh(np.cov((P-c).T)); ax=U[:,2]; ax=nr(ax-up*(ax@up)); top=V[H>H.max()*.8].mean(0); ax=ax if (top-c)@ax<0 else -ax
X=np.cross(up,ax); Q=np.c_[V@X,H,V@ax]; L=np.ptp(Q[H<.12][:,2]); k=.262/L; Q=Q*k; Q[:,2]-=Q[Q[:,1]<.03][:,2].min(); Q[:,0]-=np.median(Q[Q[:,1]<.04][:,0]); print('height',Q[:,1].max().round(3),'width',np.ptp(Q[Q[:,1]<.04][:,0]).round(3))
for z in(.03,.08,.13,.18,.22,.25): m=(abs(Q[:,2]-z)<.006)&(Q[:,1]<.03); print(z,(Q[m][:,0].min().round(3),Q[m][:,0].max().round(3)),'low',Q[m][:,1].min().round(3))
sh=Q[(Q[:,1]>Q[:,1].max()-.03)]; print('shaft top',sh.min(0).round(3),sh.max(0).round(3))
N=s['N']@np.stack([X,up,ax],1); np.savez('boots.npz',V=Q,N=nr(N),uv=s['uv'],F=F,col=s['col'])
