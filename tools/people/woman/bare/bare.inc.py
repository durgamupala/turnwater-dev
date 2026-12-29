# bare.inc.py : (inside bind) her body in ordinary running clothes, a sleeveless top and knee-length shorts, with real skin on neck, shoulders, arms, knees and shins (for judging the joints)
import os,trimesh; from skintex import skinpic
src_=open('sport.inc.py').read().split('# the collar goes round the neck')[0]; exec(src_); full=sV.copy()
import scipy.sparse as sp_; e_=np.r_[sT[:,[0,1]],sT[:,[1,2]],sT[:,[2,0]]]; Ac=sp_.coo_matrix((np.ones(len(e_)*2),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(len(sV),)*2).tocsr(); Ac=(Ac>0).astype(float); Ac=sp_.diags(1/np.maximum(np.asarray(Ac.sum(1)).ravel(),1))@Ac
nx0=6+nw; ns=MP.shape[1]
def nrmv(P): n=np.zeros_like(P); f=np.cross(P[sT[:,1]]-P[sT[:,0]],P[sT[:,2]]-P[sT[:,0]]); [np.add.at(n,sT[:,c],f) for c in range(3)]; return nr(n+1e-12)
from headfix import headfix; from lidskin import lidskin; hc_x=headfix(lidskin(__import__('earback').colour(cv2.imread('h_col.png'))),parts[0]['V'],parts[0]['F'],parts[0]['uv']); cv2.imwrite('/tmp/h_fix.png',hc_x); np.savez('/tmp/head_dbg.npz',V=parts[0]['V'],F=parts[0]['F'],uv=parts[0]['uv'])
hm_=hc_x.copy(); hm_[np.abs(hc_x.astype(int)-np.array([26,24,46])).max(2)<16]=[12,11,34]; parts[0]['col']=jpg(cheek(parting(dim(hm_))),2048,92)   # the mouth's wall: dark red, not purple
AcS=Ac; exec(open('sculpt.inc.py').read())
AN=[i for i,a in enumerate(names) if a[:4] in('uppe','lowe','hand','inde','midd','ring','pink','thum') or a.startswith(('elbow','wrist','armr','armm','fore'))]
ss3=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); wa_=sW[:,AN].sum(1)
def even(s,n=12):
    for _ in range(n): s=.5*s+.5*(Ac@s)
    return s
def facen(X,F): f=np.cross(X[F[:,1],:3]-X[F[:,0],:3],X[F[:,2],:3]-X[F[:,0],:3]); return f
# --- skin goes over into the head piece at the neck and into the hands at the wrist: there it takes their place, their light and their bones
def onto(sel,m,tp):
    F=tp['F']; tm=trimesh.Trimesh(tp['V'],F,process=False); P=X[sel,:3].astype(float); q,_,tf=trimesh.proximity.closest_point(tm,P); b=trimesh.triangles.points_to_barycentric(tp['V'][F[tf]],q); b=np.nan_to_num(b).clip(0,1); b/=b.sum(1,keepdims=True)+1e-12
    tn=nr((tp['N'][F[tf]]*b[...,None]).sum(1)); Wt=np.zeros((len(sel),nw)); [np.add.at(Wt,(np.arange(len(sel)),tp['J'][F[tf][:,c]][:,k]),tp['W'][F[tf][:,c]][:,k]*b[:,c]) for c in range(3) for k in range(4)]
    print(' join: gap mm median/95',(np.percentile(np.linalg.norm(q-P,axis=1)[m>.5],[50,95])*1000).round(1)); m=m[:,None]; X[sel,:3]=P+(q-P)*m; X[sel,3:6]=nr(X[sel,3:6]*(1-m)+tn*m); X[sel,6:6+nw]=X[sel,6:6+nw]*(1-m)+Wt*m; X[sel,6+nw:]*=1-m
def clip_(p,f):
    nv=len(p['V']); Wd=np.zeros((nv,nw)); np.put_along_axis(Wd,p['J'].astype(int),p['W'].astype(float),1); Z_=np.c_[p['V'],p['N'],p['uv'],Wd].astype('f8'); Z2,a_,_,_=cut(Z_,p['F'],f(p['V'])); W2=Z2[:,8:]; j_=np.argsort(-W2,1)[:,:4]; w_=np.take_along_axis(W2,j_,1); p.update(V=Z2[:,:3],N=nr(Z2[:,3:6]),uv=Z2[:,6:8],J=j_,W=w_/w_.sum(1,keepdims=True),F=a_); p.pop('vi',None)
cf_=np.array([-.013,1.476]); yc_=np.polyval(cf_,np.cos(az_(full))); hd_=parts[0]; hn_=[p for p in parts if p['name']=='woman_hands'][0]
nm_=ss3(full[:,1],yc_-.026,yc_-.002)*(np.hypot(full[:,0],full[:,2]-rc[1])<.12)*(np.abs(sV[:,0])<.13); k=np.where((nm_>0)&(full[:,1]<yc_+.03))[0]
hk=hd_['V'][hd_['F']][...,1].max(1)>1.40; hs2=dict(hd_); hs2['F']=hd_['F'][hk&(hd_['V'][hd_['F']][...,1].min(1)<1.52)]; hs2['F']=hs2['F'][(np.polyval(cf_,np.cos(az_(hd_['V'][hs2['F'][:,0]])))-.012<hd_['V'][hs2['F']][...,1].min(1))]; onto(k,nm_[k],hs2); kz=k[nm_[k]>.02]; mz_=nm_[kz][:,None]
for _ in range(2):   # drawn out evenly, or it lies in tiny folds that catch the light
    for _ in range(12): P_=X[:,:3].astype(float); X[kz,:3]+=.5*np.minimum(1,mz_*4)*(Ac[kz]@P_-P_[kz])
    F_=hs2['F']; tm_n=trimesh.Trimesh(hs2['V'],F_,process=False); q_n=trimesh.proximity.closest_point(tm_n,X[kz,:3].astype(float))[0]; X[kz,:3]+=(q_n-X[kz,:3])*mz_
X[k,:3]-=X[k,3:6]*(0*ss3(X[k,1],yc_[k]-.003,yc_[k]))[:,None]; s1=yc_+.002-X[:,1]; s1=np.where(np.abs(sV[:,0])>.13,1,s1); s2=np.ones(len(sV)); WR=-.006   # the skin of the arm ends this far before the wrist
for a_ in 'lr':
    el_,wr0=np.array(B[ix['lowerarm_'+a_],:3,3]),np.array(B[ix['hand_'+a_],:3,3]); ax_=nr((wr0-el_)[None])[0]; k=(sV[:,0]*np.sign(wr0[0])>.25)&(sV[:,1]>.8); th=(sV-wr0)@ax_; s2[k]=-th[k]-WR; j=np.where(k&(th>-.075)&(th<.02))[0]; kh_=hn_['V'][:,0]*np.sign(wr0[0])>.2; th_h=(hn_['V']-wr0)@ax_; rh_=hn_['V']-wr0-th_h[:,None]*ax_; hn_['V']=hn_['V']+nr(rh_)*(wrist_(th_h)*kh_)[:,None]; h2=dict(hn_); h2['F']=hn_['F'][hn_['V'][hn_['F']][...,0].mean(1)*np.sign(wr0[0])>0]; onto(j,ss3(th[j],-.050,-.010),h2); X[j,:3]-=X[j,3:6]*(0*ss3(th[j],-WR-.004,-WR))[:,None]
    clip_(hn_,lambda V:np.where(V[:,0]*np.sign(wr0[0])>.2,(V-wr0)@ax_+WR+.004,1.)); kw_=(hn_['V'][:,0]*np.sign(wr0[0])>.2); hn_['V']=hn_['V']-hn_['N']*(kw_*.0006*ss3(-((hn_['V']-wr0)@ax_)-WR,-.0035,-.001))[:,None]
# the photographed hand loses its lines towards the wrist, so nothing ends abruptly where the arm begins
hc_=cv2.imread('hand_col.png'); hn2=cv2.imread('hand_nrm.png'); HH,HW=hc_.shape[:2]; mW=np.ones((HH,HW),'f4'); dW=np.minimum(*[np.linalg.norm(hn_['V']-np.array(B[ix['hand_'+a],:3,3]),axis=1) for a in 'lr']); fw_=ss3(dW[hn_['F']].mean(1),.012,.055); tr_=(hn_['uv'][hn_['F']]*[HW,HH]*8).round().astype('i4')
for i_ in np.where(fw_<1)[0]: cv2.fillConvexPoly(mW,tr_[i_],float(fw_[i_]),8,3)
mW=cv2.GaussianBlur(cv2.erode(mW,np.ones((9,9))),(0,0),7)[...,None]; bl_=cv2.GaussianBlur(hc_,(0,0),16).astype('f4'); hc2=bl_+(hc_-bl_)*(.35+.65*mW); hn3=np.array([255,128,128.])+(hn2-np.array([255,128,128.]))*(.25+.75*mW)*.85; hF_=hn_['V'][hn_['F']].mean(1); hN_=np.cross(hn_['V'][hn_['F'][:,1]]-hn_['V'][hn_['F'][:,0]],hn_['V'][hn_['F'][:,2]]-hn_['V'][hn_['F'][:,0]]); mP=np.zeros((HH,HW),'f4'); dF_=dW[hn_['F']].mean(1)
c3_=bl_[(hn_['uv'][hn_['F']].mean(1)[:,1].clip(0,1)*(HH-1)).astype(int),(hn_['uv'][hn_['F']].mean(1)[:,0].clip(0,1)*(HW-1)).astype(int)]; lm_=c3_.mean(1); nr_=dF_<.07; ref_=np.median(c3_[nr_&(lm_<np.percentile(lm_[nr_],45))],0); print('back of the hand',ref_.round(),'palm',np.median(c3_[nr_&(lm_>np.percentile(lm_[nr_],70))],0).round())
for i_ in range(len(dF_)): cv2.fillConvexPoly(mP,tr_[i_],float(.30+.62*(1-ss3(dF_[i_],.012,.075))),8,3)
mP=cv2.GaussianBlur(cv2.dilate(mP,np.ones((7,7))),(0,0),9)[...,None]; lb_=bl_.mean(2,keepdims=True); up_=ss3(lb_,ref_.mean()*1.02,ref_.mean()*1.25)*mP; hc2=hc2*(1+up_*(ref_/np.maximum(bl_,1)-1))   # the palm is a little lighter than the arm, and comes to it slowly
hc2=hc2.clip(0,255).astype('u1'); hn_['col']=cv2.imencode('.jpg',dim(hc2),[1,93])[1].tobytes(); hn_['nrm']=cv2.imencode('.jpg',hn3.clip(0,255).astype('u1'),[1,93])[1].tobytes(); cv2.imwrite('/tmp/hand_w.png',hc2)
lv_=np.polyval(cf_,np.cos(az_(hd_['V'])))-.004-hd_['V'][:,1]; hd_['F']=hd_['F'][(lv_-.004)[hd_['F']].min(1)<0]; hd_['V']=hd_['V']-hd_['N']*(.0006*ss3(np.polyval(cf_,np.cos(az_(hd_['V'])))-hd_['V'][:,1],-.0035,-.0010)*(hd_['V'][:,1]>1.40)*(hd_['V'][:,1]<1.50))[:,None]; mor_=[k for k in('morph','mnorm') if k in hd_]
Q_=np.c_[hd_['V'],hd_['N'],hd_['uv'],hd_['J'],hd_['W'],*[m for k in mor_ for m in hd_[k]]].astype('f8'); jj_=hd_['J']; Q2,a_,_,_=cut(Q_,hd_['F'],hd_['V'][:,1]-np.polyval(cf_,np.cos(az_(hd_['V'])))+.0035); n0_=len(Q_); src2=cKDTree(Q_[:,:3]).query(Q2[n0_:,:3])[1]; J2=np.r_[Q_[:,8:12],Q_[src2,8:12]].astype(int); W2=np.r_[Q_[:,12:16],Q_[src2,12:16]]; hd_.update(V=Q2[:,:3],N=nr(Q2[:,3:6]),uv=Q2[:,6:8],J=J2,W=W2,F=a_); hd_.pop('vi',None); o_=16
ce_=np.abs(hd_['V'][:,1]-np.polyval(cf_,np.cos(az_(hd_['V'])))+.0035)<.0006; ce_&=np.hypot(hd_['V'][:,0],hd_['V'][:,2]-rc[1])<.12; mj_=ss3(cKDTree(hd_['V'][ce_]).query(hd_['V'])[0],.001,.020)[:,None]; print('at the join',ce_.sum())   # the face's movements end before the join, or an open mouth pulls the head off the neck
for k in mor_: n_=len(hd_[k]); hd_[k]=[Q2[:,o_+3*i:o_+3*i+3]*mj_ for i in range(n_)]; o_+=3*n_
# seam twins: points that lie on one another must move alike, or the skin opens in a dark tick
_,tw_=np.unique((hd_['V']*2e5).round().astype(int),axis=0,return_inverse=True); tw_=tw_.ravel(); tn_=np.bincount(tw_)[:,None]
for k in mor_:
    for i_,m_ in enumerate(hd_[k]):
        av_=np.stack([np.bincount(tw_,m_[:,c_]) for c_ in range(3)],1)/tn_; g_=np.linalg.norm(m_-av_[tw_],axis=1)
        if k=='morph' and g_.max()>1e-5: b_=g_.argmax(); print('twins apart',i_,(g_>1e-5).sum(),'most mm',(g_[b_]*1000).round(2),hd_['V'][b_].round(3))
        hd_[k][i_]=av_[tw_]
# the inside of the mouth stays inside: where the wide open mouth brings its wall to the cheek, the wall is held 2.5 mm under it
ci_=hc_x[(hd_['uv'][:,1].clip(0,1)*(hc_x.shape[0]-1)).astype(int),(hd_['uv'][:,0].clip(0,1)*(hc_x.shape[1]-1)).astype(int)].astype(int); li_=np.abs(ci_-np.array([26,24,46])).max(1)<22; li_&=(np.abs(hd_['V'][:,0])<.06)&(hd_['V'][:,2]>.02)&(hd_['V'][:,1]<1.56)
fs_=hd_['F'][(~li_[hd_['F']]).all(1)&(hd_['V'][hd_['F']][...,1].max(1)<1.60)&(hd_['V'][hd_['F']][...,2].min(1)>0)]; vs_=np.unique(fs_); far_=cKDTree(hd_['V'][vs_]).query(hd_['V'])[0]; mo_=[str(x) for x in hd_['mnames']].index('mouth_open') if 'mnames' in hd_ else 4; kl_=np.where(li_&(far_>.008))[0]
for _ in range(3):
    Po_=hd_['V']+hd_['morph'][mo_]; tm_=trimesh.Trimesh(Po_,fs_,process=False); q_,d_,t_=trimesh.proximity.closest_point(tm_,Po_[kl_]); n_=tm_.face_normals[t_]; sg_=((Po_[kl_]-q_)*n_).sum(1); low_=hd_['V'][kl_,1]<1.507; lim_=np.where(low_,.0065,.0025); mv_=(sg_>-lim_)&(d_<.012); print('mouth wall at the cheek',mv_.sum(),'of',len(kl_),'outermost mm',(sg_[d_<.010].max()*1000).round(2) if (d_<.010).any() else None); hd_['morph'][mo_][kl_[mv_]]-=n_[mv_]*(sg_[mv_]+lim_[mv_]+.0005)[:,None]
ll_=np.where(li_&(far_>.006)&(hd_['V'][:,1]<1.509))[0]; k_=np.clip((far_[ll_]-.006)/.006,0,1); hd_['morph'][mo_][ll_,0]-=.38*k_*hd_['V'][ll_,0]; hd_['morph'][mo_][ll_,2]-=.007*k_; hd_['V'][ll_,0]*=1-.15*k_; print('floor of the mouth drawn in',len(ll_))   # it came out through the jaw when the mouth is wide open
np.savez('/tmp/head_m.npz',V=hd_['V'],N=hd_['N'],F=hd_['F'],uv=hd_['uv'],M=np.array(hd_['morph']),names=np.array([str(x) for x in hd_.get('mnames',hd_.get('names',[]))]))
# --- the lines where cloth ends (+ is cloth)
x_,y_,z_=np.abs(sV[:,0]),full[:,1],sV[:,2]
from scipy.interpolate import PchipInterpolator as PC
arm_=np.minimum(PC([1.10,1.20,1.235,1.27,1.31,1.36,1.50],[.30,.21,.172,.144,.130,.127,.127])(np.clip(y_,1.10,1.5))-x_,(.45-wa_)*.12+.5*ss3(y_,1.20,1.30))   # armholes
fz=ss3(z_,-.045,.055); nek=(np.sqrt((x_/.090)**2+(np.maximum(1.452-y_,0)/(.047+.045*fz))**2)-1)*.06; nek=np.where(y_>1.452,x_-.090,nek)   # neckline: front just below the collarbones
top_=np.minimum(even(arm_,3),even(nek,2)); top_=np.where((y_<1.15)&(wa_<.45),.05+0*y_,np.where((wa_>.6)&(y_<1.2),-.05,top_))
bw_=(1-ss3(np.abs(top_),.010,np.where((top_<0)&(y_<1.33),.020,.030)))*(y_>1.15)*(1-ss3(wa_,.75,.98)*0); bw_=bw_*(1-ss3(nm_,.25,.8))*.6; k=np.where(bw_>0)[0]; Y_=X[:,6:].astype(float); Ak=Ac[k]   # along the edge of the top, skin and cloth move evenly together, so the edge stays one clean line in every pose
for _ in range(34): Y_[k]+=bw_[k][:,None]*(Ak@Y_-Y_[k])
# the neckline moves as one smooth line: what weights and shapes do along it follows a few slow waves round the neck, and the cloth and skin beside it go along
th_=np.arctan2(sV[:,0],sV[:,2]-rc[1]+.012); wv_=lambda t:np.stack([f(j*t) for j in range(5) for f in((np.cos,np.sin) if j else(np.cos,))],1); near_=(np.abs(nek)<.008)&(y_>1.36)&(np.abs(sV[:,0])<.12)&(wa_<.6); G_=wv_(th_[near_]); C_=np.linalg.solve(G_.T@G_+.02*np.eye(G_.shape[1]),G_.T@Y_[near_]); bn_=(1-ss3(np.abs(nek),.008,np.where(nek>0,.045,.022)))*(y_>1.33)*(np.abs(sV[:,0])<.14)*(1-ss3(nm_,.10,.6)); kn_=np.where(bn_>0)[0]; Yf_=wv_(th_[kn_])@C_; Yf_[:,:nw]=np.maximum(Yf_[:,:nw],0); Yf_[:,:nw]/=Yf_[:,:nw].sum(1,keepdims=True); print('neckline points',near_.sum(),len(kn_)); Y_[kn_]+=bn_[kn_][:,None]*(Yf_-Y_[kn_]); 
bm_=(1-ss3(np.abs(nek),.045,.075))*(y_>1.36)*(np.abs(sV[:,0])<.19)*(1-ss3(nm_,.10,.6))*(np.abs(nek)>.004); kn_=np.where(bm_>0)[0]
for _ in range(24): Y_[kn_]+=.5*bm_[kn_][:,None]*(Ac[kn_]@Y_-Y_[kn_])
X[kn_,6:]=Y_[kn_]
X[k,6:]=Y_[k]; LONG=int(os.environ.get('LONG','0')); KN=.086 if LONG else .665; hem_=y_-KN
# everything below is cut along these lines; each line is carried as one more column
def cols(X,*s): return np.c_[X]+0,[np.asarray(q) for q in s]
nx=X.shape[1]; AS_=B[ix['upperarm_l'],:3,3]; AE_=B[ix['lowerarm_l'],:3,3]; AH_=B[ix['hand_l'],:3,3]; ad_=nr((AH_-AE_)[None])[0]; X=np.c_[X,s1,s2,top_,hem_,(AH_-np.c_[np.abs(sV[:,0]),sV[:,1:]])@ad_-.004].astype('f4'); C1,C2,CT,CH=nx,nx+1,nx+2,nx+3
def cc(X,F,c,off=0.): X2,a,b,_=cut(X,F,X[:,c].astype(float)-off); return X2,a,b
X,F,_=cc(X,sT,C1); X,F,_=cc(X,F,C2); hs_=np.clip((.125-X[:,1])/.03,0,1);  X,F,_,_=cut(X,F,X[:,1]-.034)
wl_=lambda X:X[:,1]-(.950+.008*np.clip(-X[:,2]/.08,-1,1))   # the top hangs over the shorts
part_=src_  # (the maker of a part comes from sport.inc.py)
exec('def part('+open('sport.inc.py').read().split('def part(')[1].split('\nSP=')[0].replace('uv=tile(Y)','uv=np.full((len(Y),2),.5)').replace("Y[:,6+nw+MP.shape[1]:]","Y[:,6+nw+MP.shape[1]:nx]").replace('thick*(1-np.clip((Y[:,1]-1.02)/.10,0,1)*.9)','thick'))
MIN=.0006
X,Fu,Fd,_=cut(X,F,wl_(X)); X,Fw,_,_=cut(X,Fd,wl_(X)+.012)      # above the hem of the top / below it
X,Ftop,Fsk1=cc(X,np.r_[Fu],CT); X,Fsh,Fleg=cc(X,np.r_[Fd,],CH)
X,Fund,_=cc(X,Fsk1,CT,-.5); X,Ftopin,_=cc(X,Ftop,CT,.0); X,_,Fedge=cc(X,Ftop,CT,.012); X,_,Flegin=cc(X,Fsh,CH,.05)
CS=CH+1
if LONG:   # long sleeves: the arm from the armhole to the wrist is cloth too, in one piece with the top
    fa_=np.abs(X[Fsk1][...,0]).mean(1)>.128; X,Fslv,Fhand=cc(X,Fsk1[fa_],CS); X,_,Fcuff=cc(X,Fslv,CS,.03); Fsk1=np.r_[Fsk1[~fa_],Fhand,Fcuff]; ea_=np.abs(X[Fedge][...,0]).mean(1)>.112; Fedge=Fedge[~ea_]; print('sleeves',len(Fslv),'faces')
skin=np.r_[Fsk1,Fedge,Fleg,Flegin]; X,skin,_,_=cut(X,skin,X[:,1]-.105)
def rim_(F,c,off,w=.008):   # a sewn edge: a narrow band, a little thicker
    global X; X,_,b=cc(X,F,c,off); return b
def shell(F,t):   # cloth has a thickness: along its open edge it turns in to the skin
    e=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); d_=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; _,i,n=np.unique(e,axis=0,return_index=True,return_counts=True); return d_[i[n==1]]
def cloth(F,name,rough,rgb,t,extra=None,uvs=None,skip=None):
    p=part(F,name,rough,rgb,t); u=np.unique(F); r=np.full(len(X),-1); r[u]=np.arange(len(u)); E0_=shell(F,t); E0_=E0_ if skip is None else E0_[~(np.abs(X[E0_][...,CT]-skip)<2e-4).all(1)]; E_=r[E0_]; o=len(p['V']); ue=np.unique(E_); q=np.full(o,-1); q[ue]=o+np.arange(len(ue)); g2=o+len(ue)+np.arange(len(ue)); q2=np.full(o,-1); q2[ue]=g2
    n0=nr(X[u][:,3:6].astype(float)); tan=np.zeros((o,3)); [np.add.at(tan,E_[:,c],p['V'][E_[:,1]]-p['V'][E_[:,0]]) for c in(0,1)]; out=nr(np.cross(nr(tan),p['N'])); 
    p['F']=np.r_[p['F'],np.c_[q[E_[:,1]],q[E_[:,0]],q2[E_[:,0]]],np.c_[q[E_[:,1]],q2[E_[:,0]],q2[E_[:,1]]]]; add=lambda a,b,c:np.r_[a,b,c]; V=p['V']; p['V']=add(V,V[ue],V[ue]-p['N'][ue]*(t+.0012)); N=p['N']; p['N']=add(N,nr(N[ue]*.6+out[ue]),nr(out[ue])); 
    for k_ in('uv','J','W'): p[k_]=add(p[k_],p[k_][ue],p[k_][ue])
    p['morph']=[add(m,m[ue],m[ue]) for m in p['morph']]; p['mnorm']=[add(m,m[ue],m[ue]) for m in p['mnorm']]
    return p
def wrapuv(p,s=.11):   # threads run round and along the body: metres on a cylinder, the picture is s metres wide
    V=p['V']; a=np.arctan2(V[:,0],V[:,2]); return np.c_[a*.16/s,V[:,1]/s]
SP=[]; d_keep=d
sv_=(sV,sQ,sT,sW,sN,MP,MN); exec('def part_g'+'(): pass'); g_=open('gym.inc.py').read(); exec(g_[g_.index('TL=.115'):g_.index('LEGB=')]); img=lambda f,q=92:cv2.imencode('.jpg',cv2.imread(f'gym/{f}.png'),[1,q])[1].tobytes(); exec(g_[g_.index('def ribbon('):g_.index('def hug(')].replace('C=np.array([C[max(0,j-1):j+2].mean(0) for j in range(len(C))]); n_=nr(av(N));','n_=nr(av(N)); hh_=((C-L)*n_).sum(1); hh_=np.array([hh_[max(0,j-2):j+3].mean() for j in range(len(C))]); C=L+n_*hh_[:,None];'))
def tank_uv(P,F):   # ribs run straight up the body: always the same number round it, so they open where it is wide; front and back meet in a seam on the shoulder
    y=P[:,1]; e=np.linspace(max(.92,y.min()+.006),y.max()-.006,53); k=lambda t:(np.abs(y-t)<.012)&(np.abs(P[:,0])<.19); A=np.array([np.abs(P[k(t)][:,0]).max(initial=.13) for t in e]); C=np.array([np.ptp(P[k(t)][:,2])/2 if k(t).any() else .1 for t in e]); zc=np.array([(P[k(t)][:,2].min() if k(t).any() else -.08)+c for t,c in zip(e,C)]); g5=lambda v:np.convolve(np.pad(v,8,'edge'),np.exp(-(np.arange(-8,9)/3.5)**2)/np.exp(-(np.arange(-8,9)/3.5)**2).sum(),'valid'); A,C,zc=g5(A),g5(C),g5(zc); q=y>1.26; a_=np.where(q,np.interp(1.26,e,A),np.interp(y,e,A)); c_=np.where(q,np.interp(1.26,e,C),np.interp(y,e,C)); z_=P[:,2]-np.interp(np.minimum(y,1.26),e,zc)
    t1=np.arctan2(P[:,0]/a_,z_/c_); s_=np.arcsin(np.clip(P[:,0]/a_,-1,1)*.985); h=ss3(y,1.25,1.31); o=np.zeros((len(F),3,2)); fr=P[F].mean(1)[:,2]>np.interp(np.minimum(P[F].mean(1)[:,1],1.26),e,zc)-.012*0
    for front in(1,0):
        t2=s_ if front else np.where(P[:,0]>=0,np.pi-s_,-np.pi-s_); f=fr==bool(front); T1=t1[F[f]]; T2=t2[F[f]]
        if not front: T1=np.where(T1<0,T1+2*np.pi,T1); T2=np.where(T2<0,T2+2*np.pi,T2)
        o[f,:,0]=T1*(1-h[F[f]])+T2*h[F[f]]
    o[...,0]*=6*TL/(2*np.pi)/TL; o[...,1]=y[F]/TL; return o
def calm(X,Fb,Fe):   # the edge of a knitted top is an even line in every pose: what the skin under it does unevenly is evened along the edge, and next to it in the cloth
    X=X.astype(float); n=len(X); Fa=np.r_[Fb,Fe]; ed=lambda F:np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; op=lambda F:(lambda e:e[np.unique(np.sort(e,1),axis=0,return_index=True,return_counts=True)[1][np.unique(np.sort(e,1),axis=0,return_counts=True)[1]==1]])(ed(F))
    rim0=op(Fe); on=np.abs(X[:,CT])<2e-4; rim0=rim0[on[rim0].all(1)]; mid=op(Fe); mid=mid[(np.abs(X[mid][...,CT]-.0125)<2e-4).all(1)]; bd=np.zeros(n,bool); bd[np.unique(rim0)]=1; bd[np.unique(mid)]=1; e=ed(Fa); e=e[~bd[e[:,0]]|~bd[e[:,1]]]
    A1=lambda e:(lambda A:sp_.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A)((sp_.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr()>0).astype(float))
    L=A1(np.r_[rim0,mid]); G=A1(ed(Fa)); u=np.unique(Fa); w=np.zeros(n); w[u]=(1-ss3(X[u,CT],.015,.045))*.6; w[bd]=0; b=np.where(bd)[0]; b=b[np.asarray((L[b]!=0).sum(1)).ravel()==2]; k=np.where(w>0)[0]; Y=X[:,:nx].copy(); L=L[b]; Gk=G[k]; wk=w[k][:,None]
    for i in range(90): Y[b]=.5*Y[b]+.5*(L@Y); Y[k]+=wk*(Gk@Y-Y[k])*(i%3==0)
    print('edge of the top evened, most mm',np.linalg.norm(Y[u,:3]-X[u,:3],axis=1).max()*1000); X[:,:nx]=Y; X[:,3:6]=nr(X[:,3:6]); return X.astype('f4')
# cloth is not skin: how it hangs, and the folds it throws in each bend, come from the garments that settled by cloth physics (gym/top.npz, gym/pants.npz)
def folds(X,Fs,gn,keep,loose,amt=1.,cap=.016,fl=lambda P:0*P[:,1]):
    z=np.load(f'gym/{gn}.npz'); V=z['V'].astype(float); q=z['q']; n=len(V); nz=[str(a) for a in z['names']]; e=np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]; A=sp_.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=(A>0).astype(float); A=sp_.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    sN0=nrmv(sV); d,i=cKDTree(sV).query(V,k=12); w=np.exp(-((d-d[:,:1])/.008)**2); w/=w.sum(1,keepdims=True); off=((V-(sV[i]*w[...,None]).sum(1))*(sN0[i]*w[...,None]).sum(1)).sum(1).clip(0,.02); MPs=MP.reshape(len(sV),-1,3); own=[]
    for k,a in enumerate(nz): own.append(z['D'][k].astype(float)-(MPs[i,K.index(a)]*w[...,None]).sum(1) if a in K and not a.startswith(('knee','ankle')) else np.zeros((n,3)))
    O=np.stack(own,1).reshape(n,-1)
    for _ in range(5): O=.5*O+.5*(A@O); off=.5*off+.5*(A@off)
    u=np.unique(Fs); P=X[u,:3].astype(float); d,i=cKDTree(V).query(P,k=8); w=1/(d+.0015)**2; w/=w.sum(1,keepdims=True); m=keep(P,X[u]); O=(O[i]*w[...,None]).sum(1).reshape(len(u),-1,3)*(m*amt)[:,None,None]; mg=np.linalg.norm(O,axis=2); O*=(np.minimum(mg,cap)/np.maximum(mg,1e-9))[...,None]
    O*=np.array([.30 if LONG and a_.startswith('elbow') and int(a_.split('_')[-1])<70 else 1. for a_ in nz])[None,:,None]   # half bent, the fold in the crook is hardly there: it stood as a ledge
    X=X.astype(float); N=X[u,3:6].copy(); base=np.maximum((off[i]*w).sum(1)*loose(P)*m,fl(P)); on=(O*N[:,None]).sum(2); O-=N[:,None]*np.minimum(on+(base-fl(P))[:,None]/2.5,0)[...,None]   # a fold never goes into her
    iv=np.full(len(X),-1); iv[u]=np.arange(len(u)); F=iv[Fs]
    def nn(Q): g=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]); o=np.zeros_like(Q); [np.add.at(o,F[:,c],g) for c in range(3)]; return nr(o)
    n0=nn(P); P1=P+N*base[:,None]; n1=nn(P1); mm=np.minimum(1,m*3)[:,None]; mp=X[u,nx0:nx0+ns].reshape(len(u),-1,3); mn=X[u,nx0+ns:nx0+2*ns].reshape(len(u),-1,3); N1=nr(N+(n1-n0)*mm)
    for k,a in enumerate(nz):
        if a not in K: continue
        j=K.index(a); dn=nn(P1+mp[:,j]+O[:,k])-nn(P+mp[:,j]); mn[:,j]=N+mn[:,j]+dn*mm-N1; mp[:,j]+=O[:,k]
    for j in range(len(K)):
        if K[j] not in nz: mn[:,j]=N+mn[:,j]-N1
    X[u,:3]=P1; X[u,3:6]=N1; X[u,nx0:nx0+ns]=mp.reshape(len(u),-1); X[u,nx0+ns:nx0+2*ns]=mn.reshape(len(u),-1); print(gn,'stands off mm',(np.percentile(base,[50,95])*1000).round(1),'folds mm',(np.percentile(np.linalg.norm(O,axis=2),[90,99,100])*1000).round(1)); return X.astype('f4')
# the top: ribbed cotton with a bound edge at neck and arms, and a hem
if LONG:
    AX=PC([1.10,1.20,1.235,1.27,1.31,1.36,1.50],[.30,.21,.172,.144,.130,.127,.127]); isarm=lambda P:np.abs(P[:,0])>AX(np.clip(P[:,1],1.10,1.5))
    X,Fb,Fe=cc(X,Ftop,CT,.0125); en_=(np.abs(X[Fe][...,0]).mean(1)<.112)&(X[Fe][...,1].mean(1)>1.33); Fb=np.r_[Fb,Fe[~en_],Fslv]; Fe=Fe[en_]; Xskin=X.copy()
    def armw(P): return ss3(np.abs(P[:,0])-AX(np.clip(P[:,1],1.10,1.5)),-.03,.05)
    def keepL(P,Y):
        a=armw(P); body=ss3(Y[:,CT],.012,.060)*(.10+.90*ss3(P[:,1],.965,1.03))*(1-.85*np.exp(-((P[:,1]-1.215)/.055)**2)*ss3(P[:,2],.02,.06)); nekk=1-ss3(P[:,1],1.36,1.43); arm=(.18+.52*ss3(Y[:,5],-.3,.7))*(.15+.85*ss3(Y[:,CS],.0,.05)); pit=np.exp(-(((np.abs(P[:,0])-.165)/.060)**2+((P[:,1]-1.275)/.075)**2)); return (body*(1-a)+arm*a)*nekk*(1-.88*pit)   # in the armpit the cloth lies smooth: settled folds of a wider sleeve stood there as lumps
    def looseL(P): a=armw(P); return ((.75-.50*np.exp(-((P[:,1]-1.09)/.09)**2))*(1-a)+float(os.environ.get('SLACK','.16'))*a)
    def knit_folds(P):   # a knitted top hangs: soft folds across the waist where it slides together over the hem, and drag lines from the armpit towards the bust and the back. No two sides alike
        y=P[:,1]; a=np.arctan2(P[:,0],P[:,2]-.01); h=0*y; rg=np.random.default_rng(21)
        for y0,a0,wa,sl,am in((1.000,.9,.8,.018,.0042),(1.018,-1.1,.9,-.014,.0046),(1.030,2.3,.7,-.020,.0044),(1.040,1.5,.6,.016,.0040),(1.046,-2.2,.8,.018,.0046),(1.062,.4,.7,-.016,.0026),(1.072,-1.5,.6,.020,.0036),(1.082,1.9,.7,-.014,.0034),(1.100,-2.7,.6,.012,.0026)):
            u=np.angle(np.exp(1j*(a-a0))); h=h+am*np.exp(-((y-y0-sl*u-.005*np.sin(3*u+y0*50))/.0085)**2)*np.exp(-(u/wa)**2)
        for s_ in(1,-1):
            for x0,y0,ang,L,am in((.150,1.262,-.42,.040,.0011),(.150,1.240,-.10,.034,.0006),(.152,1.285,-.75,.034,.0011)):
                for front in(1,-1): d=np.array([-np.cos(ang),np.sin(ang)]); q=np.c_[P[:,0]*s_-x0+rg.normal()*.003,y-y0+rg.normal()*.004]; l=q@d; c=q@np.array([-d[1],d[0]]); h=h+am*np.exp(-(c/.0095)**2)*np.exp(-((l-.03)/L)**2)*(P[:,2]*front>.0)*(P[:,0]*s_>.02)
        return h
    X=folds(X,np.r_[Fb,Fe],'top',keepL,looseL,.8,.011,lambda P:(.0032*(1-ss3(P[:,1],.965,1.01))+knit_folds(P))*(1-armw(P)))
    def long_uv(P,F):
        o=tank_uv(P,F); c=P[F].mean(1); f=isarm(c); ln=np.array([0,np.linalg.norm(AE_-AS_)]); ln=np.r_[ln,ln[1]+np.linalg.norm(AH_-AE_)]; d=nr((AH_-AS_)[None])[0]
        for sg_ in(1,-1):
            Q_=P*[sg_,1,1]; t=(Q_-AS_)@d; tk_=np.array([AS_,AE_,AH_]); tt=(tk_-AS_)@d; ax=np.stack([np.interp(t,tt,tk_[:,j]) for j in range(3)],1); q=Q_-ax; n1=nr(np.cross(d,[0,0,1.])[None])[0]; n2=np.cross(d,n1); up=n1 if n1[1]>0 else -n1; a2=np.arctan2(q@n2,q@up); g=f&(c[:,0]*sg_>0); o[g]=corner(a2,np.full(len(P),.0477),t,F[g])
        return o
    tk=cloth(Fb,'t',.9,(0,0,0),.0021,skip=.0125); SP.append(lay(tk,long_uv,'woman_top','ribL')); be=cloth(Fe,'t',.9,(0,0,0),.0021,skip=.0125); SP.append(lay(be,tank_uv,'woman_top_edge','bindL'))
else:
    X,Fb,Fe=cc(X,Ftop,CT,.0125); Xskin=X.copy(); X=folds(X,np.r_[Fb,Fe],'top',lambda P,Y:ss3(Y[:,CT],.012,.060)*(1-ss3(P[:,1],1.33,1.40))*(.10+.90*ss3(P[:,1],.965,1.03))*(1-.85*np.exp(-((P[:,1]-1.215)/.055)**2)*ss3(P[:,2],.02,.06)),lambda P:(.75-.50*np.exp(-((P[:,1]-1.09)/.09)**2))/(.10+.90*ss3(P[:,1],.965,1.03))*(.6+.4*ss3(P[:,1],.965,1.03))+0*P[:,1],1.,.016,lambda P:.0032*(1-ss3(P[:,1],.965,1.01))); tk=cloth(Fb,'t',.9,(0,0,0),.0021,skip=.0125); SP.append(lay(tk,tank_uv,'woman_top','rib')); be=cloth(Fe,'t',.9,(0,0,0),.0021,skip=.0125); lift_=None; SP.append(lay(be,tank_uv,'woman_top_edge','bind'))
X=Xskin; WHITE=(214,211,204); an_=lambda q:np.arctan2(q[:,0],q[:,2])
def ringat(P,yf,ang): return np.array([P[np.argmin(((P-[np.sin(t)*.17,yf,np.cos(t)*.13+.02])*[1,3,1])@np.eye(3)**2@np.ones(3)*0+(P[:,1]-yf)**2*9+(1-np.cos(np.arctan2(P[:,0],P[:,2]-.02)-t))*.03)] for t in ang])
# (the stitch line of the hem is left out: the cloth hangs free there)
# the shorts: denim that stands off the thigh a little, more towards the hem
sh_=lambda V,N:(.0016+.0022*(1-ss3(V[:,1],KN,KN+.105)))*np.where(N[:,0]*np.sign(V[:,0])<-.2,.35,1.)-.0022*ss3(V[:,1],.925,.945)
def denim_folds(P):   # creases that worn denim keeps while she stands: stacked over the shoe, behind the knee, and fanning out from the hip. Each runs only part of the way round
    sd=np.sign(P[:,0]); y=P[:,1]; e=np.linspace(KN,.90,40); k=P[:,0]>0; mid=np.array([[(P[k&(np.abs(y-t)<.02)][:,j].min()+P[k&(np.abs(y-t)<.02)][:,j].max())/2 for j in(0,2)] for t in e]); a=np.arctan2(np.abs(P[:,0])-np.interp(y,e,mid[:,0]),P[:,2]-np.interp(y,e,mid[:,1])); h=0*y
    rg=np.random.default_rng(12)
    def fold(y0,a0,wa,slant,w,amp,side): 
        u=np.angle(np.exp(1j*(a-a0))); d=y-y0-slant*u-.006*np.sin(2*u+y0*40); return 1.9*amp*np.exp(-(d/w)**2)*np.exp(-(u/wa)**2)*np.where(sd==side,1,0)
    for side in(1,-1):
        for y0,am in((.118,.0030),(.146,.0034),(.178,.0026),(.214,.0018)): h=h+fold(y0+rg.normal()*.004,rg.uniform(-.5,.5),rg.uniform(.9,1.4),rg.uniform(-.016,.016),.0085,am,side)+fold(y0+.013+rg.normal()*.004,np.pi+rg.uniform(-.6,.6),rg.uniform(.7,1.2),rg.uniform(-.014,.014),.0085,am*.8,side)
        for y0,am in((.440,.0020),(.468,.0028),(.497,.0024),(.528,.0016)): h=h+fold(y0+rg.normal()*.004,np.pi+rg.uniform(-.5,.5),rg.uniform(.7,1.0),rg.uniform(-.02,.02),.0085,am,side)
        for y0,sl,am in((.800,.030,.0018),(.826,.040,.0022),(.852,.048,.0016)): h=h+fold(y0,-.35,.75,sl,.0085,am,side)
    return h
X=folds(X,Fsh,'pants',lambda P,Y:(ss3(P[:,1],KN+.015,KN+.11)*.92+.08)*(1-ss3(P[:,1],.875,.925)),lambda P:(.13 if not LONG else .16+.10*(1-ss3(P[:,1],.30,.55)))*(1-ss3(P[:,1],.88,.94)),.8,.012 if LONG else .008,(lambda P:denim_folds(P)+(.0015+.0025*(1-ss3(P[:,1],.45,.80))+.0085*(1-ss3(P[:,1],.13,.42)))*(1-ss3(P[:,1],.80,.90))) if LONG else (lambda P:0*P[:,1])); sp=cloth(Fsh,'s',.88,(0,0,0),.0014); add_=sh_(sp['V'],sp['N'])-.0014
nn=len(np.unique(Fsh)); sm_=nr(np.c_[sp['N'][:,0],0*sp['N'][:,1],sp['N'][:,2]]); sp['V']=sp['V']+sm_*add_[:,None]*1.
exec(g_[g_.index('LEGB='):g_.index('def top_uv')].replace('S_=spread(P,s)','S_=P')); pp=sp; SP.append(lay(sp,pants_uv,'woman_shorts','denim',rough=.88))
THR=(176,150,104); DEN=(92,121,158)
def near(P,N,x,y,z): I=np.where(N[:,2]*z>.15)[0]; r=(P[I,0]-x)**2+(P[I,1]-y)**2; q=np.argsort(r)[:8]; w=1/(r[q]+2e-6); return np.array([x,y,(P[I[q],2]*w).sum()/w.sum()])
def line(pts,name,rgb=THR,w=.0026,z=1): pts=np.array(pts); SP.append(ribbon(sp,[near(sp['V'],sp['N'],x,y,z) for x,y in np.concatenate([np.linspace(a,b,6)[:-1] for a,b in zip(pts[:-1],pts[1:])]+[pts[-1:]])],name,rgb,w=w))
for s in(1,-1):
    P=sp['V']; YS=np.arange(KN+.004,.944,.014); Q_=np.array([P[np.argmin(np.where((P[:,0]*s>0)&(np.abs(P[:,1]-y)<.007),-P[:,0]*s,9))] for y in YS]); Q_[:,2]=np.polyval(np.polyfit(YS,Q_[:,2],7 if LONG else 2),YS); Q_[:,1]=YS; SP.append(ribbon(sp,Q_,f'woman_shorts_side{s}',DEN,w=.0052,lift=.0010))
    line([(s*.070,.925),(s*.078,.905),(s*.100,.888),(s*.150,.884)],f'woman_shorts_pocket{s}')
    line([(s*.045,.893),(s*.043,.812),(s*.082,.793),(s*.121,.812),(s*.119,.893),(s*.045,.893)],f'woman_shorts_back{s}',z=-1)
    for y_h in(.0215,.0255):
        k_=(P[:,0]*s>.004)&(np.abs(P[:,1]-(KN+y_h))<.014)&(sp['N'][:,1]>-.8); L=P[k_]; m=(L.min(0)+L.max(0))/2; a_=np.arctan2(L[:,0]-m[0],L[:,2]-m[2]); r_=np.hypot(L[:,0]-m[0],L[:,2]-m[2]); B_=lambda t:np.stack([f(j*t) for j in range(7) for f in(np.cos,np.sin)],1); co=np.linalg.lstsq(B_(a_).T@B_(a_)+1e-3*np.eye(14),B_(a_).T@r_,rcond=None)[0]; t_=np.linspace(-np.pi,np.pi,73); R_=B_(t_)@co; SP.append(ribbon(sp,np.c_[m[0]+np.sin(t_)*R_,np.full(73,KN+y_h),m[2]+np.cos(t_)*R_],f'woman_shorts_hem{s}_{int(y_h*1e4)}',THR,w=.0015,lift=.0012))
line([(0,.925),(0,.84)],'woman_shorts_front',DEN,w=.005); line([(0,.925),(0,.84)],'woman_shorts_seat',DEN,w=.005,z=-1); line([(.022,.925),(.022,.875),(.002,.852)],'woman_shorts_fly')
X=Xskin; X[:,:3]-=X[:,3:6]*((.005*ss3(X[:,CH],.004,.016)+.013*ss3(X[:,CH],.012,.046))*(1-ss3(X[:,1],.80,.85)))[:,None]; d=d_keep; sk_,uv_,col_,nrm_=skinpic(X,skin,nw,hc_x,hd_,hn_,dict(el=[np.array(B[ix['lowerarm_'+a],:3,3]) for a in 'lr'],kn=[np.array(B[ix['calf_'+a],:3,3]) for a in 'lr'],wr=[np.array(B[ix['hand_'+a],:3,3]) for a in 'lr'],sh=[np.array(B[ix['upperarm_'+a],:3,3]) for a in 'lr'],an=[np.array(B[ix['foot_'+a],:3,3]) for a in 'lr'],yc=1.476),d,int(os.environ.get('SKPX','2048')),dim)
vm,F2=sk_; Xb=X; X=X[vm]; p=part(F2,'woman_skin',.6,(200,150,120),0.); uu=np.unique(F2); np.savez('/tmp/skin_m.npz',V=p['V']); p['uv']=uv_[uu]; p['col']=cv2.imencode('.jpg',col_,[1,93])[1].tobytes(); p['nrm']=cv2.imencode('.jpg',nrm_,[1,93])[1].tobytes(); SP.append(p); X=Xb; cv2.imwrite('/tmp/sk_c.png',col_); cv2.imwrite('/tmp/sk_n.png',nrm_)
# socks and shoes
sock=F[(X[F][...,1].max(1)<.150)] if False else None
X,_,Fa=cc(np.c_[X],F,CH,-(KN-.112)); sock_uv=lambda P,F:corner(np.where(P[:,0]>0,np.arctan2(P[:,0]-.172,P[:,2]-.02),np.arctan2(P[:,0]+.172,P[:,2]-.02)),np.full(len(P),.04),P[:,1],F); SP.append(lay(cloth(Fa,'woman_socks',.9,(226,226,222),.0016),sock_uv,'woman_socks','bind'))
import trainer as tr_; lcol_,lnrm_=tr_.lace(); fN=nrmv(sV)
for a_,sg in(('l',1),('r',-1)):
    kf=np.where((sV[:,1]<.13)&(sV[:,0]*sg>.02))[0]; mir=lambda v:v*np.array([sg,1,1]); np.savez('/tmp/foot_dbg.npz',V=mir(sV[kf]),N=mir(fN[kf])) if sg>0 else None; t_=tr_.build(mir(sV[kf]),mir(fN[kf])); fo_,ba_=names.index('foot_'+a_),names.index('ball_'+a_); zb=B[ba_,2,3]
    def shoe_(V,N,F,name,rgb,rough):
        global X
        v,n=mir(V),mir(N); F=F if sg>0 else F[:,::-1]; f0=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]); F=F if (f0*n[F].sum(1)).sum()>0 else F[:,::-1]; D_,i=cKDTree(sV[kf]).query(v,k=12); i=kf[i]; w=1/(D_+.004); w/=w.sum(1,keepdims=True); W_=(sW[i]*w[...,None]).sum(1); mp=(MP[i]*w[...,None]).sum(1); t=np.clip((v[:,2]-(zb-.035))/.070,0,1); t=t*t*(3-2*t); fb=W_[:,fo_]+W_[:,ba_]; W_[:,fo_]=fb*(1-t); W_[:,ba_]=fb*t; X=np.c_[v,n,W_,mp,mp*0,np.zeros((len(v),5))].astype('f4'); return part(F,name,rough,rgb)
    lac_,rows_,half_=tr_.lines(t_['pt']); up=shoe_(t_['UV'],t_['UN']*np.sign((t_['UN']*(t_['UV']-t_['UV'].mean(0))).sum()),t_['UF'],'woman_shoe_'+a_,(200,200,196),.86); up['uv']=t_['UT']
    if sg>0: pc_,pn_=tr_.picture(rows_,half_); cv2.imwrite('/tmp/shoe_c.png',pc_); jc_,jn_=[cv2.imencode('.jpg',q,[1,92])[1].tobytes() for q in(pc_,pn_)]
    up['col'],up['nrm']=jc_,jn_; SP.append(up); SP.append(shoe_(t_['SV'],t_['SN']*np.sign((t_['SN']*(t_['SV']-t_['SV'].mean(0))).sum()),t_['SF'],'woman_sole_'+a_,(198,195,186),.75))
    for i,q in enumerate(lac_): SP.append(ribbon(up,mir(np.array(q)),f'woman_lace{i}_{a_}',(214,213,208),w=.0062,lift=.0019 if i<len(rows_) else .0026)); SP[-1]['col']=lcol_; SP[-1]['nrm']=lnrm_
parts=[p for p in parts if not any(q in p['name'] for q in('knit','trousers','boot'))]+SP; print([(p['name'],len(p['V']),len(p['F']),len(p.get('morph',[]))) for p in SP])
import skintone; skintone.run(parts,B,names,eyes) if int(os.environ.get('TONE','1')) else None
