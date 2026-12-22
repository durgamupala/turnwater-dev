# Ear as thin backlit flesh (no SSS in glTF/three): redder thin rim (helix/lobe edge), darker less-saturated bowl,
# micro-roughness noise + fine rim (vellus) normal texture. Edits scan_fix3.jpg / scan_rgh.png / scan_nrm.png in place -> *_e versions.
import numpy as np, cv2, os
D='/tmp/dv/d'; E=lambda k,d: float(os.environ.get(k,d))
B=np.load(D+'/bones.npz'); Hd=B['Head']; S=np.load(D+'/david_scan.npz')
rel=S['c']-Hd; sk=S['m']==0; uv=S['uv']; ax=np.abs(rel[:,0])
ear=sk&(ax>E('EX','.062'))&(rel[:,2]>-.05)&(rel[:,2]<.05)&(rel[:,1]>-.045)&(rel[:,1]<.04)
tex=cv2.imread('/tmp/dv/scan_fix3.jpg'); H,W=tex.shape[:2]
import sys
# rasterise ear triangles with interpolated 3D centroid-relative pos (use triangle centroid per tri: ear tris are small)
lab=cv2.cvtColor(tex,cv2.COLOR_BGR2LAB).astype(np.float32)
R=int(E('RES','4096')); rg=cv2.imread('/tmp/dv/scan_rgh.png',0).astype(np.float32)/255; nm=cv2.imread('/tmp/dv/scan_nrm.png').astype(np.float32)
rim=np.zeros((H,W),np.float32); bowl=np.zeros((H,W),np.float32); em=np.zeros((H,W),np.uint8)
for side in (1,-1):
  sel=ear&(np.sign(rel[:,0])==side)
  if not sel.any(): continue
  p=rel[sel]; C=np.median(p[:,1:],0); r=np.linalg.norm(p[:,1:]-C,axis=1); r=r/np.percentile(r,95)
  x=np.abs(p[:,0]); out=(x-np.percentile(x,10))/(np.percentile(x,90)-np.percentile(x,10)+1e-6)
  rs=np.clip((r-.55)/.4,0,1)*np.clip(.4+out,0,1)*np.clip((p[:,1]+.03)/.015,0,1); bs=np.clip(1-r/.6,0,1)*np.clip(1-out,0,1)
  for t,a,b in zip(uv[sel],rs,bs):
    q=np.round(np.stack([t[:,0]*W,(1-t[:,1])*H],-1)).astype(np.int32)
    cv2.fillPoly(rim,[q],float(a)); cv2.fillPoly(bowl,[q],float(b)); cv2.fillPoly(em,[q],255)
rim=cv2.GaussianBlur(rim,(0,0),6); bowl=cv2.GaussianBlur(bowl,(0,0),8); emf=cv2.GaussianBlur(em.astype(np.float32)/255,(0,0),6)
rim*=emf; bowl*=emf
lab[...,1]+=rim*E('RIM_A','9'); lab[...,0]+=rim*E('RIM_L','2'); lab[...,2]+=rim*E('RIM_B','1')
for c in (1,2): lab[...,c]=128+(lab[...,c]-128)*(1-bowl*E('BOWL_SAT','.18'))
lab[...,0]-=bowl*E('BOWL_L','9')
cv2.imwrite('/tmp/dv/scan_fix4.jpg',cv2.cvtColor(np.clip(lab,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR),[cv2.IMWRITE_JPEG_QUALITY,93])
rng=np.random.default_rng(11)
rim4=cv2.resize(rim,(R,R),interpolation=cv2.INTER_AREA); bowl4=cv2.resize(bowl,(R,R),interpolation=cv2.INTER_AREA); e4=cv2.resize(emf,(R,R),interpolation=cv2.INTER_AREA)
skin4=(rg!=np.float32(153/255))   # skin texels (non-skin set to .6 earlier)
n1=cv2.GaussianBlur(rng.normal(0,1,(R,R)).astype(np.float32),(0,0),1.0)
rg=rg+n1*E('MICRO','.035')*skin4 + e4*n1*E('EAR_MICRO','.05') - rim4*.05 + bowl4*.04
cv2.imwrite('/tmp/dv/scan_rgh_e.png',(np.clip(rg,0,1)*255).astype(np.uint8))
# vellus / fine rim texture: tiny anisotropic-ish noise bumps on the rim
v=cv2.GaussianBlur(rng.normal(0,1,(R,R)).astype(np.float32),(0,0),.6)*rim4*E('VEL','.6')
gx=cv2.Sobel(v,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(v,cv2.CV_32F,0,1,ksize=3)/8
n=(nm/255*2-1); n[...,2]+=-gx; n[...,1]+=gy; n/=np.linalg.norm(n,axis=-1,keepdims=True)
cv2.imwrite('/tmp/dv/scan_nrm_e.png',((n*.5+.5)*255).astype(np.uint8))
print('ear texels',int((em>0).sum()),'done')
