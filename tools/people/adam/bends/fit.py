from mhr import *; from scipy.spatial import cKDTree; import time
s=np.load('/home/user/adam/suit.npz'); V=s['V']*100; Q=s['Q']; nm=list(s['names']); J=s['B'][:,:3,3]*100; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]
def nrm(V,F): n=np.zeros_like(V); f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); [np.add.at(n,F[:,c],f) for c in range(3)]; return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
NV=nrm(V,T); W=s['W']; hand=W[:,[i for i,a in enumerate(nm) if a[:4] in('hand','inde','midd','ring','pink','thum')]].sum(1); head=W[:,nm.index('Head')]; foot=W[:,[nm.index('ball_l'),nm.index('ball_r')]].sum(1)
ok=(hand<.3)&(head<.3); idx=np.where(ok)[0][::4]; tr=cKDTree(V[ok]); okid=np.where(ok)[0]
jm={2:'thigh_l',3:'calf_l',4:'foot_l',18:'thigh_r',19:'calf_r',20:'foot_r',75:'upperarm_l',76:'lowerarm_l',78:'hand_l',39:'upperarm_r',40:'lowerarm_r',42:'hand_r'}; ji=list(jm); jt=torch.tensor(np.array([J[nm.index(jm[k])] for k in ji]),dtype=torch.float32)
sk0=None; p=torch.zeros(136,requires_grad=True); I=torch.zeros(45,requires_grad=True); S=torch.zeros(68,requires_grad=True); mask=torch.zeros(136); mask[:68]=1; mask[130:]=1; mask[54:59]=1; 
# points of MHR that count: not hands, not head
v0,st=run(np.zeros(136)); v0=v0[0]*100; li=M.character_torch.linear_blend_skinning; w=np.zeros((len(v0),127)); np.add.at(w,(li.vert_indices_flattened.numpy(),li.skin_indices_flattened.numpy()),li.skin_weights_flattened.numpy())
hm=w[:,42:74].sum(1)+w[:,78:110].sum(1); hd=w[:,113:].sum(1); mok=np.where((hm<.3)&(hd<.3))[0]; sel=torch.tensor(mok)
opt=torch.optim.Adam([dict(params=[p],lr=.02),dict(params=[I],lr=.05),dict(params=[S],lr=.01)]); t=time.time(); lam=None
Vt=torch.tensor(V,dtype=torch.float32); Nt=torch.tensor(NV,dtype=torch.float32)
for it in range(420):
    q=torch.cat([(p*mask),S])[None]; v,sk=M(I[None],q,torch.zeros(1,72),True); v=v[0]; j=sk[0,ji,:3]
    if it%10==0:
        vn=v.detach().numpy(); n=nrm(vn,F.astype(int)); D,i=tr.query(np.c_[vn[mok]],k=6); c=(n[mok][:,None]*NV[okid[i]]).sum(2); b=np.argmax(c-D*.08,1); a=okid[i[np.arange(len(i)),b]]; good=torch.tensor((c[np.arange(len(i)),b]>.5)&(D[np.arange(len(i)),b]<9)); A=torch.tensor(a)
        D2,i2=cKDTree(vn[mok]).query(V[idx]); B2=torch.tensor(mok[i2])
    e=((v[sel]-Vt[A])*Nt[A]).sum(1)[good]; ls=(e**2).mean(); e2=((v[B2]-Vt[idx])*Nt[idx]).sum(1); l2=(e2**2).clamp(max=25).mean(); lj=((j-jt)**2).sum(1).mean(); k=1. if it<150 else .15
    L=ls+l2+k*lj+.02*(I**2).sum()+3*(S**2).sum()+ (.8 if it<150 else .3)*((p[6:]*mask[6:])**2).sum(); opt.zero_grad(); L.backward(); opt.step()
    if it%60==0 or it==419: print(it,round(time.time()-t),'surface mm',(ls.item()**.5*10,l2.item()**.5*10),'joints cm',lj.item()**.5)
np.savez('/tmp/mhr_adam/fit.npz',p=(p*mask).detach().numpy(),I=I.detach().numpy(),S=S.detach().numpy(),mok=mok,mw=w); v=v.detach().numpy()/100
a=save(v,'/tmp/vwa/f0.bin'); b=save(V/100,'/tmp/vwa/f1.bin',T); sheet([dict(m,az=z,d=4,at=[0,.9,0],el=4) for m in(a,b) for z in(0,45,90,180)],'/tmp/vwa/fit.jpg',4,400,560)
