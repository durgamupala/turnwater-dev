# scanform.py : the clean net takes the form of the scan-learned man fitted to it. MakeHuman's own man has dough-like thighs, a flat back and square shoulders; the scans have not.
# Head, hands and feet stay. Then the round measures are taken again.
from mhr import *; import trimesh; from scipy.sparse import coo_matrix,diags; from scipy.sparse.linalg import splu; from scipy.spatial import ConvexHull
s=dict(np.load('/home/user/adam/suit.npz')); V0=s['V'].astype(float); Q=s['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; nm=[str(a) for a in s['names']]; W=s['W']; J=s['B'][:,:3,3]; n0=len(V0)
f=np.load('/tmp/mhr_adam/fit.npz'); vm=run(f['p'].astype(float),f['I'],f['S'],True)[0][0]; tm=trimesh.Trimesh(vm,F.astype(int),process=False)
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); col=lambda *k:W[:,[i for i,a in enumerate(nm) if a[:4] in k]].sum(1)
def nrm(V): n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],f) for c in range(3)]; return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
keep=np.clip(col('hand','inde','midd','ring','pink','thum')*2.5,0,1); y=V0[:,1]; hy=J[nm.index('Head')][1]; keep=np.maximum(keep,ss(y,hy-.155,hy-.085)*(np.abs(V0[:,0])<.14)); keep=np.maximum(keep,1-ss(y,.10,.17)); m=1-keep
E=np.r_[Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]; A=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n0,n0)).tocsr(); A=(A>0).astype(float); L=diags(np.asarray(A.sum(1)).ravel())-A; Lap=diags(1/np.asarray(A.sum(1)).ravel())@L
V=V0.copy()
for it,(lam,far) in enumerate(((400,.05),(150,.04),(60,.03),(25,.02))):
    q,dd,tf=trimesh.proximity.closest_point(tm,V); ok=((nrm(V)*tm.face_normals[tf]).sum(1)>.55)&(dd<far); w=m*ok+1e-4; w[keep>.98]=20.; g=np.where((keep>.98)[:,None],V0,np.where(ok[:,None],q,V)); M=diags(w)+lam*(Lap.T@Lap); lu=splu(M.tocsc()); V=V+np.stack([lu.solve(w*(g-V)[:,c]) for c in range(3)],1)
    print(it,'off the scan form mm',(np.percentile(dd[(m>.9)],[50,95])*1000).round(1),'moved most',(np.linalg.norm(V-V0,axis=1).max()*1000).round())
# a grown man's wrist: MakeHuman's is a hand's breadth too thin
def cut(c,ax,ok,V):
    ax=ax/np.linalg.norm(ax); d=(V-c)@ax; t=T[ok[T].all(1)]; p=[]
    for a,b in((0,1),(1,2),(2,0)): i,j=t[:,a],t[:,b]; k=(d[i]<0)!=(d[j]<0); i,j=i[k],j[k]; r=(d[i]/(d[i]-d[j]))[:,None]; p.append(V[i]+(V[j]-V[i])*r)
    p=np.concatenate(p); u=np.cross(ax,[.3,.2,.9]); u/=np.linalg.norm(u); z=np.cross(ax,u); return ConvexHull(np.c_[p@u,p@z]).area*100
WR=.0022; FO=.0034; CA=.0020; KNE=.0022   # and a joiner's forearms; calf and knee as measured on men of his size
for a in 'lr':
    e,h=J[nm.index('lowerarm_'+a)],J[nm.index('hand_'+a)]; ax=(h-e)/np.linalg.norm(h-e); th=(V-h)@ax; r=V-h-th[:,None]*ax; rl=np.linalg.norm(r,axis=1); V+=r/np.maximum(rl,1e-6)[:,None]*(WR*ss(th,-.12,-.02)*(1-ss(th,.004,.045))*(rl<.06)*(np.abs(V[:,0])>.3))[:,None]
    t=(V-e)@ax; r=V-e-t[:,None]*ax; rl=np.linalg.norm(r,axis=1); V+=r/np.maximum(rl,1e-6)[:,None]*(FO*np.exp(-((t-.065)/.055)**2)*(rl<.075)*(np.abs(V[:,0])>.24)*(V[:,1]>.8)*ss(t,-.05,.03))[:,None]
    k,n=J[nm.index('calf_'+a)],J[nm.index('foot_'+a)]; ax=(n-k)/np.linalg.norm(n-k); t=(V-k)@ax; r=V-k-t[:,None]*ax; rl=np.linalg.norm(r,axis=1); V+=r/np.maximum(rl,1e-6)[:,None]*((CA*np.exp(-((t-.12)/.09)**2)+KNE*np.exp(-(t/.06)**2))*(V[:,0]*k[0]>0)*(V[:,1]<.72)*(rl<.12))[:,None]
def meas(V):
    j=lambda k:J[nm.index(k)]; arm=col('uppe','lowe','hand','inde','midd','ring','pink','thum'); body=arm<.5; Y=lambda y:cut(np.array([0,y,0]),np.array([0,1.,0]),body,V); hip,kn,an,sh,el,wr=[j(k) for k in('thigh_l','calf_l','foot_l','upperarm_l','lowerarm_l','hand_l')]; al=(arm>.4)&(V[:,0]>0); lg=(V[:,0]>0)&body&(V[:,1]<hip[1]); nk,hd=j('neck_01'),j('Head'); R=lambda f,t:[f(x) for x in t]
    return dict(chest=max(R(Y,np.arange(sh[1]-.18,sh[1]-.08,.02))),waist=min(R(Y,np.arange(hip[1]+.08,hip[1]+.26,.02))),hip=max(R(Y,np.arange(hip[1]-.1,hip[1]+.05,.02))),neck=min(R(lambda t:cut(nk+(hd-nk)*t,hd-nk,body&(np.abs(V[:,0])<.1),V),(.4,.6,.8,.95))),upperarm=max(R(lambda t:cut(sh+(el-sh)*t,el-sh,al,V),(.45,.55,.65))),forearm=max(R(lambda t:cut(el+(wr-el)*t,wr-el,al,V),(.15,.25,.35))),wrist=min(R(lambda t:cut(el+(wr-el)*t,wr-el,al,V),(.9,.95,1.))),thigh=cut(hip+(kn-hip)*.25,kn-hip,lg,V),knee=cut(kn,kn-hip,lg,V),calf=max(R(lambda t:cut(kn+(an-kn)*t,an-kn,lg,V),(.25,.32,.4))),ankle=min(R(lambda t:cut(kn+(an-kn)*t,an-kn,lg,V),(.8,.88,.94))))
from scipy.spatial import cKDTree
dm,mi=cKDTree(V0).query(V0*[-1,1,1]); print('mirror mm',(dm.max()*1000).round(2)); V=(V+V[mi]*[-1,1,1])/2; V[np.abs(V0[:,0])<2e-5,0]=0   # both halves alike, the middle line on the middle
r=lambda d:{k:round(float(v),1) for k,v in d.items()}; print('before',r(meas(V0))); print('after ',r(meas(V)))
s['V']=V.astype(s['V'].dtype); np.savez('/home/user/adam/suit.npz',**s)
C=np.tile([.10,.115,.14],(n0,1)); a_=col('uppe','lowe','hand','inde','midd','ring','pink','thum'); C[(y>.985)|(a_>.3)]=[.17,.27,.36]; C[(col('hand','inde','midd','ring','pink','thum')>.6)|(y>1.49)]=[.42,.27,.19]
a=save(V,'/tmp/vwa/s1.bin',T,C); b=save(V0,'/tmp/vwa/s0.bin',T,C); sheet([dict(x,az=z,d=4,at=[0,.9,0],el=4) for x in(b,a) for z in(0,45,90,180)],'/tmp/vwa/scanform.jpg',4,400,560)
