# dye.py PART.npz grey r g b : the cloth keeps its own weave and light and dark, takes a new colour
import sys,io,numpy as np; from PIL import Image
f=sys.argv[1]; k=float(sys.argv[2]); t=np.array([float(x) for x in sys.argv[3:6]]); d=dict(np.load(f)); C=np.asarray(Image.open(io.BytesIO(d['col'].tobytes())).convert('RGB'),'f4'); l=C.mean(2,keepdims=True); m=np.median(l[l>4]); print('was',np.median(C[l[...,0]>4],0)); C=t*(l/m)**k; o=io.BytesIO(); Image.fromarray(C.clip(0,255).astype('u1')).save(o,'PNG'); d['col']=np.frombuffer(o.getvalue(),'u1'); np.savez(f,**d)
