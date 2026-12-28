# headmix.py OUT.png [ROUGH.png]: joins the photographs without seams (coarse shades blend wide, pores blend narrow)
import sys,numpy as np,cv2; b=np.load('/tmp/ht_base.npz'); h=np.load('/tmp/ht.npz'); P,Nn,H,part=b['P'],b['Nn'],b['H'],b['part']; T=part.shape[0]; H=tuple(H); ss=lambda x,a,c:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(c-a),0,1)); G=lambda im,s:cv2.GaussianBlur(im,(0,0),s)
hair=lambda c:ss(-c.mean(1),-75,-50); hd=part[H]<=2; src={}
def img(v,fill=0): o=np.full((T,T)+v.shape[1:],fill,'f4'); o[H]=v; return o
for k in('fr','sL','sR','bk'):
    c,s,f=h[k+'_c'],h[k+'_s'],h[k+'_f']; green=c[:,1]-c[:,2]; bg=(c.min(1)>150)&(np.ptp(c,axis=1)<22); w=ss(f,.28,.6)*(s>0)*(green<4)*~bg*hd
    if k=='bk': w*=ss(P[:,1],1.512+.03*(np.abs(P[:,0])<.034),1.522+.03*(np.abs(P[:,0])<.034))*ss(-P[:,2],-.02,.01)
    if k[0]=='s': w*=~((P[:,2]<-.02)&(P[:,1]<1.56)&(np.abs(P[:,0])<.045)); w*=ss(np.abs(P[:,0]),.010,.03)
    if k=='fr': w*=ss(P[:,1],1.43,1.47)*1.0; w*=ss(-np.abs(P[:,0]),-.082,-.066)
    if k=='fr': w*=np.where(P[:,1]<1.535,ss(-hair(c),-.25,-.05)*ss(-np.abs(P[:,0]),-.055,-.04),1.)
    if k[0]=='s': w*=np.where((P[:,1]<1.535)&(P[:,2]>.035),ss(-hair(c),-.4,-.1),1.)
    w=np.maximum(w,0); m=img(w); m=np.minimum(m,cv2.erode(m,np.ones((9,9)))); m=np.minimum(m,G(m,6)*1.0+0); src[k]=[c.astype('f4'),m[H]]
# one light and one tone for all: each picture's skin and hair pulled to the front picture where they overlap
def tone(a,wa,b_,wb):
    r=[]
    for hr in(0,1):
        m=(wa>.12)&(wb>.12)&((hair(a)>.7)==hr)&((hair(b_)>.7)==hr); r.append(np.median(a[m],0)/np.maximum(np.median(b_[m],0),3) if m.sum()>500 else None)
    return r
def app(c,r): hh=hair(c)[:,None]; s_=np.ones(3) if r[0] is None else r[0]; t_=s_ if r[1] is None else r[1]; return c*(s_*(1-hh)+np.clip(t_,.5,1.6)*hh)
F,wF=src['fr']
for k in('sL','sR'): r=tone(F,wF,*src[k]); print(k,r); src[k][0]=app(src[k][0],r)
sm,ws=(src['sL'][0]*src['sL'][1][:,None]+src['sR'][0]*src['sR'][1][:,None])/(src['sL'][1]+src['sR'][1]+1e-6)[:,None],np.maximum(src['sL'][1],src['sR'][1]); r=tone(sm,ws,*src['bk']); print('bk',r); src['bk'][0]=app(src['bk'][0],r)
base=b['base'].astype('f4'); al=np.maximum(ws,wF); m=(al>.5); sk=m&(hair(base)<.2)&(hair(sm)<.2); hm=m&(hair(base)>.8); q=np.where((ws>wF)[:,None],sm,F); rb=[np.median(q[sk],0)/np.median(base[sk],0),np.median(q[hm],0)/np.maximum(np.median(base[hm],0),3)]; print('base',rb); base=app(base,rb); green=(b['base'][:,1]-b['base'][:,2]>6)&(P[:,1]<1.5)
# where nobody saw the skin (behind the ears, under the ponytail, chest): the nearest seen skin's tone with fine grain
skin_ref=np.median(q[sk],0); base[green]=skin_ref; nz=np.random.default_rng(2).normal(size=(T,T)).astype('f4'); nz=(G(nz,1.2)*2.2+G(nz,7)*8)[H]
hc=np.median(q[hm],0); earz=(np.abs(P[:,0])>.074)&(P[:,1]>1.535)&(P[:,1]<1.6)&(P[:,2]<.06); hl=np.interp(P[:,2],[-.05,.0,.02,.05,.075],[1.522,1.53,1.548,1.60,1.66]); hs=ss(P[:,1]+nz*.0045,hl-.004,hl+.007)*~earz; hs=np.where(P[:,2]>.06,hair(base),hs); sk0=skin_ref*(1+.02*nz[:,None]); keep=(hair(base)<.2)[:,None]&(P[:,1]>1.53)[:,None]; base=np.where(keep,np.maximum(base,skin_ref*.8),sk0)*(1-hs[:,None])+np.where(hair(base)[:,None]>.7,base,hc*(1+.25*nz[:,None]))*hs[:,None]
src['ba']=[base,np.full(len(P),.02,'f4')*hd]
from scipy.ndimage import distance_transform_edt as ed
hit=img(np.ones(len(P),'f4')); ni=ed(hit<.5,return_distances=False,return_indices=True); ext=lambda x:x[ni[0],ni[1]]
def bl(x,s): f=max(1,int(s/4)); y=cv2.resize(x,(T//f,T//f),interpolation=cv2.INTER_AREA); return cv2.resize(G(y,s/f),(T,T),interpolation=cv2.INTER_LINEAR)
W={k:v[1]**2 for k,v in src.items()}; W['fr']=W['fr']*6; W['ba']=np.full(len(P),4e-4,'f4'); tot=sum(W.values()); fb=ext(img(np.clip(base,0,255))); num=[0]*4; den=[0]*4
for k,v0 in src.items():
    c,w_=v0[0],v0[1]; w0=ext(img(W[k]/tot)); own=ext(img((w_>.01).astype('f4') if k!='ba' else np.ones(len(P),'f4'))); v=ext(img(np.clip(c,0,255))); fill=bl(v*own[...,None],24)/(bl(own,24)[...,None]+1e-3); have=ss(bl(own,24),.01,.05)[...,None]; v=np.where(own[...,None]>.5,v,fill*have+fb*(1-have)).astype('f4'); last=v
    for n_,s in enumerate((4,12,36)):
        B=bl(v,s); ww=(w0 if n_==0 else bl(w0,s/2.))[...,None]; num[n_]=num[n_]+(last-B)*ww; den[n_]=den[n_]+ww; last=B
    ww=bl(w0,30)[...,None]; num[3]=num[3]+last*ww; den[3]=den[3]+ww
out=sum(a_/(b_+1e-6) for a_,b_ in zip(num,den))
nt=0
# the lamps' shine and the broad shading out of the skin: the game lights her itself
o=out.clip(0,255); hh=hair(o[H]); him=img(hh); sk_=img((hh<.3).astype('f4')*hd)
L=o.mean(2); m1=bl(sk_,70)+1e-3; low=bl(L*sk_,70)/m1; mean=np.median(L[H][(hh<.2)&(P[:,2]>.05)]); gain=np.clip((mean/np.maximum(low,20))**.55,.8,1.3); 
sat=(o.max(2)-o.min(2))/np.maximum(o.max(2),1); ls=bl(L*sk_,18)/(bl(sk_,18)+1e-3); sp=ss(L-low*1.0,14,60)*sk_; o2=o*gain[...,None]; dull=o2-(np.maximum(L-low,0)*.55*sp)[...,None]*np.array([1.15,1.0,.85]); o=np.where(sk_[...,None]>0,dull,o)

# grey, washed-out patches (lamp shine in the photographs) get the warmth of the skin around them
ref_=skin_ref/skin_ref[2]; fz=bl(sk_,10)[...,None]+1e-3; lowc=bl((o*sk_[...,None]).astype('f4'),10)/fz; rat=lowc/np.maximum(lowc[...,2:],1); grey=ss(rat[...,0]-ref_[0],.01,.10)[...,None]*sk_[...,None]*.85; o=o*(1-grey)+grey*o*(ref_/np.maximum(rat,.05))*(rat@[.11,.59,.30]/(ref_@[.11,.59,.30]))[...,None]
crown=img(((P[:,1]>np.interp(P[:,2],[0,.03,.06],[1.60,1.64,1.69]))&(hd>0)).astype('f4')); hc0=np.median(o[(him>.8)],0); bad_=(crown>.5)&(o.mean(2)>60); bad_=cv2.dilate(bad_.astype('u1'),np.ones((9,9)))*(crown>.5); a_b=np.minimum(bl(bad_.astype('f4'),4)*1.6,1)[...,None]*crown[...,None]; o=o*(1-a_b)+hc0*a_b; him=np.maximum(him,crown)
# no black at the jaw and under the chin: that was hair or shade caught in the photographs
jz=img(((P[:,1]<1.528)&(P[:,2]>-.02)&((Nn[:,1]<-.25)|(np.abs(P[:,0])>.045)|(P[:,1]<1.475))&(hd>0)).astype('f4')); jl=bl(o.mean(2).astype('f4'),1.5); jb=((jz>.5)&(jl<mean*.62)).astype('u1'); print('jaw mended',int(jb.sum())); jb=cv2.dilate(jb,np.ones((13,13))); okk=((jb<1)&(hit>.5)&(part<3)&(o.mean(2)>mean*.55)).astype('f4'); fi=bl((o*okk[...,None]).astype('f4'),16)/(bl(okk,16)[...,None]+1e-3); weak=ss(bl(okk,16),.02,.1)[...,None]; fi=fi*weak+skin_ref*.93*(1-weak); jm=np.minimum(bl((jb*jz).astype('f4'),4)*1.3,1)[...,None]; o=o*(1-jm)+(fi*(1+.02*img(nz)[...,None]))*jm; him=him*(1-jm[...,0])
hm_=img(((P[:,1]>1.50)&(hd>0)&~((np.abs(P[:,0])>.076)&(P[:,2]<.056)&(P[:,2]>.012)&(P[:,1]>1.537)&(P[:,1]<1.599))).astype('f4'))*ss(bl(him,2.5),.35,.9); hm_=np.maximum(hm_,crown); pos=img(P.astype('f4')); pe=ext(pos); du=cv2.Sobel(pe,cv2.CV_32F,1,0,ksize=3)/8; dv=cv2.Sobel(pe,cv2.CV_32F,0,1,ksize=3)/8
tie=np.array([0,1.545,-.05]); D=tie-pe; far=ss(np.linalg.norm(D,axis=2),.02,.08)[...,None]; side=np.sign(pe[...,:1])*ss(np.abs(pe[...,:1]),.002,.012); part_=ss(pe[...,2:3],-.0,.05)*ss(pe[...,1:2],1.60,1.66)*(1-ss(np.abs(pe[...,:1]),.03,.075)); D=D/np.linalg.norm(D,axis=2,keepdims=True)+part_*side*np.array([1.5,0,0])
E_,F_,G_=(du*du).sum(2),(du*dv).sum(2),(dv*dv).sum(2); a_,b_=(D*du).sum(2),(D*dv).sum(2); det=E_*G_-F_*F_+1e-14; fu,fv=(G_*a_-F_*b_)/det,(E_*b_-F_*a_)/det; l_=np.hypot(fu,fv)+1e-9; fu,fv=(fu/l_).astype('f4'),(fv/l_).astype('f4')
rg=np.random.default_rng(4); n0=rg.normal(size=(T,T)).astype('f4'); n1=G(rg.normal(size=(T,T)).astype('f4'),2.2)*5; n2=G(rg.normal(size=(T,T)).astype('f4'),7)*16; ys,xs=np.where(hm_>.02); m_=-(-len(ys)//2048)*2048; X_=np.zeros(m_,'f4'); Y_=np.zeros(m_,'f4'); X_[:len(xs)]=xs; Y_[:len(ys)]=ys; X_=X_.reshape(-1,2048); Y_=Y_.reshape(-1,2048); acc=[0,0,0]; wt=0; ns=np.dstack([n0,n1,n2])
rm=lambda a,x,y:np.concatenate([cv2.remap(a,x[i:i+2048],y[i:i+2048],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT) for i in range(0,len(x),2048)]); fl=np.dstack([fu,fv]); A_=0
for sg in(1,-1):
    x,y=X_.copy(),Y_.copy()
    for st in range(34):
        q=rm(fl,x,y); x=x+sg*q[...,0]*1.5; y=y+sg*q[...,1]*1.5; w_=1-st/34; A_=A_+rm(ns,x,y)*w_; wt+=w_
A_=A_.reshape(-1,3)[:len(ys)]/wt; A_/=A_.std(0); st_=np.zeros((T,T),'f4'); st_[ys,xs]=(A_@[.55,.6,.45])
hc_=np.median(o[hm_>.9],0); lo_=bl(o.astype('f4'),14); o=o*(1-hm_[...,None])+hm_[...,None]*((lo_*.75+hc_*.25)*np.exp(.30*st_)[...,None]*[.95,1.,1.08]+o*.0)
col=o.clip(0,255).astype('u1'); inn=part>=3; mo=np.array([70,62,120]); 
if inn.any(): col[part==3]=np.array([26,24,46]); col[part==4]=np.array([58,62,112])
# the inside of the lips: dark lip colour, not the pale stand-in
inl=img(((np.abs(P[:,0])<.034)&(P[:,1]>1.5115)&(P[:,1]<1.5205)&(Nn[:,2]<.35)&(P[:,2]>.10)&(hd>0)).astype('f4')); inl=np.minimum(G(cv2.dilate(inl,np.ones((5,5))),2.0)*1.2,1)[...,None]; col=(col*(1-inl)+np.array([44,46,88])*inl).astype('u1')
# the last points along a cut in the picture are taken from further inside, below the jaw
core=cv2.erode((hit>.5).astype('u1'),np.ones((17,17))); ci=ed(core<1,return_distances=False,return_indices=True); inside=col[ci[0],ci[1]]; edg=(img(((P[:,1]<1.535)&(hd>0)&(np.abs(P[:,0])>.03)).astype('f4'))>.5)&(core<1); cf=(core>0).astype('f4'); soft=(bl(col.astype('f4')*cf[...,None],14)/(bl(cf,14)[...,None]+1e-3)); okc=bl(cf,14)[...,None]>.03; near_=ss(cv2.distanceTransform((core<1).astype('u1'),cv2.DIST_L2,5),0,6)[...,None]; edz=cv2.dilate(edg.astype('u1'),np.ones((9,9)))>0; em=G((edg).astype('f4'),4)[...,None]; em=np.maximum(em,edg[...,None]*1.); col=np.where(okc,col*(1-em)+(soft*(1+.02*img(nz)[...,None]))*em,np.where(edg[...,None],inside,col)).clip(0,255).astype('u1')
# the lids: the lashes in the photograph are not painted on the skin that shows when she blinks
ey_=np.load('eyes_wr.npy'); lm=np.zeros(len(P),'f4')
for c_ in ey_: rr=np.linalg.norm(P-c_,axis=1); lm=np.maximum(lm,(1-ss(rr,.0150,.0168))*(P[:,2]>c_[2]-.002))
lmi=img(lm)*hit; lumc=col.mean(2).astype('f4'); low_=img(1-ss(P[:,1],ey_[0][1]-.004,ey_[0][1]+.001)); lidc=skin_ref*(np.array([.62,.58,.62])+np.array([.20,.22,.20])*low_[...,None]); lmi=np.minimum(G(lmi.astype('f4'),1.2),1)[...,None]; col=(col*(1-lmi)+lidc*(1+.03*img(nz)[...,None])*lmi).clip(0,255).astype('u1'); flat_=np.maximum(em[...,0],lmi[...,0]); print('lid points',int((lm>.5).sum()))
# the neck: the picture there is stretched sideways and shows ripples like sand; its fine part is calmed, in colour and relief
nk=img(((hd>0)*(1-ss(P[:,1],1.485,1.515))*(1-hm)).astype('f4')) if 'hm' in dir() and np.ndim(hm)==1 else img(((hd>0)*(1-ss(P[:,1],1.485,1.515))).astype('f4'))*(1-hm_); nk=(nk*hit).clip(0,1).astype('f4'); cb=col.astype('f4'); col=(cb+(G(cb,7)-cb)*(.2*nk[...,None])).clip(0,255).astype('u1')
col=ext(col); cv2.imwrite(sys.argv[1],col)
# fine relief from the pictures: strands and pores
Lg=np.log(np.maximum(o.mean(2),6)).astype('f4'); hp=Lg-G(Lg,3.0); hp=np.clip(G(hp.astype('f4'),.7),-.5,.5)*(1-.25*nk)*(1-hm_)*np.where(him>.5,.0,1.3*(1-ss(np.abs(hp),.12,.3)))*hit; hp=(hp+hm_*.17*st_).astype('f4'); gx=cv2.Sobel(hp,cv2.CV_32F,1,0,ksize=3)/4; gy=cv2.Sobel(hp,cv2.CV_32F,0,1,ksize=3)/4; q_=np.dstack([-gx*1.6,gy*1.6,np.ones_like(gx)]); q_[part>=3]=[0,0,1]; q_=q_*(1-flat_[...,None])+np.array([0,0,1.])*flat_[...,None]; q_/=np.linalg.norm(q_,axis=2,keepdims=True); q_=ext(q_); cv2.imwrite('h_nrm.png',((q_[...,::-1]*.5+.5)*255).clip(0,255).astype('u1'))
ro=np.full((T,T),150,'f4'); ro=(158-22*img(ss(P[:,2],.10,.14)*ss(-np.abs(P[:,0]),-.03,-.01)))*(1-him)+142*him; ro[~(hit>.5)]=150; cv2.imwrite(sys.argv[2],np.dstack([np.zeros_like(ro),ro,np.full_like(ro,0)]).astype('u1')); print('skin tone',skin_ref)
