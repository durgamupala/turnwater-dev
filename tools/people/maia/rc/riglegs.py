# riglegs.py : trousers and boots on the leg bones. env SRC=full uses the whole-man sculpt's legs, otherwise trousers2 + boot
import os,numpy as np; from glb import read
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nrm=lambda v:v/np.linalg.norm(v)
sk=np.load('skel.npz'); nm=list(sk['names']); ix={a:i for i,a in enumerate(nm)}; par=sk['parent']; Bd=np.load('hands.npz')['Bind'].copy(); kids={i:[k for k in range(len(nm)) if par[k]==i] for i in range(len(nm))}
def turn(a,b): a,b=nrm(a),nrm(b); c=np.cross(a,b); K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]); return np.eye(3)+K+K@K/(1+a@b)
def move(i,R,p,q):
    Bd[i][:3,:3]=R@Bd[i][:3,:3]; Bd[i][:3,3]=R@(Bd[i][:3,3]-p)+q
    for k in kids[i]: move(k,R,p,q)
V,N,uv,F,g=read('../agole/engines/out/full_px.glb'); V=V*2.03; V[:,1]-=V[:,1].min(); V[:,2]+=.055; SHO=.145
JT={'l':[(.115,.962,.0),(.140,.525,.012),(.190,.085,-.04)],'r':[(-.115,.962,.0),(-.150,.525,.012),(-.200,.085,-.04)]}
F=F[(V[F][:,:,1]<.60).all(1)]
for s in 'lr':
    h,k,a=[np.array(x) for x in JT[s]]; J=lambda n:Bd[ix[n+'_'+s]][:3,3].copy(); H,K,A=J('thigh'),J('calf'),J('foot'); move(ix['thigh_'+s],turn(K-H,k-h),H,h); K,A=J('calf'),J('foot'); move(ix['calf_'+s],turn(A-K,a-k),K,k)
    A,T=J('foot'),J('ball'); print(s,'ankle',A.round(3),'want',a); move(ix['foot_'+s],turn((T-A)*[1,0,1]+1e-9,np.array([.025 if s=='l' else -.025,0,.13])),A,a)
W=np.zeros((len(V),len(nm))); y=V[:,1]; r=V[:,0]<0; up=ss(y,.45,.59); ft=1-ss(y,.075,.125); ball=ft*ss(V[:,2],.055,.095)
for s,m in(('l',~r),('r',r)): W[m,ix['thigh_'+s]]=up[m]; W[m,ix['calf_'+s]]=((1-up)*(1-ft))[m]; W[m,ix['foot_'+s]]=(ft-ball)[m]; W[m,ix['ball_'+s]]=ball[m]
u,i=np.unique(F,return_inverse=True); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); np.savez('legs.npz',V=V[u],N=N[u],uv=uv[u],F=i.reshape(-1,3),J=i4[u],W=w4[u],Bind=Bd,**{k:np.frombuffer(v,'u1') for k,v in g.items()}); print(len(F))
