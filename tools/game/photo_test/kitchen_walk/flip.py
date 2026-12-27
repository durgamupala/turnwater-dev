import numpy as np,json,os
from PIL import Image,ImageDraw
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
Z=np.load('uv.npz'); A=json.load(open('uv.json')); v=i=0; T=[];M=[]
for r in A['m']:
    t=Z['uv'][v:v+r['nv']][Z['ix'][i:i+r['ni']]].reshape(-1,3,2); T.append(t); M.append(np.full(len(t),r['i'])); v+=r['nv']; i+=r['ni']
T=np.concatenate(T); M=np.concatenate(M); _,F=np.unique(np.c_[np.repeat(M,3),np.round(T.reshape(-1,2)*32768).astype('i8')],axis=0,return_inverse=True); F=F.reshape(-1,3); v=F.max()+1
g=coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),shape=(v,v)); _,l=cc(g,False); _,c=np.unique(l[F[:,0]],return_inverse=True); n=c.max()+1; np.save('tchart.npy',c)
for W in (2048,4096):
    H=W//2; im=Image.new('I',(W,H),-1); d=ImageDraw.Draw(im)
    for t,q in zip(T*[W,H]-.5,c): d.polygon([tuple(p) for p in t],fill=int(q))
    np.save(f'raw{W}.npy',np.array(im))
q=np.load('raw2048.npy'); k=q>=0; a,b=np.load('n0.npy').mean(2),np.load('f0.npy').mean(2); s=lambda x:np.bincount(q[k],x[k],n)/np.maximum(np.bincount(q[k],None,n),1)
A_,B_=s(a),s(b); f=B_>2.5*A_+.002; np.save('flip.npy',f[c][M!=445]); nm={r['i']:r.get('name','') for r in A['m']}
print('turned',f[c].sum(),'of',len(c),'charts',n,'pieces turned',f.sum()); u,k2=np.unique(M[f[c]],return_counts=True); o=np.argsort(-k2)[:15]; print([(int(u[j]),nm[u[j]],int(k2[j]),int((M==u[j]).sum())) for j in o])
