# sym.py: the right half of the suit is the left half in a mirror (the armpits had come out different, and every slow test bends the left)
import numpy as np
z=dict(np.load('/tmp/mhr_adam/suit2.npz')); V,Q=z['V'],z['Q']; nm=[str(x) for x in z['names']]
sw=lambda n:n.replace('_l_','_#_').replace('_r_','_l_').replace('_#_','_r_') if '_l_' in n or '_r_' in n else n[:-2]+'_r' if n.endswith('_l') else n[:-2]+'_l' if n.endswith('_r') else n
p=[nm.index(sw(n)) for n in nm]; F=Q[(V[:,0][Q]>=-1e-5).all(1)]; L=np.unique(F); ren=np.full(len(V),-1); ren[L]=np.arange(len(L)); cen=np.abs(V[L,0])<1e-5; k=len(L); mir=np.arange(k); mir[~cen]=k+np.arange((~cen).sum())
F=ren[F]; Q2=np.r_[F,mir[F][:,[0,3,2,1]]]; S=np.array([-1,1,1]); W=z['W'][L]; W[cen]=(W[cen]+W[cen][:,p])/2
for a in('V','Vh'): v=z[a][L].copy(); v[cen,0]=0; z[a]=np.r_[v,v[~cen]*S].astype(z[a].dtype)
z['Q']=Q2.astype(Q.dtype); z['W']=np.r_[W,W[~cen][:,p]]
for a in('src','C'): z[a]=np.r_[z[a][L],z[a][L][~cen]]
np.savez('/tmp/mhr_adam/suit2.npz',**z); print('points',len(z['V']),'was',len(V))
