# clean_marks.py : the 478 face marks as points on Maia's own clean head -> lmk/clean3.npy
import subprocess,sys; from rig import *
dV=sc(d['body|V']); g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); Q=d['body|Q']; q=g[Q].all(1)&(dV[Q][...,1].min(1)>1.142)&(np.abs(dV[Q][...,0]).max(1)<.12); uv=d['body|uv'][q]; Q=Q[q]
T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; U=np.r_[uv[:,[0,1,2]],uv[:,[0,2,3]]].reshape(-1,2).astype(float).copy(); U[:,1]=1-U[:,1]; V=dV[T.ravel()]; F=np.arange(len(V)).reshape(-1,3)
np.savez('/tmp/mh.npz',V=V,F=F,uv=U,col=np.frombuffer(open('/tmp/maia_skin.png','rb').read(),'u1'))
