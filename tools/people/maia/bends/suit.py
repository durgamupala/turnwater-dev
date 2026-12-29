# suit.py : running leggings and a long-sleeved sports top as one opaque skin over her body: cloth spans narrow hollows and hides small detail, round forms stay
from mhr import *; from scipy.sparse import coo_matrix,diags; from scipy.spatial import cKDTree; from scipy.ndimage import distance_transform_edt as edt,map_coordinates as mc,gaussian_filter as gf
s=dict(np.load('/home/user/maia/suit.npz')); V0=s['V'].copy(); V=V0.copy(); Q=s['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; nm=list(s['names']); n0=len(V)
e=np.r_[Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]; A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n0,n0)).tocsr(); A=(A>0).astype(float); A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def nrm(V): n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],f) for c in range(3)]; return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); W=s['W']; arm=W[:,[i for i,a in enumerate(nm) if a[:4] in('uppe','lowe','hand','inde','midd','ring','pink','thum')]].sum(1); body=1-ss(arm,.2,.6)
x,y,z=V.T; N=nrm(V)
def field(lo,hi,h,close,open_,keep):
    ax=[np.arange(a,b,h) for a,b in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); P=G.reshape(-1,3); tr=cKDTree(V[keep]); D,i=tr.query(P,k=3,workers=4); sg=np.sign(((P[:,None]-V[keep][i])*N[keep][i]).sum(2).sum(1)); f=(D[:,0]*sg).reshape(G.shape[:3])
    d=edt(f<=close)*h; c=close-d            # closed: narrow hollows filled
    d=edt(c>-open_)*h; o=d-open_            # opened: small points taken off
    return gf(o,1.2),np.array(lo),h
def onto(P,fd,m,lim):
    f,lo,h=fd; g=np.stack(np.gradient(f,h),-1)
    for _ in range(12):
        q=((P-lo)/h).T; v=mc(f,q,order=1,mode='nearest'); n=np.stack([mc(g[...,k],q,order=1,mode='nearest') for k in range(3)],1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; P=P-n*(np.clip(v,-lim,lim)*m*.6)[:,None]
    return P
kb=(arm<.5)
top=field([-.24,1.0,-.16],[.24,1.42,.24],.004,.11,.055,kb); mt=ss(y,1.07,1.12)*(1-ss(y,1.32,1.37))*ss(z,.0,.05)*body; V=onto(V,top,mt,.03)
low=field([-.24,.66,-.18],[.24,1.12,.22],.004,.030,.016,kb); ml=ss(y,.71,.83)*(1-ss(y,1.04,1.10))*body; V=onto(V,low,ml,.02)
for _ in range(14): V=V+(A@V-V)*(np.maximum(mt*0,ml)*.5)[:,None]
# chest and belly: one broad calm form, worked out on an even grid so that crowded points do not matter
from scipy.interpolate import griddata
N1=nrm(V); fr=(z>.02)&(N1[:,2]>-.35)&(arm<.35)&(y>1.0)&(y<1.42); gx,gy=np.meshgrid(np.arange(-.17,.17,.004),np.arange(1.0,1.42,.004),indexing='ij'); gz=griddata(V[fr][:,:2],V[fr][:,2],(gx,gy),method='linear'); ok=~np.isnan(gz); g0=np.where(ok,gz,0); sm=gf(g0,6)/np.maximum(gf(ok*1.,6),1e-3)
q=np.stack([(V[:,0]+.17)/.004,(V[:,1]-1.0)/.004]); zt=mc(sm,q,order=1,mode='nearest'); mz=(1-ss(np.abs(V0[:,0]),.115,.150))*ss(z,.015,.045)*ss(y,1.02,1.08)*(1-ss(y,1.33,1.40))*(1-ss(arm,.05,.3))*fr
for _ in range(6): mz=A@mz
V[:,2]+=(zt-V[:,2])*mz
for _ in range(5): V=V+(A@V-V)*(mz*.3)[:,None]
# elbows: the made pose has a sharp fold line across the crook; cloth and skin run smoothly there
Jx=s['B'][:,:3,3]
for a_ in 'lr':
    k_=np.linalg.norm(V-Jx[nm.index('lowerarm_'+a_)],axis=1); m_=(1-ss(k_,.045,.085))
    for _ in range(40): V=V+(A@V-V)*(m_*.5)[:,None]; V=V-(A@V-V)*(m_*.52)[:,None]
# shoulder and armpit: the clean form of the scan model fitted to her, no corner that would be dragged along when the arm lifts
import trimesh
ft=np.load('fit.npz'); vm=run(ft['p'].astype(float),ft['I'],ft['S'],True)[0][0]; tm=trimesh.Trimesh(vm,F.astype(int),process=False)
for a_,sg in(('l',1),('r',-1)):
    c_=Jx[nm.index('upperarm_'+a_)]+[-.02*sg,-.05,.01]; rr_=V-c_; m_=(1-ss(np.linalg.norm(rr_*[1,.8,1],axis=1),.075,.125))*(1-.65*ss(rr_[:,1]+rr_[:,0]*sg*.8,.02,.07)); i_=np.where(m_>0)[0]
    q_,_,tf=trimesh.proximity.closest_point(tm,V[i_]); n_=tm.face_normals[tf]; ok_=((nrm(V)[i_]*n_).sum(1)>.2)&(np.linalg.norm(q_-V[i_],axis=1)<.03); print(a_,'armpit off the model mm',(np.linalg.norm(q_-V[i_],axis=1)[ok_].max()*1000).round(1))
    V[i_]+=(q_-V[i_])*(m_[i_]*ok_)[:,None]
    for _ in range(25): V=V+(A@V-V)*(m_*.5)[:,None]; V=V-(A@V-V)*(m_*.51)[:,None]
tub=np.abs(z*0)+1
for sg in(-1,1):
    k=(y<.16)&(x*sg>0); lo=[min(.04*sg,.30*sg),-.06,-.14]; hi=[max(.04*sg,.30*sg),.20,.30]; sh=field(lo,hi,.003,.020,.010,k); q=V[k]; m=1-ss(q[:,1],.075,.125); V[k]=onto(q,sh,m,.03)
for _ in range(25): V=V+(A@V-V)*((1-ss(y,.07,.11))*.5)[:,None]
mf=1-ss(y,.085,.115); V=V+nrm(V)*(.004*mf)[:,None]; fl=V0[:,1].min(); V[:,1]=np.where(mf>0,np.where(V[:,1]<fl+.016,fl+np.maximum(V[:,1]-fl,0)*.55+.0,V[:,1]),V[:,1])
al=(1-ss(W[:,nm.index('Head')],.1,.5))*(1-np.clip(W[:,[i for i,a in enumerate(nm) if a[:4] in('hand','inde','midd','ring','pink','thum','ball')]].sum(1)*3,0,1)); V=V+nrm(V)*(.0016*al)[:,None]
print('most moved mm',(np.linalg.norm(V-V0,axis=1).max()*1000).round(1)); hf=np.clip(W[:,[i for i,a in enumerate(nm) if a[:4] in('hand','inde','midd','ring','pink','thum')]].sum(1),0,1)
C=np.tile([.10,.115,.14],(n0,1)); C[(y>.985)|(arm>.3)]=[.17,.27,.36]; C[(hf>.6)|(y>1.44)]=[.42,.27,.19]; C[y<.085]=[.30,.31,.33]; s['C']=C
s['V']=V; np.savez('suit2.npz',**s); a=save(V,'/tmp/vw/s.bin',T,C); sheet([dict(a,az=z,d=1.9,at=[0,1.2,0],el=4) for z in(0,45,90,180)],'/tmp/vw/suit.jpg',4,400,560)
