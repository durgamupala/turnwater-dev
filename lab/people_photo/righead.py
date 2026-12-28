# righead.py : the photo-sculpted head and neck, sized, placed and hung on Head / neck / chest
import numpy as np; from glb import read
V,N,uv,F,g=read('../agole/engines/out/head_px.glb'); L=np.load('head_lm.npz')['P']; eye=(L[468]+L[473])/2; s=.485; at=np.array([0,1.712,.116]); V=(V-eye)*s+at; L=(L-eye)*s+at
V[:,2]-=np.where(V[:,2]>.02,np.interp(V[:,1],[1.30,1.44,1.52],[.035,.022,0]),0)
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); sk=np.load('coat.npz'); nm=list(np.load('skel.npz')['names']); ix={n:i for i,n in enumerate(nm)}
y,x,z=V[:,1],abs(V[:,0]),V[:,2]; keep=(x<np.interp(y,[1.30,1.47,1.53,1.57,1.6],[.05,.07,.08,.10,.3]))&(y>1.30); F=F[keep[F].all(1)]
W=np.zeros((len(V),len(nm))); q=y+(.03-z)*-.45   # the border between head and neck runs from the nape down to the chin's underside
h=ss(q,1.575,1.635); c=1-ss(y,1.49,1.56); W[:,ix['Head']]=h; W[:,ix['neck_01']]=(1-h)*(1-c); W[:,ix['spine_03']]=(1-h)*c
u,i=np.unique(F,return_inverse=True); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1)
np.savez('head.npz',V=V[u],N=N[u],uv=uv[u],F=i.reshape(-1,3),J=i4[u],W=w4[u],Bind=sk['Bind'],**{k:np.frombuffer(v,'u1') for k,v in g.items()}); np.savez('head_lmw.npz',P=L); print(len(F),'chin',L[152].round(3),'top',V[:,1].max().round(3))
