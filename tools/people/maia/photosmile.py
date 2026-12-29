# photosmile.py : her smile out of her own two photographs. MakeHuman's corner puller only draws the corners up; in a child who is glad mouth, cheeks and lids are one movement.
# shapes(V, a, mo, eye rows) -> smile (lips together), laugh (the lips open on top of it), squint_L, squint_R (what the lids do in it)
import numpy as np; from scipy.interpolate import RBFInterpolator as RBF; from scipy.spatial import cKDTree
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def sim(A,B):   # B = s R A + t
    a,b=A.mean(0),B.mean(0); U,S,Vt=np.linalg.svd((B-b).T@(A-a)); D=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); R=U@D@Vt; s=(S*np.diag(D)).sum()/((A-a)**2).sum(); return s,R,b-s*R@a
UP=[78,191,80,81,82,13,312,311,310,415,308]; LO=[78,95,88,178,87,14,317,402,318,324,308]
def shapes(V,a,mo,say=print):
    n=np.load('lmk/close_2.npy')[:468]*[1,-1,-1]; h=np.load('lmk/smile.npy')[:468]*[1,-1,-1]; a=a[:468]
    rigid=[10,109,338,67,297,151,9,8,168,6,197,33,133,362,263,127,356,234,454,21,251]
    s,R,t=sim(h[rigid],n[rigid]); h2=h@R.T*s+t; ok=~np.isnan(a[:,0]); face=[i for i in(10,151,9,8,168,6,197,5,33,133,362,263,61,291,152,50,280,234,454,199) if ok[i]]
    s2,R2,_=sim(n[face],a[face]); D=(h2-n)@R2.T*s2; say('smile: what must stand still moves mm',(np.linalg.norm(D[rigid],axis=1)*1000).round(1).tolist())
    # pose that is left over: a plane through the still points
    A_=np.c_[a[rigid],np.ones(len(rigid))]; k_=ok[rigid]; M=np.linalg.lstsq(A_[k_],D[rigid][k_],rcond=None)[0]; 
    D[:,2]*=.8
    import os
    if os.path.exists('lmk/laughfix.npy'):   # what was still missing beside the photograph (laughfit.py): brows, lips, cheeks and chin, never the lids
        x_=np.load('lmk/laughfix.npy')*.001; m_=(a[:,1]<a[[33,263],1].mean()-.010)*1.; m_[[70,63,105,66,107,55,65,52,53,46,300,293,334,296,336,285,295,282,283,276]]=1; m_[[136,365,172,397,58,288,132,361,93,323,234,454]]=0; m_[~ok]=0; D[:,:2]+=np.nan_to_num(x_)*m_[:,None]
    # both sides alike: a face half turned gives the far side its own errors
    mid=lambda y:np.interp(y,[a[152,1],a[13,1],a[1,1],a[168,1],a[10,1]],[a[152,0],a[13,0],a[1,0],a[168,0],a[10,0]]); X=a[:,:2].copy(); X[:,0]-=mid(a[:,1]); g=np.where(ok)[0]
    ups,los=set(UP),set(LO); isl=np.zeros(468,bool); pu=np.interp; ly=lambda x:np.interp(x,X[UP,0],(X[UP,1]+X[LO,1])/2); low=(X[:,1]<ly(X[:,0]))&(np.abs(X[:,0])<.045); 
    for i in LO[1:-1]: low[i]=True
    for i in UP: low[i]=False
    f0=lambda idx:RBF(X[idx],D[idx],kernel='thin_plate_spline',smoothing=2e-7); fu=f0([i for i in g if not low[i]]); fl=f0([i for i in g if low[i] or i in(78,308,61,291) or X[i,1]>X[13,1]+.02 or abs(X[i,0])>.035])
    mir=lambda f:(lambda q:.5*(f(q)+f(q*[-1,1])*[-1,1,1])); Fu,Fl=mir(fu),mir(fl)
    # the opening of the lips along the mouth
    xs=np.linspace(X[78,0],X[308,0],41); qs=np.c_[xs,ly(xs)]; ou,ol=Fu(qs),Fl(qs); seam=.80*ou+.20*ol; seam[:,1]=ou[:,1]-.30*np.maximum(ou[:,1]-ol[:,1],0)*0-.55*np.maximum(ou[:,1]-ou[[0,-1],1].mean()*0,0)*.0; seam=ou*[1,.45,1]; seam[:,1]+=.55*np.interp(np.abs(xs)/np.abs(xs).max(),[0,1],[0,1])*ou[:,1]
    P=V[:,:2].copy(); P[:,0]-=mid(V[:,1]); lo=(mo[:,1]<.45*np.percentile(mo[(np.abs(P[:,0])<.004)&(np.abs(V[:,1]-a[14,1])<.004)&(V[:,2]>a[14,2]-.006),1],20)); full=np.where(lo[:,None],Fl(P),Fu(P))
    W=np.abs(xs).max(); wx=1-ss(np.abs(P[:,0]),W*.55,W*1.25); dy=np.abs(V[:,1]-ly(P[:,0])); I=lambda A:np.stack([np.interp(P[:,0],xs,A[:,j]) for j in range(3)],1); op=np.where(lo[:,None],I(ol-seam)*(wx*(1-.35*ss(dy,.02,.045)))[:,None],I(ou-seam)*(.5*wx*np.exp(-(dy/.012)**2))[:,None])
    near=cKDTree(a[g]).query(V)[0]; hold=(1-ss(near,.010,.032))*ss(V[:,2],np.nanmin(a[[234,454],2])-.01,np.nanmin(a[[234,454],2])+.03)*(1-ss(V[:,1],a[9,1]-.004,a[9,1]+.012))
    inside=ss(np.interp(np.abs(P[:,0]),np.abs(X[UP[5:],0]),a[UP[5:],2])-V[:,2],.004,.010)*(np.abs(P[:,0])<W*1.05)*(np.abs(V[:,1]-a[13,1])<.03); k14=(ol-seam)[20,1]/np.percentile(mo[lo&(np.abs(P[:,0])<.006)&(np.abs(V[:,1]-a[14,1])<.004),1],20); say('smile mm: corner',(Fu(X[[291]])[0]*1000).round(1),'upper lip',(ou[20]*1000).round(1),'lower lip',(ol[20]*1000).round(1),'cheek',(Fu(X[[280]])[0]*1000).round(1),'jaw share',k14.round(2))
    laugh=(op*hold[:,None])*(1-inside)[:,None]+mo*k14*inside[:,None]; smile=(full-op)*hold[:,None]*(1-inside[:,None]*[0,.6,0])   # the walls of the mouth go wide with the lips, or they stand before the side teeth
    out=dict(smile=smile,laugh=laugh,jaw=float(k14))
    for sd,ids in(('L',(362,263,386,374)),('R',(33,133,159,145))):
        c=a[list(ids[:2]),:2].mean(0); r=np.abs(a[ids[0],0]-a[ids[1],0])/2; q=(V[:,:2]-c)/[r*1.35,.0125]; w=(1-ss(np.linalg.norm(q,axis=1),.75,1.25))*(V[:,2]>a[list(ids[:2]),2].min()-.012); out['lids_'+sd]=smile*w[:,None]; smile=smile*(1-w[:,None])
    # what the marks are too few to say: the cheek swells and rises, and a soft fold runs from the wing of the nose past the corner of the mouth
    for sx_,ck,fo in((-1,50,(129,203,206,216,212)),(1,280,(358,423,426,436,432))):
        c=a[ck]+np.array([-sx_*.004,.003,0]); r=np.linalg.norm((V-c)*[1,1.15,.7],axis=1); u=np.array([sx_*.45,.35,.82]); smile=smile+u*(.0038*np.exp(-(r/.0135)**2))[:,None]*hold[:,None]
        q=a[list(fo)]; q=np.concatenate([q[i]*(1-t)+q[i+1]*t for i in range(4) for t in np.linspace(0,1,12)[:,None,None]]); d_=cKDTree(q).query(V)[0]; smile=smile-np.array([sx_*.35,0,.93])*(.0042*np.exp(-(d_/.0036)**2))[:,None]*hold[:,None]*(1-inside)[:,None]
    out['smile']=smile; return out
