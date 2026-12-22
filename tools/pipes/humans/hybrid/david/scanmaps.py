# Scan skin (face/neck/ears): calm the saturated ear glow, roughness map (T-zone/lips/ears breakup), pore normal map.
import numpy as np, cv2, os
D='/tmp/dv/d'; E=lambda k,d: float(os.environ.get(k,d))
B=np.load(D+'/bones.npz'); Hd=B['Head']; S=np.load(D+'/david_scan.npz')
tex=cv2.imread(os.environ.get('IN','/tmp/dv/scan_fix2.jpg')); H,W=tex.shape[:2]
rel=S['c']-Hd; sk=S['m']==0; uv=S['uv']
def mask(sel,res):
  M=np.zeros((res,res),np.uint8)
  for t in uv[sel]: cv2.fillPoly(M,[np.round(np.stack([t[:,0]*res,(1-t[:,1])*res],-1)).astype(np.int32)],255)
  return M
ax=np.abs(rel[:,0])
ear=sk&(ax>E('EX','.062'))&(rel[:,2]>-.05)&(rel[:,2]<.05)&(rel[:,1]>-.045)&(rel[:,1]<.04)
tz=sk&(rel[:,1]<-.075)&(ax<.03)&(rel[:,2]>-.035)&(rel[:,2]<.10)
lip=sk&(rel[:,1]<-.08)&(ax<.028)&(rel[:,2]>-.085)&(rel[:,2]<-.05)
print('ear',ear.sum(),'tz',tz.sum(),'lip',lip.sum())
lab=cv2.cvtColor(tex,cv2.COLOR_BGR2LAB).astype(np.float32)
Me=cv2.GaussianBlur(mask(ear,W).astype(np.float32)/255,(0,0),10)
ka=E('EAR_A','.45'); kb=E('EAR_B','.35'); ra,rb=146,150
lab[...,1]-=Me*np.clip(lab[...,1]-ra,0,None)*ka; lab[...,2]-=Me*np.clip(lab[...,2]-rb,0,None)*kb; lab[...,0]-=Me*E('EAR_L','3')
out=cv2.cvtColor(np.clip(lab,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR)
cv2.imwrite('/tmp/dv/scan_fix3.jpg',out,[cv2.IMWRITE_JPEG_QUALITY,93])
R=int(E('RES','4096'))
L=cv2.resize(lab[...,0],(R,R),interpolation=cv2.INTER_AREA)
skin=cv2.resize(mask(sk,W),(R,R),interpolation=cv2.INTER_NEAREST)>0
rng=np.random.default_rng(3)
nz=cv2.GaussianBlur(rng.normal(0,1,(R,R)).astype(np.float32),(0,0),2.5)
rough=np.full((R,R),E('RB','.56'),np.float32)+nz*E('RN','.05')
neck=sk&(rel[:,2]<-.045)&~((rel[:,1]<-.07)&(rel[:,2]>-.11))
for sel,v in ((neck,E('RNECK','.68')),(tz,E('RTZ','.44')),(lip,E('RLIP','.42')),(ear,E('REAR','.52'))):
  m=cv2.GaussianBlur(mask(sel,R).astype(np.float32)/255,(0,0),6); rough=rough*(1-m)+(v+nz*.06)*m
# pores darker in the scan texture -> dents; also roughness slightly up in pores
hp=L-cv2.GaussianBlur(L,(0,0),2.0); hp=np.clip(hp,-25,25)
rough+=np.clip(-hp,0,None)/25*E('RPORE','.08')
rough=np.where(skin,rough,.6)
cv2.imwrite('/tmp/dv/scan_rgh.png',(np.clip(rough,0,1)*255).astype(np.uint8))
h=cv2.GaussianBlur(hp,(0,0),.7)*skin*E('NS','.035')
gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8
nx,ny=-gx,gy; l=np.sqrt(nx**2+ny**2+1)
cv2.imwrite('/tmp/dv/scan_nrm.png',((np.stack([1/l,ny/l,nx/l],-1)*.5+.5)*255).astype(np.uint8))
ov=cv2.resize(out,(2048,2048)); me=cv2.resize(mask(ear,2048),(2048,2048))>0; ov[me]=(ov[me]*.5+np.array([255,0,0])*.5).astype(np.uint8)
cv2.imwrite('/tmp/dv/ear_ov.jpg',ov[1000:1700,1000:2048]); print('done')
