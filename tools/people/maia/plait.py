# plait.py : a child's combed hair with a parting and two plaits, as nets whose picture runs with the hair. hair(parts,head V,F,N,eyes,ears,names index)
import numpy as np,cv2; from mathutils.bvhtree import BVHTree
nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def strands(col,H=1024,W=512,seed=7,edge=True,hard=.30,deep=.55):
    """hairs that run down the picture. left fifth: single hairs with air between (for soft edges), the rest full"""
    rg=np.random.default_rng(seed); co=np.ones((H,W),'f4')*.55; al=np.ones((H,W),'f4'); he=np.zeros((H,W),'f4'); y=np.arange(H); a=W//5; al[:,:a]=0
    for i in range(1500):
        x0=rg.uniform(-4,W+4); fr=x0<a
        if fr and rg.random()<.52: continue
        w=np.cumsum(np.cumsum(rg.normal(size=H)))*rg.uniform(0,.0005); w-=np.linspace(w[0],w[-1],H); x=x0+w*.5+rg.normal()*4*(y/H-.5)
        if fr: x=np.clip(x,3,a-3)
        q0,q1=(0,H) if not fr else (int(H*rg.uniform(0,.32)),int(H*rg.uniform(.62,1))); q=np.zeros((H,W),'u1'); cv2.polylines(q,[np.c_[x*8,y*8].astype(int)[q0:q1]],False,255,1 if rg.random()<.75 else 2,cv2.LINE_AA,3); q=q.astype('f4')/255; v=np.exp(rg.normal()*hard); co=co*(1-q)+v*q; he=he*(1-q)+rg.uniform(.3,1)*q
        if fr: al=np.maximum(al,q)
    tex=np.dstack([np.array(col,float)[None,None]*(co**.9)[...,None],al*255]).clip(0,255).astype('u1'); gx=cv2.Sobel(cv2.GaussianBlur(he,(0,0),.8),cv2.CV_32F,1,0)*deep; n=np.dstack([np.ones_like(gx),0*gx,-gx]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    return cv2.imencode('.png',tex)[1].tobytes(),cv2.imencode('.jpg',((n*.5+.5)*255).astype('u1'),[1,92])[1].tobytes()
def gridnet(P,U,flip=False):
    a,b,_=P.shape; I=np.arange(a*b).reshape(a,b); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); q=q[:,::-1] if flip else q; F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; V=P.reshape(-1,3); n=np.zeros_like(V); f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); [np.add.at(n,F[:,c],f) for c in range(3)]; return V,F,nr(n),U.reshape(-1,2)
def ride_(x,bones):   # which links a place on the plait goes with: three of them, evenly, and each bend lies at its own joint. With the blend half a link beside the joint a bent plait caved in there
    J=np.zeros((len(x),4),int); W=np.zeros((len(x),4),'f4'); x=np.clip(x,0,5.999); k=np.floor(x).astype(int)+1; u=x-(k-.5); w=np.stack([.5*(.5-u)**2,.75-u**2,.5*(.5+u)**2],1); b=np.array(bones)
    for c in range(3): J[:,c]=b[np.clip(k-1+c,0,6)]; W[:,c]=w[:,c]
    return J,W
def hair(parts,V,F,eye,cfg,ix,back,solid,first):
    """V,F: the head's skin; eye: middle between the eyes; back: tree of what the plaits lie on"""
    b=BVHTree.FromPolygons(V.tolist(),F.tolist()); top=V[np.argmax(V[:,1])]; hd=V[V[:,1]>eye[1]-.02]; C=np.array([0,eye[1]+.022,(hd[:,2].min()+hd[:,2].max())/2-.004]); rg=np.random.default_rng(11); crown=top[1]-eye[1]
    def on(d,h):   # the skull in this direction, h above it
        o=np.zeros((len(d),3)); nn=np.zeros((len(d),3))
        for i,u in enumerate(nr(d)):
            p,n,_,dist=b.ray_cast((C+u*.25).tolist(),(-u).tolist(),.25); p=np.array(p) if p else C+u*.075; o[i]=p+u*(h[i] if np.ndim(h) else h)
        return o
    ear=[]; 
    for s in(1,-1):
        if getattr(cfg,'EARS',None) is not None: ear.append(cfg.EARS[0 if s>0 else 1]); continue
        k=(V[:,0]*s>0)&(np.abs(V[:,1]-eye[1])<.045)&(np.abs(V[:,2]-C[2])<.05); e=V[k][np.argsort(-V[k][:,0]*s)[:40]].mean(0); ear.append(e)
    print('middle of the skull',C.round(3),'ears',np.round(ear,3).tolist(),'crown above eyes',crown.round(3)); hz=eye[1]+getattr(cfg,'LINE',crown*.60); roots={}; png,nrmj=strands(cfg.HAIR); pngp,nrmp=strands([x*.6 for x in cfg.HAIR],seed=9,hard=.45,deep=1.1)
    H_,T_=56,40; LIFT=lambda x:.0026*ss(x,.25,.45)*(1-ss(x,.88,1))   # over the crown the skull is rounder than the net
    for s,sd,e in((1,'l',ear[0]),(-1,'r',ear[1])):
        P=cfg.PLAITS[sd]; root=nr(np.array([s*.055,eye[1]-.028,C[2]-.036])-C); eD=nr(e-C)
        # the parting: from the forehead over the crown down to the nape, a little crooked
        a=np.linspace(0,1,H_); ph0=np.arctan2(hz-C[1],.075); ph=ph0+(np.pi+.80-ph0)*a; wob=.0035*np.sin(5*a+1)+.0018*np.sin(13*a+2); start=np.stack([wob/.08+s*.009,np.sin(ph),np.cos(ph)],1); G=np.zeros((H_,T_,3)); Hh=np.zeros((H_,T_)); t=np.linspace(0,1,T_)
        up_=e[1]+.027; temple=nr(np.array([s*.070,up_+.006,e[2]+.022])-C); over=nr(np.array([s*.077,up_+.006,e[2]-.008])-C)
        for i in range(H_):
            p0=nr(start[i]); om=np.arccos(np.clip(p0@root,-1,1)); g=(np.sin((1-t)*om)[:,None]*p0+np.sin(t*om)[:,None]*root)/np.sin(om); w=(1-ss(a[i],0,.34))   # the front hairs go round by the temple and over the ear
            fr=np.stack([np.interp(t,[0,.36,.66,1],[p0[j],temple[j],over[j],root[j]]) for j in range(3)],1)
            for _ in range(8): fr[1:-1]=.5*fr[1:-1]+.25*(fr[:-2]+fr[2:])
            g=nr(g*(1-w)+nr(fr)*w)
            for _ in range(3):   # the ear stays free
                d_=g@eD; far=np.cos(.34); k=(d_>far)&(t<.93); away=nr(g-eD*d_[:,None]+np.array([0,.05,-.02])); g[k]=nr(eD*np.cos(.34)+away[k]*np.sin(.34)); g[1:-1]=nr(.5*g[1:-1]+.25*(g[:-2]+g[2:]))
            h=.0012+LIFT(a[i])+(.0075-LIFT(a[i]))*ss(t,0,.35)*(1-.35*ss(t,.75,1))*(.35+.65*ss(a[i],0,.10)); h=h*(1+.10*np.sin(a[i]*60+3*t)); G[i]=on(g,h); Hh[i]=h
        for _ in range(3): G[1:-1,1:-1]=.6*G[1:-1,1:-1]+.1*(G[:-2,1:-1]+G[2:,1:-1]+G[1:-1,:-2]+G[1:-1,2:])
        for i in range(H_):   # smoothing must not draw the hair into the skull
            l_=on(nr(G[i]-C),np.maximum(Hh[i],.0022+LIFT(a[i]))*.9); k=(np.linalg.norm(G[i]-C,axis=1)<np.linalg.norm(l_-C,axis=1))&(np.arange(T_)>0); G[i][k]=l_[k]
        PT_=getattr(cfg,'PAINTED',False)
        if s==1 and not PT_:   # the scalp in the parting, a thin pale line
            ls=nr(np.stack([wob/.08,np.sin(ph),np.cos(ph)],1)); ls=nr(np.stack([np.interp(np.linspace(0,1,220),a,ls[:,j]) for j in range(3)],1)); wv=.0115+.004*np.sin(np.arange(220)*.9)*np.sin(np.arange(220)*.23); wv[-60:]*=np.linspace(1,.5,60); wv[:14]*=np.linspace(.1,1,14); E0=on(nr(ls+np.c_[wv,wv*0,wv*0]),np.array([.0011+LIFT(x) for x in np.linspace(0,1,220)])); E1=on(nr(ls-np.c_[wv,wv*0,wv*0]),np.array([.0011+LIFT(x) for x in np.linspace(0,1,220)])); Vs=np.stack([E0,E1],1).reshape(-1,3); Ns=np.repeat(nr((E0+E1)/2-C),2,0); q_=np.arange(219)*2; Fs=np.r_[np.c_[q_,q_+1,q_+2],np.c_[q_+1,q_+3,q_+2]]; sc=np.clip(np.random.default_rng(4).normal(0,9,(256,16,1))+np.array([92,120,158]),0,255).astype('u1')
            parts.append(dict(V=Vs,N=Ns,uv=np.c_[np.tile([0.,1.],220),np.repeat(np.linspace(0,1,220),2)],F=Fs,bone='Head',name='maia_hair_parting',rough=.7,col=cv2.imencode('.jpg',sc)[1].tobytes(),two=True))
        tie=G[:,-1].mean(0); roots[sd]=tie; ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G[:,T_//2],axis=0),axis=1))]; U=np.zeros((H_,T_,2)); U[...,0]=(.21+ar/.10)[:,None]; U[...,1]=t[None]*1.0; 
        v,f,n,u=gridnet(G,U,s<0); bad=(n*(v-C)).sum()<0; f=f[:,::-1] if bad else f; n=-n if bad else n; print('cap turned',bad); PT_ or parts.append(dict(V=v,N=n,uv=u,F=f,bone='Head',name='maia_hair_cap_'+sd,rough=.62,col=png,nrm=nrmj,two=True))
        # loose layers over it: flat locks of single hairs, and short ones that grow out in front of the line where the hair begins
        PV=[];PN=[];PU=[];PF=[]
        for j in range(420):
            i0=rg.beta(.6,1.1)*(H_-1.01) if j>150 else rg.uniform(0,3.5); t0=rg.uniform(0,.45) if j>150 else rg.uniform(0,.55); L=rg.uniform(.25,.6); m=8; tt=np.linspace(t0,min(t0+L,.99),m)*(T_-1); ii=np.clip(i0+np.linspace(0,1,m)*rg.normal()*1.2,0,H_-1.01); a0=ii.astype(int); b0=np.minimum(tt.astype(int),T_-2); fa=(ii-a0)[:,None]; fb=(tt-b0)[:,None]; at=lambda A:(A[a0,b0]*(1-fa)+A[a0+1,b0]*fa)*(1-fb)+(A[a0,b0+1]*(1-fa)+A[a0+1,b0+1]*fa)*fb
            nn=nr(at(n.reshape(H_,T_,3))); nn=nn*np.sign((nn*(at(G)-C)).sum(1))[:,None]; c=at(G)+nn*(.0016+rg.uniform(.0003,.0020)*np.sin(np.pi*np.linspace(.05,.95,m)))[:,None]; sdv=nr(np.cross(np.gradient(c,axis=0),nn)); wd=rg.uniform(.004,.008)
            if j<=150: c=c+np.array([0,0,1.])*rg.uniform(0,.004)*0-sdv*0
            o=len(PV); u0=rg.uniform(.005,.19-.05)
            for k in range(m):
                for g_ in(0,1): PV.append(c[k]+sdv[k]*wd*(g_-.5)*(1-.5*k/m)); PN.append(nn[k]); PU.append([u0+.05*g_,k/(m-1)])
            for k in range(m-1): q=o+2*k; PF+=[[q,q+1,q+2],[q+1,q+3,q+2]]
        # baby hairs
        # The line where the hair begins is no edge: single hairs grow out of the forehead back and then turn into the way of the combed hair
        for j in range(1100):
            x_=min(rg.beta(.8,1.25)*T_*.66,T_*.62); k=int(x_); fk=x_-k; row=lambda i,z:(lambda z0:G[i,z0]*(1-(z-z0))+G[i,z0+1]*(z-z0))(int(min(z,T_-2.01))); p=row(0,x_); f_=nr(p-row(3,x_)); un=nr(p-C); lead=rg.uniform(-.003,.0055)+.0035*np.exp(-(x_/2.2)**2); st=p+f_*lead; m=6; q1=row(int(rg.integers(1,4)),min(x_+rg.uniform(1.2,3.5),T_-2.1)); al=nr(q1-row(1,x_)); d0=nr(-f_*rg.uniform(.5,1.1)+al*rg.uniform(.35,1.)+rg.normal(size=3)*.10); L=rg.uniform(.012,.030); tt=np.linspace(0,1,m); c=np.array([st]); 
            pts=[st]
            for z in range(m-1): dd=nr(d0*(1-z/(m-1))+al*(.35+1.2*z/(m-1))); pts.append(pts[-1]+dd*L/(m-1))
            c=np.array([on([p_-C],.0004+.0034*ss(z,0,.8)+rg.uniform(0,.0004))[0] for p_,z in zip(pts,tt)]); sdv=nr(np.cross(np.gradient(c,axis=0),un)); o=len(PV); u0=rg.uniform(.005,.16); wd=rg.uniform(.0016,.0036)
            for x in range(m):
                for g_ in(0,1): PV.append(c[x]+sdv[x]*wd*(g_-.5)); PN.append(un); PU.append([u0+.03*g_,.45+.5*x/(m-1)])
            for x in range(m-1): qq=o+2*x; PF+=[[qq,qq+1,qq+2],[qq+1,qq+3,qq+2]]
        if not PT_: parts.append(dict(V=np.array(PV),N=np.array(PN),uv=np.array(PU),F=np.array(PF),bone='Head',name='maia_hair_loose_'+sd,rough=.62,col=png,nrm=nrmj,two=True,alpha=.42))
        if PT_:   # a few single hairs stand off the combed head, as on every head
            FV=[];FN=[];FF=[]
            for j in range(150):
                i=rg.uniform(1,H_-8); t0=rg.uniform(.02,.62); L=rg.uniform(.10,.34); m=9; tt=np.linspace(t0,min(t0+L,.97),m)*(T_-1); ii=np.clip(i+np.linspace(0,1,m)*rg.normal()*2.5,0,H_-1.01); a0=ii.astype(int); b0=np.minimum(tt.astype(int),T_-2); fa=(ii-a0)[:,None]; fb=(tt-b0)[:,None]; c=(G[a0,b0]*(1-fa)+G[a0+1,b0]*fa)*(1-fb)+(G[a0,b0+1]*(1-fa)+G[a0+1,b0+1]*fa)*fb
                q=np.linspace(0,1,m); hh=rg.gamma(1.6,.0011)*(np.sin(np.pi*np.minimum(q*.95+.02,1)) if rg.random()<.75 else q**1.5*1.6); u=nr(c-C); r0=np.linalg.norm(on(c-C,0)-C,axis=1)
                if np.abs(np.diff(r0,2)).max()>.0035 or (nr(c-C)@eD).max()>np.cos(.42): continue   # not over the ear
                c=on(c-C,0)+u*(.0006+hh)[:,None]; sdv=nr(np.cross(np.gradient(c,axis=0),u)); o=len(FV)
                for x in range(m):
                    for g_ in(-1,1): FV.append(c[x]+sdv[x]*g_*.00008*(1-.6*q[x])); FN.append(u[x])
                for x in range(m-1): k=o+2*x; FF+=[[k,k+1,k+2],[k+1,k+3,k+2]]
            parts.append(dict(V=np.array(FV),N=np.array(FN),uv=np.zeros((len(FV),2)),F=np.array(FF),bone='Head',name='maia_fly_'+sd,rough=.8,col=cv2.imencode('.jpg',np.full((8,8,3),(26,24,25),'u1'))[1].tobytes(),two=True))
        # the plait: down beside the neck, over the front of the shoulder, onto the chest. It lies on what is under it
        n_=170; Lp=P['long']; w0=P['wide']; ks=[tie+(nr(C-tie)*.013+[0,.004,0] if PT_ else 0),tie+[s*.005,-.026,.002],np.array([s*.060,tie[1]-.070,C[2]-.012]),np.array([s*.070,tie[1]-.115,C[2]+.022]),np.array([s*.068,tie[1]-Lp,C[2]+.066])]; from scipy.interpolate import CubicSpline; ks=np.array(ks); sp=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ks,axis=0),axis=1))]; pc=CubicSpline(sp,ks)(np.linspace(0,sp[-1],n_)); 
        if PT_:   # made straight: every bend it then takes in the game is a real one, and it bends evenly. Made lying on her it had four bends already, and new ones on top broke the strands
            p0_=ks[0]; p1_=np.array([s*.078,tie[1]-Lp*.96,tie[2]+.55*Lp]); pc=p0_+(p1_-p0_)*np.linspace(0,1,n_)[:,None]
        for _ in range(0 if PT_ else 60):   # a string that hangs, and lies on jumper and pinafore
            pc[1:-1]=.5*pc[1:-1]+.25*(pc[:-2]+pc[2:])
            for i in range(6,n_):
                q,nq,_,ds=solid.find_nearest(pc[i].tolist()); q,nq=np.array(q),np.array(nq); h=(pc[i]-q)@nq; tk=w0*(.95 if i>25 else .95*i/25)+.002
                if abs(h)<.06: pc[i]+=nq*(np.clip(tk-h,0,.02) if i<60 else (tk-h)*(.6 if h>tk else 1))
        sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pc,axis=0),axis=1))]; pc=np.stack([np.interp(np.linspace(0,sl[-1],n_),sl,pc[:,j]) for j in range(3)],1); tg=nr(np.gradient(pc,axis=0)); out=np.array([nr(p-np.array([0,p[1],C[2]-.01])) for p in pc]); out=nr(out-tg*(out*tg).sum(1)[:,None]); 
        for _ in range(12): out[1:-1]=nr(.5*out[1:-1]+.25*(out[:-2]+out[2:]))
        sd_=np.cross(tg,out); f_=np.linspace(0,1,n_); wd=w0*(.55+.55*ss(f_,.0,.13)-.42*ss(f_,.35,1)); phi=2*np.pi*np.cumsum(1/(wd*3.3*2))*sl[-1]/n_/1.0; phi=phi*1.0; nb=16; PV=[];PN=[];PU=[];PF=[];PT=[];PAO=[]
        tz=int(n_*.90)
        for k in range(3):
            a_=phi[:tz]+2*np.pi*k/3; cx=np.sin(a_)*wd[:tz]*.60; cz=np.sin(2*a_)*wd[:tz]*.33; c=pc[:tz]+sd_[:tz]*cx[:,None]+out[:tz]*cz[:,None]; tt=nr(np.gradient(c,axis=0)); e1=nr(np.cross(tt,out[:tz])); e2=np.cross(e1,tt); plump=1+.10*np.cos(2*a_); ra=wd[:tz]*.66*plump; rb=wd[:tz]*.50; g_=np.arange(nb+1)/nb*2*np.pi; P3=c[:,None]+e1[:,None]*(np.cos(g_)[None,:,None]*ra[:,None,None])+e2[:,None]*(np.sin(g_)[None,:,None]*rb[:,None,None]); le=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]
            U=np.zeros((tz,nb+1,2)); U[...,0]=.22+k*.13+.5*np.abs(((np.arange(nb+1)/nb*2)%2)-1)[None]; U[...,1]=(le/.16)[:,None]; v,f,n,u=gridnet(P3,U); n=n if (n*(v-np.repeat(c,nb+1,0))).sum()>0 else -n; f=f if (np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])*n[f[:,0]]).sum()>0 else f[:,::-1]; o=len(PV); PV+=v.tolist(); PN+=n.tolist(); PU+=u.tolist(); PF+=(f+o).tolist(); PT+=np.repeat(f_[:tz],nb+1).tolist()
            # where a strand goes in under the next one it is dark, and only its crest catches the light
            j_=np.repeat(np.arange(tz),nb+1); r_v=v-pc[j_]; e_x=np.abs((r_v*sd_[j_]).sum(1))/wd[j_]; e_z=np.abs((r_v*out[j_]).sum(1))/wd[j_]; hull=np.sqrt((e_x/1.24)**2+(e_z/.80)**2); PAO+=(.16+.84*ss(hull,.62,1.0)).tolist()
        # hairs that have worked loose, and the brush under the string
        NL=0 if PT_ else 150
        for j in range(NL+80):
            br=j>=NL; i0=rg.integers(4,tz-12) if not br else tz-3; m=6; L=rg.integers(8,16) if not br else n_-tz+3; an_=rg.uniform(0,2*np.pi); o=len(PV); u0=rg.uniform(.005,.15) if not br else rg.uniform(.02,.9); r_=rg.uniform(1.0,1.10); lean=rg.normal()*.8; wd_=rg.uniform(.0012,.003)
            for x in range(m):
                i=min(i0+int(L*x/(m-1)),n_-1); aa=an_+lean*x/m; f2=x/(m-1); rr=wd[i]*(r_+.16*np.sin(np.pi*f2)) if not br else wd[tz]*(.62+.55*np.sin(np.pi*min(f2*.8+.05,1)))*rg.uniform(.85,1.1); ds=out[i]*np.sin(aa)*.85+sd_[i]*np.cos(aa); p=pc[i]+ds*rr+(tg[i]*(.006*rg.uniform(0,1) if br and x==m-1 else 0)); w_=nr(np.cross(tg[i],ds))
                for g_ in(0,1): PV.append((p+w_*wd_*(g_-.5)*(1-.6*f2)).tolist()); PN.append(nr(ds).tolist()); PU.append([u0+(.03 if not br else .05)*g_,.98*f2]); PT.append(f_[i])
            for x in range(m-1): q=o+2*x; PF+=[[q,q+1,q+2],[q+1,q+3,q+2]]
        PT=np.array(PT); Jn_=np.zeros((len(PV),4),int); Wn=np.zeros((len(PV),4),'f4'); bones=[ix['Head']]+[ix[f'plait_{sd}_{k}'] for k in range(1,7)]; Jn_,Wn=ride_(PT*6,bones)
        parts.append(dict(V=np.array(PV),N=np.array(PN),uv=np.array(PU),F=np.array(PF),J=Jn_,W=Wn,name='maia_hair_plait_'+sd,rough=.74,ao=np.r_[PAO,np.full(len(PV)-len(PAO),.75)],col=pngp,nrm=nrmp,two=True,alpha=.42))
        # single hairs have worked loose along the plait
        QV=[];QN=[];QF=[];QT=[]
        for j in range(170):
            i0=rg.integers(3,tz-14); L=rg.integers(8,24); m=6; an_=rg.uniform(0,2*np.pi); lean=rg.normal()*1.1; hh=rg.gamma(1.5,.0011); o=len(QV)
            for x in range(m):
                f2=x/(m-1); i=min(i0+int(L*f2),n_-1); aa=an_+lean*f2; ds=out[i]*np.sin(aa)*.85+sd_[i]*np.cos(aa); p=pc[i]+ds*(wd[i]*1.02+hh*np.sin(np.pi*min(1,f2*.8+.03))); w_=nr(np.cross(tg[i],ds))
                for g_ in(-1,1): QV.append(p+w_*g_*.00008); QN.append(ds); QT.append(f_[i])
            for x in range(m-1): k=o+2*x; QF+=[[k,k+1,k+2],[k+1,k+3,k+2]]
        Jq,Wq=ride_(np.array(QT)*6,bones); parts.append(dict(V=np.array(QV),N=np.array(QN),uv=np.zeros((len(QV),2)),F=np.array(QF),J=Jq,W=Wq,name='maia_fly_plait_'+sd,rough=.8,col=cv2.imencode('.jpg',np.full((8,8,3),(26,24,25),'u1'))[1].tobytes(),two=True))
        # the string: four turns and two ends
        i=tz-2; TV=[];TN=[];TU=[];TF=[]; n1,n2=90,7; r_=wd[i]*.78; th=np.arange(n1)/n1*8*np.pi
        for a_ in range(n1):
            c=pc[i]+tg[i]*(-.003+.0062*a_/n1)+(sd_[i]*np.cos(th[a_])+out[i]*np.sin(th[a_])*.85)*r_; rd=nr(c-pc[i]-tg[i]*((c-pc[i])@tg[i]))
            for k in range(n2): q=k/n2*2*np.pi; n=rd*np.cos(q)+tg[i]*np.sin(q); TV.append(c+n*.0010); TN.append(n); TU.append([a_/4,k/n2])
        for a_ in range(n1-1):
            for k in range(n2): x0=a_*n2+k; x1=a_*n2+(k+1)%n2; TF+=[[x0,x0+n2,x1],[x1,x0+n2,x1+n2]]
        J_,W_=ride_(np.full(len(TV),i/(n_-1)*6),bones); parts.append(dict(V=np.array(TV),N=np.array(TN),uv=np.array(TU),F=np.array(TF),J=J_,W=W_,name='maia_string_'+sd,rough=.9,col=cv2.imencode('.jpg',np.full((8,8,3),(52,56,62),'u1'))[1].tobytes(),two=True))
        print('plait',sd,'middle',C.round(3),'tie',tie.round(3),pc[::17].round(3).tolist())
        first[sd]=pc[(np.linspace(0,1,7)*(n_-1)).astype(int)]
    return C,hz
