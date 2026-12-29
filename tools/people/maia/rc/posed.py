# posed.py IN.npz OUT.glb : the hands as the game would stand them (bone turns from pose.json, own bone lengths), baked into still points
import sys,json,io,numpy as np; from glb import write
P=json.load(open('shots/p/pose.json')); sk=np.load('skel.npz'); nm=list(sk['names']); par=sk['parent']; d=dict(np.load(sys.argv[1])); B=d['Bind']; n_=lambda A:A/np.linalg.norm(A,axis=0)
W={}
for i,n in enumerate(nm):
    m=np.array(P[n]).reshape(4,4).T if n in P else None
    if m is None: continue
    m=m.copy(); m[:3,:3]=n_(m[:3,:3]); 
    if any(f in n for f in('thumb','index','middle','ring','pinky')): p=par[i]; Bp=B[p].copy(); Bp[:3,:3]=n_(Bp[:3,:3]); l=np.linalg.inv(Bp)@B[i][:,3]; m[:3,3]=(W[p]@l)[:3]
    W[i]=m
S=np.tile(np.eye(4),(len(nm),1,1))
for i in W: b=B[i].copy(); b[:3,:3]=n_(b[:3,:3]); S[i]=W[i]@np.linalg.inv(b)
T=(S[d['J']]*d['W'][...,None,None]).sum(1); d['V']=np.einsum('nij,nj->ni',T,np.c_[d['V'],np.ones(len(d['V']))])[:,:3]; d['N']=np.einsum('nij,nj->ni',T[:,:3,:3],d['N']); np.savez(sys.argv[2],**d); print(d['V'].min(0),d['V'].max(0),'hand l',W[nm.index('hand_l')][:3,3])
