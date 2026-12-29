# specs.py : round steel glasses with one hinge mended with wire, and a joiner's pencil behind the ear; both rest on his own nose and ears and go through neither.
import numpy as np,trimesh; from scipy.spatial import cKDTree
nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def tube(P,r,n=8,closed=False,flat=1.,up=None,caps=True):   # a wire along points; flat: thinner across
    P=np.asarray(P,float); m=len(P); r=np.broadcast_to(np.asarray(r,float),(m,)); t=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); t=nr(t); u=np.zeros_like(P); u0=np.array([0,1.,.013]) if up is None else np.asarray(up,float); u0=nr(u0-t[0]*(u0@t[0])); u[0]=u0
    for i in range(1,m): q=u[i-1]-t[i]*(u[i-1]@t[i]); u[i]=nr(q)
    s=np.cross(t,u); a=np.arange(n)/n*2*np.pi; V=(P[:,None]+(np.cos(a)[None,:,None]*u[:,None]+np.sin(a)[None,:,None]*s[:,None]*flat)*r[:,None,None]).reshape(-1,3); N=nr(np.cos(a)[None,:,None]*u[:,None]*flat+np.sin(a)[None,:,None]*s[:,None]).reshape(-1,3); F=[]
    for i in range(m if closed else m-1):
        for j in range(n): A,B=i*n+j,i*n+(j+1)%n; C,D=((i+1)%m)*n+j,((i+1)%m)*n+(j+1)%n; F+=[[A,B,D],[A,D,C]]
    F=np.array(F); 
    if caps and not closed:
        for e,k in((0,-1),(m-1,1)): o=len(V); ring=V[e*n:e*n+n]; V=np.r_[V,ring]; N=np.r_[N,np.tile(t[e]*k,(n,1))]; f=np.array([[o,o+j,o+j+1] for j in range(1,n-1)]); F=np.r_[F,f if k>0 else f[:,::-1]]
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); bad=(fn*N[F].sum(1)).sum(1)<0; F[bad]=F[bad][:,::-1]; return V,N,F
def cat(L): o=0; V=[];N=[];F=[]; [(V.append(v),N.append(n)) for v,n,_ in L]; k=np.cumsum([0]+[len(v) for v in V]); return np.concatenate(V),np.concatenate(N),np.concatenate([f+a for (_,_,f),a in zip(L,k)])
def smooth(P,n,it=0):
    P=np.asarray(P,float); from scipy.interpolate import PchipInterpolator as PC; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; u=np.linspace(0,s[-1],n); return np.stack([PC(s,P[:,c])(u) for c in range(3)],1)
class Skin:   # his head as a solid: how far outside a point lies
    def __init__(s,V,F): s.m=trimesh.Trimesh(V,F,process=False); s.V=V; s.F=F
    def out(s,P): P=np.atleast_2d(P); q,d,f=trimesh.proximity.closest_point(s.m,P); n=s.m.face_normals[f]; sg=((P-q)*n).sum(1); return np.where(sg<0,-d,d),q,n
    def clear(s,P,gap,it=6):   # pushed out until it lies gap outside
        P=np.array(P,float)
        for _ in range(it): d,q,n=s.out(P); k=d<gap; P[k]=q[k]+n[k]*gap
        return P
def groove(S,L,s,r=.0009,ths=(80,95,110,125,140,155,170,185,198)):   # the furrow between head and ear, all the way round the ear's root: looking in from outside, the first place beside the head where one sees down to the ear. L: the points of this ear
    c=np.median(L,0); xs=np.arange(.060,.104,.0006); P=[]
    for th in ths:
        a=np.radians(th); d=np.array([0,np.sin(a),np.cos(a)]); o=np.array([[s*x,c[1],c[2]] for x in xs])+d*.12; h,i,_=S.m.ray.intersects_location(o,np.tile(-d,(len(o),1)),multiple_hits=False); q=np.full(len(xs),9.); q[i]=(h-[0,c[1],c[2]])@d; k=np.where((q<.0265)&(q>.004))[0]
        if len(k): P.append(np.array([s*(xs[k[0]]+r*1.3),c[1],c[2]])+d*(q[k[0]:k[0]+3].max()+r))
    P=np.array(P); Q=P.copy()
    for _ in range(3): Q[1:-1]=(Q[:-2]+2*Q[1:-1]+Q[2:])/4
    return Q
def glasses(eyes,V,F,ears,tilt=8.,rl=.0205,wire=.00085):
    """eyes: his two eyeball middles (left first); ears: for each side the point where the ear joins the head at its top, and the low point behind it"""
    S=Skin(V,F); c=eyes.mean(0); R_=.0128; hx=max(abs(eyes[0][0]-c[0]),rl+.0088); zc=eyes[:,2].max()+R_+.0135; th=np.radians(tilt); up=np.array([0,np.cos(th),np.sin(th)]); fw=np.array([0,-np.sin(th),np.cos(th)]); cy=c[1]-.0025
    def ring(sx,n=64): a=np.arange(n)/n*2*np.pi; return np.array([c[0]+sx*hx,cy,zc])+np.array([1,0,0])*np.cos(a)[:,None]*rl+up*np.sin(a)[:,None]*rl*.97
    for _ in range(40):   # ahead until no rim touches cheek or brow
        d=min(S.out(ring(s))[0].min() for s in(1,-1))
        if d>.0016: break
        zc+=.0007
    print('rims stand off the skin mm',round(d*1000,1),'ahead of the eye mm',round((zc-eyes[:,2].max()-R_)*1000,1)); steel=[]; lens=[]; sides=[]
    for s in(1,-1):
        P=ring(s); steel.append(tube(P,wire*1.05,8,True,1.0,up=fw)); m=P.mean(0); n=48; L=[m]; a=np.arange(n)/n*2*np.pi; LV=[];LN=[];LF=[]
        for r_ in np.linspace(0,1,6):
            for q in a: x,y_=np.cos(q)*r_,np.sin(q)*r_; LV.append(m+np.array([1,0,0])*x*rl*.985+up*y_*rl*.955+fw*.0016*(1-r_*r_)); LN.append(nr(fw+np.array([1,0,0])*x*.16+up*y_*.16))
        for i in range(5):
            for j in range(n): A,B,C,D=i*n+j,i*n+(j+1)%n,(i+1)*n+j,(i+1)*n+(j+1)%n; LF+=[[A,C,D],[A,D,B]]
        lens.append((np.array(LV),np.array(LN),np.array(LF)))
    ctr=lambda s:np.array([c[0]+s*hx,cy,zc])
    # the bridge: an arch of wire that lies on the nose
    e=[ctr(s)-np.array([s*rl*np.cos(np.radians(24)),0,0])+up*rl*np.sin(np.radians(24)) for s in(1,-1)]; best=None
    nose=[S.m.ray.intersects_location([[c[0]+x,e[0][1]+dy,zc+.08]],[[0,0,-1.]])[0] for x,dy in((0,.0035),)]; nz=max(p[2] for p in nose[0]) if len(nose[0]) else zc-.01; top=np.array([c[0],e[0][1]+.0035,nz+wire]); B=[e[0],e[0]*.6+top*.4+[0,.0012,.0006],top+[(e[0][0]-c[0])*.35,0,0],top,top+[(e[1][0]-c[0])*.35,0,0],e[1]*.6+top*.4+[0,.0012,.0006],e[1]]; B=smooth(B,31); mid=slice(4,27); B[mid]=S.clear(B[mid],wire*1.0); 
    for _ in range(3): B[1:-1]=(B[:-2]+2*B[1:-1]+B[2:])/4
    B[mid]=S.clear(B[mid],wire*1.0); steel.append(tube(B,np.interp(np.arange(31),[0,15,30],[wire,wire*1.25,wire]),8,flat=1.)); db=S.out(B)[0]; print('bridge lies on the nose mm',round((db.min()-wire)*1000,2))
    wirep=[]
    for i,s in enumerate((1,-1)):   # end piece, hinge, side wire to the ear and round behind it
        E=ctr(s)+np.array([s*rl,0,0])+up*.0035; gr=groove(S,ears[i],s); er=gr[0]; H=E+np.array([s*.0052,.0004,-.0035]); steel.append(tube([E-[s*.0012,0,0],E+[s*.002,0,.0002],E+[s*.0042,0,-.0008],H],[.0011,.0013,.0014,.0012],8,flat=.75)); steel.append(tube([H+[0,.0022,-.0004],H+[0,-.0022,-.0004]],.00125,8))
        on=er; G_=[H,H+(on-H)*.35+[s*.0022,0,0],H+(on-H)*.7+[s*.0014,.0008,0],on]; behind=list(gr[1:])+[gr[-1]+[0,-.004,.0005]]; T_=smooth(np.array(G_+behind),70); k=np.arange(70)>4
        for _ in range(4):
            T_[k]=S.clear(T_[k],wire*1.02); T_[1:-1]=(T_[:-2]+2*T_[1:-1]+T_[2:])/4
        T_[k]=S.clear(T_[k],wire*1.02); d=S.out(T_)[0]; sides.append(T_); print('side','LR'[i],'nearest mm',round((d.min()-wire)*1000,2),'on the ear mm',round((S.out(on)[0][0]-wire)*1000,2)); steel.append(tube(T_,np.interp(np.arange(70),[0,6,45,69],[.0011,.00085,.0008,.00075]),8))
        if s<0:   # his right hinge: broken once, bound with thin copper wire, the end twisted off
            ax=nr(T_[5]-H); u=nr(np.cross(ax,[0,1.,0])); v=np.cross(ax,u); q=np.linspace(0,1,150); a=q*2*np.pi*8.5; cen=E+[s*.0030,0,0]; W_=(H*(1-q[:,None])+(H+ax*.0085)*q[:,None])-ax*.0014+(u*np.cos(a)[:,None]+v*np.sin(a)[:,None])*(.00195+.00022*np.sin(q*37))[:,None]; wirep.append(tube(W_,.00030,5)); e_=W_[-1]; q=np.linspace(0,1,40); tw=e_+u*.0035*q[:,None]+np.array([0,.0026,0])*q[:,None]
            for ph in(0,np.pi): wirep.append(tube(tw+(v*np.cos(q*22+ph)[:,None]+ax*np.sin(q*22+ph)[:,None])*.00033,.00026,5))
            cr=[E+up*.0018+fw*.0006,E+np.array([s*.0035,-.0021,.0013]),H+[s*.0014,.0024,-.0024],H+[-s*.0016,0,-.0046],E+np.array([s*.0030,.0022,-.0022]),E-up*.0022+fw*.0006]; wirep.append(tube(smooth(cr,40),.00030,5))
    return cat(steel),cat(lens),cat(wirep),sides
def pencil(ear,wire_,V,F,s,L=.150,w=.0062,h=.0042):   # flat joiner's pencil, lying in the groove between ear and head
    on=np.asarray(ear); c_=V[F].mean(1); F=F[np.linalg.norm(c_-on,axis=1)<.12]; m_=trimesh.Trimesh(V,F,process=False); sp,fi=trimesh.sample.sample_surface(m_,60000,seed=1); sn=m_.face_normals[fi]; ts=cKDTree(sp); tw=cKDTree(wire_); best=None
    def free(P): dd,i=ts.query(P); sg=((P-sp[i])*sn[i]).sum(1); return np.where(sg<0,-dd,dd)
    for pitch in np.radians(np.arange(-26,13,2)):
        for yaw in np.radians(np.arange(-24,25,2)):
            d=np.array([-s*np.sin(yaw)*np.cos(pitch)*-1,np.sin(pitch),np.cos(pitch)*np.cos(yaw)]); d=nr(d); 
            for up_ in(.001,.003,.005,.008):
                for out_ in(0,.002,.004,.006,.009): P=on+[s*out_,up_,0]+d*np.linspace(-.062,L-.062,40)[:,None]; q=np.minimum(free(P),tw.query(P)[0]-.0009); need=np.hypot(w,h)/2; m=q.min()-need; sc=(-1e3*max(0,-m)-abs(m)*4-up_*2-out_-(q[:8].min())*.4-abs(pitch+.10)*.006); best=max([best or (-9,),(sc,m,d,on+[s*out_,up_,0],pitch,yaw)],key=lambda a:a[0])
    _,m,d,o,p,y=best; print('pencil free of skin and ear by mm',round(m*1000,2),'slope',np.degrees([p,y]).round()); return o-d*.062,d
def pencil_mesh(o,d,s,L=.150,w=.0062,h=.0042):
    side=nr(np.cross([0,1.,0],d)); up=np.cross(d,side); body=[];uv=[]
    prof=np.array([(w/2,h*.2),(w/2,-h*.2),(w*.32,-h/2),(-w*.32,-h/2),(-w/2,-h*.2),(-w/2,h*.2),(-w*.32,h/2),(w*.32,h/2)]); st=[(0,.0),(0,1),(L-.017,1),(L-.0045,.36),(L-.0045,.36),(L,.10),(L,0)]; V=[];N=[];F=[];U=[]
    for i in range(len(st)-1):
        (z0,k0),(z1,k1)=st[i],st[i+1]; col=[.1,.1,.4,.4,.8,.8][i]
        for j in range(8):
            a,b=prof[j],prof[(j+1)%8]; q=[(a,k0,z0),(b,k0,z0),(b,k1,z1),(a,k1,z1)]; pts=[o+up*x[0]*k+side*x[1]*k+d*z for x,k,z in q]; mid=(a+b)/2; n=nr(up*mid[0]/w+side*mid[1]/h) if abs(z1-z0)>1e-6 else (-d if i==0 else d); c=len(V); V+=pts; N+=[n]*4; F+=[[c,c+1,c+2],[c,c+2,c+3]]; U+=[[col,.1+.8*z/L] for _,_,z in q]
    V,N,F=np.array(V),np.array(N),np.array(F); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); bad=(fn*N[F].sum(1)).sum(1)<0; F[bad]=F[bad][:,::-1]; return V,N,F,np.array(U)
