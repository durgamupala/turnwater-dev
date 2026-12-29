# capcalm.py : the cap's bumps at half depth, and none where a nick was mended
import io,numpy as np; from PIL import Image,ImageFilter
d=dict(np.load('cp_lo.npz')); 
if 'calm' not in d:
    B=np.asarray(Image.open(io.BytesIO(d['nrm'].tobytes())).convert('RGB')).astype('f4'); S=B.shape[0]; K=np.zeros((S,S),'u1'); V=d['V']
    for a in d['F']:
        p=d['uv'][a]*S; n=int(np.ptp(p,0).max()*1.5)+3; i,j=np.meshgrid(np.arange(n+1),np.arange(n+1)); b,c=i.ravel()/n,j.ravel()/n; k=b+c<=1.02; w=np.c_[1-b-c,b,c][k]; P=w@V[a]; t=(w@p).astype(int).clip(0,S-1); r=np.linalg.norm(P-[.004,1.819,.113],axis=1); K[t[:,1],t[:,0]]=np.maximum(K[t[:,1],t[:,0]],(255*np.clip((.042-r)/.014,0,1)).astype('u1'))
    k=np.asarray(Image.fromarray(K).filter(ImageFilter.GaussianBlur(2))).astype('f4')[...,None]/255; q=.55*(1-k); B=np.array([128,128,255],'f4')*(1-q)+B*q; o=io.BytesIO(); Image.fromarray(B.astype('u1')).save(o,'PNG'); d['nrm']=np.frombuffer(o.getvalue(),'u1'); d['calm']=1; np.savez('cp_lo.npz',**d)
    # the points there too, on the smooth surface round them
    print('calmed',K.mean())
