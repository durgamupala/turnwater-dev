# skintex.py : skin pictures for bare arms, shoulders and legs: colours of a photographed body (MakeHuman, CC0) in the tone of her own face and hands, with pores, fine lines, redder joints and faint veins laid on by place on the body
import numpy as np,cv2,xatlas; from scipy.spatial import cKDTree
S=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
SKIN='/home/user/dl/sys/x/skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png'
def lowsample(img,uv): h,w=img.shape[:2]; return cv2.remap(img,((uv[:,0]%1)*w).astype('f4')[None],((1-uv[:,1])%1*h).astype('f4')[None] if False else ((uv[:,1])%1*h).astype('f4')[None],1)[0]
def noise(P,scale,seed):   # soft noise in space
    r=np.random.default_rng(seed); o=np.zeros(len(P))
    for i in range(14): k=r.normal(size=3); k*=2*np.pi/scale*r.uniform(.6,1.4)/np.linalg.norm(k); o+=np.sin(P@k+r.uniform(0,6.28))
    return o/np.sqrt(7)
def skinpic(X,F,nw,hcol,hd,hn,J,d,Z,dim):
    V=X[:,:3].astype('f4'); u,iv=np.unique(F,return_inverse=True); at=xatlas.Atlas(); at.add_mesh(V[u],iv.reshape(-1,3).astype('u4'),X[u,3:6].astype('f4')); co=xatlas.ChartOptions(); co.max_cost=8.; co.normal_deviation_weight=.6; co.normal_seam_weight=0.; po=xatlas.PackOptions(); po.padding=6; po.resolution=Z; po.bilinear=True; at.generate(co,po); vm,f2,uv=at[0]; vm=u[vm]; f2=f2.astype(int); print('skin charts',at.chart_count,'filled',round(float(at.utilization),2))
    # where each texel lies on the body
    px=uv*Z; own=np.full((Z,Z),-1,'i4'); 
    tri=(px[f2]*256).round().astype('i4')
    lay=np.zeros((Z,Z,3),'u1')
    for i,t in enumerate(tri): cv2.fillConvexPoly(lay,t,(int((i+1)&255),int(((i+1)>>8)&255),int(((i+1)>>16)&255)),lineType=8,shift=8)
    own=lay[...,0].astype(int)+(lay[...,1].astype(int)<<8)+(lay[...,2].astype(int)<<16)-1; yy,xx=np.where(own>=0); ti=own[yy,xx]; a,b,c=[px[f2[ti,k]] for k in range(3)]; p=np.c_[xx+.5,yy+.5]; v0,v1,v2=b-a,c-a,p-a; dn=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1]; dn=np.where(np.abs(dn)<1e-9,1e-9,dn); B1=(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1])/dn; B2=(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1])/dn; B=np.c_[1-B1-B2,B1,B2].clip(-.3,1.3); g=vm[f2[ti]]; P=(V[g]*B[...,None]).sum(1).astype(float); print('texels',len(P),'mm each',round(1000*np.sqrt(np.linalg.norm(np.cross(V[vm[f2[:,1]]]-V[vm[f2[:,0]]],V[vm[f2[:,2]]]-V[vm[f2[:,0]]]),axis=1).sum()/2/len(P)),2))
    # the photographed body colour at the same place
    q=d['body|Q']; ok=(d['body|grp|body'][q]>.5).all(1); q=q[ok]; quv=d['body|uv0'][ok] if 'body|uv0' in d else np.load('ex.npz')['body|uv'][ok]; bv=np.load('ex.npz')['body|V']; n=5; g_=(np.arange(n)+.5)/n; pts=[];uvs=[]
    for s in g_:
        for t in g_: w=np.array([(1-s)*(1-t),s*(1-t),s*t,(1-s)*t]); pts.append((bv[q]*w[:,None]).sum(1)); uvs.append((quv*w[:,None]).sum(1))
    pts=np.concatenate(pts); uvs=np.concatenate(uvs); im=cv2.imread(SKIN); k=cKDTree(pts); _,I=k.query(P,k=1,workers=-1); us=uvs[I]; h=im.shape[0]
    c=cv2.remap(im,(us[:,0]*h-.5).astype('f4').reshape(-1,1)[:32000*0+len(us)].reshape(1,-1)[:, :1] if False else np.zeros((1,1),'f4'),np.zeros((1,1),'f4'),1) if False else im[np.clip(((1-us[:,1])*h).astype(int),0,h-1),np.clip((us[:,0]*h).astype(int),0,h-1)]
    pic=np.zeros((Z,Z,3),'f4'); m=np.zeros((Z,Z),'f4'); pic[yy,xx]=c; m[yy,xx]=1; G=lambda a,s:cv2.GaussianBlur(a,(0,0),s); fine=G(pic,.9)/np.maximum(G(m,.9),1e-3)[...,None]; det=None
    r0=np.random.default_rng(1); si=r0.choice(len(P),40000,replace=False); sp0=P[si]; sc=c[si].astype(float); k2=cKDTree(sp0); w0=k2.query(sp0,k=220,workers=-1)[1]; sb=np.median(sc[w0],1); w0=k2.query(sp0,k=80,workers=-1)[1]; sb=sb[w0].mean(1); D,i=k2.query(P,k=5,workers=-1); w=1/(D+.001); w/=w.sum(1,keepdims=True); big=(sb[i]*w[...,None]).sum(1); det=np.clip(fine[yy,xx]/np.maximum(big,1),.80,1.15)
    # her own tone: hands at the wrist, neck at the collar line
    def tone(pt,img,sel): f=pt['F'][sel]; t=pt['uv'][f].mean(1); H,W=img.shape[:2]; return np.median(img[np.clip((t[:,1]*H).astype(int),0,H-1),np.clip((t[:,0]*W).astype(int),0,W-1)],0)
    hc=hn['V'][hn['F']].mean(1); dw=np.minimum(*[np.linalg.norm(hc-w,axis=1) for w in J['wr']]); himg=cv2.imread('/tmp/hand_w.png'); tw=tone(hn,himg,dw<.045).astype(float); nc=hd['V'][hd['F']].mean(1); az=np.arctan2(nc[:,0],nc[:,2]); r=(nc[:,1]<J['yc']+.018)&(np.hypot(nc[:,0],nc[:,2])<.12); A=np.linspace(-np.pi,np.pi,17); tn=np.array([tone(hd,hcol,r&(np.abs((az-a0+np.pi)%(2*np.pi)-np.pi)<.35)) if (r&(np.abs((az-a0+np.pi)%(2*np.pi)-np.pi)<.35)).any() else [np.nan]*3 for a0 in A]); tn=np.where(np.isnan(tn),np.nanmedian(tn,0),tn); ro=tn/np.median(tn,0); sat=(tn[:,2]/tn[:,1])/np.median(tn[:,2]/tn[:,1]); print('sat',sat.round(2)); bad=(sat>1.06)|(tn.sum(1)<.8*np.median(tn.sum(1))); tn[bad]=np.stack([np.interp(A[bad],A[~bad],tn[~bad][:,k]) for k in range(3)],1); print('tone wrist BGR',tw.round(),'neck',np.median(tn,0).round(),'front',tn[8].round(),'back',tn[0].round())
    az=np.arctan2(P[:,0],P[:,2]); TN=np.stack([np.interp(az,A,tn[:,k]) for k in range(3)],1); mid=(tw*.55+np.median(tn[5:12],0)*.45); wn=S(P[:,1],1.36,1.462)*(np.abs(P[:,0])<.14); dwr=np.minimum(*[np.linalg.norm(P-w,axis=1) for w in J['wr']]); ww=1-S(dwr,.03,.16); T=mid+(TN-mid)*wn[:,None]; T=T+(tw-T)*ww[:,None]
    # the last hand's breadth of the arm takes the colour the hand has right there, round the wrist
    hP=[];hC=[]
    for w_ in J['wr']: q_=np.where(np.linalg.norm(hc-w_,axis=1)<.050)[0]; q_=q_[np.argsort(np.linalg.norm(hc[q_]-w_,axis=1))]; hP.append(hc[q_]); u_=hn['uv'][hn['F'][q_]].mean(1); bl_=cv2.GaussianBlur(himg,(0,0),9); hC.append(bl_[np.clip((u_[:,1]*himg.shape[0]).astype(int),0,himg.shape[0]-1),np.clip((u_[:,0]*himg.shape[1]).astype(int),0,himg.shape[1]-1)].astype(float))
    hP=np.concatenate(hP); hC=np.concatenate(hC); nq=np.where(dwr<.10)[0]; D,i=cKDTree(hP).query(P[nq],k=12); w=1/(D+.003)**2; w/=w.sum(1,keepdims=True); ck=(hC[i]*w[...,None]).sum(1); f_=1-S(D[:,0],.002,.065); T[nq]=T[nq]*(1-f_[:,None])+ck*f_[:,None]
    yj=J['yc']-.013*np.cos(az); q_=np.where((np.abs(nc[:,1]-J['yc'])<.035)&(np.hypot(nc[:,0],nc[:,2])<.12)&(nc[:,1]>J['yc']-.016))[0]; hb=cv2.GaussianBlur(dim(hcol) if False else hcol,(0,0),9); u_=hd['uv'][hd['F'][q_]].mean(1); cc=hb[np.clip((u_[:,1]*hb.shape[0]).astype(int),0,hb.shape[0]-1),np.clip((u_[:,0]*hb.shape[1]).astype(int),0,hb.shape[1]-1)].astype(float); gd=np.abs(cc.sum(1)/np.median(cc.sum(1))-1)<.45; q_=q_[gd]; cc=cc[gd]
    nq=np.where((P[:,1]>J['yc']-.075)&(np.hypot(P[:,0],P[:,2])<.13))[0]; D,i=cKDTree(nc[q_]).query(P[nq],k=16); w=1/(D+.004)**2; w/=w.sum(1,keepdims=True); f_=1-S(yj[nq]-P[nq,1],.0,.050); T[nq]=T[nq]*(1-f_[:,None])+(cc[i]*w[...,None]).sum(1)*f_[:,None]; calm=1-.75*(1-S(yj-P[:,1],.0,.035))*(P[:,1]>1.40)*(np.abs(P[:,0])<.12)
    leg=1-S(P[:,1],.5,.8)*1.; T=T*(1+leg[:,None]*np.array([.03,.02,.0]))
    # blood and use: elbows and knees redder and darker, shins paler, blotches, faint veins inside the forearm
    red=np.zeros(len(P))
    for e_ in J['el']: red+=.9*np.exp(-(np.linalg.norm(P-e_-[0,0,-.035],axis=1)/.030)**2)
    for e_ in J['kn']: red+=.8*np.exp(-(np.linalg.norm((P-e_-[0,-.005,.045])*[1,.8,1],axis=1)/.040)**2)
    bl=.5*noise(P,.045,1)+.35*noise(P,.018,2)+.2*noise(P,.008,3); mid_=.6*noise(P,.0055,21)+.5*noise(P,.0030,22)+.4*noise(P,.0095,23); mix=1+bl[:,None]*np.array([.044,.036,.014])+mid_[:,None]*np.array([.032,.027,.013])+red[:,None]*np.array([-.10,-.085,-.015])*(1+.35*noise(P,.012,5))[:,None]
    r_=np.random.default_rng(3); fk=P[r_.choice(len(P),520)]; D,i=cKDTree(fk).query(P,workers=-1); fs=r_.uniform(.0004,.0011,520)[i]; fr=(1-S(D,fs*.5,fs*1.3))*r_.uniform(.05,.30,520)[i]; mix*=1-fr[:,None]*np.array([1.,.75,.4])
    # pores and the fine net of lines
    sp=.00085; ns=int(len(P)*(np.linalg.norm(np.cross(V[vm[f2[:,1]]]-V[vm[f2[:,0]]],V[vm[f2[:,2]]]-V[vm[f2[:,0]]]),axis=1).sum()/2/len(P))/sp**2/.75); C=P[r_.choice(len(P),min(ns,len(P)),replace=False)]; D,_=cKDTree(C).query(P,k=2,workers=-1); cell=S(D[:,1]-D[:,0],0,.00035); H_=np.zeros((Z,Z),'f4'); H_[yy,xx]=cell*.000075+noise(P,.004,7)*.000035+noise(P,.0017,8)*.000022
    # wrinkled skin over the point of the elbow and over the kneecap: fine lines across
    for e_,off,sz,dr in [(e,[0,0,-.035],.024,'el') for e in J['el']]+[(e,[0,.012,.045],.030,'kn') for e in J['kn']]:
        w=np.exp(-(np.linalg.norm(P-e_-off,axis=1)/sz)**2); w=np.where(w>.02,w,0); t_=P[:,1]/.0032+1.1*noise(P,.014,11)+.4*noise(P,.004,12); ln=np.abs((t_%1)-.5)*2; H_[yy,xx]+=(w*S(ln,.0,.4)*(.00010 if dr=='el' else .00006)); mix*=1-(w*(1-S(ln,0,.35))*.10)[:,None]
    for e_ in J['kn']:   # two soft creases across the back of the knee
        q=P-e_; b_=np.exp(-(q[:,0]/.030)**2)*(q[:,2]<-.015)
        for dy,am in((.004,1.),(-.013,.55)): ln=np.abs(q[:,1]-dy-.10*q[:,0]-.0022*noise(P,.03,31)); mix*=1-(b_*am*np.exp(-(ln/.0011)**2))[:,None]*np.array([.26,.20,.12]); H_[yy,xx]-=b_*am*np.exp(-(ln/.0013)**2)*.00028
    mix=1+(mix-1)*calm[:,None]; H_[yy,xx]*=np.clip((calm-.25)/.5,0,1)
    mix*=(1-.11*(1-cell)*calm)[:,None]; det=1+(det-1)*(1-S(P[:,1],1.38,1.42)*(np.abs(P[:,0])<.12))[:,None]; dl=det.mean(1,keepdims=True); det=dl+(det-dl)*.5
    col=np.zeros((Z,Z,3),'f4'); col[yy,xx]=T*det*mix; m=np.zeros((Z,Z),'u1'); m[yy,xx]=1
    from scipy.ndimage import distance_transform_edt as ed; i=ed(m==0,return_distances=False,return_indices=True); col=col[i[0],i[1]]; H_=H_[i[0],i[1]]
    mm=np.sqrt(np.linalg.norm(np.cross(V[vm[f2[:,1]]]-V[vm[f2[:,0]]],V[vm[f2[:,2]]]-V[vm[f2[:,0]]]),axis=1).sum()/2/len(P)); H_=G(H_,.6); gx=cv2.Sobel(H_,5,1,0,scale=1/8)/mm; gy=cv2.Sobel(H_,5,0,1,scale=1/8)/mm; N=np.dstack([-gx,gy,np.ones_like(gx)]); N/=np.linalg.norm(N,axis=2,keepdims=True); nrm=((N*.5+.5)*255).clip(0,255).astype('u1')[...,::-1]
    return (vm,f2),uv,dim(col.clip(0,255).astype('u1')),nrm
