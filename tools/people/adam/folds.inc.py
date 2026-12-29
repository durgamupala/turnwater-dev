# folds.inc.py : folds of worn linen on the shirt's net: some always there (elbow, armpit, waist), others grow with the bend. Each fold is a line on the cloth; the cloth rises beside it as a soft ridge. Only outward, so nothing gets nearer to the skin
rf=np.random.default_rng(5); sb=G['shirt']; sT=cKDTree(sb.V); dA_=nr((E0-S0)[None])[0]; dF_=nr((H0_-E0)[None])[0]; LU=np.linalg.norm(E0-S0)
def onarm(s_,l,th):   # l: m from the shoulder joint, th: 0 front, 90 up, 180 back, -90 below (arm held out)
    a=S0+dA_*l if l<LU else E0+dF_*(l-LU); d=dA_ if l<LU else dF_; f=nr((np.array([0,0,1.])-d*d[2])[None])[0]; u=nr(np.cross(f,d)[None])[0]; u=u*np.sign(u[1]); t=np.radians(th); r=a+(f*np.cos(t)+u*np.sin(t))*.075; return r*[s_,1,1]
def net(p): return sb.V[sT.query(p)[1]]
def fold(P,sig,amp):   # P: a few guide points in space, laid on the cloth
    P=np.array(P); t=np.linspace(0,1,40); k=np.linspace(0,1,len(P)); q=np.stack([np.interp(t,k,P[:,c]) for c in range(3)],1); q=np.array([net(p) for p in q])
    for _ in range(12): q[1:-1]=.5*q[1:-1]+.25*(q[:-2]+q[2:])
    t2=np.linspace(0,1,160); q=np.stack([np.interp(t2,t,q[:,c]) for c in range(3)],1); d,i=cKDTree(q).query(sb.V,distance_upper_bound=.05); i=np.minimum(i,159); d=np.where(np.isfinite(d),d,9); w=np.sin(np.pi*np.clip(t2[i]*.94+.03,0,1))**.6; return amp*w*(np.exp(-(d/sig)**2)-.30*np.exp(-((d-2.1*sig)/(sig*.9))**2))
arc=lambda s_,l,c,h,tilt,n=7:[onarm(s_,l+tilt*x,c+h*x) for x in np.linspace(-1,1,n)]
def stack(s_,seed,k0=1.):   # the elbow crook: folds lie over one another in front and run out to the sides
    r=np.random.default_rng(seed); o=0
    for l in np.linspace(LU-.058,LU+.040,6): o=np.maximum(o,fold(arc(s_,l+r.normal(0,.003),r.normal(8,14),r.uniform(55,95),r.normal(0,.018)),r.uniform(.0058,.0078),r.uniform(.0030,.0052)*k0))
    return o
def worn(s_,seed):
    r=np.random.default_rng(seed); o=np.zeros(len(sb.V))
    for th0,th1,l1 in((-70,25,.150),(-60,55,.120),(-110,-200,.150),(-115,-235,.115),(-85,-20,.195),(-95,-160,.205)):   # drawn from the armpit round the sleeve, slanting
        o=np.maximum(o,fold([onarm(s_,.030+(l1-.030)*x,th0+(th1-th0)*x+r.normal(0,4)) for x in np.linspace(0,1,7)],r.uniform(.0062,.0088),r.uniform(.0026,.0042)))
    for _ in range(7): o=np.maximum(o,fold(arc(s_,r.uniform(LU-.075,LU+.045),r.uniform(0,360),r.uniform(28,60),r.normal(0,.020)),r.uniform(.0055,.0075),r.uniform(.0018,.0036)))
    return o
def waistf(seed):   # tucked in: the cloth stands in small upright folds above the band
    r=np.random.default_rng(seed); o=np.zeros(len(sb.V))
    for a in np.linspace(-np.pi,np.pi,19)[:-1]+r.normal(0,.07,18):
        h=r.uniform(.05,.14); lean=r.normal(0,.12); f=lambda y,a:np.array([np.sin(a)*.17,y,np.cos(a)*.13]); o=np.maximum(o,fold([f(WAIST+.004+h*x,a+lean*x) for x in np.linspace(0,1,5)],r.uniform(.0060,.0095),r.uniform(.0020,.0040)))
    return o
def back_(s_): return np.maximum(fold([[s_*.165,1.29,-.085],[s_*.12,1.33,-.11],[s_*.05,1.35,-.11]],.0085,.0026),fold([[s_*.170,1.25,-.080],[s_*.13,1.20,-.10],[s_*.09,1.10,-.10]],.0090,.0030))
def lifted(s_,k):   # arm up: the cloth is drawn from the armpit down the side and piles up on the shoulder
    o=np.zeros(len(sb.V))
    for z0,x1,y1,z1 in((.050,.140,1.10,.085),(.030,.150,1.04,.045),(-.030,.150,1.05,-.050),(-.060,.120,1.10,-.090),(.070,.060,1.18,.125)): o=np.maximum(o,fold([[s_*.178,1.272,z0*.6],[s_*(.178+x1)/2,(1.272+y1)/2,(z0+z1)/2],[s_*x1,y1,z1]],.0088,.0045*k))
    for l in(-.052,-.026,.002): o=np.maximum(o,fold(arc(s_,l,90,62,.006),.0085,.0050*k))
    return o
ap_d=cKDTree(G['apron'].V).query(sb.V)[0]; free_=ss(ap_d,.012,.034); y_=sb.V[:,1]; free_=free_*ss(NK[1]-.02-y_,-.0,.03)
BASE=np.maximum(np.maximum(worn(1,3),worn(-1,14)),np.maximum(waistf(9),np.maximum(back_(1),back_(-1))))*free_; crook={1:stack(1,31)*free_,-1:stack(-1,47)*free_}; crook0=.45
# closer on the shoulder and the upper arm: linen that is not starched lies on the round of the shoulder
pm=sb.V*np.c_[np.sign(sb.V[:,0]),np.ones((len(y_),2))]; al_s=(pm-S0)@dA_; dd,ii=cKDTree(body.V).query(sb.V); clr=((sb.V-body.V[ii])*body.N[ii]).sum(1); reg=ss(al_s,-.075,-.02)*(1-ss(al_s,.10,.20))*ss(y_,S0[1]-.03,S0[1]+.02); pull=np.maximum(clr-.0032,0)*.72*reg; sb.V=sb.V-sb.N*pull[:,None]; print('shoulder drawn in, most mm',(pull.max()*1000).round(1))
V0s=sb.V.copy(); N0s=sb.N.copy(); FD=BASE+crook0*np.maximum(crook[1],crook[-1]); sb.V=V0s+N0s*FD[:,None]; N1s=nrm(sb.V,sb.F); base0=nrm(V0s,sb.F); sb.N=nr(N0s+(N1s-base0))
for k_,a_ in enumerate(sb.n):
    j_,s_,*r_=a_.split('_'); add=None
    if j_=='elbow': add=crook[1 if s_=='l' else -1]*(1.35*np.clip(float(r_[0])/110,0,1.1)-.0)
    elif j_=='shoulder' and r_[0] in('side','fwd'): add=lifted(1 if s_=='l' else -1,np.clip(float(r_[1])/100,0,1.15))*free_
    if add is None: continue
    X=sb.V+sb.D[k_]; n0=nrm(X,sb.F); D2=sb.D[k_]+n0*add[:,None]; n1=nrm(sb.V+D2,sb.F); sb.D[k_]=D2; sb.DN[k_]=nr(sb.N+sb.DN[k_]+(n1-n0)*1.0)-sb.N
print('folds, highest mm',(FD.max()*1000).round(1))
