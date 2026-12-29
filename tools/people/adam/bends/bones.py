# bones.py : what lies hard under the skin at knee and elbow, and skin drawn taut over it when the joint bends
from xf import *
ee=np.r_[Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]; Av=coo_matrix((np.ones(len(ee)*2),(np.r_[ee[:,0],ee[:,1]],np.r_[ee[:,1],ee[:,0]])),shape=(n0,n0)).tocsr(); Av=(Av>0).astype(float); Av=diags(1/np.maximum(np.asarray(Av.sum(1)).ravel(),1))@Av
def axes(a,b,arm):   # made pose: along the limb, forward (knee) or back (elbow), and sideways
    u=nr(Jn[ix[b]]-Jn[ix[a]]); return u
def reach(K,u,n):   # how far the skin is from the joint that way, m
    r=V-K; t=r@n; p=np.linalg.norm(r-t[:,None]*n,axis=1); k=(p<.012)&(t>0)&(t<.12); return np.median(np.sort(t[k])[-12:])
class Joint: pass
def make(kind,a):
    J=Joint(); knee=kind=='knee'; up,lo,en=('thigh_','calf_','foot_') if knee else('upperarm_','lowerarm_','hand_'); J.up,J.lo=ix[up+a],ix[lo+a]; K=J.K=Jn[J.lo]; J.u1=nr(K-Jn[J.up]); J.u2=nr(Jn[ix[en+a]]-K)
    f=np.array([0,0,1.]) if knee else np.array([0,0,-1.]); J.f1=nr(f-J.u1*(f@J.u1)); J.h=np.cross(J.u1,J.f1); J.f2=nr(f-J.u2*(f@J.u2)); J.kind=kind
    J.front=reach(K,J.u1,J.f1); J.back=reach(K,J.u1,-J.f1); J.sd=[reach(K,J.u1,J.h),reach(K,J.u1,-J.h)]; return J
JN={(k,a):make(k,a) for k in('knee','elbow') for a in 'lr'}
def solids(J,G,X,deg):   # ellipsoids: centre, axes (columns), half sizes; in the bent pose, skin's thickness taken in
    U,L=G[J.up],G[J.lo]; K=X[J.lo]; o=[]; u1,f1,h=U@J.u1,U@J.f1,U@J.h; u2,f2=L@J.u2,L@J.f2; h2=np.cross(u2,f2); fr=J.front
    if J.kind=='knee':
        wd=(J.sd[0]+J.sd[1])/2
        for s,sd in((1,J.sd[0]),(-1,J.sd[1])):
            o.append((K+h*s*(sd-.0235)+u1*.004+f1*.002,np.stack([h,u1,f1],1),np.array([.018,.031,.034])))      # ends of the thigh bone
            o.append((K+h2*s*(sd-.026)+u2*.030+f2*.006,np.stack([h2,u2,f2],1),np.array([.018,.016,.026])))      # upper rim of the shin bone
        o.append((K+u1*.010+f1*.010,np.stack([h,u1,f1],1),np.array([.026,.022,.026])))      # the hollow between them is filled
        q=.62*np.radians(deg); d=np.cos(q)*f1+np.sin(q)*u1; t=np.cross(d,h); r=fr-.0125-.001*ss(deg,30,110)
        o.append((K+d*r,np.stack([h,t,d],1),np.array([.0255,.0225,.0105])))                                        # kneecap
        o.append((K+u2*.058+f2*(fr-.021),np.stack([h2,u2,f2],1),np.array([.013,.018,.011])))                        # knob below it
    else:
        o.append((K-u2*(.010+.013*ss(deg,60,130))+f2*(fr-.0115+.003*ss(deg,60,130)),np.stack([h2,u2,f2],1),np.array([.0092,.0200,.0112])))                      # the elbow's point, on the forearm
        for s,sd in((1,J.sd[0]),(-1,J.sd[1])): o.append((K+h*s*(sd-.0145)-u1*.012,np.stack([h,u1,f1],1),np.array([.0100,.012,.0095])))   # knobs at the sides
    return o
def out_of(P,S,k=.006):   # out of the bones, joined softly as gristle and fat join them
    d=[];n=[]
    for c,A,r in S: q=(P-c)@A/r; l=np.linalg.norm(q,axis=1)+1e-6; g=nr((q/r)@A.T); d.append((l-1)*l/np.linalg.norm(q/r,axis=1)); n.append(g)
    d=np.array(d); w=np.exp(-np.clip(d-d.min(0),0,.2)/k); f=d.min(0)-k*np.log(w.sum(0)); g=nr((w[...,None]*np.array(n)).sum(0)); return P+g*np.clip(-f,0,.02)[:,None]*.7
LIMB={(k,a):W[:,[i for i,x in enumerate(nm+hn) if x.endswith('_'+a) and x[:-2] in(('thigh','calf','knee','thighroll','foot','ankle') if k=='knee' else('upperarm','lowerarm','elbow','armroll','armmid','foreroll','hand','wrist'))]].sum(1) for k in('knee','elbow') for a in 'lr'}
from scipy.interpolate import LinearNDInterpolator
def press(P,D_,kind,a,deg):   # limb lies on limb: only where the two really meet; there both give way by half, and what is pressed away goes out to the sides
    J=JN[kind,a]; G,X=rig(D_); K=X[J.lo]; u1,u2=G[J.up]@J.u1,G[J.lo]@J.u2; n=nr(-u1-u2); m=nr(u2-u1); hh=G[J.up]@J.h; r0=V-J.K; up=(r0@nr(J.u1+J.u2))<0; near=(np.linalg.norm(r0,axis=1)<.40)&(LIMB[kind,a]>.6)
    if deg<50: return P
    P=P.copy(); N_=nrm(P,T); q=P-K; s_=q@n; u=np.c_[q@m,q@hh]; face=lambda sg,w:np.where(near&w&(N_@n*sg<.15)&(u[:,0]>-.03))[0]; A,B_=face(1,up),face(-1,~up)
    if len(A)<10 or len(B_)<10: return P
    fa,fb=LinearNDInterpolator(u[A],s_[A]),LinearNDInterpolator(u[B_],s_[B_]); i=np.where(near&(u[:,0]>-.02))[0]; av,bv=fa(u[i]),fb(u[i]); ok=~(np.isnan(av)|np.isnan(bv)); ov=np.where(ok,bv-av,0); mid=np.where(ok,(av+bv)/2,0); k=.0015
    f=ss(u[i,0],-.016,.006); g=ss(ov,0,.006)*f; sg=np.where(up[i],1,-1); dl=k*np.log1p(np.exp(np.clip((mid-s_[i])*sg/k,-40,40))); dl=np.minimum(dl,.06)*g; P[i]+=n*(sg*dl)[:,None]+hh*(np.tanh(u[i,1]/.02)*np.minimum(dl,.03)*np.where(sg<0,.9 if kind=='knee' else .35,.35))[:,None]
    return P
def relax(P,c,r0,r1,n,where=None):   # cloth pulls its own small puckers flat; size is kept
    m=1-ss(np.linalg.norm(V-c,axis=1),r0,r1); m=m if where is None else m*where; i=np.where(m>0)[0]; P=P.copy()
    for _ in range(n):
        P[i]+=((Av[i]@P)-P[i])*(m[i]*.5)[:,None]; P[i]-=((Av[i]@P)-P[i])*(m[i]*.51)[:,None]
    return P
Rv=(Av-diags(np.ones(n0))).tocsr()
def fill(P,cs,r0,r1,soft):   # cloth spans a hollow: the evenest surface through what lies round it (soft: how freely it leaves the old one, larger is evener)
    d=np.min([np.linalg.norm((V-c),axis=1) for c in cs],0); m=1-ss(d,r0,r1); i=np.where(d<r1+.03)[0]; L=Rv[i][:,i]; ok=np.asarray(np.abs(Rv[i].sum(1)-L.sum(1))).ravel()<1e-9; L=diags(ok.astype(float))@L
    w=np.where(m[i]>0,1/(soft*np.maximum(m[i],1e-4)),1e5); A=(L.T@L+diags(w)).tocsc(); P=P.copy(); P[i]=splu(A).solve(w[:,None]*P[i]); return P
def bony(x,D_,kind,a,deg):   # the bone's point shows again after all smoothing
    J=JN[kind,a]; G,X=rig(D_); S=solids(J,G,X,deg); ids=np.where((np.linalg.norm(V-J.K,axis=1)<.12)&((V-J.K)@J.f1>-.01))[0]; P=x.copy()
    for _ in range(3): P[ids]=out_of(P[ids],S,.006); P[ids]+=((Av[ids]@P)-P[ids])*(.6 if kind=='knee' else .3)
    return P
def spots():
    K,E,S=JN['knee','l'],JN['elbow','l'],Jn[ix['upperarm_l']]; return dict(knee_sides=[K.K+K.h*K.sd[0]*.9-K.f1*.018,K.K-K.h*K.sd[1]*.9-K.f1*.018],elbow_sides=[E.K+E.h*E.sd[0]*.9-E.f1*.012,E.K-E.h*E.sd[1]*.9-E.f1*.012],kneepit=K.K-K.f1*K.back,crook=E.K-E.f1*E.back,elb=E.K,arm=S)
def taut(x,D_,kind,a,deg,rounds=26):
    J=JN[kind,a]; G,X=rig(D_); S=solids(J,G,X,deg); K=X[J.lo]; r0=V-J.K; al=r0@J.u1; m=np.exp(-(np.maximum(np.abs(al)-.02,0)/(.030 if kind=='knee' else .022))**2)*ss(r0@J.f1,-.018,.012)*(np.linalg.norm(r0,axis=1)<.14)*ss(deg,10,80)
    near=np.linalg.norm(r0,axis=1)<.15; ids=np.where(near)[0]; P=x.copy()
    for i in range(rounds):
        P[ids]+=((Av[ids]@P)-P[ids])*(m[ids]*.5)[:,None]
        P[ids]=out_of(P[ids],S)
    mm=np.exp(-(np.linalg.norm(r0,axis=1)/.09)**2)*ss(deg,10,80)*near
    for i in range(5): P[ids]+=((Av[ids]@P)-P[ids])*(mm[ids]*.4)[:,None]
    return P,S
if __name__=='__main__':
    for k,J in JN.items(): print(k,'front',J.front.round(3),'back',J.back.round(3),'sides',np.round(J.sd,3))
    it=[]
    for n,dp,at,az,d,el,k in((62,45,'calf_l',90,1.0,5,'knee'),(62,90,'calf_l',90,1.0,5,'knee'),(62,90,'calf_l',45,1.0,5,'knee'),(62,90,'calf_l',0,1.0,20,'knee'),(62,130,'calf_l',90,1.0,5,'knee'),(62,130,'calf_l',30,1.0,20,'knee'),(46,-90,'lowerarm_l',90,.8,5,'elbow'),(46,-90,'lowerarm_l',160,.8,5,'elbow')):
        p=np.zeros(136); p[n]=dp*D; x,lb,M_,Dd,Vp,sk=target(p); y,S=taut(x,Dd,k,'l',abs(dp)); G,X=rig(Dd); c=X[ix[at]].tolist()
        it.append((0,dict(save(x,f'/tmp/vwa/M{n}{dp}.bin',T,C),az=az,el=el,d=d,at=c))); it.append((1,dict(save(y,f'/tmp/vwa/N{n}{dp}.bin',T,C),az=az,el=el,d=d,at=c)))
    sheet([b for a,b in sorted(it,key=lambda q:q[0])],'/tmp/vwa/t4.jpg',8,340,380)
