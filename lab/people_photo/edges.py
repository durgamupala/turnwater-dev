# edges.py COAT.npz : no bump steeper than a fold of thick wool, or thin edges flash white in the sun
import sys,io,numpy as np; from PIL import Image
d=dict(np.load(sys.argv[1])); n=np.asarray(Image.open(io.BytesIO(d['nrm'].tobytes())).convert('RGB'),'f4')/127.5-1; r=np.hypot(n[...,0],n[...,1]); f=np.minimum(1,.42/np.maximum(r,1e-6)); n[...,0]*=f; n[...,1]*=f; n[...,2]=np.sqrt(np.maximum(0,1-n[...,0]**2-n[...,1]**2)); o=io.BytesIO(); Image.fromarray(((n+1)*127.5).round().clip(0,255).astype('u1')).save(o,'PNG'); d['nrm']=np.frombuffer(o.getvalue(),'u1'); np.savez(sys.argv[1],**d)
