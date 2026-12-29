# headjoin.inc.py : his own head (head.pkl, built in the clean head's frame) set on his neck: right size, neck skin runs under the collar band, all face movements kept
import pickle,bpy
HZ=pickle.load(open('/home/user/face/head.pkl','rb')); HP_={p['name']:p for p in HZ['parts']}; h0=HP_['woman_head']; HS=globals().get('HEADSIZE',.94); CR_=float(h0['V'][:,1].max()); BC_=float(body.V[:,1].max())
put=lambda V:np.stack([V[:,0]*HS,BC_-.001-(CR_-V[:,1])*HS,V[:,2]*HS-.0035],1); eyes_=put(HZ['eyes']); BB[74:76,:3,3]=eyes_ if eyes_[0][0]>0 else eyes_[::-1]
def hw(p): o=np.zeros((len(p['V']),len(names))); np.add.at(o,(np.arange(len(o))[:,None],p['J']),p['W']); return o/o.sum(1,keepdims=True)
nkl=lambda P:P[:,1]-(NK[1]-.005-.27*(P[:,2]-NK[2])); P=put(h0['V'].astype(float)); N=h0['N'].astype(float); lv=nkl(P); wn=1-ss(lv,.004,.050)
nf=body.F[(nkl(body.V)[body.F].max(1)<.075)&(limb[body.F].max(1)<.3)&(body.V[body.F][...,1].min(1)>1.36)]; from mathutils.bvhtree import BVHTree; BT=BVHTree.FromPolygons(body.V.tolist(),nf.tolist()); ax0=np.array([0,0,NK[2]+.012]); Pn=P.copy(); Nn=N.copy()
for i in np.where((wn>0)&(lv<.06))[0]:   # straight out from the middle of the neck to his own neck
    o=np.array([0,P[i,1],ax0[2]]); u=P[i]-o; u[1]=0; u/=np.linalg.norm(u)+1e-9; h=BT.ray_cast((o+u*.16).tolist(),(-u).tolist(),.16)
    if h[0] is not None: Pn[i]=np.array(h[0]); n_=np.array(h[1]); Nn[i]=n_*np.sign(n_@u or 1)
wb=wn[:,None]; P2_=P*(1-wb)+Pn*wb; print('neck moved to his own, most mm',(np.linalg.norm(P2_-P,axis=1).max()*1000).round(1)); N2_=nr(N*(1-wb)+Nn*wb)
rw,rD,rDN=ride(P2_,body); W_=hw(h0)*(1-wb)+rw*wb; k_=len(body.n); keep=((lv>-.012)&(np.hypot(P2_[:,0],P2_[:,2]-NK[2]-.005)<.085+np.maximum(lv-.03,0)*9))[h0['F']].all(1); print('head faces kept',keep.sum(),'of',len(keep))
mm=surf(P2_,h0['F'],W_,list(h0['mnames'])+body.n,np.concatenate([np.array(h0['morph'])*HS*(1-wb*.0)[None],rD*wb[None]]),np.concatenate([np.array(h0['mnorm']),rDN*wb[None]]),N2_)
keepH=keep; hd=sub(mm,keep); hu_=h0['uv'][np.unique(h0['F'][keep])]; part(hd,'adam_head',hu_,h0['col'],h0['nrm'],rough=1.,mr=h0['mr'])
eg=np.load('/home/user/face/ex.npz')['body|grp|ears'][h0['vi']]>.5; EARS=[P2_[eg&(P2_[:,0]*s_>0)] for s_ in(1,-1)]
for a_ in('eyes','teeth','tongue','lash'):
    p=HP_['woman_'+a_]; n=len(p['V']); mo='morph' in p; m=surf(put(p['V'].astype(float)),p['F'],hw(p),p['mnames'] if mo else (),np.array(p['morph'])*HS if mo else None,np.array(p['mnorm']) if 'mnorm' in p else None,p['N']); part(m,'adam_'+a_,p['uv'],p['col'],p.get('nrm'),rough=p['rough'],**{k:p[k] for k in('two','alpha') if k in p})
np.savez('/tmp/ears.npz',l=EARS[0],r=EARS[1])
