# clothfit.py : her clothes take the shape of the sculpted ones (folds, belt, drape). First her limbs are laid as the sculpt's, then the cloth is drawn onto it, then all goes back to the bind pose.
import sys,json,numpy as np,cv2,bpy; exec(open('bind.py').read().split('# ---- pieces')[0].replace("sys.argv[1]","'ex.npz'")); from scipy.optimize import least_squares
SW,JE='toigo_fisherman_sweater','punkduck_female_tight_jeans'; ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
s=np.load('sf.npz'); SV,SF=s['V'].copy(),s['F']; k=1.715/np.ptp(SV[:,1]); SV=(SV-[0,SV[:,1].min(),0])*k; SV[:,2]+=.03; im=cv2.imdecode(s['col'],1); uvc=(s['uv'][SF].mean(1)*im.shape[0]).astype(int).clip(0,im.shape[0]-1); fc=im[uvc[:,1],uvc[:,0]].astype(float); C=SV[SF].mean(1); SN=nr(np.cross(SV[SF[:,1]]-SV[SF[:,0]],SV[SF[:,2]]-SV[SF[:,0]])+1e-12)
par2={b:None for b in bn}; idx={b:i for i,b in enumerate(bn)}; alias={'root':'Root','Head':'head'}
bones=['pelvis','spine_01','spine_02','spine_03','clavicle_l','clavicle_r','upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','foot_l','upperarm_r','lowerarm_r','hand_r','thigh_r','calf_r','foot_r','neck_01','Head']; pa={a:nm[par[ix[a]]] for a in bones}
free=['spine_01','spine_03','clavicle_l','upperarm_l','lowerarm_l','hand_l','thigh_l','calf_l','clavicle_r','upperarm_r','lowerarm_r','hand_r','thigh_r','calf_r','foot_l','foot_r']
def pose(x):
    T={'Root':np.eye(4)}; g=np.eye(4); g[:3,3]=x[:3]
    for a in nm:
        p=nm[par[ix[a]]] if par[ix[a]]>=0 else None; M=T[p] if p in T else g
        if a in free: r=x[3+free.index(a)*3:][:3]; L=np.eye(4); L[:3,:3]=R.from_rotvec(r).as_matrix(); L[:3,3]=J[ix[a]]-L[:3,:3]@J[ix[a]]; M=M@L
        T[a]=M
    return T
def skinM(T,W): return np.einsum('vb,bij->vij',W,np.stack([T.get({'root':'Root','head':'Head'}.get(b,b),np.eye(4)) if {'root':'Root','head':'Head'}.get(b,b) in T else T['Root'] for b in bn]))
P={}
for n in(SW,JE,'body','shoes04'): P[n]=(sc(d[n+'|V']),d[n+'|W']/d[n+'|W'].sum(1,keepdims=True),d[n+'|Q'])
def vn(V,Q): o=np.zeros_like(V); f=np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]]); [np.add.at(o,Q[:,j],f) for j in range(4)]; return nr(o+1e-12)
hand=np.array([b[:4] in('hand','inde','midd','ring','pink','thum') for b in bn]); hv=P['body'][1][:,hand].sum(1)>.6; rg=np.random.default_rng(0)
pts=[];nrs=[];ws=[]
for n,m in((SW,1000),(JE,900),('body',240)):
    V,W,Q=P[n]; N=vn(V,Q); i=rg.choice(np.where(hv)[0] if n=='body' else len(V),m,False); pts.append(V[i]); nrs.append(N[i]); ws.append(W[i])
pts,nrs,ws=map(np.concatenate,(pts,nrs,ws)); nk=.05; tr=cKDTree(np.c_[C,SN*nk])
def res(x):
    M=skinM(pose(x),ws); q=np.einsum('vij,vj->vi',M[:,:3,:3],pts)+M[:,:3,3]; n=np.einsum('vij,vj->vi',M[:,:3,:3],nrs); d_,i=tr.query(np.c_[q,n*nk]); return np.r_[np.minimum(d_,.06)*30,x[3:]*.05]
x=np.zeros(3+3*len(free)); 
for s_,sg in(('l',1),('r',-1)):
    v=nr(J[ix['lowerarm_'+s_]]-J[ix['upperarm_'+s_]]); t=nr(np.array([sg*.10,-1,.0])); r=np.cross(v,t); x[3+free.index('upperarm_'+s_)*3:][:3]=nr(r)*np.arccos(v@t); Rm=R.from_rotvec(nr(r)*np.arccos(v@t)).as_matrix(); v2=nr(Rm@(J[ix['hand_'+s_]]-J[ix['lowerarm_'+s_]])); t2=nr(np.array([sg*.03,-1,.12])); r2=np.cross(v2,t2); w=nr(r2)*np.arccos(v2@t2); x[3+free.index('lowerarm_'+s_)*3:][:3]=Rm.T@w
print('start',(res(x)[:len(pts)]/30).mean()); 
o=least_squares(res,x,loss='soft_l1',f_scale=.4,max_nfev=14,diff_step=2e-3); x=o.x; print('laid',(res(x)[:len(pts)]/30).mean()); T=pose(x)
for i,a in enumerate(free): print(a,np.degrees(x[3+i*3:][:3]).round(0),end='; ')
np.savez('/tmp/cf1.npz',x=x,k=k)
for n in P: V,W,Q=P[n]; M=skinM(T,W); np.savez(f'/tmp/cf_{n}.npz',V=np.einsum('vij,vj->vi',M[:,:3,:3],V)+M[:,:3,3],M=M,Q=Q,W=W,V0=V)
np.savez('/tmp/cf_s.npz',V=SV,F=SF,fc=fc,SN=SN,C=C)
