# repaint neck-zone scan triangles whose texels are cool (blue/grey atlas fringe) with the warm neck skin tone
import numpy as np, cv2, os
D='/tmp/dv/d'; E=lambda k,d: float(os.environ.get(k,d))
B=np.load(D+'/bones.npz'); Hd=B['Head']; S=np.load(D+'/david_scan.npz')
tex=cv2.imread(os.environ.get('IN','/tmp/dv/scan_fix.png')); H,W=tex.shape[:2]
lab=cv2.cvtColor(tex,cv2.COLOR_BGR2LAB)
rel=S['c']-Hd; sk=S['m']==0; uv=S['uv']
zone=sk&(rel[:,2]>E('ZLO','-.22'))&(rel[:,2]<E('ZHI','-.0'))
front_face=(rel[:,1]<-.06)&(rel[:,2]>-.10)   # keep the face itself
zone&=~front_face
bw=np.array([[1/3,1/3,1/3],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6],[.45,.45,.1],[.1,.45,.45],[.45,.1,.45]],np.float32)
pts=np.einsum('kj,njc->nkc',bw,uv)    # n,7,2
px=np.stack([pts[...,0]*W,(1-pts[...,1])*H],-1).astype(int); px[...,0]=px[...,0].clip(0,W-1); px[...,1]=px[...,1].clip(0,H-1)
L=lab[px[...,1],px[...,0]].astype(np.float32)  # n,7,3
m=L.mean(1); mn=L[...,2].min(1)
ref_b=148; bad=zone&((m[:,2]<ref_b-E('DB','9'))|(mn<E('BMIN','130'))|(m[:,1]<E('AMIN','134')))
good=zone&~bad
tgt=np.median(m[good],0); print('zone',zone.sum(),'bad',bad.sum(),'good target LAB',tgt)
Mb=np.zeros((H,W),np.uint8)
for t in uv[bad]: cv2.fillPoly(Mb,[np.round(np.stack([t[:,0]*W,(1-t[:,1])*H],-1)).astype(np.int32)],255)
Mb=cv2.dilate(Mb,np.ones((int(E('DIL','9')),)*2,np.uint8))
f=lab.astype(np.float32)
lo=cv2.GaussianBlur(f[...,0],(0,0),8); hi=f[...,0]-lo
rng=np.random.default_rng(1); nz=cv2.GaussianBlur(rng.normal(0,1,(H//8,W//8)).astype(np.float32),(0,0),1.5); nz=cv2.resize(nz,(W,H))*E('NZ','3')
new=np.stack([tgt[0]+hi*E('HI','.6')+nz, np.full((H,W),tgt[1])+nz*.4, np.full((H,W),tgt[2])+nz*.3],-1)
fm=cv2.GaussianBlur(Mb.astype(np.float32)/255,(0,0),3)[...,None]
out=f*(1-fm)+new*fm
# baked subsurface warmth on the shadow side of the neck (no SSS in glTF/three): a,b up under the jaw and neck sides
wz=zone&(rel[:,2]<E('WZHI','-.05'))&(rel[:,2]>E('WZLO','-.16'))&(rel[:,1]>-.075)
Mw=np.zeros((H,W),np.uint8)
for t in uv[wz]: cv2.fillPoly(Mw,[np.round(np.stack([t[:,0]*W,(1-t[:,1])*H],-1)).astype(np.int32)],255)
fw=cv2.GaussianBlur(Mw.astype(np.float32)/255,(0,0),12)
out[...,1]+=fw*E('WA','5'); out[...,2]+=fw*E('WB','3'); out[...,0]-=fw*E('WL','2')
out=np.clip(out,0,255).astype(np.uint8)
cv2.imwrite('/tmp/dv/scan_fix2.jpg',cv2.cvtColor(out,cv2.COLOR_LAB2BGR),[cv2.IMWRITE_JPEG_QUALITY,93])
cv2.imwrite('/tmp/dv/mask_bad.png',cv2.resize(Mb,(2048,2048)))
