# mhead_fit.py SCULPT.npz MARKS3.npy OUT.npz : Maia's clean head (lids and lips that move, own ears) drawn onto her sculpted face. All places come from the marks, none is written in metres of another head
import bpy,sys; A_=sys.argv; from rig import *
import scipy.sparse as sp; from scipy.sparse.linalg import splu; from scipy.interpolate import RBFInterpolator as RBF; from mathutils.bvhtree import BVHTree; ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
V0=sc(d['body|V']); Qa=d['body|Q']; g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); reg=g&(V0[:,1]>1.03)&(np.abs(V0[:,0])<.13); Q=Qa[reg[Qa].all(1)]; vi=np.unique(Q); re=np.full(len(V0),-1); re[vi]=np.arange(len(vi)); Q=re[Q]; X=V0[vi].copy(); n=len(X)
E=np.unique(np.sort(np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]),1),axis=0); E=E[E[:,0]!=E[:,1]]; A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); A=(A>0).astype(float); L=sp.diags(np.asarray(A.sum(1)).ravel())-A
def nor(X):
    o=np.zeros_like(X); f=np.cross(X[Q[:,2]]-X[Q[:,0]],X[Q[:,3]]-X[Q[:,1]]); [np.add.at(o,Q[:,j],f) for j in range(4)]; return nr(o+1e-12)
s=np.load(A_[1]); SV,SF=s['V'].astype(float),s['F']; a=np.load(A_[2]); b=np.load('lmk/clean3.npy'); rim=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
lid=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
ok=~(np.isnan(a[:,0])|np.isnan(b[:,0])); ok[468:]=False; core=ok.copy(); core[rim]=False; eyeball=[i for i in range(468) if i in lid]; stiff=core.copy(); stiff[lid]=False
def sim(a,b):
    ma,mb=a.mean(0),b.mean(0); U,D_,Vt=np.linalg.svd((b-mb).T@(a-ma)); S_=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); R_=U@S_@Vt; k=(D_*np.diag(S_)).sum()/((a-ma)**2).sum(); return k,R_,mb-k*R_@ma
k,Rm,t=sim(a[stiff],b[stiff]); SV=k*SV@Rm.T+t; a=k*a@Rm.T+t; EYE=(b[133]+b[362])/2; U_=np.linalg.norm(b[33]-b[263]); print('size x',round(float(k),4),'turn',np.degrees(np.arccos((np.trace(Rm)-1)/2)).round(1),'eyes apart, hers / the clean head mm',(np.linalg.norm(a[33]-a[263])*1000).round(1),(U_*1000).round(1),'chin below eyes',((a[152]-a[[133,362]].mean(0))[1]*1000).round(1),((b[152]-EYE)[1]*1000).round(1),'marks apart mm',(np.linalg.norm(a[core]-b[core],axis=1).mean()*1000).round(1))
# colour of the sculpt: which faces are hair, which cloth
SC=cv2.imdecode(s['col'],1); uvc=(s['uv'][SF].mean(1)*SC.shape[0]).astype(int).clip(0,SC.shape[0]-1); fc=SC[uvc[:,1],uvc[:,0]].astype(float); lum=fc.mean(1); hairf=(lum<62)&(np.ptp(fc,axis=1)<30); green=(fc[:,1]-fc[:,2])>4; SN=nr(np.cross(SV[SF[:,1]]-SV[SF[:,0]],SV[SF[:,2]]-SV[SF[:,0]])+1e-15); cen=SV[SF].mean(1); print('hair faces',hairf.mean().round(2),'cloth',green.mean().round(2))
N0=nor(X); T4=BVHTree.FromPolygons(X.tolist(),Q.tolist()); vis=np.zeros(n)
for i in range(n):
    for dr in((0,0,1),(.6,0,.8),(-.6,0,.8),(0,-.5,.86),(0,.5,.86),(1,0,0),(-1,0,0),(0,0,-1),(.7,0,-.7),(-.7,0,-.7),(0,-.9,.3)):
        if N0[i]@dr>-.05 and T4.ray_cast((X[i]+N0[i]*.0006).tolist(),dr)[0] is None: vis[i]+=1
skin=vis>=1; ear=(d['body|grp|ears'][vi]>.5)
# ears: her own clean ears, moved, turned and sized as one piece onto the sculpted ones
hard=np.zeros(n); tgt=X.copy(); fit0=np.where(stiff)[0]; f0=RBF(b[fit0],a[fit0]-b[fit0],kernel='thin_plate_spline',smoothing=1e-4)
for sd in(1,-1):
    e=np.where(ear&(X[:,0]*sd>0))[0]; o=vis[e]>0; c=X[e].mean(0); h=np.ptp(X[e][:,1]); er=(np.abs(cen-c)<[.03,h*.75,h*.6]).all(1)&~hairf&~green&(cen[:,0]*sd>np.abs(c[0])-.022); Es,En=cen[er],SN[er]
    if er.sum()<200: print('no ear in the sculpt',sd,er.sum()); hard[e]=1; continue
    st=cKDTree(Es); kk=1.; Rr=np.eye(3); top=np.sort(Es[:,0]*sd)[int(len(Es)*.97)]*sd; tt=np.array([(top-np.max(X[e][:,0]*sd)*sd)*.8,0,0])
    for it in range(90):
        Z=kk*X[e]@Rr.T+tt; M0=N0[e]@Rr.T; lim=np.interp(it,[0,90],[.016,.004]); D_,i_=st.query(Z,k=16); al=(En[i_]*M0[:,None]).sum(2); dd=np.where(al>.4,D_,9); c_=dd.argmin(1); r_=np.arange(len(e)); ok_=o&(dd[r_,c_]<lim)
        if ok_.sum()<30: break
        k2,R2,t2=sim(X[e][ok_],Es[i_[r_,c_]][ok_]); k2=float(np.clip(k2,1.16,1.18)); kk,Rr=k2,R2; tt=Es[i_[r_,c_]][ok_].mean(0)-kk*Rr@X[e][ok_].mean(0)
    Z=kk*X[e]@Rr.T+tt; print('ear',sd,'size',round(kk,3),'turn',np.degrees(np.arccos(np.clip((np.trace(Rr)-1)/2,-1,1))).round(0),'fits',ok_.mean().round(2),'moved mm',((Z-X[e]).mean(0)*1000).round(1)); tgt[e]=Z; hard[e]=1
# lids as open as in the photograph
ph=np.load('lmk/close_2.npy'); s1=np.c_[ph[:468,0],-ph[:468,1]]; st_=[i for i in np.where(stiff)[0]]; Aff=np.linalg.lstsq(np.c_[s1[st_],np.ones(len(st_))],a[st_][:,:2],rcond=None)[0]; rs=RBF(s1[st_],a[st_][:,:2]-np.c_[s1[st_],np.ones(len(st_))]@Aff,kernel='thin_plate_spline',smoothing=50)
for L_,c0,c1 in(([i for i in lid if b[i,0]>0],362,263),([i for i in lid if b[i,0]<0],133,33)):
    f2=np.c_[s1[L_],np.ones(len(L_))]@Aff+rs(s1[L_]); zc=np.median(a[[c0,c1],2]-b[[c0,c1],2]); a[L_,:2]=f2; a[L_,2]=b[L_,2]+zc; ok[L_]=True; print('eye opening mm',((a[159]-a[145] if c0==133 else a[386]-a[374])[1]*1000).round(1),'width',(np.linalg.norm(a[c0]-a[c1])*1000).round(1),'clean',(np.linalg.norm(b[c0]-b[c1])*1000).round(1))
use=ok.copy(); use[rim]=False; fit=np.where(use)[0]; dv=a[fit]-b[fit]; nn=cKDTree(b[fit]).query(b[fit],k=9)[1]; r=np.linalg.norm(dv-np.median(dv[nn[:,1:]],1),axis=1); fit=np.array([i for i,x in zip(fit,r) if x<(.0035 if i not in lid else .02)]); low=np.where(X[:,1]<1.10)[0][::25]; es=np.where(hard>0)[0][::25]
src=np.r_[b[fit],X[low],X[es]]; dst=np.r_[a[fit],X[low],tgt[es]]; _,ui=np.unique(src.round(5),axis=0,return_index=True); f=RBF(src[ui],dst[ui]-src[ui],kernel='thin_plate_spline',smoothing=2e-6); D=f(X); fcx=b[[4,10,152]].mean(0); q=ss(-np.linalg.norm((X-fcx)*[1,.9,1],axis=1),-.155,-.075); de=cKDTree(X[hard>0]).query(X)[0]; q=np.maximum(q,ss(-de,-.05,-.015))[:,None]; mv=(a[fit]-b[fit]).mean(0); up=ss(X[:,1],1.10,1.17)[:,None]; Y=X+up*(D*q+mv*(1-q))
near_ear=np.zeros(len(SF),bool)
for sd in(1,-1): e=hard.astype(bool)&(X[:,0]*sd>0); lo,hi=tgt[e].min(0)-.004,tgt[e].max(0)+.004; near_ear|=((cen>lo)&(cen<hi)).all(1)
okf=np.where(~near_ear)[0]; Bn=BVHTree.FromPolygons(SV.tolist(),SF[okf].tolist()); marks=cKDTree(X).query(b[fit])[1]; chin=a[152]; hairline=a[10,1]
for it,(lam,far) in enumerate([(30,.008),(12,.006),(5,.005),(2,.004),(1,.003),(.6,.003)]):
    Ny=nor(Y); w=np.zeros(n); G_=Y.copy()
    for i in np.where(skin&(Y[:,1]>chin[1]-.035)&(hard<1))[0]:
        p,_,fi,dd=Bn.find_nearest(Y[i].tolist(),far*2)
        if p is None: continue
        fi=okf[fi]
        if hairf[fi] and not(abs(p[0])<.045 and p[2]>chin[2]-.03) or green[fi] or SN[fi]@Ny[i]<.6: continue
        G_[i]=np.array(p); w[i]=ss(-dd,-far*2,-far)
    ne=np.minimum(np.linalg.norm(Y-a[[159,145]].mean(0),axis=1),np.linalg.norm(Y-a[[386,374]].mean(0),axis=1)); w*=ss(ne,.010,.016); w*=ss(de,.002,.010); w[(Y[:,2]<J[ix['Head']][2])]*=.15
    M=sp.diags(w+1e-4)+lam*(L.T@L)*.02; mk=np.zeros(n); mk[marks]=.6 if it<3 else .15; near=np.array([ne[m] for m in marks])<.015; mk[marks[near]]=1.; mk=np.where(hard>0,30.,mk); tg=Y.copy(); tg[marks]=a[fit]; tg[hard>0]=tgt[hard>0]; M=M+sp.diags(mk+(Y[:,1]<1.10)*50.); rhs=w[:,None]*(G_-Y)+mk[:,None]*(tg-Y); lu=splu(M.tocsc()); Y=Y+np.stack([lu.solve(rhs[:,j]) for j in range(3)],1); print(it,'miss mm',(np.linalg.norm(G_-Y,axis=1)[w>.5].mean()*1000).round(2),'points',(w>.5).sum(),'marks',(np.linalg.norm(Y[marks]-a[fit],axis=1).mean()*1000).round(2))
for _ in range(25):   # small pits the sculptor left
    De=Y-X; av=(A@De)/np.asarray(A.sum(1)); r=np.linalg.norm(De-av,axis=1); m=ss(r,.00015,.0006)*(hard<1)*ss(ne,.013,.019)*ss(np.linalg.norm(Y-a[[4,2,164]].mean(0),axis=1),.040,.052)*ss(np.linalg.norm((Y-a[[13,14]].mean(0))*[.8,1.6,1],axis=1),.020,.028); Y=Y+(av-De)*m[:,None]
# under the hair the skull lies about 11 mm below what the sculptor saw; the bundle of hair behind counts more
o_=np.array([0,(a[33,1]+a[263,1])/2+.012,Y[Y[:,1]>a[33,1]][:,2].mean()]); BS=BVHTree.FromPolygons(SV.tolist(),SF.tolist()); dr=nr(Y-o_); rr=np.linalg.norm(Y-o_,axis=1); lim=rr.copy()
for i in np.where(skin&(Y[:,1]>a[33,1]+.01)&(hard<1))[0]:
    h=BS.ray_cast((o_+dr[i]*.3).tolist(),(-dr[i]).tolist(),.3)
    if h[0] is not None and hairf[h[2]]: lim[i]=min(rr[i],np.linalg.norm(np.array(h[0])-o_)-.011)
cut_=(rr-lim)*ss(Y[:,1],a[10,1]-.004,a[10,1]+.022 if True else 0)
for _ in range(40): cut_=.5*cut_+.5*(A@cut_)/np.asarray(A.sum(1)).ravel()
Y=Y-dr*(cut_*skin)[:,None]; print('skull drawn in, mm',(cut_.max()*1000).round(1))
full_=V0.copy(); full_[vi]=Y; print('moved most mm',(np.linalg.norm(Y-X,axis=1).max()*1000).round(1),'chin to crown',(full_[g][:,1].max()-full_[g&(np.abs(V0[:,0])<.02)&(V0[:,2]>.07)&(V0[:,1]<1.19)&(V0[:,1]>1.13)][:,1].min()).round(3)); np.savez(A_[3],open_=np.array([(a[159]-a[145])[1]/(b[159]-b[145])[1],(a[386]-a[374])[1]/(b[386]-b[374])[1]]),b=b,V=full_,vi=vi,Q=Q,X=X,a=a,k=k,R=Rm,t=t,vis=vis,ear=ear,SV=SV,SF=SF,hairf=hairf,green=green)
