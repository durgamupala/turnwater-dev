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
