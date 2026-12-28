# capfit.py SX SY SZ DOWN TILT : the cap made to the size of his head (from cp_lo0.npz, the first one, to cp_lo.npz)
import sys,os,shutil,numpy as np
if not os.path.exists('cp_lo0.npz'): shutil.copy('cp_lo.npz','cp_lo0.npz')
sx,sy,sz,dn,ti=map(float,sys.argv[1:]); d=dict(np.load('cp_lo0.npz')); c=np.array([.0024,1.75,.02]); V=(d['V']-c)*[sx,sy,sz]; N=d['N']/[sx,sy,sz]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); t=np.radians(ti); R=np.array([[1,0,0],[0,np.cos(t),-np.sin(t)],[0,np.sin(t),np.cos(t)]]); d['V']=V@R.T+[0,1.75-dn,.02]; d['N']=N@R.T; np.savez('cp_lo.npz',**d)
import bpy; from mathutils.bvhtree import BVHTree
b=BVHTree.FromPolygons(d['V'].tolist(),d['F'].tolist()); h=np.load('head_q.npz'); H=h['V'][np.unique(h['F'])]; H=H[H[:,1]>1.74]; n=0; w=0
for p in H:
    q,m,_,r=b.find_nearest(p.tolist())
    if r<.03 and (np.array(p)-np.array(q))@np.array(m)>.0 and np.linalg.norm((p-[0,1.75,.02])[[0,2]])>np.linalg.norm((np.array(q)-[0,1.75,.02])[[0,2]]) and b.ray_cast(p.tolist(),(0,1,0))[0] is None and p[1]>d['V'][:,1].min()+.03: n+=1; w=max(w,r)
print('hair outside the cap',n,'of',len(H),'worst',w,'rim',d['V'].min(0).round(3),d['V'].max(0).round(3))
