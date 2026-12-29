# suit.py OUT.glb NODES.json : Victor, 52. Adam's finished body, head and trousers (tools/people/adam) with another face, another hair, a belly and a three-piece suit over them.
# The suit is Adam's settled shirt net, calmed, carried on down the arms and over the hips, cut open in front, and laid in three layers: shirt, waistcoat, jacket.
import sys,os; os.environ['PHONE']='1'; A_='/home/user/adam/man/'; MY=os.path.dirname(os.path.abspath(__file__))+'/'; WK=os.environ.get('WK','/tmp/victor/'); src=open(A_+'bind.py').read(); src=src.replace('/tmp/ears.npz',WK+'ears.npz')
cutat=src.index('# --- shirt: linen'); argv=sys.argv; sys.argv=['bind.py',argv[1],argv[2],'cloth_c.npz']; exec(src[:cutat]); SRCL=src.split('\n')
take=lambda a,b:'\n'.join(SRCL[next(i for i,l in enumerate(SRCL) if l.startswith(a)):next(i for i,l in enumerate(SRCL) if l.startswith(b))])
exec(take('def shirt_uv','exec(open(HERE+\'folds')); exec(take('def ring(host','ua=nr(H0_-E0)')); exec(take('nb=np.where','def pband')); exec(take('def strip(host','pl=strip(st')); exec(take('def button(c','yb=[VB')); exec(take('def pants_uv','hy=lambda'))
from mathutils.bvhtree import BVHTree
st=G['shirt']; pt=G['pants']; ALL=sorted(set(st.n)|set(pt.n)|set(body.n))
def allD(m):
    o=M(); o.V,o.F,o.N,o.W,o.n=m.V,m.F,m.N,m.W,ALL; o.D=np.zeros((len(ALL),len(m.V),3)); o.DN=np.zeros_like(o.D)
    for k,a in enumerate(m.n): o.D[ALL.index(a)]=m.D[k]; o.DN[ALL.index(a)]=m.DN[k]
    return o
def adj(F,n): e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); a=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); return sp.diags(1/np.maximum(np.asarray(a.sum(1)).ravel(),1))@a
def belly(V): x,y,z=V.T; f=np.exp(-((y-1.075)/np.where(y>1.075,.110,.165))**2); ax=np.arctan2(x,z+.01); w=.5+.5*np.cos(np.clip(ax/1.9,-np.pi/2,np.pi/2)*2); d=np.stack([np.sin(ax),0*x,np.cos(ax)],1); return d*(f*(.006+.026*w)*(np.abs(x)<.21))[:,None]
bs_=allD(st); bd=allD(body); pa=allD(pt)
# --- the host: the shirt's net, its folds calmed, longer in the sleeves and over the hips
def loops(F):
    e=rimloop(F); nx=dict(zip(e[:,0],e[:,1])); out=[]
    while nx:
        s=next(iter(nx)); l=[s]; k=nx.pop(s)
        while k!=s and k in nx: l.append(k); k=nx.pop(k)
        out.append(np.array(l))
    return [l for l in out if len(l)>20]
Af=adj(bs_.F,len(bs_.V)); rim=np.unique(rimloop(bs_.F)); X=bs_.V.copy()
for k in range(26): Y=Af@X; Y[rim]=X[rim]; X=.4*X+.6*Y if k%2==0 else X+1.03*.6*(X-Y)*0+(Y-X)*.25
bs_.V=X; LP=loops(bs_.F); print('loops',[(len(l),bs_.V[l].mean(0).round(3).tolist()) for l in LP])
arm2=np.where((body.V[:,0]>S0[0]+.05)&(t_>.0)&(t_<1.02)&(limb>.6))[0]; ua=nr(H0_-E0); e2=nr(np.array([0,0,1.])-ua*ua[2]); e1=np.cross(ua,e2); q_=body.V[arm2]-E0; at_=np.c_[q_@ua,np.arctan2(q_@e1,q_@e2)*.045]; at3=np.r_[at_,at_+[0,2*np.pi*.045],at_-[0,2*np.pi*.045]]; rad=np.hypot(q_@e1,q_@e2); TR=cKDTree(at3)
def girth(al,l): dd,i=TR.query(np.c_[np.full(np.shape(al),l),np.angle(np.exp(1j*np.asarray(al)))*.045],k=6); w=1/(dd+.002)**2; return (rad[i%len(arm2)]*w).sum(-1)/w.sum(-1)
newV=[bs_.V]; newF=[bs_.F]; newW=[bs_.W]; newD=[bs_.D]; cnt=len(bs_.V)
def extrude(loop,rings,host,k,s,calm_=6,keepr=5):
    global cnt
    n=len(loop); R_=len(rings); P=np.array(rings); W,D,_=ride(P.reshape(-1,3),host,k=k,s=s); W=W.reshape(R_,n,-1); D=D.reshape(len(ALL),R_,n,3)
    for _ in range(calm_): W=.5*W+.25*(np.roll(W,1,1)+np.roll(W,-1,1)); D=.5*D+.25*(np.roll(D,1,2)+np.roll(D,-1,2)); W[1:-1]=.5*W[1:-1]+.25*(W[:-2]+W[2:]); D[:,1:-1]=.5*D[:,1:-1]+.25*(D[:,:-2]+D[:,2:])
    b=(1-ss((np.arange(R_)+1.)/keepr,0,1)); W=W*(1-b)[:,None,None]+bs_.W[loop][None]*b[:,None,None]; D=D*(1-b)[None,:,None,None]+bs_.D[:,loop][:,None]*b[None,:,None,None]
    I=np.concatenate([loop[None],cnt+np.arange(R_*n).reshape(R_,n)]); J=np.roll(I,-1,1); q=np.stack([I[:-1],I[1:],J[1:],J[:-1]],-1).reshape(-1,4); newF.append(T2(q)); newV.append(P.reshape(-1,3)); newW.append(W.reshape(R_*n,-1)); newD.append(D.reshape(len(ALL),-1,3)); cnt+=R_*n
CUFF=LA-.020
for l in LP:
    c=bs_.V[l].mean(0)
    if abs(c[0])>.25:   # a sleeve
        s_=np.sign(c[0]); Q=bs_.V[l]*[s_,1,1]-E0; l0=Q@ua; a0=np.arctan2(Q@e1,Q@e2); r0=np.hypot(Q@e1,Q@e2); rg_=[]; mr0=r0.mean()
        for f in np.linspace(0,1,22)[1:]:
            ln=l0*(1-f)+CUFF*f; g=girth(a0,ln.mean()); gm=g.mean(); w=.45*g+.55*gm+np.interp(f,[0,1],[.013,.0105]); r=r0*(1-ss(f,0,.55))+w*ss(f,0,.55); rg_.append((E0+ua*ln[:,None]+(e1*np.sin(a0)[:,None]+e2*np.cos(a0)[:,None])*r[:,None])*[s_,1,1])
        extrude(l,rg_,bd,10,.006)
    elif c[1]<1.05:   # over the hips
        y0=bs_.V[l][:,1]; cz=-.005; a0=np.arctan2(bs_.V[l][:,0],bs_.V[l][:,2]-cz); r0=np.hypot(bs_.V[l][:,0],bs_.V[l][:,2]-cz); HEMY=.775; pr=np.hypot(pt.V[:,0],pt.V[:,2]-cz); pa_=np.arctan2(pt.V[:,0],pt.V[:,2]-cz); ys=np.linspace(0,1,24)[1:]; best=r0*0; rg_=[]; order=np.argsort(a0)
        for f in ys:
            y=y0*(1-f)+HEMY*f; k_=np.abs(pt.V[:,1]-y.mean())<.008; df=np.abs(np.angle(np.exp(1j*(a0[:,None]-pa_[k_][None])))); g=np.where(df<.10,pr[k_][None],0).max(1); g=np.where(g<=0,best,g); go=g[order]
            for _ in range(14): go=np.maximum(go,.5*go+.25*(np.roll(go,1)+np.roll(go,-1)))
            for _ in range(8): go=.5*go+.25*(np.roll(go,1)+np.roll(go,-1))
            g=np.empty_like(go); g[order]=go; best=np.maximum(best*.996,g); r=np.maximum(r0*(1-ss(f,0,.35)),0)+(best+.004)*ss(f,0,.35); r=np.maximum(r,best+.002); rg_.append(np.stack([np.sin(a0)*r,y,np.cos(a0)*r+cz],1))
        extrude(l,rg_,pa,30,.012,calm_=14,keepr=7)
H=surf(np.concatenate(newV),np.concatenate(newF),np.concatenate(newW),ALL,np.concatenate(newD,1)); 
if (H.N[:len(st.V)]*st.N).sum()<0: H.F=H.F[:,::-1]; H.N=-H.N
Af=adj(H.F,len(H.V)); rim=np.unique(rimloop(H.F)); X=H.V.copy()
for k in range(8): Y=Af@X; Y[rim]=X[rim]; X=.5*X+.5*Y

def seamsoft(X):   # where the net was carried on: no corner at the elbow or the waist
    w=np.zeros(len(X))
    for s_ in(1,-1): l_=(X*[s_,1,1]-E0)@ua; w=np.maximum(w,(X[:,0]*s_>S0[0]+.05)*np.exp(-((l_-.045)/.062)**2))
    w=np.maximum(w,(np.abs(X[:,0])<.235)*np.exp(-((X[:,1]-1.005)/.045)**2)*(1-ss(np.abs(X[:,0]),.2,.235))); w[rim]=0
    for s_ in(1,-1):   # the shirt was wide where it had been rolled up; a jacket's sleeve is not
        q=X*[s_,1,1]-E0; l_=q@ua; k_=np.where((X[:,0]*s_>S0[0]+.05)&(l_>-.015)&(l_<.16))[0]; r_=np.hypot(q[k_]@e1,q[k_]@e2); a_=np.arctan2(q[k_]@e1,q[k_]@e2); lim=np.array([.5*girth(np.array([a]),max(l,.004))[0] for a,l in zip(a_,l_[k_])])+.5*np.interp(l_[k_],np.linspace(0,.16,9),[girth(np.linspace(-3,3,24),max(x,.004)).mean() for x in np.linspace(0,.16,9)])+.0125; cut_=np.maximum(r_-lim,0)*ss(l_[k_],-.015,.02)*.9; X[k_]-=(e1*(q[k_]@e1/r_)[:,None]+e2*(q[k_]@e2/r_)[:,None])*cut_[:,None]*[s_,1,1]
    for _ in range(70): X=X+(Af@X-X)*(w*.8)[:,None]
    return X
X=seamsoft(X); H.V=X+belly(X); H.N=nrm(H.V,H.F); print('host',len(H.V),'points, y',H.V[:,1].min().round(3),H.V[:,1].max().round(3))
def hangs(m):   # the skirt of the jacket belongs to the hips, not to the legs: sitting, it hangs beside the thigh instead of clinging to it
    a=np.abs(np.arctan2(m.V[:,0],m.V[:,2]+.005)); s=ss(a,.55,1.35)*(.72-.34*ss(a,2.2,2.7))*ss(1.0-m.V[:,1],.02,.13)*(np.abs(m.V[:,0])<.235); L=[i for i,b in enumerate(names) if b[:-2] in('thigh','hip','thighroll','calf','knee')]; W=m.W.copy(); mv=(W[:,L]*s[:,None]); W[:,L]-=mv; W[:,names.index('pelvis')]+=mv.sum(1); m.W=W; m.D=m.D.copy()
    for k,n_ in enumerate(m.n):
        if n_.startswith('hip'): m.D[k]*=(1-s)[:,None]
    return m
hangs(H)
def recalc(m):
    m.N=nrm(m.V,m.F); m.DN=np.array([nrm(m.V+d_,m.F)-m.N if np.abs(d_).max()>.0008 else 0*d_ for d_ in m.D]); return m
def layer(off):   # the host, laid further out
    o=M(); o.F,o.W,o.n,o.D=H.F,H.W,H.n,H.D; d_=off(H.V) if callable(off) else np.full(len(H.V),off); o.V=H.V+H.N*d_[:,None]; return recalc(o)
def clip(m,f):   # cut clean along f=0, what is >0 stays
    f=np.where(np.abs(f)<1e-6,1e-6,f); F=m.F; pos=(f[F]>0); n=pos.sum(1); keepF=[F[n==3]]; new={}; ab=[]; base=len(m.V)
    def mid(a,b):
        k=(a,b) if a<b else (b,a)
        if k not in new: new[k]=base+len(ab); ab.append((k[0],k[1],f[k[0]]/(f[k[0]]-f[k[1]])))
        return new[k]
    ex=[]
    for t in np.where((n==1)|(n==2))[0]:
        T_=F[t]; p=pos[t]; i=int(np.argmax(p) if n[t]==1 else np.argmin(p)); a,b,c=int(T_[i]),int(T_[(i+1)%3]),int(T_[(i+2)%3]); u,v=mid(a,b),mid(a,c)
        ex+=[[a,u,v]] if n[t]==1 else [[u,b,c],[u,c,v]]
    ab=np.array(ab).reshape(-1,3); i,j=ab[:,0].astype(int),ab[:,1].astype(int); w=ab[:,2]; lerp=lambda A:np.concatenate([A,A[i]*(1-w)[:,None]+A[j]*w[:,None]]); o=M(); o.V,o.W=lerp(m.V),lerp(m.W); o.N=nr(lerp(m.N)); o.n=m.n; L3=lambda A:np.concatenate([A,A[:,i]*(1-w)[None,:,None]+A[:,j]*w[None,:,None]],1); o.D,o.DN=L3(m.D),L3(m.DN); o.F=np.concatenate(keepF+[np.array(ex,int).reshape(-1,3)]); return sub(o,np.ones(len(o.F),bool))
class Host:
    def __init__(s,m): s.m=m; s.t=BVHTree.FromPolygons(m.V.tolist(),m.F.tolist())
    def front(s,x,y):
        h=s.t.ray_cast((float(x),float(y),.6),(0,0,-1),1.); return np.array(h[0]) if h[0] is not None else np.array([x,y,.08])
    def near(s,p):
        h=s.t.find_nearest(tuple(map(float,p))); n_=np.array(h[1]); return np.array(h[0]),n_
def grid(P,host,two=False,cup=None,**k):   # a net of points n x m as a surface riding on host
    n_,m_=P.shape[:2]; i=np.arange(n_*m_).reshape(n_,m_); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); m=on(P.reshape(-1,3),T2(q),host,**({'k':8,'s':.004}|k)); c=np.array([0,m.V[:,1].mean(),0]); 
    ref=m.V.copy(); ref[:,1]=0
    if (m.N*ref).sum()<0: m.F=m.F[:,::-1]; m.N=-m.N
    return m
def thick(m,t,part_=None): b=back(m,t); e=edge(m,t); return join([m,b,e])
wool=lambda m:shirt_uv(m)
LIN=pic('tx_linen_col.png'),pic('tx_linen_nrm.png'); WO=pic('tx_wool_col.png'),pic('tx_wool_nrm.png'); wo_=cv2.imdecode(np.frombuffer(WO[0],'u1'),1).astype('f4'); wo_=wo_*.15+wo_.mean(2,keepdims=True)*np.array([1.03,1.,.99])*.85; WO=(cv2.imencode('.jpg',wo_.clip(0,255).astype('u1'),[1,93])[1].tobytes(),WO[1])
exec(open(MY+'tailor.py').read())
exec(open(MY+'finish.py').read())
