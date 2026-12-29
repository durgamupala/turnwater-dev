# her stand-in head as npz with picture, in metres
import numpy as np,cv2,re
exec(open('bind.py').read().split('# ---- pieces')[0].replace("sys.argv[1]","'ex.npz'")); V=sc(d['body|V']); Q=d['body|Q']; g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); q=g[Q].all(1)&(V[Q][...,1].min(1)>1.42)&(np.abs(V[Q][...,0]).max(1)<.13); uv=d['body|uv'][q]; Q=Q[q]
T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); U=np.concatenate([uv[:,[0,1,2]],uv[:,[0,2,3]]]); c=cv2.imread('/home/user/mpfb_home/data/skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png'); u=U.reshape(-1,2).copy(); u[:,1]=1-u[:,1]
np.savez('mh.npz',V=V[T].reshape(-1,3),F=np.arange(len(T)*3).reshape(-1,3),uv=u,col=np.frombuffer(cv2.imencode('.png',c)[1].tobytes(),'u1'),vi=T.ravel())
