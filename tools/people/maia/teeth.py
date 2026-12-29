# teeth.py : her own teeth, one by one, as in her laughing photograph: two big new front ones with a gap, small milk teeth beside them, each round at its corners with dark between them, and gum that hangs in points between the necks.
# make(V, low) : V the placed row of the kit (tells where the arch runs), low 1 where it belongs to the lower jaw -> V, F, U (a corner), low, shade, picture
import numpy as np,cv2
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
#        wide  high  edge (mm above the front ones), point
UPPER=[(8.3,9.6,0.,0.),(5.7,8.1,1.7,.0),(5.9,8.1,1.7,.9),(6.4,7.6,2.4,.5),(7.2,7.0,3.0,.3)]
LOWER=[(5.4,8.0,0.,0.),(5.6,7.8,.1,0.),(5.8,7.6,-.2,.7),(6.4,6.6,.2,.4),(7.4,6.2,.5,.3)]
def arch(V):
    x=np.abs(V[:,0]); X=[];Z=[]
    for b in np.arange(0,.024,.0015):
        q=(x>=b)&(x<b+.0015)
        if q.sum()>3: X.append(b+.00075); Z.append(np.percentile(V[q,2],97))
    X,Z=np.array(X),np.array(Z); A=np.c_[np.ones(len(X)),-X**2,-X**4*1e4]; c=np.linalg.lstsq(A,Z,rcond=None)[0]; c[1:]=np.maximum(c[1:],0); print('arch',c.round(4),'left mm',(np.abs(A@c-Z).max()*1000).round(1))
    t=np.linspace(0,.028,400); z=A_(t,c); s=np.r_[0,np.cumsum(np.hypot(np.diff(t),np.diff(z)))]; return lambda u:(np.sign(u)*np.interp(np.abs(u),s,t),np.interp(np.abs(u),s,z))
A_=lambda t,c:c[0]-c[1]*t**2-c[2]*t**4*1e4
def make(V,low,lift=-.0010):
    r=np.random.default_rng(11); OV,OF,OU,OL,OA=[],[],[],[],[]; n0=0
    def put(v,f,u,l,a):
        nonlocal n0; OV.append(v); OF.append(f+n0); OU.append(u); OL.append(np.full(len(v),float(l))); OA.append(a); n0+=len(v)
    for lo,ROW,gap in((0,UPPER,1.9),(1,LOWER,.9)):
        T=V[(low>.5)==bool(lo)]; at=arch(T-[0,0,0] if not lo else T+[0,0,.0009]); f=T[np.abs(T[:,0])<.006]; edge=(f[:,1].max()+.0007 if lo else f[:,1].min()+lift); up=-1. if lo else 1.; necks=[]
        for sd in(1,-1):
            s=gap/2
            for k,(w,h,e,pt) in enumerate(ROW):
                w=w*(1+r.uniform(-.02,.02)); c=(s+w/2)*sd*.001; s+=w+(.22 if k else .30)+r.uniform(0,.12); e=e+r.uniform(-.2,.2)*(k>0); x0,z0=at(c); x1,z1=at(c+.0004); x_,z_=at(c-.0004); tx=np.array([x1-x_,0,z1-z_]); tx/=np.linalg.norm(tx); out=np.cross(tx,[0,1.,0]); out*=np.sign(out[2]) if abs(out[2])>1e-6 else 1
                yaw=r.uniform(-.07,.07); tx,out=tx*np.cos(yaw)+out*np.sin(yaw),out*np.cos(yaw)-tx*np.sin(yaw); roll=r.uniform(-.035,.035)*(k>0)
                H=np.r_[np.linspace(-.25,.80,7),.88,.94,.975,.993,1.]; m=18; th=np.arange(m)/m*2*np.pi; P=[]; Uv=[]; Ao=[]
                for i,t in enumerate(H):
                    q=np.clip((t-.80)/.20,0,1); wid=(.76+.24*ss(t,-.05,.62))*(1-.42*(1-np.sqrt(np.clip(1-q**2.4,0,1)))*1.)*(.0 if t==1. else 1); thk=(5.2-3.6*ss(t,.1,1.) if k<3 else 7.-1.5*ss(t,.3,1.))*(np.sqrt(np.clip(1-q**3,0,1)))
                    cx,cz=np.cos(th),np.sin(th); X=np.sign(cx)*np.abs(cx)**(2/3.0)*w/2*wid; Z=np.sign(cz)*np.abs(cz)**(2/2.6)*thk/2; bow=.55*np.sin(np.pi*np.clip(t,0,1)**.8)-.9*ss(t,.5,1.)*(0 if lo else .35)      # full in the middle, a little in at the edge
                    yy=(1-t)*h+pt*(np.abs(X)/(w/2))**1.4*ss(t,.55,1.)+(.25*(np.abs(X)/(w/2))**3)*ss(t,.6,1.); xx=X+roll*(yy-h); zz=Z-thk/2+bow-.35*(X/(w/2))**2
                    P.append(np.array([x0,edge+up*e*.001,z0])+.001*(xx[:,None]*tx+zz[:,None]*out+yy[:,None]*np.array([0,up,0]))); Uv.append(np.c_[.02+.46*(X/w+.5),np.full(m,.03+.94*np.clip(t,0,1))]); side=ss(cz,-.15,.75); Ao.append((.16+.84*side)*(1-.45*ss(np.full(m,abs(x0)),.009,.021))*(.80+.20*ss(t,.0,.35)))
                P=np.concatenate(P); I=np.arange(len(P)).reshape(len(H),m); q=np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; vol=np.einsum('ij,ij->i',P[F[:,0]]-P.mean(0),np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])).sum(); F=F if vol>0 else F[:,::-1]; a2=np.linalg.norm(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]),axis=1)>1e-12; F=F[a2]
                put(P,F,np.concatenate(Uv)[F],lo,np.concatenate(Ao)); necks.append((c*1000,w,h+e))
        necks.sort(); C,Wd,Hh=np.array(necks).T; u=np.linspace(C[0]-Wd[0]/2,C[-1]+Wd[-1]/2,150); near=np.abs(u[:,None]-C[None]).argmin(1); d=np.clip(np.abs(u-C[near])/(Wd[near]/2+.12),0,1); hh=np.interp(u,C,Hh); line=np.where(True,Hh[near]*(1-ss(d,.6,1))+hh*ss(d,.6,1),0)-.7-2.3*d**2.6; gx,gz=at(u*.001); g=np.gradient(np.c_[gx,gz],axis=0); nx=np.c_[-g[:,1],g[:,0]]; nx/=np.linalg.norm(nx,axis=1)[:,None]; nx*=np.sign(nx[:,1:2]+1e-9)
        prof=[(9.,.6),(5.,1.0),(2.4,1.05),(1.0,.85),(.35,.55),(.05,.15),(-.02,-.6),(.3,-2.4)]; P=[]; Uv=[]
        for j,(dy,do) in enumerate(prof): o=do-.55*d**2*(j>1)-.10; P.append(np.c_[gx+nx[:,0]*o*.001,edge+up*(line+dy)*.001,gz+nx[:,1]*o*.001]); Uv.append(np.c_[.54+.42*((u*.045)%1 if False else (u-u[0])/np.ptp(u)),np.full(len(u),.05+.9*j/7)])
        P=np.concatenate(P); I=np.arange(len(P)).reshape(len(prof),-1); q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); mid=np.array([0,0,gz.mean()-.01]); 
        if ((fn*(P[F[:,0]]-mid)*[1,0,1]).sum(1)).sum()<0: F=F[:,::-1]
        put(P,F,np.concatenate(Uv)[F],lo,np.tile(1-.5*ss(np.abs(gx),.009,.021),len(prof))*np.repeat([.55,.8,1,1,1,.9,.5,.3],len(u)))
    V2,F2,U2,L2,A2=np.concatenate(OV),np.concatenate(OF),np.concatenate(OU),np.concatenate(OL),np.concatenate(OA); print('teeth',len(V2),'points',len(F2),'faces')
    H=512; y,x=np.mgrid[0:H,0:H]/H; t=np.clip((y-.03)/.94,0,1); nz=lambda s,k:(lambda a:a/a.std())(cv2.GaussianBlur(np.random.default_rng(k).normal(size=(H,H)).astype('f4'),(0,0),s)); tooth=np.array([196,212,222.])*(1-ss(t,0,.45))[...,None]+np.array([222,229,233.])*ss(t,0,.45)[...,None]; tooth+=np.array([4,-5,-12.])*ss(t,.80,1.)[...,None]; tooth*=(1+.008*nz(9,1)+.010*cv2.GaussianBlur(nz(2,2),(0,0),sigmaX=.1,sigmaY=14))[...,None]
    gum=np.array([116,112,188.])*(1+.05*nz(3,3)+.06*nz(26,4))[...,None]+np.array([14,20,18.])*ss(t,.45,.8)[...,None]; im=np.where((x<.5)[...,None],tooth,gum).clip(0,255).astype('u1')
    return V2,F2,U2,L2,A2,cv2.imencode('.jpg',im,[1,94])[1].tobytes()
