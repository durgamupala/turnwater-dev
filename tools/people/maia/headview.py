# headview.py FIT.npz TEX.png UV.npz OUT.jpg : her head alone from five sides, cut off above the collar, to judge form and skin
import sys,numpy as np,cv2,subprocess
w=np.load(sys.argv[1]); u=np.load(sys.argv[3]); d=np.load('ex_maia.npz'); Qa=d['body|Q'][u['fm']]; O=u['O']; V=w['V']; a=w['a']; cut=a[152,1]-.03; k=V[Qa][...,1].min(1)>cut; Q=Qa[k]; O=O[k]
T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; U=np.r_[O[:,[0,1,2]],O[:,[0,2,3]]].reshape(-1,2); X=V[T.ravel()]; F=np.arange(len(X)).reshape(-1,3)
_,i,inv=np.unique(np.c_[T.ravel(),U.round(5)],axis=0,return_index=True,return_inverse=True); t='/tmp/hv_%s'%abs(hash(sys.argv[4])); np.savez(t+'.npz',V=X[i],F=inv.reshape(-1,3),uv=U[i],col=np.frombuffer(open(sys.argv[2],'rb').read(),'u1'))
cy=(cut+V[Qa][...,1].max())/2; ims=[]
s=open('orth.py').read(); open(t+'.py','w').write(s)
ps=[subprocess.Popen([sys.executable,t+'.py',t+'.npz',f'{t}_{z}.png','0',str(cy),'.262',str(z)],stdout=-3,stderr=-3) for z in(0,45,90,270,180)]; [p.wait() for p in ps]
cv2.imwrite(sys.argv[4],np.hstack([cv2.resize(cv2.imread(f'{t}_{z}.png'),(640,640),interpolation=3) for z in(0,45,90,270,180)]))
