# eyes, tie and ponytail that belong to the photographed head (used by bind.py)
import person as W1; import numpy as np,cv2; from scipy.spatial import cKDTree; from scipy.optimize import least_squares
nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); jp=lambda im,q=94:cv2.imencode('.jpg',im.clip(0,255).astype('u1'),[1,q])[1].tobytes()
LID={0:[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382],1:[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]}; R=.0128
def centres(P0,P1,E0):
    o=[]
    for s in(0,1):
        c0,r0=E0[s]; q=np.linalg.norm(P0-c0,axis=1)-r0; k=(np.abs(q)<.0016)&(P0[:,2]>c0[2]+r0*.6); mv=np.median(P1[k]-P0[k],0); o.append(c0+mv+[0,0,r0-R-.0004]); print('eye',s,'ball was',round(r0*1000,1),'moved',mv.round(4))
    o=np.array(o); y=o[:,1].mean(); z=o[:,2].mean(); x=(o[0,0]-o[1,0])/2; return np.array([[x,y,z],[-x,y,z]])
def eyetex(S=512):
    yy,xx=np.mgrid[0:S,0:S]; u=(xx+.5)/S*2-1; v=(yy+.5)/S*2-1; r=np.hypot(u,v)*np.pi/2; th=np.arctan2(v,u); rg=np.random.default_rng(3); mm=np.sin(np.minimum(r,np.pi/2))*R*1000*getattr(W1,'IRISK',1.)
    def ring(n,k): t=np.linspace(0,2*np.pi,n,endpoint=False); a=sum(rg.normal()*np.cos(j*t+rg.uniform(0,6.3))/j**.45 for j in range(3,k)); return np.interp(th%(2*np.pi),np.r_[t,2*np.pi],np.r_[a,a[0]])/3
    scl=np.array(getattr(W1,'SCLERA',[150,160,170.]))-np.array([14,20,6.])*ss(mm,7,11.5)[...,None]
    n=np.zeros((S,S));                                  # a few thin veins from the corners
    for _ in range(26):
        t=rg.choice([0,np.pi])+rg.normal()*.55; q=1.45; pts=[]
        for _ in range(60): pts.append((q*np.cos(t),q*np.sin(t))); q-=.011; t+=rg.normal()*.02
        pts=np.array(pts)/(np.pi/2); cv2.polylines(n,[((pts+1)/2*S*8).astype(int)],False,rg.uniform(.3,.9),1,cv2.LINE_AA,3)
    n=cv2.GaussianBlur(n,(0,0),.8)[...,None]; scl=scl*(1-n*.5)+np.array([70,70,170.])*n*.5
    f=ring(720,150); g=ring(720,40); iris=np.array([15,25,40.])*(1+.32*f[...,None]*ss(mm,2,3)[...,None]+.12*g[...,None]); iris+=np.array([5,12,21.])*(ss(mm,1.9,2.7)*(1-ss(mm,2.7,4.4)))[...,None]*(1+.35*f[...,None]); iris*=(1-.72*ss(mm+.12*g,4.9,6.05))[...,None]
    iris*=W1.IRIS*np.array(W1.IRIS_RGB)   # out of doors a dark brown iris mirrors more sky than it shows brown: from two metres it was grey
    k=ss(mm+.05*g,5.75,6.4)[...,None]; im=iris*(1-k)+scl*k; pu=ss(mm+.04*f,1.5,1.8)[...,None]; im=im*pu+np.array([6,6,7.])*(1-pu)
    ls=getattr(W1,'LIDSHADE',None); im*=(1-(.45*ss(-v*np.pi/2*R*1000,1.8,5.2) if ls is None else ls*ss(-v*np.pi/2*R*1000,.4,4.8)))[...,None]*(1 if ls is None else (1-.28*ss(np.abs(u)*np.pi/2*R*1000,6.5,11.5))[...,None])    # the upper lid's shade, and the corners'
    return jp(im)
def eye(c,b,parts,out=0.):   # out: degrees by which the iris points outward of the line of sight, as in every real eye (about 4); without it a look at somebody near seems crossed
    n=36; m=22; V=[];U=[];F=[]
    for s in(0,1):
        o=len(V); V.append([0,0,1]); U.append([.5,.5])
        for i in range(1,m+1):
            t=i/m*np.pi*.5*1.0
            for j in range(n): p=j/n*2*np.pi; V.append([np.sin(t)*np.cos(p),np.sin(t)*np.sin(p),np.cos(t)]); U.append([.5+.5*t/(np.pi/2)*np.cos(p),.5-.5*t/(np.pi/2)*np.sin(p)])
        for j in range(n): F.append([o,o+1+j,o+1+(j+1)%n])
        for i in range(m-1):
            for j in range(n): x,y=o+1+i*n+j,o+1+i*n+(j+1)%n; F+=[[x,x+n,y],[y,x+n,y+n]]
    V=np.array(V); a=np.arccos(V[:,2].clip(-1,1)); rot=np.array([(lambda t:[[np.cos(t),0,np.sin(t)],[0,1,0],[-np.sin(t),0,np.cos(t)]])(np.radians(out)*(1 if c[z][0]>0 else -1)) for z in(0,1)]); bul=.0003*(1-ss(a,.18,.52)); k=np.repeat([0,1],len(V)//2); N=nr(V+np.c_[V[:,:2]*(ss(a,.05,.3)*(1-ss(a,.3,.55))*getattr(W1,'CORNEA',.25))[:,None],0*a]); turn=lambda A:np.einsum('nij,nj->ni',rot[k],A); N=turn(N); P=c[k]+turn(V*(R+bul)[:,None])
    J=np.zeros((len(P),4),int); W=np.zeros((len(P),4),'f4'); J[:,0]=74+k; W[:,0]=1
    parts.append(dict(V=P,N=N,uv=np.array(U),F=np.array(F),J=J,W=W,name='woman_eyes',rough=getattr(W1,'WET',.09),col=eyetex()))
def pony(back,ix,parts,tie=W1.TIE):
    # the tail as one full lock with loose ends, from her own photograph
    k=1024/660; im=cv2.imread('ph/pics/head_back.png'); c=im[int(262*k):int(420*k),int(255*k):int(412*k)].astype('f4'); lum=c.mean(2); H=512; W_=384; tex=np.zeros((H,512,4),'f4'); Lk=cv2.GaussianBlur((lum<62).astype('f4'),(0,0),1.5)>.5
    for y in range(H):
        r=int(y/H*(len(c)-1)*.93); x=np.where(Lk[r])[0]; cx=c.shape[1]/2; x=x[abs(x-cx)<c.shape[1]*(.12+.40*ss(r/len(c),0,.45))]; a,b=(x.min(),x.max()) if len(x) else (cx-10,cx+10); u=a+(b-a)*(.06+.88*np.arange(W_)/W_); tex[y,:W_,:3]=cv2.remap(c,u.astype('f4').reshape(1,-1),np.full((1,W_),r,'f4'),cv2.INTER_LINEAR)[0]
    m=np.median(tex[:,:W_,:3],0,keepdims=True); tex[:,:W_,:3]=tex[:,:W_,:3]*1.15+[1,3,6]; tex[:,:W_,3]=255; rg=np.random.default_rng(5); yy=np.arange(H)/H
    for _ in range(95):   # loose strands
        x0=rg.uniform(W_+6,505); l=rg.uniform(.55,1.); w=np.cumsum(rg.normal(size=H))*.05; col=tex[rg.integers(100,400),rg.integers(20,W_-20),:3]*rg.uniform(.8,1.3)
        q0=int(H*rg.uniform(0,.22)); pts=np.c_[(x0+(W_+64-x0)*.25*(yy)+w).clip(W_+3,508),np.arange(H)].astype(int)[q0:int(H*l)]; q=np.zeros((H,512),'u1'); cv2.polylines(q,[pts],False,255,2 if rg.random()<.6 else 1); tex[q>0]=[*col,255]
    # the photograph shows a brown lit lock with her jumper at its tip: the strands keep their light and dark, the colour is the hair's own
    hx=cv2.imread('h_col.png'); hx=hx[(hx.mean(2)>14)&(hx.mean(2)<46)]; hc=np.median(hx,0); al=tex[...,3]>0; L_=tex[...,:3].mean(2); md=np.median(L_[:,:W_]); st=cv2.GaussianBlur(rg.normal(size=(H,512)).astype('f4'),(0,0),sigmaX=.9,sigmaY=26); st/=st.std(); lo=cv2.GaussianBlur(L_,(0,0),18); q_=np.log(np.maximum(L_,5)/np.maximum(lo,8)).clip(-.6,.45)*al*(np.arange(512)<W_)+.24*st; tex[...,:3]=hc*np.array([.80,.80,.82])*np.exp(q_)[...,None]
    gx_=cv2.Sobel(q_.astype('f4'),cv2.CV_32F,1,0,ksize=3)/4; tn_=np.dstack([-gx_*1.8,0*gx_,np.ones_like(gx_)]); tn_/=np.linalg.norm(tn_,axis=2,keepdims=True) if 0 else np.linalg.norm(tn_,axis=2)[...,None]
    bgm=tex[...,3:]>0; mean=np.median(tex[:,:W_,:3].reshape(-1,3),0); tex[...,:3]=np.where(bgm,tex[...,:3],mean); png=cv2.imencode('.png',tex.clip(0,255).astype('u1'))[1].tobytes()
    ys=np.array([tie[0]+.004,1.532,1.51,1.48,1.45,1.42,1.39,1.36,1.33]); w=np.array([.0128,.0155,.024,.033,.035,.031,.025,.017,.007]); dp=w*np.array([1,.95,.85,.72,.66,.62,.6,.6,.6]); z=[]
    z0=np.array([tie[1],-.064,-.078,-.086,-.09,-.092,-.093,-.094,-.095])
    for y,zz,q in zip(ys,z0,dp): z.append(min(zz,back(y)-q-.004))
    z=np.array(z); z[0]=tie[1]; from scipy.interpolate import PchipInterpolator as PC; t=np.linspace(0,1,len(ys)); T=np.linspace(0,1,30); f=[PC(t,v)(T) for v in(ys,z,w,dp)]; n=28; V=[];U=[];F=[];N=[];S=[]
    for i in range(30):
        for j in range(n+1):
            p=j/n*2*np.pi; lob=1+.05*np.sin(5*p+3*T[i])+.03*np.sin(9*p-4*T[i]); cp,sp=np.cos(p),np.sin(p); V.append([f[2][i]*cp*lob,f[0][i],f[1][i]+f[3][i]*sp*lob]); u=abs((j/n*2+.5)%2-1); U.append([(.02+.96*u)*W_/512,.01+T[i]*.97]); N.append([cp/f[2][i],0,sp/f[3][i]]); S.append(T[i])
    for i in range(29):
        for j in range(n): a=i*(n+1)+j; F+=[[a,a+1,a+n+1],[a+1,a+n+2,a+n+1]]
    for q in range(46):    # ribbons: over the lock and past its end
        p=rg.uniform(0,2*np.pi); s0=rg.uniform(.02,.5); s1=min(s0+rg.uniform(.45,.7),1.22); wd=rg.uniform(.006,.012); o=len(V); dv=rg.normal()*.25; u0=(W_+4+rg.uniform(0,60))/512; m=9
        for i in range(m):
            s=s0+(s1-s0)*i/(m-1); sc=min(s,1); g=[np.interp(sc,T,v) for v in f]; ex=max(0,s-1)*.22; pp=p+dv*(s-s0); cp,sp=np.cos(pp),np.sin(pp); off=1.03+.10*ss(s,.6,1.2)+(.004/g[2]); pos=np.array([g[2]*cp*off,g[0]-ex,g[1]+g[3]*sp*off]); pos[2]=min(pos[2],back(pos[1])-.003); tn=np.array([-sp,0,cp])
            for e in(-1,1): V.append(pos+tn*wd*e/2); U.append([u0+(e+1)/2*58/512,.01+.98*(s-s0)/(s1-s0)]); N.append([cp,0,sp]); S.append(sc)
        for i in range(m-1): a=o+2*i; F+=[[a,a+1,a+2],[a+1,a+3,a+2]]
    V=np.array(V); N=nr(np.array(N)); S=np.array(S); x=S*3; J=np.zeros((len(V),4),int); W=np.zeros((len(V),4),'f4'); hb=ix['Head']; bones=[hb,76,77,78]; i0=np.minimum(x.astype(int),2); fr=np.minimum(x-i0,1); J[:,0]=np.array(bones)[i0]; J[:,1]=np.array(bones)[i0+1]; W[:,0]=1-fr; W[:,1]=fr
    # the tie
    TV=[];TF=[];TN=[];TU=[]
    for i in range(24):
        for j in range(8):
            p,q=i/24*2*np.pi,j/8*2*np.pi; d=np.array([np.cos(p),0,np.sin(p)]); ax=nr(np.array([0,-1.,-.75])); s1=np.array([1.,0,0]); s2=np.cross(ax,s1); d=s1*np.cos(p)+s2*np.sin(p); TV.append(np.array([0,tie[0]-.002,tie[1]-.006])+d*(.0118+.0032*np.cos(q))+ax*.0055*np.sin(q)); TN.append(d*np.cos(q)+ax*np.sin(q)); TU.append([i/24,j/8]); a=i*8+j; b=((i+1)%24)*8+j; a2=i*8+(j+1)%8; b2=((i+1)%24)*8+(j+1)%8; TF+=[[a,b,a2],[b,b2,a2]]
    TJ=np.zeros((len(TV),4),int); TJ[:,0]=hb; TW=np.zeros((len(TV),4),'f4'); TW[:,0]=1
    parts.append(dict(V=np.array(TV),N=np.array(TN),uv=np.array(TU),F=np.array(TF),J=TJ,W=TW,name='woman_tie',rough=.8,col=jp(np.full((8,8,3),14.)),two=True))
    parts.append(dict(V=V,N=N,uv=np.array(U),F=np.array(F),J=J,W=W,name='woman_hair',rough=.7,col=png,nrm=cv2.imencode('.jpg',((tn_[...,::-1]*.5+.5)*255).clip(0,255).astype('u1'),[1,92])[1].tobytes(),alpha=.5,two=True)); q=np.interp([1/3,2/3,1],T,f[0]),np.interp([1/3,2/3,1],T,f[1]); return np.c_[np.zeros(3),q[0],q[1]]
hairy=lambda L,c:(L<W1.DARK)&~((np.abs(c[:,0])>W1.EAR_X)&(c[:,1]<W1.EAR_TOP))&(c[:,1]>W1.NAPE)&~((c[:,2]>W1.FACE_Z)&(c[:,1]<W1.FACE_TOP))   # which faces of the head carry hair
def fly(V,N,F,FU,parts,hb,n=W1.LOOSE):
    # single hairs that stand off the combed head: along the hairline, over the crown, at the nape
    im=cv2.imread('h_col.png'); S=im.shape[0]; uv=FU.mean(1)%1; L=im[(uv[:,1]*S).astype(int).clip(0,S-1),(uv[:,0]*S).astype(int).clip(0,S-1)].mean(1).astype(float); c=V[F].mean(1); dark=hairy(L,c); t=cKDTree(c); skin=(L>W1.SCALP)&(c[:,1]>1.53); d=cKDTree(c[skin]).query(c)[0]; rg=np.random.default_rng(12); tv=cKDTree(V)
    e=np.where(dark&(d<.009))[0]; r=np.where(dark&(d>=.009))[0]; s=np.r_[rg.choice(e,int(n*.60)),rg.choice(r,n-int(n*.60))]; tie=np.array([0,W1.TIE[0],W1.TIE[1]-.007]); P_=[];N_=[];U_=[];F_=[]; m=7
    def on(p,h): D,i=tv.query(p,k=4); w=1/(D+1e-4); w/=w.sum(); nn=nr((N[i]*w[:,None]).sum(0)); q=(V[i]*w[:,None]).sum(0); return p+nn*(h-((p-q)@nn)),nn
    for j in s:
        p,nn=on(c[j],0.); l=rg.uniform(.02,.06); hmax=rg.uniform(.0012,.0045)*(1.9 if rg.random()<.22 else 1); dr=rg.normal(size=3)*.22; pts=[];ns=[]
        for i in range(m):
            f=i/(m-1); h=hmax*np.sin(np.pi*min(f*.62+.02,1)); q,nn=on(p,h); pts.append(q); ns.append(nn); dd=tie-q; far=np.linalg.norm(dd); dd=nr(dd/far+dr*(1+f)+(np.array([0,0,0]))); dd=nr(dd-nn*(dd@nn)); p=p+dd*l/(m-1)
            if far<.02: break
        k=len(pts)
        if k<4 or skin[t.query(np.array(pts)[2:])[1]].mean()>.34 or (c[j][2]>.06 and np.array(pts)[-1][1]<c[j][1]-.03): continue
        o=len(P_); pts=np.array(pts); tg=nr(np.gradient(pts,axis=0)); ro=rg.uniform(.3,1.2)*rg.choice([-1,1]); wd=rg.uniform(.00030,.00048)
        for i in range(k):
            sd=np.cos(ro)*np.cross(tg[i],ns[i])+np.sin(ro)*ns[i]; w=wd*(1-.75*i/(k-1))
            for g in(-1,1): P_.append(pts[i]+sd*w*g/2); N_.append(ns[i]); U_.append([.30+.001*g,.2+.05*i])
        for i in range(k-1): a=o+2*i; F_+=[[a,a+1,a+2],[a+1,a+3,a+2]]
    # down before the hairline: thin single hairs, each with its own root, length and way, so that hair begins little by little
    dk=c[dark]; dt=cKDTree(dk); dist=dt.query(c)[0]; ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); q=np.where((dist<.013)&(L>W1.DARK)&(c[:,2]>.01)&(c[:,1]>W1.EAR_TOP-.004))[0]; pr=ar[q]*(np.exp(-(dist[q]/.0050)**2)+.14*np.exp(-(dist[q]/.010)**2)); nd=0
    for j in rg.choice(q,W1.DOWN,p=pr/pr.sum()):
        w3=rg.dirichlet([1,1,1]); p,nn=on((V[F[j]]*w3[:,None]).sum(0),0.); to=nr(dk[dt.query(p,k=24)[1]].mean(0)-p); a=np.clip((p[2]-.03)/.05,0,1); go=nr(to*.55+np.array([.55*np.sign(p[0]),.30,-.75])*a+nr(tie-p)*(1-a)+rg.normal(size=3)*.34); l=rg.uniform(.2,1)**1.3*(.024-.95*min(dist[j],.012)); cv=rg.normal(size=3)*.5; pts=[];ns=[]
        for i in range(4): x,nn=on(p,.00008+.0011*(i/3)**1.4*rg.uniform(.6,1.4)); pts.append(x); ns.append(nn); go=nr(go+cv/3); go=nr(go-nn*(go@nn)); p=p+go*l/3
        o=len(P_); pts=np.array(pts); tg=nr(np.gradient(pts,axis=0)); wd=rg.uniform(.00010,.00021); nd+=1
        for i in range(4):
            sd=np.cross(tg[i],ns[i])
            for g in(-1,1): P_.append(pts[i]+sd*wd*(1-.7*i/3)*g/2); N_.append(ns[i]); U_.append([.30+.001*g,.2+.05*i])
        for i in range(3): a=o+2*i; F_+=[[a,a+1,a+2],[a+1,a+3,a+2]]
    print('down at the hairline',nd)
    h=[p for p in parts if p['name']=='woman_hair'][0]; o=len(h['V']); J=np.zeros((len(P_),4),int); J[:,0]=hb; W=np.zeros((len(P_),4),'f4'); W[:,0]=1; h.update(V=np.r_[h['V'],P_],N=np.r_[h['N'],N_],uv=np.r_[h['uv'],U_],F=np.r_[h['F'],np.array(F_)+o],J=np.r_[h['J'],J],W=np.r_[h['W'],W]); print('loose hairs',len(s),'faces',len(F_))
def lashes(body,near,full,mk,c,parts,hb,seed):
    # real single lashes: rooted on the edge of the lid, curved, thin at the end; in a blink the upper ones turn down with the lid. near: body points of the head, full: how a blink moves them
    V=body[near]; r=np.linalg.norm(V-c,axis=1); s=np.sign(c[0]); rg=np.random.default_rng(seed); X=(V[:,0]-c[0])*s; ok=(r<R+.0016)&(V[:,2]>c[2]+.003); P_=[];N_=[];F_=[];M={k:[] for k in mk}; tr=cKDTree(V)
    for up in(1,0):
        k=ok&((full[near][:,1]<-2e-4) if up else (full[near][:,1]>-1e-5)&(V[:,1]<c[1])); xs=np.linspace(-.0118,.0128,27); q=[]
        for x in xs:
            w=np.where(k&(np.abs(X-x)<.0011))[0]
            if len(w): j=w[np.argmin(V[w,1])] if up else w[np.argmax(V[w,1])]; q.append(np.r_[X[j],V[j,1:]])
        q=np.array(q); fy,fz=np.polyfit(q[:,0],q[:,1],4),np.polyfit(q[:,0],q[:,2],4); n=W1.LASH[0] if up else W1.LASH[1]; lo,hi=q[:,0].min()+.0008,q[:,0].max()-.0002
        for x in np.linspace(lo,hi,n)+rg.normal(size=n)*.00012:
            root=np.array([c[0]+s*x,np.polyval(fy,x),np.polyval(fz,x)]); o=nr(root-c); u=(x-lo)/(hi-lo); L=(.0042+.0042*np.sin(np.pi*np.clip(u*.8+.12,0,1)))*(1 if up else .5)*rg.uniform(.78,1.1); fan=np.array([s*(x*36+rg.normal()*.16),0,0]); root=root-o*.0002; wd=.00034 if up else .00021
            def curve(clo):
                a=nr(o*np.array([1,.2,1])+fan*.55+[0,(-.12 if up else -.35)-.45*clo,0]); b=np.array([0,(.62 if up else -.10)-(.55*clo),0]); return [root+a*L*t+b*L*t*t for t in(0,.35,.7,1.)]
            A=np.array(curve(0)); B=np.array(curve(1)) if up else A; tg=nr(np.gradient(A,axis=0)); sd=nr(np.cross(tg,[0,0,1.])+1e-6) if 0 else np.tile(np.array([1.,0,0]),(4,1)); i0=len(P_); jn=near[tr.query(root)[1]]
            for i in range(4):
                for g in((-1,1) if i<3 else (0,)):
                    P_.append(A[i]+sd[i]*g*wd*(1-.28*i)/2); N_.append(nr(o+[0,.4,0]))
                    for kk in mk: M[kk].append(mk[kk][jn]+((B[i]-A[i]) if up and kk==('blink_L' if s>0 else 'blink_R') else 0))
            F_+=[[i0,i0+1,i0+2],[i0+1,i0+3,i0+2],[i0+2,i0+3,i0+4],[i0+3,i0+5,i0+4],[i0+4,i0+5,i0+6]]
    J=np.zeros((len(P_),4),int); J[:,0]=hb; W=np.zeros((len(P_),4),'f4'); W[:,0]=1; return dict(V=np.array(P_),N=np.array(N_),F=np.array(F_),J=J,W=W,M={k:np.array(v) for k,v in M.items()})
def cap(V,N,F,FU,parts,hb,n=W1.LOCKS):
    # combed hair as real layers: flat locks of many fine hairs lying over the painted scalp, from the hairline to the tie, each a little higher or lower; so the outline is hair and not the edge of a shell
    im=cv2.imread('h_col.png'); S=im.shape[0]; uv=FU.mean(1)%1; L=im[(uv[:,1]*S).astype(int).clip(0,S-1),(uv[:,0]*S).astype(int).clip(0,S-1)].mean(1).astype(float); c=V[F].mean(1)
    dark=hairy(L,c); skin=(L>W1.SCALP)&(c[:,1]>1.53); t=cKDTree(c); d=cKDTree(c[skin]).query(c)[0]; tv=cKDTree(V); rg=np.random.default_rng(31); ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1); tie=np.array([0,W1.TIE[0],W1.TIE[1]-.007])
    e=np.where(dark&(d<.007))[0]; r=np.where(dark&(d>=.007))[0]; s=np.r_[rg.choice(e,int(n*.42),p=ar[e]/ar[e].sum()),rg.choice(r,n-int(n*.42),p=ar[r]/ar[r].sum())]; P_=[];N_=[];U_=[];F_=[]; m=9
    def on(p,h): D,i=tv.query(p,k=6); w=1/(D+2e-3); w/=w.sum(); nn=nr((N[i]*w[:,None]).sum(0)); q=(V[i]*w[:,None]).sum(0); return p+nn*(h-((p-q)@nn)),nn
    def flow(q):   # the way the hair is combed: to the tie; in front, where the tie lies right behind the skull, back from the brow and away from the parting
        a=np.clip((q[2]-.03)/.05,0,1); a=a*a*(3-2*a); return nr(nr(tie-q)*(1-a)+nr(np.array([.95*np.tanh((q[0]-px)/.014),.45,-.85]))*a)
    fr=np.where(skin&(np.abs(c[:,0])<.02)&(c[:,2]>.04)&(c[:,1]>1.60))[0]; pk=c[fr[np.argsort(-c[fr,1])[:6]]].mean(0); px=pk[0]; print('top of the parting',pk.round(4)); nk=np.where(np.linalg.norm(c-pk-[0,-.004,.003],axis=1)<.013)[0]; s=np.r_[s,rg.choice(nk,46,p=ar[nk]/ar[nk].sum())]; n_=len(s)-46
    for a_,j in enumerate(s):
        edge=a_<int(n*.42); p=on(c[j],0.)[0]; far0=np.linalg.norm(tie-p); l=min(far0*1.12,rg.uniform(.07,.16)); top=rg.uniform(.0006,.0030); dr=rg.normal(size=3)*.045; pts=[];ns=[]
        for i in range(m):
            f=i/(m-1); q,nn=on(p,.0004+top*np.sin(np.pi*np.clip(f*.9+.05,0,1))**.7); pts.append(q); ns.append(nn); dd=tie-q; far=np.linalg.norm(dd)
            if far<.017: break
            dd=nr(flow(q)+dr*(.5 if q[2]>.04 else 1)); dd=nr(dd-nn*(dd@nn)); p=p+dd*l/(m-1)
        k=len(pts)
        if k<5 or np.array(pts)[:,1].min()<W1.NAPE+.002 or a_<n_ and skin[t.query(np.array(pts)[2:])[1]].mean()>.2 or (c[j][2]>.06 and pts[-1][1]<c[j][1]-.03): continue
        o=len(P_); pts=np.array(pts); tg=nr(np.gradient(pts,axis=0)); near=d[t.query(pts)[1]].min(); wd=rg.uniform(.0055,.0105)*(.6 if near<.010 else 1); col=rg.integers(2,4) if near<.012 else rg.integers(0,4); tilt=rg.normal()*.10
        for i in range(k):
            sd=nr(np.cross(tg[i],ns[i])); sd=sd*np.cos(tilt)+ns[i]*np.sin(tilt); nar=wd*np.clip(np.linalg.norm(tie-pts[i])/.055,.25,1)
            for g in(-1,1): P_.append(pts[i]+sd*nar*g/2); N_.append(nr(ns[i]+sd*g*.18)); U_.append([(col+.5+.46*g)/5,.015+.97*i/(k-1)])
        for i in range(k-1): a=o+2*i; F_+=[[a,a+1,a+2],[a+1,a+3,a+2]]
    # short fine hairs that grow out of the skin before the hair begins: at the nape upwards, at the temples and the forehead backwards; so there is no line where hair starts
    sk=np.where(skin&(d<.0135)&(d>=0)&(c[:,1]>1.50))[0]; dd_=cKDTree(c[dark]).query(c[sk])[0]; dk=c[dark]; di=cKDTree(dk); sk2=np.where((dist:=di.query(c)[0])<.0125)[0]; sk2=sk2[(L[sk2]>W1.DARK)&(c[sk2][:,1]>1.505)&~((np.abs(c[sk2][:,0])>W1.EAR_X)&(c[sk2][:,1]<W1.EAR_TOP)&(np.abs(c[sk2][:,2]-.012)<.035))]
    pr=ar[sk2]*np.exp(-(dist[sk2]/.008)**2)*~((np.abs(c[sk2][:,0])>.050)&(c[sk2][:,1]<1.60)); np_=(c[sk2][:,2]<0)&(c[sk2][:,1]<1.58); print('edge: nape',np_.sum(),'front',(~np_).sum()); pick=np.r_[rg.choice(sk2,170,p=pr*np_/(pr*np_).sum()),rg.choice(sk2,W1.BABY,p=pr*~np_/(pr*~np_).sum())]; nb0=len(F_)
    for j in pick:
        p=on(c[j],0.)[0]; q0=dk[di.query(p,k=12)[1]].mean(0); fa=float(np.clip((p[2]-.02)/.03,0,1)); go=(nr(q0-p)*.55+nr(tie-p)*.6)*(1-fa)+nr(flow(p)+nr(q0-p)*.5)*fa+rg.normal(size=3)*(.22-.15*fa); l=rg.uniform(.013,.032)*(1-.25*fa); pts=[];ns=[]
        for i in range(4):
            q,nn=on(p,.0003+.0007*i/3); pts.append(q); ns.append(nn); g_=nr(go-nn*(go@nn)); p=p+g_*l/3; go=nr(go+.35*flow(p))
        o=len(P_); pts=np.array(pts); tg=nr(np.gradient(pts,axis=0)); wd=rg.uniform(.004,.008)
        for i in range(4):
            sd=nr(np.cross(tg[i],ns[i]))
            for g in(-1,1): P_.append(pts[i]+sd*wd*g/2); N_.append(ns[i]); U_.append([(4+.5+.46*g)/5,.015+.97*i/3])
        for i in range(3): a=o+2*i; F_+=[[a,a+1,a+2],[a+1,a+3,a+2]]
    print('fine hairs at the edge, faces',len(F_)-nb0)
    # the picture on them: four strips of fine hairs, each hair with its own start, end, light and dark
    rg=np.random.default_rng(7); H=1024; Wd=640; hx=im[(im.mean(2)>14)&(im.mean(2)<46)]; hc=np.median(hx,0); al=np.zeros((H,Wd),'f4'); co=np.ones((H,Wd),'f4'); y=np.arange(H)
    for g in range(5):
        for _ in range((70,58,44,28,20)[g]):
            x0=g*128+rg.uniform(7,121); wob=np.cumsum(np.cumsum(rg.normal(size=H)))*rg.uniform(0,.00035); wob-=wob.mean(); x=np.clip(x0+wob+rg.normal()*5*(y/H-.5),g*128+4,g*128+123); a,b=(int(H*rg.beta(1,5)*(.45 if g<2 else .8)),int(H*(1-rg.beta(1,4)*.5))) if g<4 else (lambda u:(int(H*u),int(H*min(1,u+rg.uniform(.35,.8)))))(rg.uniform(0,.55)); q=np.zeros((H,Wd),'u1'); cv2.polylines(q,[np.c_[x*8,y*8].astype(int)[a:b]],False,255,2 if rg.random()<.65 else 1,cv2.LINE_AA,3); q=q.astype('f4')/255; v=np.exp(rg.normal()*.26); co=co*(1-q)+v*q; al=np.maximum(al,q)
    # colour runs on under the clear parts, so no light seam shows when it is far away
    tex=np.dstack([hc[None,None]*np.array([.56,.55,.57])*(co**.8)[...,None],al*255]).clip(0,255).astype('u1')
    J=np.zeros((len(P_),4),int); J[:,0]=hb; W=np.zeros((len(P_),4),'f4'); W[:,0]=1; parts.append(dict(V=np.array(P_),N=np.array(N_),uv=np.array(U_),F=np.array(F_),J=J,W=W,name='woman_hair_cap',rough=.75,col=cv2.imencode('.png',tex)[1].tobytes(),alpha=.4,two=True)); print('locks over the scalp',len(s),'faces',len(F_))
