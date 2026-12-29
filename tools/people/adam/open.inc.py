# open.inc.py : the shirt stands open at the neck as in his photograph: a band collar with two rounded ends, and a slit of 7 cm below it with a narrow hem on both sides
f_v=lambda P:nkl(P); fr_=(np.abs(st_.V[:,0])<.012)&(st_.N[:,2]>.2)&(nkl(st_.V)<-.008); VT=float(st_.V[fr_][:,1].max()); VB=VT-.068; print('slit from',round(VT,3),'to',round(VB,3))
half=lambda y:.0015+.0245*np.clip((y-VB)/(VT-VB),0,1.4)**.85
# points beside the line go onto it, so that the cut runs clean; the lips stand a little open
fz=st_.V[:,2]>NK[2]+.01; d_=np.abs(st_.V[:,0])-half(st_.V[:,1]); lies=fz&(st_.V[:,1]>VB-.003)&(np.abs(st_.V[:,0])<.06); near_=lies&(np.abs(d_)<.0032); st_.V[near_,0]=np.where(st_.V[near_,0]>=0,1,-1)*half(st_.V[near_,1])
fc_=st_.V[st_.F].mean(1); dv_=np.abs(st_.V[:,0])-half(st_.V[:,1]); above=(fc_[:,2]>NK[2]+.01)&(fc_[:,1]>VT-.002)&(np.abs(fc_[:,0])<half(fc_[:,1])+.013); gone=above|(fc_[:,2]>NK[2]+.01)&(fc_[:,1]>VB)&(np.abs(fc_[:,0])<.05)&((np.abs(fc_[:,0])<half(fc_[:,1])-.0002)|(dv_[st_.F].min(1)<-.0008)); st_=sub(st_,~gone); st_o=st_; print('faces cut out of the slit',int(gone.sum()))
def lip(s_,y):   # on the line itself; how far out from the cloth round about, not from one point of it, or the hem wavers
    P=st_o.V; x=s_*(half(y)+.0050); d=(P[:,0]-x)**2+(P[:,1]-y)**2+np.where(P[:,2]>NK[2]+.01,0,9); i=np.argsort(d)[:14]; w=1/(d[i]+4e-6); return np.array([x,y,(P[i,2]*w).sum()/w.sum()])
def openband(n=68,A0=.36):   # the band, open in front from -A0 to A0; its ends rounded, closed and a little apart
    a=np.linspace(A0,2*np.pi-A0,n); k=len(pband(0)); P=[]
    for s,al in enumerate(a):
        e=min(al,2*np.pi-al)-A0; al_=al if al<np.pi else al-2*np.pi; pr=pband(al_); low=np.sqrt(np.clip(1-(1-np.clip(e/.16,0,1))**2,0,1)); pr=[(l if l<0 else l*(.45+.55*low),h+.0035*np.exp(-e/.20)) for l,h in pr]; P.append(plband(al_,s,pr))
    P=np.array(P); i=np.arange(n*k).reshape(n,k); F=np.concatenate([np.stack([i[:-1,q],i[1:,q],i[1:,(q+1)%k],i[:-1,(q+1)%k]],-1) for q in range(k)]); F=T2(F); cap=[[i[0,0],i[0,q+1],i[0,q]] for q in range(1,k-1)]+[[i[-1,0],i[-1,q],i[-1,q+1]] for q in range(1,k-1)]; nq=len(F); F=np.r_[F,np.array(cap)]
    V=P.reshape(-1,3); m=on(V,F,body,k=6,s=.004); c=P.mean(1); 
    uv=np.concatenate([np.stack([np.stack([np.arange(n-1),np.full(n-1,q)],-1),np.stack([np.arange(n-1)+1,np.full(n-1,q)],-1),np.stack([np.arange(n-1)+1,np.full(n-1,q+1)],-1),np.stack([np.arange(n-1),np.full(n-1,q+1)],-1)],1) for q in range(k)]).astype(float); uv=np.r_[uv[:,[0,1,2]],uv[:,[0,2,3]],np.tile([[[0,0],[0,1],[.2,1]]],(len(cap),1,1))]
    if ((V-np.repeat(c,k,0))*m.N).sum()<0: m.F=m.F[:,::-1]; m.N=-m.N; uv=uv[:,::-1]
    m.uvq=uv/[n,k]; return m
