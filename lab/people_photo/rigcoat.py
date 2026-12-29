# rigcoat.py COAT.glb OUT.npz : the photo-sculpted coat, sized to the hero and hung on his bones IN THE POSE IT WAS SCULPTED (arms down)
import sys,numpy as np; from glb import read; from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SC,YO,ZO=1.165,.56,.012
V,N,uv,F,g=read(sys.argv[1]); V*=SC; V[:,1]-=V[:,1].min(); V[:,1]+=YO; V[:,2]+=ZO; V[:,0]+=.004
sk=np.load('skel.npz'); nm=list(sk['names']); M=sk['M'].copy(); par=sk['parent']; ix={n:i for i,n in enumerate(nm)}
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def norm(v): return v/np.linalg.norm(v,axis=-1,keepdims=True)
def turn(a,b):
    a,b=norm(a),norm(b); c=np.cross(a,b); d=a@b; K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]); return np.eye(3)+K+K@K/(1+d)
kids={i:[k for k in range(len(nm)) if par[k]==i] for i in range(len(nm))}
def move(i,R,p,q):
    """turn bone i and all below it by R about p, p goes to q"""
    M[i][:3,:3]=R@M[i][:3,:3]; M[i][:3,3]=R@(M[i][:3,3]-p)+q
    for k in kids[i]: move(k,R,p,q)
J=lambda n:M[ix[n]][:3,3].copy()
Q={'l':[np.array([.19,1.451,.012]),np.array([.267,1.2,.004]),np.array([.290,.955,.075])]}; Q['r']=[p*[-1,1,1] for p in Q['l']]
for s in 'lr':
    S,E,W=Q[s]; a=J('upperarm_'+s); b=J('lowerarm_'+s); w=J('hand_'+s); move(ix['upperarm_'+s],turn(b-a,E-S),a,S)
    b=J('lowerarm_'+s); w=J('hand_'+s); move(ix['lowerarm_'+s],turn(w-b,W-E),b,b)
    print(s,'elbow',J('lowerarm_'+s).round(3),'wrist',J('hand_'+s).round(3))
# sleeves: joined points below the armpit, then a slanted seam above it
_,u=np.unique((V*4000).round().astype(int),axis=0,return_inverse=True); u=u.ravel(); n=u.max()+1; ARM=1.26  # height of the armpit
P=np.zeros((n,3)); np.add.at(P,u,V); P/=np.bincount(u)[:,None]
E=np.vstack([u[F[:,[0,1]]],u[F[:,[1,2]]],u[F[:,[2,0]]]]); E=E[E[:,0]!=E[:,1]]
low=P[:,1]<ARM-.005; e=E[low[E].all(1)]; nc,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)),False)
mx=np.zeros(nc); np.add.at(mx,lab,abs(P[:,0])); mx/=np.bincount(lab); wid=np.zeros(nc); np.maximum.at(wid,lab,abs(P[:,0])); mn=np.full(nc,9.); np.minimum.at(mn,lab,abs(P[:,0]))
sl=low&(mx[lab]>.235)&(mn[lab]>.18)   # sleeve
print('sleeve points',sl.sum(),'of',n)
W=np.zeros((n,len(nm))); y,x,z=P[:,1],abs(P[:,0]),P[:,2]; side=np.where(P[:,0]>0,'l','r')
# back and chest
hs=[('pelvis',.98),('spine_01',1.07),('spine_02',1.18),('spine_03',1.32)]
T=np.zeros((n,len(nm))); up=1.0*np.ones(n)
for i,(b,h) in enumerate(hs):
    lo=1. if i==0 else ss(y,(hs[i-1][1]+h)/2-.05,(hs[i-1][1]+h)/2+.05); hi=0. if i==3 else ss(y,(hs[i+1][1]+h)/2-.05,(hs[i+1][1]+h)/2+.05); T[:,ix[b]]=lo*(1-hi)
nk=ss(y,1.53,1.62)*.45; T*=(1-nk)[:,None]; T[:,ix['neck_01']]+=nk
# skirt: front halves and back, on the bones that follow the legs
k=ss(y,1.02,.84)[:,None] if False else (1-ss(y,.84,1.02))[:,None]; f=ss(z,-.06,.08); l=ss(P[:,0],-.05,.05); H=np.zeros_like(T); H[:,ix['hem_fl']]=f*l; H[:,ix['hem_fr']]=f*(1-l); H[:,ix['hem_b']]=1-f; fr=ss(z,-.11,.0)*.92
for b_,h_,m_ in(('thigh_l','hem_fl',l),('thigh_r','hem_fr',1-l)): H[:,ix[b_]]=H[:,ix[h_]]*fr; H[:,ix[h_]]*=1-fr   # the front lies on the thigh and goes with it, or the knee comes through
T=T*(1-k)+H*k
# shoulder: from the seam line (tip .235 at 1.49, armpit .185 at 1.26) outwards
seam=.185+(y-1.26)/(1.49-1.26)*.045; d=x-seam; a=np.where(sl,1.,np.where(y>ARM-.03,ss(d,-.055,.05),0.))
cl=ss(x,.05,.17)*ss(y,1.36,1.46)*.6
for s in 'lr':
    m=side==s; T[m,ix['clavicle_'+s]]+=cl[m]*T[m,ix['spine_03']]; T[m,ix['spine_03']]*=1-cl[m]
    S,E_,W_=J('upperarm_'+s),J('lowerarm_'+s),J('hand_'+s); t1=((P-S)@norm(E_-S)); L1=np.linalg.norm(E_-S); d1=norm(norm(E_-S)+norm(W_-E_)); q=(P-E_)@d1; fo=ss(q,-.05,.05)
    A=np.zeros_like(T); A[:,ix['upperarm_'+s]]=1-fo; A[:,ix['lowerarm_'+s]]=fo; W[m]=(T*(1-a[:,None])+A*a[:,None])[m]
    # sleeve as long as the arm: the forearm part drawn in a little
    ax=norm(W_-E_); t=(P-E_)@ax; s_=m&(a>.99)&(t>0); P[s_]-=(t[s_]*.15)[:,None]*ax
# even out along the cloth
D=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); D.data[:]=1; dg=np.maximum(np.asarray(D.sum(1)).ravel(),1)
for _ in range(12): W=.5*W+.5*(D@W)/dg[:,None]
# a level hem: the lowest part of the back drawn up
hem=.615; q=~sl&(y<.80); an=np.arctan2(P[:,0],P[:,2]-.0); B=72; bi=((an+np.pi)/(2*np.pi)*B).astype(int)%B; lo=np.array([y[q&(bi==k)].min() for k in range(B)])
for _ in range(6): lo=np.minimum(lo,1)*.5+.25*(np.roll(lo,1)+np.roll(lo,-1))
fb=(an+np.pi)/(2*np.pi)*B-.5; i0=np.floor(fb).astype(int); L=lo[i0%B]*(1-(fb-i0))+lo[(i0+1)%B]*(fb-i0); P[:,1]+=np.where(q,(hem-L)*ss(.82-y,0,.2),0); print('hem before',lo.min().round(3),lo.max().round(3),'after',P[q&(y<.64),1].min().round(3))
P[:,2]=np.where(~sl&(y<1.0),np.where(z<-.13,-.13+(z+.13)*(1-.55*(1-ss(y,.6,1.0))),z),z)
i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True)
np.savez(sys.argv[2],V=P[u],N=N,uv=uv,F=F,J=i4[u],W=w4[u],Bind=M,**{k:np.frombuffer(v,'u1') for k,v in g.items()}); print('ok')
