# pack.py OUT.glb TEX PART.npz[:rough] ... : parts that share one bind pose -> skinned glb (pictures as jpg at TEX)
import sys,io,numpy as np; from glb import write; from PIL import Image
sk=np.load('skel.npz'); parts=[]; B=None
def jp(b,s,nrm=False):
    im=Image.open(io.BytesIO(b.tobytes())).convert('RGB').resize((s,s),Image.LANCZOS); o=io.BytesIO(); im.save(o,'JPEG',quality=93,subsampling=0); return o.getvalue()
for a in sys.argv[3:]:
    f,_,r=a.partition(':'); d=np.load(f); B=d['Bind'] if B is None else B; s=int(sys.argv[2])
    parts.append(dict(name=f.split('/')[-1][:-4],V=d['V'],N=d['N'],uv=d['uv'],F=d['F'],J=d['J'],W=d['W'],col=jp(d['col'],s) if 'col' in d else None,nrm=jp(d['nrm'],s) if 'nrm' in d else None,rough=float(r or .9),two=True,morph=d['morph'] if 'morph' in d else None,mnames=d['mnames'] if 'mnames' in d else None))
import os
if os.environ.get('FING'):   # finger bones as relax.py set them
    q=np.load(os.environ['FING'])['Bind']; B=B.copy()
    for i,n in enumerate(sk['names']):
        if any(f in str(n) for f in('thumb','index','middle','ring','pinky')): B[i]=q[i]
names,parent=list(sk['names']),list(sk['parent'])
for a in sys.argv[3:]:
    e=np.load(a.partition(':')[0])
    if 'eyes' in e:
        for n,c in zip(('eye_l','eye_r'),e['eyes']): m=np.eye(4); m[:3,3]=c; B=np.concatenate([B,m[None]]); parent.append(names.index('Head')); names.append(n)
write(sys.argv[1],parts,names,B,parent); print(sys.argv[1])
