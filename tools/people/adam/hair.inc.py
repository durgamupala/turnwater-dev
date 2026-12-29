# hair.inc.py : his short hair as real strands over the photographed hair: flat tufts for body, single hairs for the edge. Where it grows, and how thick, comes from the photographs (hair_map.npy)
rq=np.random.default_rng(21); HM=np.load('/home/user/face/hair_map.npy'); Fh=h0['F'][keepH]; uvh=h0['uv']; ctr_=P2_[Fh].mean(1); uc=(uvh[Fh].mean(1)%1); dens=HM[(uc[:,1]*1023).astype(int),(uc[:,0]*1023).astype(int)]
im_=cv2.imread('/home/user/face/h_col.png'); lm_=cv2.GaussianBlur(im_,(0,0),4).mean(2); lum_=lm_[(uc[:,1]*(im_.shape[0]-1)).astype(int),(uc[:,0]*(im_.shape[0]-1)).astype(int)]
earF=eg[Fh].any(1); chin_=P2_[:,1].min(); top_=P2_[:,1].max(); at=lambda x,y,z:put(np.array([[x,y,z]]))[0]; whorl=at(-.018,1.700,-.045); ar_=np.linalg.norm(np.cross(P2_[Fh[:,1]]-P2_[Fh[:,0]],P2_[Fh[:,2]]-P2_[Fh[:,0]]),axis=1)/2
grow=(dens>.12)&~earF&(ctr_[:,1]>at(0,1.500,0)[1]); thin=np.clip((lum_-34)/40,0,1); pr=ar_*np.clip(dens,0,1)*(1-.72*thin)*grow; print('hair grows on cm2',(ar_*grow).sum()*1e4); TV=cKDTree(P2_[np.unique(Fh)]); TU=np.unique(Fh); edge_d=cKDTree(ctr_[(dens<.08)&~earF]).query(ctr_)[0]
def onh(p):
    D,i=TV.query(p,k=4); w=1/(D+1e-4); w/=w.sum(); n=nr((N2_[TU[i]]*w[:,None]).sum(0)); return (P2_[TU[i]]*w[:,None]).sum(0),n
def way(p,n):   # out of the whorl at the back of the crown: forward on top, down at the sides and the back; in front a little to his left
    a=nr(p-whorl); s_=np.clip((abs(p[0])-.045)/.03,0,1); b=np.clip((whorl[2]-p[2]+.01)/.03,0,1)*np.clip((whorl[1]-p[1])/.04,0,1); low=max(s_,b); f=np.clip((p[2]-.09)/.05,0,1)*(1-s_); d=a*(1-.75*low)+np.array([0,-1.,-.10*s_])*low*.9+np.array([.35,-.2,.6])*f; d=d-n*(d@n); return nr(d)
def grow_(j,k,wd,lift,Lm,flat_):   # one ribbon of k steps
    w3=rq.dirichlet([1,1,1]); p=(P2_[Fh[j]]*w3[:,None]).sum(0); q,n=onh(p); n=nr((N2_[Fh[j]]*w3[:,None]).sum(0)); y=(p[1]-chin_)/(top_-chin_); L=np.interp(y,[.25,.45,.7,.9,1.],[.0018,.0036,.0066,.0088,.0095])*Lm*rq.uniform(.7,1.2)*np.clip(edge_d[j]/.007,.45,1); g=way(p,n); g=nr(g+np.cross(n,g)*rq.normal()*.28); lf=lift*rq.uniform(.6,1.4)*np.interp(y,[.3,.6],[.45,1]); pts=[p-n*.0004]; d=nr(g*np.cos(lf)+n*np.sin(lf))
    for _ in range(k-1): pts.append(pts[-1]+d*L/(k-1)); d=nr(d-n*.38/(k-1)*np.sin(lf)*1.6)
    pts=np.array(pts); sd=nr(np.cross(d,n)); tl=rq.normal()*(.25 if flat_ else 1.2); sd=nr(sd*np.cos(tl)+n*np.sin(tl)); return pts,sd,nr(n+.35*g*0+sd*0),L
SEG,HAIRW=globals().get('SEG',4),globals().get('HAIRW',1.); shade=lambda:float(np.clip(rq.beta(1.5,2.6)+.04,.03,.97))   # each hair its own shade
hV_=[];hN_=[];hU_=[];hF_=[]; pr/=pr.sum(); nT,nS=globals().get('TUFTS',0),globals().get('SINGLES',24000)
pt_=pr*(edge_d>.010); pt_/=pt_.sum()
for j in rq.choice(len(pr),nT,p=pt_):
    pts,sd,n,L=grow_(j,4,0,.30,.95,True); wd=rq.uniform(.0034,.0052)*np.clip(edge_d[j]/.006,.4,1); c_=rq.integers(0,4) if edge_d[j]>.006 else rq.integers(4,8); o=len(hV_)
    for i in range(4):
        for g in(-1,1): hV_.append(pts[i]+sd*g*wd/2*(1+.15*i)); hN_.append(n); hU_.append([(c_*254+127+120*g)/2048,.02+.96*i/3])
    for i in range(3): a=o+2*i; hF_+=[[a,a+1,a+2],[a+1,a+3,a+2]]
pe_=pr*np.where(edge_d<.012,3.,1.); pe_/=pe_.sum(); down=np.where((dens<=.12)&(cKDTree(ctr_[grow]).query(ctr_)[0]<.006)&~earF&(ctr_[:,1]>at(0,1.60,0)[1])&(ctr_[:,2]>at(0,1.6,.03)[2]))[0]; js=np.r_[rq.choice(len(pr),nS,p=pe_),rq.choice(down,70) if len(down) else []].astype(int)
for j in js:
    pts,sd,n,L=grow_(j,SEG,0,.45,1.05,False); wd=rq.uniform(.000045,.000075)*HAIRW; o=len(hV_); sv=shade()
    for i in range(SEG):
        for g in((-1,1) if i<SEG-1 else (0,)): hV_.append(pts[i]+sd*g*wd*(1-.2*i)); hN_.append(n); hU_.append([.998,sv])
    hF_+=[[o,o+1,o+2],[o+1,o+3,o+2],[o+2,o+3,o+4],[o+3,o+5,o+4],[o+4,o+5,o+6]] if SEG==4 else [[o,o+1,o+2],[o+1,o+3,o+2],[o+2,o+3,o+4]]
hV_=np.array(hV_);hF_=np.array(hF_)
# hair gives way to what lies on it: no strand through the glasses or the pencil
sol=[np.concatenate([po+pd*t for t in np.linspace(0,.150,60)]).reshape(-1,3)]; K1=cKDTree(sol[0]); K2=cKDTree(np.concatenate(GL[3])); bad=(K1.query(hV_)[0]<.0042)|(K2.query(hV_)[0]<.0011); kf=~bad[hF_].any(1); hF_=hF_[kf]; print('strands taken away under glasses and pencil, faces',(~kf).sum())
# the picture on the tufts: many fine hairs, each with its own start, end and shade
Ht,Wt=512,2048; al=np.zeros((Ht,Wt),'f4'); co=np.ones((Ht,Wt),'f4'); yy=np.arange(Ht); hc=np.median(im_[(im_.mean(2)>12)&(im_.mean(2)<40)],0)
for g in range(8):
    for _ in range(26 if g<4 else 11):
        x=g*254+rq.uniform(14,236)+rq.normal()*24*(yy/Ht-.5)+rq.normal()*16*(yy/Ht)**2; e=int(Ht*(1-rq.beta(1.2,3)*.7)); q=np.zeros((Ht,Wt),'u1'); cv2.polylines(q,[np.c_[np.clip(x,g*254+4,g*254+248)*8,yy*8].astype(int)[:e]],False,255,3,cv2.LINE_AA,3); q=q.astype('f4')/255; q*=np.where(yy>e-120,np.clip((e-yy)/120,0,1)**.5,1)[:,None]; v=np.exp(rq.normal()*.35)*(.7+.45*yy/Ht)[:,None]; co=co*(1-q)+v*q; al=np.maximum(al,q)
al[:,2036:]=1; co[:,2036:]=np.linspace(1.3,6.2,Ht)[:,None]; tex=np.dstack([hc[None,None]*.42*co[...,None],al*255]).clip(0,255).astype('u1')
u_,iv=np.unique(hF_,return_inverse=True); hm2=surf(hV_[u_],iv.reshape(-1,3),wo(len(u_)),N=np.array(hN_)[u_]); part(hm2,'adam_hair',np.array(hU_)[u_],cv2.imencode('.png',tex)[1].tobytes(),rough=.62,alpha=.35,two=True)
