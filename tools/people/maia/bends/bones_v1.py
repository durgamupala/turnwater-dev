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
        q=.62*np.radians(deg); d=np.cos(q)*f1+np.sin(q)*u1; t=np.cross(d,h); r=fr-.0125-.004*ss(deg,30,110)
        o.append((K+d*r,np.stack([h,t,d],1),np.array([.0215,.0225,.0115])))                                        # kneecap
        o.append((K+u2*.058+f2*(fr-.021),np.stack([h2,u2,f2],1),np.array([.013,.018,.011])))                        # knob below it
    else:
        o.append((K-u2*.010+f2*(fr-.0125),np.stack([h2,u2,f2],1),np.array([.0105,.0215,.0115])))                      # the elbow's point, on the forearm
        for s,sd in((1,J.sd[0]),(-1,J.sd[1])): o.append((K+h*s*(sd-.0125)-u1*.008,np.stack([h,u1,f1],1),np.array([.0115,.012,.0105])))   # knobs at the sides
    return o
def out_of(P,S,k=.006):   # out of the bones, joined softly as gristle and fat join them
    d=[];n=[]
    for c,A,r in S: q=(P-c)@A/r; l=np.linalg.norm(q,axis=1)+1e-6; g=nr((q/r)@A.T); d.append((l-1)*l/np.linalg.norm(q/r,axis=1)); n.append(g)
    d=np.array(d); w=np.exp(-np.clip(d-d.min(0),0,.2)/k); f=d.min(0)-k*np.log(w.sum(0)); g=nr((w[...,None]*np.array(n)).sum(0)); return P+g*np.clip(-f,0,.02)[:,None]*.7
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
        it.append((0,dict(save(x,f'/tmp/vw/M{n}{dp}.bin',T,C),az=az,el=el,d=d,at=c))); it.append((1,dict(save(y,f'/tmp/vw/N{n}{dp}.bin',T,C),az=az,el=el,d=d,at=c)))
    sheet([b for a,b in sorted(it,key=lambda q:q[0])],'/tmp/vw/t4.jpg',8,340,380)
