# riglegs2.py : full trousers (own sculpt, legs apart) + the boots of the whole-man sculpt, on the leg bones, in the pose they were sculpted in
import numpy as np; from glb import read; import io; from PIL import Image
exec(open('riglegs.py').read().split("V,N,uv,F,g=read")[0])
def save(o,V,N,uv,F,W,g):
    u,i=np.unique(F,return_inverse=True); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True); np.savez(o,V=V[u],N=N[u],uv=uv[u],F=i.reshape(-1,3),J=i4[u],W=w4[u],Bind=Bd,**{k:np.frombuffer(v,'u1') for k,v in g.items()}); print(o,len(F))
V,N,uv,F,g=read('../agole/engines/out/trousers2_px.glb'); V=V*1.08; V[:,1]-=V[:,1].min(); V[:,1]+=.045; V[:,0]+=.004
# the sculpt leans: straightened front to back by its own middle line, waist to ankle
yy=np.linspace(V[:,1].min(),V[:,1].max(),24); mid=np.array([np.mean(np.percentile(V[abs(V[:,1]-a)<.03][:,2],[3,97])) for a in yy]); want=np.interp(yy,[.06,.10,.52,.95,1.06],[-.03,-.03,.012,-.005,.0]); V[:,2]+=np.interp(V[:,1],yy,want-mid)
JT={'l':[(.105,.95,.0),(.150,.53,.012),(.196,.10,-.03)]}; JT['r']=[(-a,b,c) for a,b,c in JT['l']]
J=lambda n,s:Bd[ix[n+'_'+s]][:3,3].copy()
for s in 'lr':
    h,k,a=[np.array(x) for x in JT[s]]; move(ix['thigh_'+s],turn(J('calf',s)-J('thigh',s),k-h),J('thigh',s),h); move(ix['calf_'+s],turn(J('foot',s)-J('calf',s),a-k),J('calf',s),k); A=J('foot',s); T=J('ball',s)-A; print(s,'ankle',A.round(3),'toe way',T.round(3))
    f=np.array([.03 if s=='l' else -.03,0,.13]); R=turn(T*[1,0,1],f); move(ix['foot_'+s],R,A,A); T=J('ball',s)-A; x=np.cross([0,1,0],nrm(f)); move(ix['foot_'+s],turn(T,f*np.linalg.norm(T)*.9/np.linalg.norm(f)-np.array([0,.062,0])),A,A)
r=V[:,0]<0; y=V[:,1]; W=np.zeros((len(V),len(nm))); hip=ss(y,.80,.99); kn=ss(y,.45,.61); sd=ss(V[:,0],-.03,.03)*ss(y,.66,.76); L_=np.where(y>.70,sd,(~r)*1.)
W[:,ix['pelvis']]=hip
for s,m in(('l',L_),('r',1-L_)): W[:,ix['thigh_'+s]]=(1-hip)*kn*m; W[:,ix['calf_'+s]]=(1-hip)*(1-kn)*m
# the cuffs lie on the shoes and go with them: on the shin alone they went into the floor when the foot tilted
cu=(1-ss(y,.055,.17))*.75
for s,m in(('l',L_),('r',1-L_)): W[:,ix['foot_'+s]]=cu*m; W[:,ix['calf_'+s]]*=1-cu; W[:,ix['thigh_'+s]]*=1-cu
# waist tucked in under the coat, seat kept clear of its back
c=ss(y,.62,.85); V[:,0]*=1-.10*c; V[:,2]*=1-.18*c; b=ss(y,.61,.76)*(V[:,2]<0); in_=ss(-V[:,2],-.025,.03)*(1-ss(abs(V[:,0]),.135,.175)); V[:,2]*=1-.38*b; e_=ss(y,.61,.75)*.5*in_+ss(y,.565,.645)*.55*(1-in_); lx=np.where(V[:,0]>0,1,-1)*np.interp(y,[.53,.95],[.150,.105]); V[:,0]+=(lx-V[:,0])*e_; V[:,2]+=(.012-V[:,2])*e_; 
for sd in(-1,1):   # a workman's trouser leg, not a tube: closer to the shin and the knee
    m=np.where((V[:,0]*sd>0)&(y>.10)&(y<.66))[0]; yb=np.linspace(.10,.66,15); cx=[np.median(V[m][abs(y[m]-t)<.03,0]) for t in yb]; cz=[(V[m][abs(y[m]-t)<.03,2].max()+V[m][abs(y[m]-t)<.03,2].min())/2 for t in yb]; q=.13*ss(y[m],.15,.25)*(1-ss(y[m],.55,.64)); V[m,0]+=(np.interp(y[m],yb,cx)-V[m,0])*q; V[m,2]+=(np.interp(y[m],yb,cz)-V[m,2])*q
k=(V[F][:,:,1]<.86).all(1); F=F[k]
cw=(1-ss(y,.12,.34))*.24; ax_=np.where(V[:,0]>0,1,-1)*.196; V[:,2]+=(-.022-V[:,2])*cw; V[:,0]+=(ax_-V[:,0])*cw*.6   # wide cuffs went into the hearth behind him
save('trousers.npz',V,N,uv,F,W,g)
raise SystemExit
V,N,uv,F,g=read('../agole/engines/out/full_px.glb'); V=V*2.03; V[:,1]-=V[:,1].min(); F=F[(V[F][:,:,1]<.125).all(1)]; col=np.asarray(Image.open(io.BytesIO(g['col'])).convert('RGB'),'f4'); c=col[(uv[F].mean(1)[:,1]*4095).astype(int).clip(0,4095),(uv[F].mean(1)[:,0]*4095).astype(int).clip(0,4095)]
W=np.zeros((len(V),len(nm)))
for s,m in(('l',V[:,0]>0),('r',V[:,0]<0)):
    A=J('foot',s); q=m&(V[:,1]<.125); lo,hi=V[q].min(0),V[q].max(0); heel=V[q&(V[:,2]<lo[2]+.07)]; V[q]+=np.array([A[0]-heel[:,0].mean(),0,A[2]-.055-lo[2]]); b=ss(V[:,2],A[2]+.085,A[2]+.125); W[m,ix['ball_'+s]]=b[m]; W[m,ix['foot_'+s]]=1-b[m]; print(s,'shoe',lo.round(3),hi.round(3))
save('boots.npz',V,N,uv,F,W,g)
