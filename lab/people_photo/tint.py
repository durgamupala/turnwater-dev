# tint.py IN.npz OUT.npz saturation r g b : colour of a part, evenly
import sys,io,numpy as np; from PIL import Image
d=dict(np.load(sys.argv[1])); s=float(sys.argv[3]); C=np.asarray(Image.open(io.BytesIO(d['col'].tobytes())).convert('RGB'),'f4'); l=(C@[.3,.59,.11])[...,None]; C=(l+(C-l)*s)*[float(x) for x in sys.argv[4:7]]; o=io.BytesIO(); Image.fromarray(C.clip(0,255).astype('u1')).save(o,'PNG',compress_level=1); d['col']=np.frombuffer(o.getvalue(),'u1'); np.savez(sys.argv[2],**d); print(np.median(C[l[...,0]>6],0).round())
