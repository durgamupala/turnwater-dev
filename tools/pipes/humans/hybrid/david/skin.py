# David skin tone fixes: neck/jaw cool patch -> cheek chroma; D hands -> face skin tone.
import numpy as np, cv2, sys, os
D='/tmp/dv/d'; E=lambda k,d: float(os.environ.get(k,d))
B=np.load(D+'/bones.npz'); Hd=B['Head']
S=np.load(D+'/david_scan.npz'); tex=cv2.imread(D+'/david_scan_1.png')  # BGR
H,W=tex.shape[:2]
def px(uv,w,h): return np.stack([uv[...,0]*w,(1-uv[...,1])*h],-1)
rel=S['c']-Hd; sk=S['m']==0
# reference: cheeks/jaw front
cheek=sk&(rel[:,2]>-.07)&(rel[:,2]<-.02)&(rel[:,1]<-.05)&(np.abs(rel[:,0])>.035)&(np.abs(rel[:,0])<.07)
lab=cv2.cvtColor(tex,cv2.COLOR_BGR2LAB)
def samp(idx,img,w,h):
  p=px(S['uv'][idx].mean(1),w,h).astype(int); p[:,0]=p[:,0].clip(0,w-1); p[:,1]=p[:,1].clip(0,h-1); return img[p[:,1],p[:,0]].astype(np.float32)
ref=np.median(samp(cheek,lab,W,H),0); print('cheek ref LAB',ref,cheek.sum())
# neck zone (all round), skin material, below the jaw line
zlo,zhi=E('ZLO','-.20'),E('ZHI','-.045')
jaw = rel[:,2] - (E('JB','-.05') + (E('JF','-.115')-E('JB','-.05'))*np.clip(-(rel[:,1]+.0)/.10,0,1))  # jaw line falls toward the chin
neck=sk&(rel[:,2]>zlo)&(jaw<0)
M=np.zeros((H,W),np.uint8)
for t in S['uv'][neck]: cv2.fillPoly(M,[np.round(px(t,W,H)).astype(np.int32)],255)
M=cv2.dilate(M,np.ones((5,5),np.uint8))
nl=samp(neck,lab,W,H); print('neck med LAB',np.median(nl,0),neck.sum())
# work at quarter res for low-pass
q=4; Ms=cv2.resize(M,(W//q,H//q),interpolation=cv2.INTER_AREA).astype(np.float32)/255
Ls=cv2.resize(lab,(W//q,H//q),interpolation=cv2.INTER_AREA).astype(np.float32)
s=E('SIG','24')
den=cv2.GaussianBlur(Ms,(0,0),s)+1e-4
LF=np.stack([cv2.GaussianBlur(Ls[...,c]*Ms,(0,0),s)/den for c in range(3)],-1)
dl=np.zeros_like(LF)
tL=ref[0]*E('LT','.9'); dl[...,0]=np.clip(tL-LF[...,0],0,E('LMAX','25'))
for c in (1,2): dl[...,c]=np.clip(ref[c]-LF[...,c],0,40)*E('CH','1.0')
# local cool-patch pull (small sigma): texels whose local b is well below the cheek b
s2=E('SIG2','6'); LF2=np.stack([cv2.GaussianBlur(Ls[...,c]*Ms,(0,0),s2)/(cv2.GaussianBlur(Ms,(0,0),s2)+1e-4) for c in range(3)],-1)
cool=np.clip((ref[2]-E('COOL0','6')-LF2[...,2])/E('COOLR','10'),0,1)
for c in (1,2): dl[...,c]=np.maximum(dl[...,c],(ref[c]-LF2[...,c])*cool)
dl[...,0]=np.maximum(dl[...,0],np.clip(tL-LF2[...,0],0,30)*cool)
print('cool frac',(cool[Ms>.5]>.3).mean())
fe=cv2.GaussianBlur(Ms,(0,0),E('FEATHER','6'))
dl*=fe[...,None]
dlf=cv2.resize(dl,(W,H),interpolation=cv2.INTER_LINEAR)
out=np.clip(lab.astype(np.float32)+dlf,0,255).astype(np.uint8)
res=cv2.cvtColor(out,cv2.COLOR_LAB2BGR)
cv2.imwrite('/tmp/dv/scan_fix.png',res,[cv2.IMWRITE_PNG_COMPRESSION,1])
# hands on dress_body base
T=np.load(D+'/dress_body.npz'); dt=cv2.imread(D+'/dress_body_0.png'); h,w=dt.shape[:2]
names=list(T['names']); hb=[i for i,n in enumerate(names) if any(k in n for k in ['hand','thumb','index','middle','ring','pinky'])]
hand=(T['m']==0)&((np.isin(T['d'],hb))|(np.abs(T['c'][:,0])>.6))
Mh=np.zeros((h,w),np.uint8)
for t in T['uv'][hand]: cv2.fillPoly(Mh,[np.round(px(t,w,h)).astype(np.int32)],255)
Mh=cv2.dilate(Mh,np.ones((3,3),np.uint8))
dlab=cv2.cvtColor(dt,cv2.COLOR_BGR2LAB).astype(np.float32)
hm=np.median(dlab[Mh>0],0); print('hand med LAB',hm,hand.sum())
tgt=ref.copy(); tgt[0]=ref[0]*E('HL','1.0'); tgt[1]=128+(ref[1]-128)*E('HA','.9'); tgt[2]=128+(ref[2]-128)*E('HB','1.0')
# shift + local contrast (detail) boost
lo=cv2.GaussianBlur(dlab,(0,0),6); b1=cv2.GaussianBlur(dlab,(0,0),1.5)
newl=lo+(tgt-hm)+(b1-lo)*E('MID','.35')+(dlab-b1)*E('HDET','1.0')
fm=cv2.GaussianBlur(Mh.astype(np.float32)/255,(0,0),2)[...,None]
o2=np.clip(dlab*(1-fm)+newl*fm,0,255).astype(np.uint8)
cv2.imwrite('/tmp/dv/body_fix.png',cv2.cvtColor(o2,cv2.COLOR_LAB2BGR))
cv2.imwrite('/tmp/dv/mask_neck.png',cv2.resize(M,(2048,2048))); cv2.imwrite('/tmp/dv/mask_hand.png',Mh)
print('done')
