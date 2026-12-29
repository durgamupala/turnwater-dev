# handtex.py : her hand photographs are the picture of the hands: every point of the hand finds its place in the photo of the back or of the palm -> hand_col.jpg hand_nrm.jpg hand_uv.npz
exec(open('hsk.py').read().split("A=P(V); r=[]")[0]); from scipy.interpolate import RBFInterpolator as RBF; from scipy.ndimage import distance_transform_edt as ed
A=P(V); JN=lambda k:P(J[k])[:2]; ks=['hand_l']+[f'{f}_{n}_l' for f in('thumb','index','middle','ring','pinky') for n in('01','02','03','04_leaf')]; M2=np.array([JN(k) for k in ks]); G=lambda im,s:cv2.GaussianBlur(im,(0,0),s)
fw={f:sum(W[:,bn.index(f'{f}_0{i}_l')] for i in(1,2,3)) for f in('thumb','index','middle','ring','pinky')}; out=[]; uv=np.zeros((len(q),4,2)); fn=np.cross(A[q][:,2]-A[q][:,0],A[q][:,3]-A[q][:,1]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
side0=fn[:,2]>-.12; tone=np.array([94,131,187.])*1.0; H=1024
for s,(ph,back) in enumerate((('hand',True),('palm',False))):
    im=cv2.imread(f'ph/pics/{ph}.png'); L=np.load(f'lm_{ph}.npy')[:,:2].astype(float); f=im.astype(int); bgc=np.median(f[:120].reshape(-1,3),0); m=(f[...,2]-f[...,0]>26)|(np.abs((f-f.mean(2,keepdims=True))-(bgc-bgc.mean())).sum(2)>13); m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,3)))>0
    src=[M2[0]]; dst=[L[0]]
    def edge(p,dv,lim=90):
        i=0
        while i<lim and m[int(np.clip(p[1]+dv[1]*i,0,1023)),int(np.clip(p[0]+dv[0]*i,0,1023))]: i+=1
        return p+dv*(i-1.5)
    for fi,fg in enumerate(('thumb','index','middle','ring','pinky')):
        id_=[1+fi*4+i for i in range(4)]; vv=A[fw[fg]>.55][:,:2]
        for a,b in((1,2),(2,3)):
            m0,m1=M2[id_[a]],M2[id_[b]]; d2=nr(m1-m0); pm=np.array([d2[1],-d2[0]]); l0,l1=L[id_[a]],L[id_[b]]; e2=nr(l1-l0); pl=np.array([-e2[1],e2[0]])   # right-hand side in both (picture y runs down)
            for u in((0,.5,1.) if b==3 else (0,.5) if a>1 else (.35,.7)):
                mp=m0+(m1-m0)*u*(.9 if b==3 else 1); k=vv[np.abs((vv-mp)@d2)<.0035]; w=(k-mp)@pm; w=w[np.abs(w)<.0125]; lp=l0+(l1-l0)*u*(.9 if b==3 else 1); r_,l_=edge(lp,pl,60),edge(lp,-pl,60); bad=max(np.linalg.norm(r_-lp),np.linalg.norm(l_-lp))>46
                if len(w)<4 or bad: src.append(mp); dst.append(lp); continue
                src+= [mp+pm*w.max(),mp+pm*w.min(),mp+pm*(w.max()+w.min())/2]; dst+=[r_,l_,(r_+l_)/2]
            if b==3: src.append(m0+d2*((vv-m0)@d2).max()); c=(dst[-1]); dst.append(edge(c,e2,70))
        if fg!='thumb': src.append(M2[id_[0]]); dst.append(L[id_[0]])
        else: src+=[M2[1],M2[2]]; dst+=[L[1],L[2]]
    # palm edges and wrist
    ax=nr(M2[9]-M2[0]); ex=nr(L[9]-L[0]); pm=np.array([ax[1],-ax[0]]); pl=np.array([-ex[1],ex[0]]); hvv=A[(hw>.3)&g][:,:2]; k0=np.linalg.norm(L[9]-L[0])/np.linalg.norm(M2[9]-M2[0]); fa=nr(np.array([-0.62,.78])) 
    for u in(.35,.7): mp=M2[0]+(M2[9]-M2[0])*u; k=hvv[np.abs((hvv-mp)@ax)<.004]; w=((k-mp)@pm).min(); lp=L[0]+(L[9]-L[0])*u; src.append(mp+pm*w); dst.append(edge(lp,-pl,260))
    k=hvv[np.abs(hvv[:,1])<.006]; wr=np.array([-fa[1],fa[0]]); src+=[np.array([k[:,0].min(),0]),np.array([k[:,0].max(),0])]; e_=[edge(L[0]+fa*25,wr,300),edge(L[0]+fa*25,-wr,300)]; e_.sort(key=lambda p:p[0]); dst+=e_
    for dy in(-.03,-.06): src+=[np.array([k[:,0].min(),dy]),np.array([k[:,0].max(),dy])]; dst+=[e_[0]+fa*-dy*k0,e_[1]+fa*-dy*k0]
    src,dst=np.array(src),np.array(dst); _,ui=np.unique(src.round(4),axis=0,return_index=True); src,dst=src[ui],dst[ui]; cx=dst.mean(0); mp_=RBF(src,dst,kernel='thin_plate_spline',smoothing=1e-7); X=mp_(A[:,:2]*1.)
    sel=side0 if s==0 else ~side0; u=X[q[sel]]
    # never outside the skin of the photo
    inn=cv2.erode(m.astype('u1'),np.ones((7,7)))>0; D,ix=ed(~inn,return_indices=True); ui_=u.round().astype(int).clip(0,1023); u=np.where(inn[ui_[...,1],ui_[...,0]][...,None],u,np.stack([ix[1][ui_[...,1],ui_[...,0]],ix[0][ui_[...,1],ui_[...,0]]],-1)); uv[sel]=(u+[s*1024,0])/[2048,1024]
    fill=im[ix[0],ix[1]].astype('f4'); skin=np.median(im[inn][:],0); r=tone/skin if s==0 else out[0][1]; low=G(fill,60); fl=fill*(np.median(low[inn],0)/low)**.35; out.append((fl*(r if s==0 else (r*.6+.4*tone*1.12/skin)),r)); print(ph,'skin',skin.round(),'x',r.round(2),'points',len(src)); dbg=im.copy(); [cv2.polylines(dbg,[c.astype(int)],True,(0,255,0),1) for c in (uv[sel]*[2048,1024]-[s*1024,0])]; cv2.imwrite(f'/tmp/hu{s}.jpg',dbg)
col=np.hstack([out[0][0],out[1][0]]).clip(0,255); cv2.imwrite('hand_col.png',col.astype('u1')); L_=np.log(np.maximum(col.mean(2),8)).astype('f4'); hp=G(L_,.7)-G(L_,5); hp=np.clip(hp,-.3,.3)*1.7; gx=cv2.Sobel(hp,cv2.CV_32F,1,0)/4; gy=cv2.Sobel(hp,cv2.CV_32F,0,1)/4; n_=np.dstack([-gx*1.6,gy*1.6,np.ones_like(gx)]); n_/=np.linalg.norm(n_,axis=2,keepdims=True); cv2.imwrite('hand_nrm.png',((n_[...,::-1]*.5+.5)*255).astype('u1'))
uv[...,1]=1-uv[...,1]; np.savez('hand_uv.npz',q=q,uv=uv); cv2.imwrite('/tmp/c.jpg',np.hstack([cv2.imread('/tmp/hu0.jpg'),cv2.imread('/tmp/hu1.jpg')]))
