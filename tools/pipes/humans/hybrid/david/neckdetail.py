# s4 neck/ear: horizontal neck wrinkles + crepey fine texture + stronger pores (normal), rougher neck, uneven/sun-red tone.
import numpy as np, cv2, os
D='/tmp/dv/d'; E=lambda k,d: float(os.environ.get(k,d))
B=np.load(D+'/bones.npz'); Hd=B['Head']; S=np.load(D+'/david_scan.npz')
rel=S['c']-Hd; sk=S['m']==0; uv=S['uv']; ax=np.abs(rel[:,0])
neck=sk&(rel[:,2]<-.045)&(rel[:,2]>-.24)&~((rel[:,1]<-.07)&(rel[:,2]>-.11))
ear=sk&(ax>.062)&(rel[:,2]>-.05)&(rel[:,2]<.05)&(rel[:,1]>-.045)&(rel[:,1]<.04)
R=4096
# need per-vertex positions: approximate per-texel z by triangle-corner interpolation using centroid +- (no corner pos in npz) -> use centroid z (tri ~ 5-10 mm) plus UV-space smoothing
Z=np.zeros((R,R),np.float32); M=np.zeros((R,R),np.float32); Y=np.zeros((R,R),np.float32)
for t,c in zip(uv[neck],rel[neck]):
  q=np.round(np.stack([t[:,0]*R,(1-t[:,1])*R],-1)).astype(np.int32)
  cv2.fillPoly(Z,[q],float(c[2])); cv2.fillPoly(Y,[q],float(c[1])); cv2.fillPoly(M,[q],1.)
den=cv2.GaussianBlur(M,(0,0),6)+1e-5; Zs=cv2.GaussianBlur(Z*M,(0,0),6)/den; Ys=cv2.GaussianBlur(Y*M,(0,0),6)/den
Mf=cv2.GaussianBlur(M,(0,0),4)*M
rng=np.random.default_rng(5)
warp=cv2.resize(cv2.GaussianBlur(rng.normal(0,1,(R//32,R//32)).astype(np.float32),(0,0),1.5),(R,R))*.003
zz=Zs+warp
sp=E('WSP','.0085'); ph=(zz/sp)%1.0; line=np.exp(-((ph-.5)/E('WW','.07'))**2)
front=np.clip((-Ys-.0)/.05,0,1)   # wrinkles strongest at the front/sides of the neck
brk=np.clip(cv2.resize(cv2.GaussianBlur(rng.normal(0,1,(R//16,R//16)).astype(np.float32),(0,0),1.2),(R,R))*1.5+.6,0,1)
hw=-line*brk*(.35+.65*front)*Mf*E('WH','1.0')
crepe=(cv2.GaussianBlur(rng.normal(0,1,(R,R)).astype(np.float32),(0,0),.7)*.5+cv2.GaussianBlur(rng.normal(0,1,(R,R)).astype(np.float32),(0,0),1.4)*.35)*Mf*E('CR','.5')
h=(hw+crepe)*E('NS','.09')
gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8
nm=cv2.imread('/tmp/dv/scan_nrm_e.png').astype(np.float32)/255*2-1
# stronger pores on neck: amplify existing xy perturbation
nm[...,1]*=1+Mf*E('PAMP','1.5'); nm[...,2]*=1+Mf*E('PAMP','1.5')
nm[...,2]+=-gx; nm[...,1]+=gy; nm/=np.linalg.norm(nm,axis=-1,keepdims=True)
cv2.imwrite('/tmp/dv/scan_nrm_s4.png',((nm*.5+.5)*255).astype(np.uint8))
rg=cv2.imread('/tmp/dv/scan_rgh_e.png',0).astype(np.float32)/255
rg=rg*(1-Mf)+(E('RNECK','.76')+(rg-.68)*.8)*Mf - hw*.06
cv2.imwrite('/tmp/dv/scan_rgh_s4.png',(np.clip(rg,0,1)*255).astype(np.uint8))
# colour: uneven tone + sun redness (nape/back of neck, ear rims already redder)
tex=cv2.imread('/tmp/dv/scan_fix4.jpg'); W=tex.shape[0]
lab=cv2.cvtColor(tex,cv2.COLOR_BGR2LAB).astype(np.float32)
Me=np.zeros((R,R),np.float32)
for t in uv[ear]: cv2.fillPoly(Me,[np.round(np.stack([t[:,0]*R,(1-t[:,1])*R],-1)).astype(np.int32)],1.)
Mz=np.clip(cv2.GaussianBlur(M,(0,0),8),0,1)*M
back=np.clip((Ys+.0)/.05,0,1)*M
lf=cv2.resize(cv2.GaussianBlur(rng.normal(0,1,(R//24,R//24)).astype(np.float32),(0,0),1.3),(R,R))
mid=cv2.resize(cv2.GaussianBlur(rng.normal(0,1,(R//6,R//6)).astype(np.float32),(0,0),1.0),(R,R))
dA=(lf*E('UA','3.5')+mid*E('MIDA','1.5'))*Mz+cv2.GaussianBlur(back,(0,0),10)*E('SUN','5')
dL=(lf*E('UL','3')+mid*2.0)*Mz-cv2.GaussianBlur(back,(0,0),10)*2
up=lambda x: cv2.resize(x,(W,W),interpolation=cv2.INTER_LINEAR)
lab[...,1]+=up(dA); lab[...,0]+=up(dL); lab[...,2]+=up(dA*.4)
cv2.imwrite('/tmp/dv/scan_fix5.jpg',cv2.cvtColor(np.clip(lab,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR),[cv2.IMWRITE_JPEG_QUALITY,93])
print('neck texels',int(M.sum()),'done')
