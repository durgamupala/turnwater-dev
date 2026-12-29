# clothphoto.py : her cloth in the colours and with the grain of her photographs. The woven pictures alone looked drawn: every thread alike, a net of lines. Real wool is flecked, real worn cotton has threads of uneven thickness
import cv2,numpy as np; rg=np.random.default_rng(3)
def nz(H,W,sy,sx,ang=0):   # soft noise that goes on at the edges
    f=np.fft.rfft2(rg.normal(size=(H,W))); y=np.fft.fftfreq(H)[:,None]; x=np.fft.rfftfreq(W)[None]; c,s=np.cos(ang),np.sin(ang); a=(y*c+x*s)*sy; b=(x*c-y*s)*sx; r=np.fft.irfft2(f*np.exp(-2*np.pi**2*(a*a+b*b)),(H,W)); return r/r.std()
def do(name,rgb,keep,layers,nrm=1.,tint=()):
    c=cv2.imread(f'cloth_old/{name}_col.png').astype(float); H,W=c.shape[:2]; g=c.mean(2); k_=(g/ (cv2.blur(np.tile(g,(3,3)),(181,181))[H:2*H,W:2*W])-1)*keep; e=k_+sum(a*nz(H,W,sy,sx,an) for a,sy,sx,an in layers); o=np.array(rgb[::-1],float)[None,None]*np.exp(e-e.var()/2)[...,None]
    for a,s_,d in tint: o*=np.exp(a*nz(H,W,s_*1.6,s_)[...,None]*np.array(d[::-1]))
    cv2.imwrite(f'cloth/{name}_col.png',o.clip(0,255).astype('u1')); n=cv2.imread(f'cloth_old/{name}_nrm.png').astype(float); m=np.array([255,127.5,127.5]); h=sum(a*nz(H,W,sy,sx,an) for a,sy,sx,an in layers); gx=(np.roll(h,-1,1)-np.roll(h,1,1)); gy=(np.roll(h,-1,0)-np.roll(h,1,0)); n=m+(n-m)*nrm; n[...,2]-=gx*160; n[...,1]+=gy*160; cv2.imwrite(f'cloth/{name}_nrm.png',n.clip(0,255).astype('u1'))
KN=[(.075,5,2.4,.12),(.07,3,1.8,-.2),(.05,2,1.2,0),(.012,60,40,0)]
J=(63,71,63)
do('knit',J,.42,KN,.8,[(.022,5,(1,.2,-.8)),(.008,30,(.6,0,-.6))]); do('knitrib',J,.55,KN,.9,[(.022,5,(1,.2,-.8))])
do('linen',(66,79,100),.20,[(.055,26,1.5,0),(.040,1.5,18,0),(.025,3,2,0)],.45,[(.008,8,(.8,.2,-.6))])
do('rib',(98,97,95),.6,[(.10,6,2.5,.1),(.05,2,1.5,0)],.9)
