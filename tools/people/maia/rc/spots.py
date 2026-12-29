# spots.py FULL.npz PHONE.npz : finds thinned faces whose baked colour or bump is not that of the full part under them, repaints them; counts what is left
import sys,io,numpy as np; from PIL import Image,ImageDraw; from scipy.spatial import cKDTree
h=np.load(sys.argv[1]); d=dict(np.load(sys.argv[2])); im=lambda b:Image.open(io.BytesIO(b.tobytes())).convert('RGB'); H=np.asarray(im(h['col'])); C=im(d['col']); B=im(d['nrm']); S=C.size[0]; X=H.shape[0]
hc=H[(h['uv'][:,1]*X).astype(int).clip(0,X-1),(h['uv'][:,0]*X).astype(int).clip(0,X-1)].astype('f4'); T=cKDTree(h['V']); V,F,uv=d['V'],d['F'],d['uv']; cc=V[F].mean(1); dd,n=T.query(cc,k=9); want=np.median(hc[n],1)
q=(uv[F].mean(1)*S).astype(int).clip(0,S-1); a=np.asarray(C).astype('f4')[q[:,1],q[:,0]]; b=np.asarray(B).astype('f4')[q[:,1],q[:,0]]; f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); ar=np.linalg.norm(f,axis=1)/2; g=(f*d['N'][F].mean(1)).sum(1)/(2*ar+1e-12)
TH=float(sys.argv[3]) if len(sys.argv)>3 else .3; lum=want.mean(1); bad=(a.mean(1)<lum*TH-4)|(b[:,2]<165); print(sys.argv[2],'faces off colour',(a.mean(1)<lum*TH-4).sum(),'off bump',(b[:,2]<165).sum(),'turned away',(g<0).sum(),'far from full',(dd[:,0]>.006).sum())
D=ImageDraw.Draw(C); E=ImageDraw.Draw(B)
for i in np.where(bad)[0]:
    p=uv[F[i]]*S; c=p.mean(0); r=np.linalg.norm(p-c,axis=1,keepdims=True); p=c+(p-c)*(1+1.5/(r+.5)); p=[tuple(x) for x in p]; D.polygon(p,fill=tuple(int(x) for x in want[i])); E.polygon(p,fill=(128,128,255))
for k,I in(('col',C),('nrm',B)): o=io.BytesIO(); I.save(o,'PNG',compress_level=1); d[k]=np.frombuffer(o.getvalue(),'u1')
if g.min()<0: k=g>=0; d['F']=np.concatenate([F[k],F[~k][:,::-1]])
np.savez(sys.argv[2],**d)
_,k,u=np.unique((V*20000).round().astype(int),axis=0,return_index=True,return_inverse=True); Q=u.ravel()[F]; e=np.sort(np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]),1); w,c=np.unique(e,axis=0,return_counts=True); print('open edges',(c==1).sum(), [tuple(x.round(3)) for x in V[k][w[c==1][:,0]]][:12])
