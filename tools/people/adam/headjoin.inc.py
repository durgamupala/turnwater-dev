# headjoin.inc.py : his own head (head.pkl, built in the clean head's frame) set on his neck: right size, neck skin runs under the collar band, all face movements kept
import pickle,bpy
HZ=pickle.load(open('/home/user/face/head.pkl','rb')); HP_={p['name']:p for p in HZ['parts']}; h0=HP_['woman_head']; HS=globals().get('HEADSIZE',.965); CR_=float(h0['V'][:,1].max()); BC_=float(body.V[:,1].max())
def hlift(b):   # the hair in five joined photographs came out three times darker than in any one of them: its light back, and the single hairs clearer
    c=cv2.imdecode(np.frombuffer(b,'u1'),1).astype('f4'); m=np.load('/home/user/face/hair_map.npy').astype('f4'); m=cv2.resize(m,(c.shape[1],c.shape[0])); L=c.mean(2); m=np.clip(cv2.GaussianBlur(m,(0,0),3),0,1)*np.clip((78-cv2.GaussianBlur(L,(0,0),3))/40,0,1); d=L-cv2.GaussianBlur(L,(0,0),3.5); r=np.random.default_rng(2).standard_normal(L.shape).astype('f4'); r=cv2.GaussianBlur(r,(0,0),.9); r/=r.std(); new=(c+13+(d*1.6+np.abs(r)*4.5)[...,None]*np.array([.96,.98,1.])); c=c*(1-m[...,None])+new*m[...,None]; return cv2.imencode('.jpg',c.clip(0,255).astype('u1'),[1,94])[1].tobytes()
put=lambda V:np.stack([V[:,0]*HS,BC_-.001-(CR_-V[:,1])*HS,V[:,2]*HS-.0035],1); eyes_=put(HZ['eyes']); BB[74:76,:3,3]=eyes_ if eyes_[0][0]>0 else eyes_[::-1]
def hw(p): o=np.zeros((len(p['V']),len(names))); np.add.at(o,(np.arange(len(o))[:,None],p['J']),p['W']); return o/o.sum(1,keepdims=True)
nkl=lambda P:P[:,1]-NKY(P[:,2]); P=put(h0['V'].astype(float)); N=h0['N'].astype(float); lv=nkl(P); wn=1-ss(lv,.004,.050)
nf=body.F[(nkl(body.V)[body.F].max(1)<.075)&(limb[body.F].max(1)<.3)&(body.V[body.F][...,1].min(1)>1.30)]; from mathutils.bvhtree import BVHTree; BT=BVHTree.FromPolygons(body.V.tolist(),nf.tolist()); ax0=np.array([0,0,NK[2]+.012]); Pn=P.copy(); Nn=N.copy()
for i in np.where((wn>0)&(lv<.06))[0]:   # straight out from the middle of the neck to his own neck
    o=np.array([0,P[i,1],ax0[2]]); u=P[i]-o; u[1]=0; u/=np.linalg.norm(u)+1e-9; h=BT.ray_cast((o+u*.16).tolist(),(-u).tolist(),.16)
    if h[0] is not None: Pn[i]=np.array(h[0]); n_=np.array(h[1]); Nn[i]=n_*np.sign(n_@u or 1)
wb=wn[:,None]; P2_=P*(1-wb)+Pn*wb; print('neck moved to his own, most mm',(np.linalg.norm(P2_-P,axis=1).max()*1000).round(1)); N2_=nr(N*(1-wb)+Nn*wb)
rw,rD,rDN=ride(P2_,body); W_=hw(h0)*(1-wb)+rw*wb; k_=len(body.n); keep=((lv>-.012)&(np.hypot(P2_[:,0],P2_[:,2]-NK[2]-.005)<.135+np.maximum(lv-.03,0)*9))[h0['F']].all(1); print('head faces kept',keep.sum(),'of',len(keep))
SQ_=1.6   # the lower lids of the scanned faces barely rise; in a smile his eyes stayed as wide as before
for kk_ in('morph','mnorm'): h0[kk_]=[np.array(x_)*(SQ_ if n_.startswith('squint') else 1) for n_,x_ in zip(h0['mnames'],h0[kk_])]
mm=surf(P2_,h0['F'],W_,list(h0['mnames'])+body.n,np.concatenate([np.array(h0['morph'])*HS*(1-wb*.0)[None],rD*wb[None]]),np.concatenate([np.array(h0['mnorm']),rDN*wb[None]]),N2_)
sh_=.0085*ss(np.abs(mm.V[:,0]),.055,.072)*(1-ss(nkl(mm.V),-.014,-.004)); mm.V=mm.V-mm.N*sh_[:,None]; print('neck skin sunk under the shirt, points',int((sh_>.001).sum())); keepH=keep; hd=sub(mm,keep); hu_=h0['uv'][np.unique(h0['F'][keep])]; part(hd,'adam_head',hu_,hlift(h0['col']),h0['nrm'],rough=1.,mr=h0['mr'])
eg=np.load('/home/user/face/ex.npz')['body|grp|ears'][h0['vi']]>.5; EARS=[P2_[eg&(P2_[:,0]*s_>0)] for s_ in(1,-1)]
def mouthroom(p):   # behind his lips there was nothing: when he spoke one saw the street beside a bright tongue that filled the mouth. The tongue lies lower and in its own shade, and round it is the dark room of the mouth; one part, one picture
    im=cv2.imdecode(np.frombuffer(p['col'],'u1'),1).astype('f4'); h_,w_=im.shape[:2]; s_=max(8,w_//7); v_=np.linspace(0,1,h_)[:,None,None]**.8; strip=np.repeat(np.array([10.,12.,46.])*(1-v_)+np.array([2.,2.,4.])*v_,s_,1); im=np.concatenate([im*np.array([.33,.37,.50]),strip],1); fx=w_/(w_+s_); q=dict(p); q['col']=cv2.imencode('.jpg',im.clip(0,255).astype('u1'),[1,94])[1].tobytes()
    if p.get('nrm') is not None: nm=cv2.imdecode(np.frombuffer(p['nrm'],'u1'),1); s2=round(nm.shape[1]*s_/w_); q['nrm']=cv2.imencode('.png',np.concatenate([nm,np.repeat(np.repeat(np.array([[[255,128,128]]],'u1'),nm.shape[0],0),s2,1)],1))[1].tobytes()
    V=np.array(h0['V'],float); D=np.array(h0['morph'])[list(h0['mnames']).index('mouth_open')]; l=np.linalg.norm(D,axis=1); low=np.where(l>.8*l.max())[0]; lip=low[(abs(V[low,0])<.006)&(V[low,2]>V[low,2].max()-.022)]; Y=V[lip,1].max(); d=D[lip].mean(0); d[0]=0; xs=np.arange(0,.031,.005); zf=np.array([V[(abs(V[:,1]-Y)<.004)&(abs(abs(V[:,0])-x)<.0025),2].max() for x in xs])
    n_,r_=28,8; pts=[]; k=[]; vv=[]
    for r in range(r_+1):
        v=r/r_
        for a in np.arange(n_)/n_*2*np.pi: s=np.sin(a); x=.0245*np.cos(a)*(1+.45*np.sin(min(1,v*1.7)*np.pi/2)-.75*max(0,v-.6)); e=np.sin(min(1,v*2.)*np.pi/2)*(1-.8*max(0,v-.6)); pts.append([x,Y+((.0015+.019*e)*s if s>0 else (.0012+.016*e)*s),np.interp(min(abs(x),.0245),xs,zf)-.0075-.075*v]); k.append(max(0,-s)**.5*(1-.55*v) if s<0 else 0); vv.append(v)
    pts.append([0,Y,zf[0]-.088]); k.append(.25); vv.append(1.); B=np.array(pts); k=np.array(k); F=[]
    for r in range(r_):
        for a in range(n_): i=r*n_+a; j=r*n_+(a+1)%n_; F+=[[i,j,i+n_],[j,j+n_,i+n_]]
    F+=[[r_*n_+a,r_*n_+(a+1)%n_,len(B)-1] for a in range(n_)]; F=np.array(F); fn=np.cross(B[F[:,1]]-B[F[:,0]],B[F[:,2]]-B[F[:,0]]); mid=np.array([0,Y,0])-B[F].mean(1); mid[:,2]=0; out=(fn*mid).sum(1)<0; F[out]=F[out][:,::-1]; fn=np.cross(B[F[:,1]]-B[F[:,0]],B[F[:,2]]-B[F[:,0]]); N=np.zeros_like(B)
    for c in range(3): np.add.at(N,F[:,c],fn)
    N/=np.linalg.norm(N,axis=1)[:,None]+1e-12; T=np.array(p['V'],float); fr=ss(T[:,2],.085,.120); T=T-np.stack([0*fr,.0045+.002*fr,.004+0*fr],1); n0=len(T); q['V']=np.concatenate([T,B]); q['N']=np.concatenate([p['N'],N]); q['F']=np.concatenate([p['F'],F+n0]); uv=np.array(p['uv'],float)*[fx,1]; q['uv']=np.concatenate([uv,np.stack([np.full(len(B),fx+(1-fx)*.55),np.clip(np.array(vv),.02,.98)],1)])
    q['J']=np.concatenate([p['J'],np.repeat(p['J'][:1],len(B),0)]); q['W']=np.concatenate([p['W'],np.repeat(p['W'][:1],len(B),0)]); mo=[np.concatenate([np.array(m_),(k[:,None]*d if nm_=='mouth_open' else np.zeros_like(B))]) for nm_,m_ in zip(p['mnames'],p['morph'])]; q['morph']=mo; q['mnorm']=[np.concatenate([np.array(m_),np.zeros_like(B)]) for m_ in p['mnorm']]; q['rough']=1.; print('mouth: lips at',Y.round(4),'opens',d.round(4)); return q
HP_['woman_tongue']=mouthroom(HP_['woman_tongue'])
def lowerteeth(p):   # of the lower row only the front ones, a little deeper: a single one far back in the corner stood in the sun like a white post
    D=np.linalg.norm(np.array(p['morph'])[list(p['mnames']).index('mouth_open')],axis=1); lo=D>.4*D.max(); V=np.array(p['V'],float); print('lower teeth',int(lo.sum()),'points, y',V[lo][:,1].min().round(4),V[lo][:,1].max().round(4),'z',V[lo][:,2].max().round(4)); q=dict(p); V[lo,1]-=.0022; V[lo,2]-=.001; q['V']=V; F=np.array(p['F']); q['F']=F[~(lo[F].all(1)&(np.abs(V[F][...,0]).max(1)>.0125))]; print('faces',len(F),'->',len(q['F'])); return q
HP_['woman_teeth']=lowerteeth(HP_['woman_teeth'])
for a_ in('eyes','teeth','tongue','lash'):
    p=HP_['woman_'+a_]; n=len(p['V']); mo='morph' in p; m=surf(put(p['V'].astype(float)),p['F'],hw(p),p['mnames'] if mo else (),np.array(p['morph'])*HS if mo else None,np.array(p['mnorm']) if 'mnorm' in p else None,p['N']); part(m,'adam_'+a_,p['uv'],p['col'],p.get('nrm'),rough=p['rough'],**{k:p[k] for k in('two','alpha') if k in p})
np.savez('/tmp/ears.npz',l=EARS[0],r=EARS[1])
# the photographed neck ends above the breastbone: under it his own body goes on, in the colour the neck has at that side
lb_=nkl(body.V); fc_=body.F; vee_=(np.abs(body.V[fc_][...,0]).max(1)<.052)&(body.V[fc_][...,2].min(1)>NK[2]+.02)&(lb_[fc_].min(1)>-.130); k_=(lb_[fc_].max(1)<.030)&((lb_[fc_].min(1)>-.007)|vee_)&(limb[fc_].max(1)<.3)&(body.V[fc_][...,1].min(1)>(1.33-.14*vee_))&(np.hypot(body.V[fc_][...,0],body.V[fc_][...,2]-NK[2]).max(1)<.17+.06*vee_)&~(~vee_&(lb_[fc_].min(1)<.009)&(np.hypot(body.V[fc_][...,0],body.V[fc_][...,2]-NK[2]).max(1)>.102)); th=sub(body,k_); th.V=th.V-th.N*(.0016+.0050*(1-ss(nkl(th.V),-.003,.005))+.0022*ss(nkl(th.V),.016,.028)+.0075*ss(np.abs(th.V[:,0]),.055,.072)*(1-ss(nkl(th.V),-.014,-.004)))[:,None]   # on the shoulders, outside the band collar, it lies well under the shirt: else it came through beside the strap
hi_=cv2.imdecode(np.frombuffer(h0['col'],'u1'),1).astype('f4'); uf=hu_%1; lk=nkl(hd.V); q_=(lk<.030); cc_=cv2.GaussianBlur(hi_,(0,0),6)[(uf[q_][:,1]*(hi_.shape[0]-1)).astype(int),(uf[q_][:,0]*(hi_.shape[1]-1)).astype(int)]; aq=np.arctan2(hd.V[q_][:,0],hd.V[q_][:,2]-NK[2]+.012)
ab=(np.arange(256)+.5)/256*2*np.pi-np.pi; rowc=[]
for a in ab: w=np.exp(-(np.angle(np.exp(1j*(aq-a)))/.22)**2)+1e-6; rowc.append((cc_*w[:,None]).sum(0)/w.sum())
g_=np.random.default_rng(3).standard_normal((128,256)).astype('f4'); g_=cv2.GaussianBlur(g_,(0,0),.8); im2=np.repeat(np.array(rowc)[None],128,0)*(1+.018*g_/g_.std())[...,None]
at2=np.arctan2(th.V[:,0],th.V[:,2]-NK[2]+.012)/(2*np.pi)+.5; uvt=np.stack([at2,np.clip((nkl(th.V)+.10)/.16,0,1)],1); UF=uvt[th.F]; w_=np.ptp(UF[...,0],axis=1)>.5; UF[w_,:,0]=np.where(UF[w_,:,0]<.5,UF[w_,:,0]+1,UF[w_,:,0]); part(th,'adam_skin_neck',UF,cv2.imencode('.jpg',im2.clip(0,255).astype('u1'),[1,94])[1].tobytes(),rough=.62)
