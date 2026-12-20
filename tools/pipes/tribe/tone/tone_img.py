# Even out image-to-3D body albedo: skin -> one even tone matched to the projected face,
# hide -> a leather tone clearly apart from skin, red/magenta blotches + green gap texels -> hide.
import sys, json, hashlib, numpy as np
from PIL import Image
from scipy import ndimage as nd
body, face, outb, outf, pid = sys.argv[1:6]
viz = sys.argv[6] if len(sys.argv) > 6 else None
hm = sys.argv[7] if len(sys.argv) > 7 else None
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(np.float64)/255
def lin(c): return np.where(c<=0.04045, c/12.92, ((c+0.055)/1.055)**2.4)
def srgb(c): c=np.clip(c,0,1); return np.where(c<=0.0031308, c*12.92, 1.055*c**(1/2.4)-0.055)
M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]]); Wn=np.array([0.9505,1,1.089])
def f(t): return np.where(t>0.008856, np.cbrt(t), 7.787*t+16/116)
def fi(t): return np.where(t>0.2069, t**3, (t-16/116)/7.787)
def lab(rgb):
    x=lin(rgb)@M.T/Wn; fx,fy,fz=f(x[...,0]),f(x[...,1]),f(x[...,2])
    return np.stack([116*fy-16, 500*(fx-fy), 200*(fy-fz)],-1)
def rgb(L):
    fy=(L[...,0]+16)/116; fx=fy+L[...,1]/500; fz=fy-L[...,2]/200
    x=np.stack([fi(fx),fi(fy),fi(fz)],-1)*Wn
    return srgb(x@np.linalg.inv(M).T)
B=load(body); F=load(face)
P=np.abs(B-F).sum(-1)>0.02            # projected portrait texels
LB=lab(B); LF=lab(F)
def hc(Lb): return (np.degrees(np.arctan2(Lb[...,2],Lb[...,1]))%360, np.hypot(Lb[...,1],Lb[...,2]))
h,C=hc(LB); L=LB[...,0]
hf,Cf=hc(LF)
fs=P&(hf>25)&(hf<85)&(Cf>8)&(LF[...,0]>15)
face_skin=np.median(LF[fs],0) if fs.sum()>500 else None
Cm=np.median(C[(h>30)&(h<88)&(C>6)&~P])
sk0=(h>30)&(h<88)&(C>max(5,0.4*Cm))&(L>5)&~P
Lsk=np.median(L[sk0])
mag0=((h>285)|(h<25))&(C>6)
dmag=mag0&(L<Lsk+3)
mag=mag0&~dmag
gap=(h>=95)&(h<=260)&(L<40)&(C>3)
hide=mag|(L>Lsk+15)|((L>Lsk+10)&(C<0.6*Cm))|gap
dark=((~hide)&(C<6)&(L<Lsk-2))|dmag
skin=~hide
hh=hide&~gap
mauve=float((mag[hh]|(C[hh]<0.6*Cm)).mean()) if hh.any() else 0
recolor=(mauve>0.5)and(Lsk<35)
skin_p=nd.gaussian_filter(nd.median_filter(skin.astype(np.uint8),5).astype(float),1.5)
body_skin=np.median(LB[sk0],0)
tgt=body_skin.copy()
if face_skin is not None: tgt=0.35*body_skin+0.65*face_skin
tgt[0]=0.5*body_skin[0]+0.5*(face_skin[0] if face_skin is not None else body_skin[0])
CCAP=22.0; HMIN,HMAX=48.0,68.0
def clamp_ab(A,Bv,cap=CCAP):
    hh_=np.degrees(np.arctan2(Bv,A))%360; cc=np.hypot(A,Bv)
    hh_=np.where(hh_>180,hh_-360,hh_); hh_=np.clip(hh_,HMIN,HMAX); cc=np.minimum(cc,cap)
    return cc*np.cos(np.radians(hh_)), cc*np.sin(np.radians(hh_))
tgt[1],tgt[2]=clamp_ab(np.array(tgt[1]),np.array(tgt[2]))
rs=np.random.RandomState(int(hashlib.md5(pid.encode()).hexdigest()[:8],16))
def lowpass(ch,s): return nd.gaussian_filter(ch,s)
Ls=lowpass(L,20); hi=L-Ls
sk=np.empty_like(LB)
sk[...,0]=hi*0.9+(0.35*Ls+0.65*tgt[0])
sk[...,1]=tgt[1]+0.25*(LB[...,1]-lowpass(LB[...,1],20))
sk[...,2]=tgt[2]+0.25*(LB[...,2]-lowpass(LB[...,2],20))
if recolor:
    hue=np.radians(rs.uniform(58,78)); Ch=rs.uniform(14,20)
    hL=(tgt[0]+rs.uniform(16,22)) if tgt[0]<48 else (tgt[0]-rs.uniform(16,22))
    hL=float(np.clip(hL,28,68))
    hd=np.empty_like(LB)
    hd[...,0]=np.clip(hi,-14,14)+hL+0.25*(Ls-np.median(Ls))
    hd[...,1]=Ch*np.cos(hue)+0.15*(LB[...,1]-lowpass(LB[...,1],20))
    hd[...,2]=Ch*np.sin(hue)+0.15*(LB[...,2]-lowpass(LB[...,2],20))
else:
    hL=None; hd=LB.copy()
    # keep the hide, but take the red/magenta stains out
    s_=np.where(mag,0.35,1.0); hd[...,1]*=s_; hd[...,2]=np.where(mag,np.abs(hd[...,2])*0.6+4,hd[...,2])
    hd[...,1:]=np.where(gap[...,None], np.stack(clamp_ab(hd[...,1],hd[...,2],12),-1), hd[...,1:])
w=skin_p[...,None]
new=w*sk+(1-w)*hd
kp=(dark&~gap).astype(float)
keep=nd.gaussian_filter(kp,1.5)[...,None]
LK=LB.copy(); LK[...,1:]*=np.where(dmag,0.5,1.0)[...,None]
new=keep*LK+(1-keep)*new
if not recolor:
    # hide too close to skin to split safely: only take the red/magenta cast out, everywhere
    A3,B3=clamp_ab(LB[...,1],LB[...,2])
    sel=((h>18)&(h<95))|mag0
    new=LB.copy(); new[...,1]=np.where(sel,A3,LB[...,1]); new[...,2]=np.where(sel,B3,LB[...,2])
    new[...,1:]=np.where(gap[...,None], np.stack(clamp_ab(LB[...,1],LB[...,2],10),-1), new[...,1:])
hf_=float(hide.mean())
OB=rgb(new)
Image.fromarray((OB*255+0.5).astype(np.uint8)).save(outb)
# face copy: same treatment, portrait texels untouched (soft edge)
LF2=LF.copy(); A2,B2=clamp_ab(LF[...,1],LF[...,2],CCAP*1.1)
skf=(hf>20)&(hf<90)|(hf>300)
LF2[...,1]=np.where(skf,A2,LF[...,1]); LF2[...,2]=np.where(skf,B2,LF[...,2])
F2=rgb(LF2)
pm=nd.gaussian_filter(P.astype(float),1.0)[...,None]
OF=pm*F2+(1-pm)*OB
Image.fromarray((OF*255+0.5).astype(np.uint8)).save(outf)
rep=dict(id=pid,face_skin=None if face_skin is None else face_skin.round(1).tolist(),body_skin=body_skin.round(1).tolist(),
 target=tgt.round(1).tolist(),hide_L=None if hL is None else round(hL,1),recolor=recolor,mauve=round(mauve,2),skin_frac=round(float(skin.mean()),3),hide_frac=round(hf_,3))
print('TONE',json.dumps(rep))
if viz:
    v=np.zeros(B.shape); v[...,0]=skin; v[...,1]=gap; v[...,2]=dark
    Image.fromarray(np.concatenate([(B*255).astype(np.uint8),(v*255).astype(np.uint8),(OB*255).astype(np.uint8)],1)).resize((1536,512)).save(viz)
