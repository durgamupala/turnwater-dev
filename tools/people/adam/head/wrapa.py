# wrap.py SCULPT.npz SCULPT_MARKS.npy OUT.npz : the clean head (one skin with neck and chest, lids and lips that move) drawn onto the sculpted face
import bpy,sys,numpy as np,scipy.sparse as sp,cv2,io; from scipy.sparse.linalg import splu; from scipy.interpolate import RBFInterpolator as RBF; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree
exec(open('bind.py').read().split('# ---- pieces')[0].replace("sys.argv[1]","'ex.npz'")); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
V0=sc(d['body|V']); Q=d['body|Q']; g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); reg=g&(V0[:,1]>1.36)&(np.abs(V0[:,0])<.16); fq=reg[Q].all(1); Q=Q[fq]; vi=np.unique(Q); re=np.full(len(V0),-1); re[vi]=np.arange(len(vi)); Q=re[Q]; X=V0[vi].copy(); n=len(X)
E=np.unique(np.sort(np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]),1),axis=0); E=E[E[:,0]!=E[:,1]]; A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); L=sp.diags(np.asarray(A.sum(1)).ravel())-A
def nor(X):
    o=np.zeros_like(X); f=np.cross(X[Q[:,2]]-X[Q[:,0]],X[Q[:,3]]-X[Q[:,1]]); [np.add.at(o,Q[:,j],f) for j in range(4)]; return nr(o+1e-12)
# the sculpt to her size: marks on marks
s=np.load(sys.argv[1]); SV,SF=s['V'],s['F']; a=np.load(sys.argv[2]); b=np.load('l3_mh.npy'); ok=~(np.isnan(a[:,0])|np.isnan(b[:,0])); eyein=set([33,133,263,362,159,145,386,374]); rim=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
ok[468:]=False; core=ok.copy(); core[rim]=False
def sim(a,b):
    ma,mb=a.mean(0),b.mean(0); U,D,Vt=np.linalg.svd((b-mb).T@(a-ma)); S_=np.diag([1,1,np.sign(np.linalg.det(U@Vt))]); R_=U@S_@Vt; k=(D*np.diag(S_)).sum()/((a-ma)**2).sum(); return k,R_,mb-k*R_@ma
k,Rm,t=sim(a[core],b[core]); 
# her head's real size: 13.2 cm between the cheekbones' outer marks would be wide; eyes 6.2 cm apart as in life
eye=np.linalg.norm((a[[33,133]].mean(0)-a[[263,362]].mean(0))*k); k2=k*float(sys.argv[4] if len(sys.argv)>4 else .0615)/eye; mb=b[core].mean(0); t=mb-k2*Rm@a[core].mean(0); k=k2; SV=k*SV@Rm.T+t; a=k*a@Rm.T+t; print('size x',k.round(4),'turn',np.degrees(np.arccos((np.trace(Rm)-1)/2)).round(1),'chin to crown',(SV[np.abs(SV[:,0])<.03][:,1].max()-a[152,1]).round(3))
SC=cv2.imdecode(s['col'],1); uvc=(s['uv'][SF].mean(1)*SC.shape[0]).astype(int).clip(0,SC.shape[0]-1); fc=SC[uvc[:,1],uvc[:,0]].astype(float); lum=fc.mean(1); green=fc[:,1]-fc[:,2]; _c=SV[SF].mean(1); hairf=(lum<66)&(fc.max(1)-fc.min(1)<30)&~((_c[:,2]>.052)&(_c[:,1]<1.615))&(_c[:,1]>1.49); B=BVHTree.FromPolygons(SV.tolist(),SF.tolist()); SN=nr(np.cross(SV[SF[:,1]]-SV[SF[:,0]],SV[SF[:,2]]-SV[SF[:,0]]))
# inside of mouth, nose and lid pockets only follow
N0=nor(X); T4=BVHTree.FromPolygons(X.tolist(),Q.tolist()); vis=np.zeros(n)
for i in range(n):
    c=0
    for dr in((0,0,1),(.6,0,.8),(-.6,0,.8),(0,-.5,.86),(0,.5,.86),(1,0,0),(-1,0,0),(0,0,-1),(.7,0,-.7),(-.7,0,-.7),(0,-.9,.3)):
        if N0[i]@dr>-.05 and T4.ray_cast((X[i]+N0[i]*.0006).tolist(),dr)[0] is None: c+=1
    vis[i]=c
skin=vis>=1; NAPE=1.482; print('open skin',skin.sum(),'of',n)
# ears: her own clean ear, moved, turned and sized as one piece onto the sculpted one, then the skin round it follows
eg=d['body|grp|ears'][vi]; hard=np.zeros(n); tgt=X.copy(); SC_=SV[SF].mean(1); skinf=~hairf&(green<12); st=cKDTree(SC_[skinf]); sn=SN[skinf]; sc_=SC_[skinf]
for sd in(1,-1):
    e=np.where((eg>.5)&(X[:,0]*sd>0))[0]; o=vis[e]>0; er=(sc_[:,1]>1.535)&(sc_[:,1]<1.607)&(sc_[:,0]*sd>.07)&(sc_[:,2]<.056); Es,En=sc_[er],sn[er]; st=cKDTree(Es)
    kk=1.18; Rr=np.eye(3); c0=X[e].mean(0); lo,hi=X[e].min(0),X[e].max(0); tt=np.array([sd*.089,1.571,.036])-kk*np.array([sd*(np.abs(X[e][:,0]).mean()),(lo[1]+hi[1])/2,(lo[2]+hi[2])/2])
    for it in range(80):
        Z=kk*X[e]@Rr.T+tt; M0=N0[e]@Rr.T; lim=np.interp(it,[0,80],[.02,.005]); D_,i_=st.query(Z,k=16); al=(En[i_]*M0[:,None]).sum(2); r_=np.arange(len(e)); c_=np.where(al>.4,D_,9).argmin(1); ok_=o&(np.where(al>.4,D_,9)[r_,c_]<lim); q1=Es[i_[r_,c_]][ok_]; p1=X[e][ok_]
        zt=cKDTree(Z[o]); D2,i2=zt.query(Es); ok2=D2<lim; p2=X[e][o][i2[ok2]]; q2=Es[ok2]; P_=np.r_[p1,p2]; Q_=np.r_[q1,q2]; _,Rr,_=sim(P_,Q_); tt=Q_.mean(0)-kk*Rr@P_.mean(0)
    Z=kk*X[e]@Rr.T+tt; D_=D2[ok2]; print('turn',np.degrees(np.arccos((np.trace(Rr)-1)/2)).round(0),Z.min(0).round(3),Z.max(0).round(3),end=' '); ok_=ok2
    print('ear',sd,'size',round(float(kk),3),'fits',ok_.mean().round(2),'miss mm',(D_.mean()*1000).round(2),'at',Z.mean(0).round(3)); tgt[e]=Z; hard[e]=1
earf=np.zeros(len(SF),bool)
for sd in(1,-1): earf|=(SC_[:,0]*sd>.069)&(SC_[:,1]>1.532)&(SC_[:,1]<1.61)&(SC_[:,2]<.062)&~hairf
nof=np.where(~earf)[0]; Bn=BVHTree.FromPolygons(SV.tolist(),SF[nof].tolist()); es=np.where(hard>0)[0]; es=es[::len(es)//60]
# first a broad pull by the marks, held at the chest
lid=[i for i in(33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466)]; use=ok.copy(); use[rim]=False
# the lids as open as in the photograph: the photo's marks set beside the sculpt's, depth from the clean head
ph=np.load('lm_close.npy'); st_=[i for i in range(468) if ok[i] and core[i] and i not in lid and i not in eyein]; s1=np.c_[ph[:468,0],-ph[:468,1]]; Hm=np.c_[s1[st_],np.ones(len(st_))]; near_=[i for i in st_ if a[i,2]>a[4,2]-.055]
Aff=np.linalg.lstsq(np.c_[s1[near_],np.ones(len(near_))],a[near_][:,:2],rcond=None)[0]; rs=RBF(s1[near_],a[near_][:,:2]-np.c_[s1[near_],np.ones(len(near_))]@Aff,kernel='thin_plate_spline',smoothing=50)
for L_,c0,c1 in(([i for i in lid if b[i,0]>0],362,263),([i for i in lid if b[i,0]<0],133,33)):
    old=a[L_].copy(); f2=np.c_[s1[L_],np.ones(len(L_))]@Aff+rs(s1[L_]); zc=np.median(a[[c0,c1],2]-b[[c0,c1],2]); a[L_,0:2]=f2; a[L_,2]=b[L_,2]+zc; print('lids moved mm',(np.linalg.norm(a[L_]-old,axis=1).mean()*1000).round(1),'eye opening mm',((a[159]-a[145] if c0==133 else a[386]-a[374])[1]*1000).round(1),'width',(np.linalg.norm(a[c0]-a[c1])*1000).round(1))
fit=np.where(use)[0]; _dd,_nn=cKDTree(b[fit]).query(b[fit],k=9); _dv=a[fit]-b[fit]; _r=np.linalg.norm(_dv-np.median(_dv[_nn[:,1:]],1),axis=1); print('marks that jump',[(int(i),round(float(x)*1000,1)) for i,x in zip(fit,_r) if x>.003]); fit=np.array([i for i,x in zip(fit,_r) if x<(.0075 if i not in lid else .02)]); low=np.where(X[:,1]<1.40)[0][::40]; src=np.r_[b[fit],X[low],X[es]]; dst=np.r_[a[fit],X[low],tgt[es]]
# the back of the head and the nape: ray for ray from the middle, so that the neck starts at his own width
Xo=np.where((vis>=1)&(hard<1))[0]; BX=BVHTree.FromPolygons(X.tolist(),Q.tolist()); gs=[];gd=[]
def outmost(B_,o,d):
    p=None; o=np.array(o,float); q0=B_.ray_cast((o+d*.2).tolist(),(-d).tolist(),.2)
    return None if q0[0] is None else (np.array(q0[0]),q0[2])
for y in np.arange(1.462,1.70,.017):
    for an in np.radians(np.arange(100,261,14)):
        d_=np.array([np.sin(an),0,np.cos(an)]); o_=[0,y,.032]
        if abs(np.degrees(an)-180)>62 and 1.52<y<1.625: continue
        p,q_=outmost(BX,o_,d_),outmost(B,o_,d_)
        if p is None or q_ is None or np.linalg.norm(p[0]-q_[0])>.07: continue
        th_=(.0008+.0036*float(ss(y,1.50,1.60))); gs.append(p[0]); gd.append(q_[0]-d_*th_)
co_=np.array([0,1.615,.035])
for el in np.radians(np.arange(8,91,9)):
    for az in np.radians(np.arange(0,360,max(12,int(12/max(np.cos(el),.12))))):
        if np.degrees(el)<62 and abs(np.degrees(az)-180)>95: continue
        d_=np.array([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)]); p=outmost(BX,co_,d_); hs_=[outmost(B,co_+np.array(o__),d_) for o__ in((0,0,0),(.004,0,0),(-.004,0,0),(0,.004,.004),(0,-.004,-.004))]; hs_=[h[0]@d_ for h in hs_ if h is not None]
        if p is None or not hs_: continue
        gs.append(p[0]); gd.append(co_+d_*(np.median(hs_)-co_@d_-.0045))
gs,gd=np.array(gs),np.array(gd); dv_=gd-gs; nn_=cKDTree(gs).query(gs,k=8)[1]; okg=np.linalg.norm(dv_-np.median(dv_[nn_],1),axis=1)<.008; print('odd guides',(~okg).sum()); gs,gd=gs[okg],gd[okg]; print('guides at the back',len(gs)); src=np.r_[src,gs]; dst=np.r_[dst,gd]
_,ui=np.unique(src.round(5),axis=0,return_index=True); f=RBF(src[ui],dst[ui]-src[ui],kernel='thin_plate_spline',smoothing=2e-6); D=f(X); q=ss(np.linalg.norm((X-[0,1.56,.11])*[1,.9,1],axis=1),.17,.09)[:,None]
# far from the marks (back of the head, neck) the pull becomes the plain move of the whole head
mv=(a[fit]-b[fit]).mean(0); up=ss(X[:,1],1.40,1.50)[:,None]; de=cKDTree(X[hard>0]).query(X)[0]; q=np.maximum(q[:,0],ss(-de,-.06,-.02))[:,None]; q=np.maximum(q,ss(cKDTree(np.array(gs)).query(X)[0]*-1,-.05,-.025)[:,None]); up=ss(X[:,1],1.415,1.465)[:,None]; Y=X+up*(D*q+mv*(1-q)); lipi=set([78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95])
eyc=np.array([X[np.argmin(np.linalg.norm(X-b[j],axis=1))] for j in(159,386)]); marks=cKDTree(X).query(b[fit])[1]
import os; print('eye z',[(int(i),(a[i]-b[i]).round(3).tolist()) for i in (33,133,159,145,4,152)])
CH='/tmp/wrfit.npz'; C_=os.environ.get('CACHED')
for it,(lam,far) in enumerate([] if C_ else [(200,.022),(90,.016),(30,.010),(12,.006),(5,.005),(2,.004),(1,.003),(.6,.003)]):
    Ny=nor(Y); w=np.zeros(n); G_=Y.copy(); hr=np.zeros(n,bool)
    for i in np.where(skin&(Y[:,1]>1.415))[0]:
        p,_,fi,dd=Bn.find_nearest(Y[i].tolist(),far*2)
        if p is None or hard[i]: continue
        fi=nof[fi]
        p=np.array(p); under=hairf[fi] and not(p[2]>a[4,2]-.075 and p[1]<a[10,1]-.012 and abs(p[0])<.055)
        if under: G_[i]=p-SN[fi]*(.0008+.0036*ss(p[1],1.50,1.60)*(1-.5*ss(p[2],.06,.10))); w[i]=.9*(SN[fi]@Ny[i]>.3)*ss(p[1],NAPE,NAPE+.03 if p[2]<.0 else NAPE+.001); hr[i]=True; continue
        if green[fi]>12: continue
        if SN[fi]@Ny[i]<.6: continue
        G_[i]=p; w[i]=ss(-dd,-far*2,-far)
    ne=np.minimum(np.linalg.norm(Y-a[[159,145]].mean(0),axis=1),np.linalg.norm(Y-a[[386,374]].mean(0),axis=1)); w*=ss(ne,.011,.017)   # lids keep to the marks, the sculptor closed them half
    w*=ss(de,.002,.010); w[(Y[:,1]<1.475)&(Y[:,2]<.05)]*=.0
    M=sp.diags(w+1e-4)+lam*(L.T@L)*.02; mk=np.zeros(n); mk[marks]=.6 if it<3 else .15; near=np.array([ne[m] for m in marks])<.016; mk[marks[near]]=1.; mk=np.where(hard>0,30.,mk); tg=Y.copy(); tg[marks]=a[fit]; tg[hard>0]=tgt[hard>0]
    M=M+sp.diags(mk+(Y[:,1]<1.41)*50.); rhs=(w[:,None]*(G_-Y)+mk[:,None]*(tg-Y)); lu=splu(M.tocsc()); Y=Y+np.stack([lu.solve(rhs[:,j]) for j in range(3)],1); print(it,'mean miss mm',(np.linalg.norm(G_-Y,axis=1)[w>.5].mean()*1000).round(2),'marks',(np.linalg.norm(Y[marks]-a[fit],axis=1).mean()*1000).round(2))
if C_: c=np.load(CH); Y,hr,ne=c['Y'],c['hr'],c['ne']
else: np.savez(CH,Y=Y,hr=hr,ne=ne)
dist=np.linalg.norm(Y-X,axis=1)*0+1
# small pits and creases left by the sculptor: iron only what is sharper than the clean head
for _ in range(25):
    De=Y-X; av=(A@De)/np.asarray(A.sum(1)); r=np.linalg.norm(De-av,axis=1); m=ss(r,.00015,.0006)*(hard<1)*np.where(de<.05,1,1)*ss(ne,.014,.02)*ss(np.linalg.norm(Y-a[[4,2,164]].mean(0),axis=1),.045,.06)*ss(np.linalg.norm((Y-a[[13,14]].mean(0))*[.8,1.6,1],axis=1),.022,.03); Y=Y+(av-De)*m[:,None]
# what lies behind lips and chin stays behind them
lipm_=a[[13,14]].mean(0); hid=np.where((vis<1)&(np.abs(Y[:,0])<.055)&(np.abs(Y[:,1]-lipm_[1])<.05)&(Y[:,2]>.05))[0]; dl=cKDTree(a[sorted(lipi)]).query(Y[hid])[0]; dz_=np.zeros(n)
for i,dl_ in zip(hid,dl):
    h=Bn.ray_cast((Y[i][0],Y[i][1],.4),(0,0,-1))[0]
    if h is not None: dz_[i]=min(0,h[2]-.0034*min(1,dl_/.006)-Y[i][2])
dz_=np.maximum(dz_,-.015); mh_=np.zeros(n); mh_[hid]=1
for _ in range(12): dz_=np.minimum(dz_,(A@dz_)/np.asarray(A.sum(1)).ravel())*mh_
Y[:,2]+=dz_; print('lining moved back',(dz_<-1e-4).sum(),'most mm',(-dz_.min()*1000).round(1)); print('chin',a[152].round(3),'brow',a[10].round(3)); full=V0.copy(); full[vi]=Y; hd_=np.zeros(len(V0)); 
np.savez(sys.argv[3],V=full,vi=vi,Q=Q,hair=hr,a=a,k=k,R=Rm,t=t,vis=vis,SV=SV,SF=SF,hairf=hairf,green=green,X=X)
