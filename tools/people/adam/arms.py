# arms.py : the skin of his hands and forearms, one picture without a seam: his two hand photographs laid on by their marks, the forearm's skin and dark hair grown on from them -> arm_col.png arm_nrm.png arm_uv.npz
import sys,numpy as np,cv2; sys.path.insert(0,'/home/user/face'); from scipy.interpolate import RBFInterpolator as RBF; from scipy.ndimage import distance_transform_edt as ed; from scipy.spatial import cKDTree
z=np.load('/tmp/mhr_adam/suit2.npz'); e=np.load('/home/user/adam/ex.npz'); V=z['V'].astype(float); Q=z['Q']; W=z['W']; nm=[str(a) for a in z['names']]; Jn={a:z['B'][i][:3,3] for i,a in enumerate(nm)}; F_='/home/user/face/'; T=2048
d_={tuple(x):i for i,x in enumerate(np.sort(e['body|Q'],1))}; sq=z['src'][Q]; fi=np.array([d_[tuple(x)] for x in np.sort(sq,1)]); eq=e['body|Q'][fi]; eu=e['body|uv'][fi]; UV=np.zeros((len(Q),4,2))
for c in range(4): k=(eq==sq[:,[c]]).argmax(1); UV[:,c]=eu[np.arange(len(Q)),k]
nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); G=lambda im,s:cv2.GaussianBlur(im,(0,0),s); fingers=('thumb','index','middle','ring','pinky')
hw=W[:,[i for i,a in enumerate(nm) if a.endswith('_l') and a[:4] in('hand','inde','midd','ring','pink','thum')]].sum(1); lim=hw+W[:,nm.index('lowerarm_l')]+W[:,nm.index('upperarm_l')]
E0,H0=Jn['lowerarm_l'],Jn['hand_l']; ua=nr(H0-E0); LA=np.linalg.norm(H0-E0); al=(V-E0)@ua/LA; sel=((lim>.6)&(al>.02)&(V[:,0]>0))[Q].all(1); q=Q[sel]; uv=UV[sel]
y=nr(Jn['middle_01_l']-H0); t=Jn['index_01_l']-Jn['pinky_01_l']; t=nr(t-y*(t@y)); n=np.cross(y,t); P=lambda v:np.stack([(v-H0)@t,(v-H0)@y,(v-H0)@n],-1); A=P(V); n_=n
# the hand laid flat as in the photographs: each finger piece turned into the plane of the palm
Vb=V.copy(); Rv=np.tile(np.eye(3),(len(V),1,1)); Rv[:]=0; Mv=np.zeros_like(V); wt=np.zeros(len(V)); Jf=dict(Jn)
from scipy.spatial.transform import Rotation as Ro
for f in fingers:
    c=Jn[f'{f}_01_l']
    for i in(1,2,3):
        a_=Jn[f'{f}_0{i}_l']; w=W[:,nm.index(f'{f}_0{i}_l')]; tipc=(V[w>.8]-a_)
        d1=nr(Jn[f'{f}_0{i+1}_l']-a_) if i<3 else nr(tipc[np.argsort(tipc@d1)[-60:]].mean(0)); d2=nr(d1-n*(d1@n)); ax_=np.cross(d1,d2); R_=Ro.from_rotvec(nr(ax_)*np.arcsin(np.clip(np.linalg.norm(ax_),0,1))).as_matrix(); Jf[f'{f}_0{i}_l']=c; Mv+=w[:,None]*((V-a_)@R_.T+c); Rv+=w[:,None,None]*R_; wt+=w; print(f,i,'turned',np.degrees(np.arcsin(np.linalg.norm(ax_))).round())
        c=c+R_@((Jn[f'{f}_0{i+1}_l'] if i<3 else a_)-a_)
Mv+=(1-wt)[:,None]*V; Rv+=(1-wt)[:,None,None]*np.eye(3); A=P(Mv)
fw={f:sum(W[:,nm.index(f'{f}_0{i}_l')] for i in(1,2,3)) for f in fingers}; M2=[P(H0)[:2]]
for f in fingers:
    j=[P(Jf[f'{f}_0{i}_l'])[:2] for i in(1,2,3)]; a=nr(j[2]-j[1]); vv=A[fw[f]>.55][:,:2]; M2+=j+[j[2]+a*(((vv-j[2])@a).max()-.004)]
M2=np.array(M2); nv=np.zeros_like(V); f_=np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]]); [np.add.at(nv,Q[:,c],f_) for c in range(4)]; nv=nr(nv); An=np.stack([nv@t,nv@y,nv@n],-1); print('back of the hand looks',n.round(2)); BACK=1 if n[1]>0 else -1
nb=nr(np.einsum('nji,j->ni',Rv,n*BACK))
maps=[]
for s,ph in enumerate(('hand','palm')):
    im=cv2.imread(F_+f'ph/pics/{ph}.png'); L=np.load(F_+f'lm_{ph}.npy')[:,:2].astype(float); f=im.astype(int); m=(f[...,2]-f[...,0]>11); m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_CLOSE,np.ones((5,5)))>0; nlab,lab,st,_=cv2.connectedComponentsWithStats(m.astype('u1')); m=lab==1+np.argmax(st[1:,4]); src=[M2[0]]; dst=[L[0]]
    def edge(p,dv,lim=90):
        i=0
        while i<lim and m[int(np.clip(p[1]+dv[1]*i,0,1023)),int(np.clip(p[0]+dv[0]*i,0,1023))]: i+=1
        return p+dv*(i-2.5)
    for k_,fg in enumerate(fingers):
        id_=[1+k_*4+i for i in range(4)]; vv=A[fw[fg]>.55][:,:2]
        for a,b in((1,2),(2,3)):
            m0,m1=M2[id_[a]],M2[id_[b]]; d2=nr(m1-m0); pm=np.array([d2[1],-d2[0]]); l0,l1=L[id_[a]],L[id_[b]]; e2=nr(l1-l0); pl=np.array([-e2[1],e2[0]])
            for u in((0,.5,.85) if b==3 else (0,.5) if a>1 else (.35,.7)):
                mp=m0+(m1-m0)*u; k=vv[np.abs((vv-mp)@d2)<.0035]; w=(k-mp)@pm; w=w[np.abs(w)<.0135]; lp=l0+(l1-l0)*u; r_,l_=edge(lp,pl,60),edge(lp,-pl,60)
                if len(w)<4 or max(np.linalg.norm(r_-lp),np.linalg.norm(l_-lp))>50: src.append(mp); dst.append(lp); continue
                src+=[mp+pm*w.max(),mp+pm*w.min(),mp+pm*(w.max()+w.min())/2]; dst+=[r_,l_,(r_+l_)/2]
            if b==3: src.append(m0+d2*((vv-m0)@d2).max()); dst.append(edge(dst[-1],e2,70))
        if fg!='thumb': src.append(M2[id_[0]]); dst.append(L[id_[0]])
        else: src+=[M2[1],M2[2]]; dst+=[L[1],L[2]]
    ax=nr(M2[9]-M2[0]); ex=nr(L[9]-L[0]); pm=np.array([ax[1],-ax[0]]); pl=np.array([-ex[1],ex[0]]); hv=A[(hw>.3)][:,:2]; k0=np.linalg.norm(L[9]-L[0])/np.linalg.norm(M2[9]-M2[0])
    for u in(.35,.7): mp=M2[0]+(M2[9]-M2[0])*u; k=hv[np.abs((hv-mp)@ax)<.004]; w=((k-mp)@pm).min(); lp=L[0]+(L[9]-L[0])*u; src.append(mp+pm*w); dst.append(edge(lp,-pl,260))
    fa=nr(np.array([-.72,.70])); wr=np.array([-fa[1],fa[0]])   # the way the arm runs in the photo
    fal=nr(P(E0)[:2]-M2[0]); pf=np.array([fal[1],-fal[0]]); hv=A[(lim>.6)&(al>.4)][:,:2]
    for dy,dp in((.004,8),(.03,.03*k0),(.06,.06*k0)):
        c=M2[0]+fal*dy; k=hv[np.abs((hv-c)@fal)<.005]; w=(k-c)@pf; o=[c+pf*w.max(),c+pf*w.min()]; lp=L[0]+fa*dp; e_=[edge(lp,wr,300),edge(lp,-wr,300)]; o.sort(key=lambda p:p[0]); e_.sort(key=lambda p:p[0]); src+=o; dst+=e_
    src,dst=np.array(src),np.array(dst); _,ui=np.unique(src.round(4),axis=0,return_index=True); mp_=RBF(src[ui],dst[ui],kernel='thin_plate_spline',smoothing=1e-7); m2=m&((f[...,2]-f[...,0])>.10*f[...,2])&(f.mean(2)>75); inn=cv2.erode(m2.astype('u1'),np.ones((13,13)))>0; ix=ed(~inn,return_distances=False,return_indices=True); gy_,gx_=np.mgrid[0:1024,0:1024]; mi=[np.clip(2*ix[0]-gy_,0,1023),np.clip(2*ix[1]-gx_,0,1023)]; bad_=~inn[mi[0],mi[1]]; mi=[np.where(bad_,ix[0],mi[0]),np.where(bad_,ix[1],mi[1])]; I=im.astype('f4'); io=inn.astype('f4')   # beyond the edge the skin goes on as its mirror picture, without the dark rim
    lo_=lambda s_:G(I*io[...,None],s_)/(G(io,s_)[...,None]+1e-4); wide=lo_(26); flat_=I*(np.median(I[inn],0)/np.maximum(wide,30))**.7; fill=flat_[mi[0],mi[1]]; soft=G(fill,5); dist=cv2.distanceTransform((~inn).astype('u1'),cv2.DIST_L2,5); fill=np.where(dist[...,None]>0,soft+(fill-soft)*.8,fill); maps.append((mp_,G(m.astype('f4'),3),fill,np.median(im[inn],0)))
    dbg=im.copy(); X=mp_(A[q[(hw[q].min(1)>.3)&(((nv*nb).sum(1)[q].mean(1)*(1 if s==0 else -1))>0)]].reshape(-1,3)[:,:2]).reshape(-1,4,2); [cv2.polylines(dbg,[c.astype(int)],True,(0,255,0),1) for c in X]; cv2.imwrite(f'/tmp/hu{s}.jpg',dbg)
# --- the picture: each point asks both photographs
fan=(nr(f_[sel])*nb[q].mean(1)).sum(1); fal_=al[q].mean(1); grp=np.where(fal_<.93,2,np.where(fan>0,0,1)); O=np.zeros((len(q),4,2)); hk=.21/1.0
nf_=P(H0+nr(np.einsum('nij,nj->ni',Rv,nv))); th=np.arcsin(np.clip(np.linalg.norm(nf_[:,:2],axis=1),0,1)); rr=np.interp(sum(fw.values()),[.1,.8],[.013,.0062]); Au=A.copy(); Au[:,:2]+=nf_[:,:2]/np.maximum(np.linalg.norm(nf_[:,:2],axis=1),1e-6)[:,None]*(rr*(th-np.sin(th)))[:,None]; Aq=Au[q]; x0=Au[q[grp<2]].reshape(-1,3)[:,0]; mx=(x0.min()+x0.max())/2; y0=Au[q[grp<2]].reshape(-1,3)[:,1].min(); y1=Au[q[grp<2]].reshape(-1,3)[:,1].max(); K=.485/max(y1-y0,x0.max()-x0.min())
for g_ in(0,1): k=grp==g_; O[k]=np.stack([.25+.5*g_+(Aq[k][...,0]-mx)*K*(1 if g_==0 else -1),.495-(Aq[k][...,1]-y0)*K],-1)
k=grp==2; e1=nr(np.cross(ua,n*BACK)); r_=(V-E0)-((V-E0)@ua)[:,None]*ua; an_=np.arctan2(r_@e1,r_@(n*BACK))/(2*np.pi)+.5; w_=an_[q[k]]; w_=np.where((np.ptp(w_,axis=1)>.5)[:,None]&(w_<.5),w_+1,w_); O[k]=np.stack([.005+.985*(al[q[k]]-.0)/.96,.505+.47*w_],-1); print('faces back, palm, forearm',[(grp==i).sum() for i in range(3)])
from uvmap import posmap,bleed
co=O.reshape(-1,2); F=np.arange(len(co)).reshape(-1,4); F=np.r_[F[:,[0,1,2]],F[:,[0,2,3]]]; pi=q.ravel(); (Pm,Nm,Bm,Am),hit=posmap(co,F,T,V[pi],nv[pi],nb[pi],A[pi]); H=np.where(hit); X=Pm[H].astype(float); N=nr(Nm[H].astype(float)); a=Am[H].astype(float); an=(N*nr(Bm[H].astype(float))).sum(1); al_=(X-E0)@ua/LA; print('texels',len(X))
def take(im,p): m=-(-len(p)//2048)*2048; r=np.zeros((m,2),'f4'); r[:len(p)]=p; return np.concatenate([cv2.remap(im,r[i:i+2048*2048,0].reshape(-1,2048),r[i:i+2048*2048,1].reshape(-1,2048),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).reshape(-1,im.shape[2] if im.ndim>2 else 1) for i in range(0,m,2048*2048)])[:len(p)]
def far(mp_,p):   # the map on a grid, read between
    g0,g1=p.min(0)-.002,p.max(0)+.002; nx=160; gx,gy=np.meshgrid(np.linspace(g0[0],g1[0],nx),np.linspace(g0[1],g1[1],nx)); M=mp_(np.c_[gx.ravel(),gy.ravel()]).reshape(nx,nx,2).astype('f4'); return take(M,(p-g0)/(g1-g0)*(nx-1))
close=np.array([146,170,212.])  # his cheek and brow in the photograph; the hands see more sun
tone=close*np.array([.86,.88,.93]); ref=maps[0][3]; S=[]
for s,(mp_,mk,fill,med) in enumerate(maps):
    p=far(mp_,a[:,:2]); c=take(fill,p); r=tone/ref if s==0 else tone*np.array([1.03,1.02,1.05])/med*.75+.25; sat=(c[:,2]-c[:,0])/np.maximum(c[:,2],1); nail=(1-ss(sat,.26,.36))[:,None]; cs=lambda c_:c_*r*(1-nail)+nail*c_*(tone.mean()/med.mean())*np.array([.80,.84,.93])*.97; S.append((cs(c),cs(take(G(fill,14),p))))
rg=np.random.default_rng(3); img=lambda v:(lambda o:(o.__setitem__(H,v),o)[1])(np.zeros((T,T)+np.shape(v)[1:],'f4')); ni=ed(~hit,return_distances=False,return_indices=True); ext=lambda i:i[ni[0],ni[1]]
wb=ss(an,-.22,.12); wn=ss(an,-.10,.0); WB,WN=wb[:,None],wn[:,None]; col=S[0][1]*WB+S[1][1]*(1-WB)+(S[0][0]-S[0][1])*WN+(S[1][0]-S[1][1])*(1-WN); lowa=np.median(col[(al_>.90)&(al_<1.0)],0); col=ext(img(col))   # parted in the photographs, not here, so both sides of an edge are the same
# --- the forearm grows on from the wrist: tone by direction, fine grain, then hairs
fo=ext(img(ss(-al_,-.918,-.83)))[...,None]; ang=np.arctan2((X-E0)@nr(np.cross(ua,n)),(X-E0-((X-E0)@ua)[:,None]*ua)@n*BACK); dors=ext(img((np.cos(ang)*.5+.5)))[...,None]; base=tone*(np.array([.90,.92,.95])*dors+np.array([1.05,1.03,1.02])*(1-dors)); noise=sum(G(rg.normal(size=(T,T)).astype('f4'),s_)*s_*k for s_,k in((1.1,.020),(5,.035),(26,.06),(70,.08)))[...,None]
gr=np.zeros((T,T),'f4');   # skin lines: small lozenges
g1=rg.normal(size=(T,T)).astype('f4')
for ang_ in(35,-35,80):
    k=np.zeros((15,15),'f4'); cv2.line(k,(int(7-6*np.cos(np.radians(ang_))),int(7-6*np.sin(np.radians(ang_)))),(int(7+6*np.cos(np.radians(ang_))),int(7+6*np.sin(np.radians(ang_)))),1.); k/=k.sum(); l=cv2.filter2D(g1,-1,k); gr+=np.abs(l)/l.std()
gr=(gr-gr.mean())/gr.std(); arm=base*(1+noise*np.array([1.1,1.,.8])+.018*gr[...,None]); 
for _ in range(60):   # a few freckles and little marks
    i=rg.integers(len(X)); 
    if al_[i]>.9: continue
    cv2.circle(arm,(int(H[1][i]),int(H[0][i])),int(rg.integers(1,4)),tuple((tone*rg.uniform(.62,.8)).tolist()),-1,cv2.LINE_AA)
arm=G(arm.astype('f4'),.6); col=col*(1-fo)+arm*fo
# hairs: from elbow to hand and towards the little finger's side, thick on the outside, hardly any inside
du,dv=[ext(img(X))]*2; pe=ext(img(X)); gu=cv2.Sobel(pe,cv2.CV_32F,1,0,ksize=5)/128; gv=cv2.Sobel(pe,cv2.CV_32F,0,1,ksize=5)/128; hair=np.zeros((T,T),'f4'); dn=np.clip(np.cos(ang)*.65+.40,0.,1)*ss(-al_,-.985,-.90); pick=rg.choice(len(X),5200,p=dn/dn.sum()); ul=nr(np.cross(n,ua)); lay=np.zeros((T,T),'u1'); roots=[]
for i in pick:
    way=nr(ua*1.+(-t)*(.55+rg.normal()*.25)+rg.normal(size=3)*.22); u_,v_=float(H[1][i]),float(H[0][i]); L_=rg.uniform(.005,.013); pts=[(u_,v_)]; bend=rg.normal(size=3)*.25
    for j in range(5):
        a_,b_=int(np.clip(v_,0,T-1)),int(np.clip(u_,0,T-1)); J2=np.stack([gu[a_,b_],gv[a_,b_]],1); st=np.linalg.lstsq(J2,(way+bend*j/5)*L_/5,rcond=None)[0]; st=st*min(1,8/ (np.linalg.norm(st)+1e-9)); u_+=st[0]; v_+=st[1]; pts.append((u_,v_))
    one=np.zeros((1,1)); cv2.polylines(lay,[(np.array(pts)*16).astype(int)],False,int(rg.uniform(90,215)),1,cv2.LINE_AA,4)
    roots.append((i,*way,L_))
hair=lay.astype('f4')/255*(hit); hf=ss(ext(img(al_*-1)),-1.0,-.9)*0+1; col=col*(1-.62*hair[...,None])+np.array([34,40,58.])*(.62*hair[...,None])
col=ext(np.where(hit[...,None],col,0)); cv2.imwrite('/home/user/adam/man/arm_col.png',col.clip(0,255).astype('u1'))
Lg=np.log(np.maximum(col.mean(2),8)).astype('f4'); hp=np.clip(G(Lg,.7)-G(Lg,5),-.3,.3)*(.75*(1-fo[...,0])+1.1*fo[...,0]); gx=cv2.Sobel(hp,cv2.CV_32F,1,0)/4; gy=cv2.Sobel(hp,cv2.CV_32F,0,1)/4; nn=np.dstack([-gx*1.5,gy*1.5,np.ones_like(gx)]); nn/=np.linalg.norm(nn,axis=2,keepdims=True); cv2.imwrite('/home/user/adam/man/arm_nrm.png',((nn[...,::-1]*.5+.5)*255).astype('u1'))
roots=np.array(roots); np.savez('/home/user/adam/man/arm_uv.npz',q=q,uv=O,P=X[roots[:,0].astype(int)],N=N[roots[:,0].astype(int)],way=roots[:,1:4],L=roots[:,4]); cv2.imwrite('/tmp/vwa/arm.jpg',np.hstack([cv2.imread('/tmp/hu0.jpg'),cv2.imread('/tmp/hu1.jpg'),cv2.resize(col.clip(0,255).astype('u1'),(1024,1024))]))
