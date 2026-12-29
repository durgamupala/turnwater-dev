# sculpt.inc.py : what cloth hid and bare skin shows: collarbones, the hollow above them, neck cords, the fuller forearm; and in the bends the cap of the shoulder and the point of the elbow
def bump(c,r): return np.exp(-(((sV-np.asarray(c))/np.asarray(r))**2).sum(1))
def alongline(pts,front=True):   # distance to a line drawn on the front of the body, + above it, and where along it (0..1)
    P=sV[:,:2]*[1,1]; L=np.array(pts); L=np.stack([np.interp(np.linspace(0,1,60),np.linspace(0,1,len(L)),L[:,j]) for j in(0,1)],1); d,i=cKDTree(L).query(P); t=nr(np.gradient(L,axis=0)); up=np.c_[-t[:,1],t[:,0]]; up*=np.sign(up[:,1:2]+1e-9); return ((P-L[i])*up[i]).sum(1),i/59.,d
SC={}; S3=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); base=np.zeros(len(sV)); fr_=S3(sN[:,2],.05,.35)*(sV[:,2]>.0)*(sV[:,1]>1.25); G1=lambda x,w:np.exp(-(x/w)**2)
for s in(1,-1):
    h,t,dd_=alongline([(s*.016,1.374),(s*.045,1.385),(s*.075,1.392),(s*.105,1.398),(s*.138,1.402)]); en=S3(t,-.05,.10)*(1-S3(t,.80,1.0)); near_=(np.abs(dd_-np.abs(h))<.004)
    base+=fr_*en*near_*(.0088*G1(h,.0075)-.0085*G1(h-.019,.0110)*S3(t,.12,.4)-.0010*G1(h+.014,.008))
    h,t,dd_=alongline([(s*.013,1.386),(s*.026,1.420),(s*.042,1.455)]); base+=fr_*(np.abs(dd_-np.abs(h))<.004)*.0026*G1(h,.0065)*(1-S3(t,.5,.95))*S3(sV[:,2],.02,.05)
    base-=fr_*.0018*bump([s*.128,1.350,.08],[.012,.030,.05])
base-=fr_*.0055*bump([0,1.388,.088],[.0095,.0100,.04])
for a_,sg in(('l',1),('r',-1)):
    el_,wr_h,sh_j=[np.array(B[ix[k+a_],:3,3]) for k in('lowerarm_','hand_','upperarm_')]; ax=nr((wr_h-el_)[None])[0]; up_=nr((sh_j-el_)[None])[0]; bk=nr(-(ax+up_)[None])[0]; hg=nr(np.cross(up_,ax)[None])[0]; md=hg if hg[0]*sg<0 else -hg   # bk: out over the point of the elbow, md: to the body
    q=sV-el_; t=q@ax; rad_=q-t[:,None]*ax; rl=np.linalg.norm(rad_,axis=1); on=(rl<.07)&(sV[:,0]*sg>.2)&(sV[:,1]>.9); sd=(rad_@(-md))/np.maximum(rl,1e-6)   # the thumb's side is away from the body here
    base+=on*S3(t,.0,.03)*G1(t-.062,.045)*(.0012+.0034*S3(sd,-.2,.8)); base-=on*G1(t-.175,.035)*.0010
    # the point of the elbow, and the smaller knob on its inner side, come out as it bends
    skq=lambda c,r:bump(c,[r]*3)*(sV[:,0]*sg>.2)
    tip=el_+bk*.036; kn=el_+md*.030+bk*.010; dn=el_+md*.017+bk*.030
    for kk,g in(('39',.25),('59',.5),('84',.8),('129',1.),('154',1.)):
        n=f'elbow_{a_}_{kk}'; j=K.index(n); MPj=np.r_[((.0032+(.0035 if kk in('129','154') else 0))*skq(tip,.012)+.0024*skq(kn,.011)-.0022*skq(dn,.0085))*g]; SC.setdefault(n,np.zeros(len(sV))); SC[n]+=MPj
    for kk,g in(('90',.3),('110',.6),('130',.9),('148',1.),('165',1.),('178',1.)):
        n=f'shoulder_{a_}_side_{kk}'; SC.setdefault(n,np.zeros(len(sV))); SC[n]+=g*(.0095*bump([sg*.190,1.365,.025],[.030,.036,.045])-.0045*bump([sg*.158,1.335,.075],[.010,.040,.030])-.0035*bump([sg*.205,1.300,.055],[.016,.012,.030])-.0045*bump([sg*.140,1.412,.012],[.024,.026,.034])+.0040*bump([sg*.085,1.425,-.010],[.034,.030,.036]))
# wrist: the cut was 12.6 cm round, a grown woman's is about 15; the seat was 3 cm flatter than real women with these hips
WRI=.0042; wrist_=lambda th:WRI*S3(th,-.115,-.020)*(1-S3(th,.004,.040))
for a_ in 'lr':
    el_,wr_h=[np.array(B[ix[k+a_],:3,3]) for k in('lowerarm_','hand_')]; ax=nr((wr_h-el_)[None])[0]; th=(sV-wr_h)@ax; r=np.linalg.norm(sV-wr_h-th[:,None]*ax,axis=1); base+=wrist_(th)*(r<.06)*(np.abs(sV[:,0])>.3)*(sV[:,1]>.8)
SEAT=float(os.environ.get('SEAT','1')); zb_=S3(-sV[:,2],-.015,.045)
for s in(1,-1): base+=SEAT*zb_*(np.abs(sV[:,0])<.2)*(.0170*bump([s*.078,.868,-.10],[.062,.062,.09])-.0035*bump([s*.075,.780,-.09],[.060,.020,.09]))   # seat_
ft_=S3(sV[:,2],.02,.06)*S3(sN[:,2],-.1,.4); bk2=S3(-sN[:,2],.1,.6)*(sV[:,1]>.95)
for s in(1,-1): base+=SEAT*ft_*(.0080*bump([s*.082,1.222,.10],[.052,.048,.08])-.0020*bump([s*.080,1.165,.10],[.055,.018,.08])); base+=SEAT*bk2*(.0042*bump([s*.082,1.300,-.10],[.026,.050,.06])+.0012*bump([s*.038,1.10,-.09],[.024,.090,.06]))   # an ordinary bust, shoulder blades, the two cords beside the spine
base-=SEAT*bk2*.0030*G1(sV[:,0],.024)*S3(sV[:,1],.97,1.03)*(1-S3(sV[:,1],1.30,1.38))
base+=SEAT*.0055*np.exp(-((sV[:,1]-.862)/.062)**2)*(np.abs(sV[:,0])<.22)*S3(np.abs(sN[:,0]),.35,.85)*(sV[:,0]*sN[:,0]>0)   # hips, at their widest
base-=SEAT*.0070*np.exp(-((sV[:,1]-1.080)/.052)**2)*(np.abs(sV[:,0])<.20)*S3(np.abs(sN[:,0]),.3,.8)
CAPW=float(os.environ.get('CAPW','1')); ARM=float(os.environ.get('ARM','1'))   # Raju, 28 Dec: arms a little fuller. Muscle in shoulder, upper arm and the top of the forearm; elbow and wrist stay narrow
def girth(P,c,ax,r=.075):   # round a limb, by a plane through c
    s=(P-c)@ax; w=np.linalg.norm(P-c-s[:,None]*ax,axis=1); T=sT[(np.abs(s[sT]).max(1)<.03)&(w[sT].max(1)<r)]; o=[]
    for t in T[(s[T].min(1)<0)&(s[T].max(1)>=0)]:
        q=[P[t[i]]+(P[t[(i+1)%3]]-P[t[i]])*s[t[i]]/(s[t[i]]-s[t[(i+1)%3]]) for i in range(3) if (s[t[i]]<0)!=(s[t[(i+1)%3]]<0)]
        if len(q)==2: o.append(np.linalg.norm(q[0]-q[1]))
    return sum(o)*100
def girths(P):
    p0,p1,p2=[np.array(B[ix[k],:3,3]) for k in('upperarm_l','lowerarm_l','hand_l')]; a1,a2=nr((p1-p0)[None])[0],nr((p2-p1)[None])[0]; return dict(upper=[round(girth(P,p0+(p1-p0)*t,a1),1) for t in(.45,.6,.75,.9)],fore=[round(girth(P,p1+(p2-p1)*t,a2,.06),1) for t in(.15,.25,.4,.6,.8,.97)])
for a_,sg in(('l',1),('r',-1)):
    p0,p1,p2=[np.array(B[ix[k+a_],:3,3]) for k in('upperarm_','lowerarm_','hand_')]; L_=np.linalg.norm(p1-p0); ax=(p1-p0)/L_; t=((sV-p0)@ax)/L_; r=sV-p0-(t*L_)[:,None]*ax; rl=np.linalg.norm(r,axis=1); on=(rl<.085)*(sV[:,0]*sg>.14)*1.*(sV[:,1]>1.0); fr2=r[:,2]/np.maximum(rl,1e-6); out_=r[:,0]*sg/np.maximum(rl,1e-6)
    inn=S3(-out_,-.3,.5); base+=ARM*on*(S3(t,.12+.22*inn,.36+.30*inn)*(1-.42*S3(t,.66,.97))*(1-S3(t,1.0,1.22))*(.0042+.0016*np.abs(fr2))-CAPW*.0088*G1(t-.10,.17)*S3(out_,-.1,.6))
    ax=nr((p2-p1)[None])[0]; t=(sV-p1)@ax; r=sV-p1-t[:,None]*ax; on=(np.linalg.norm(r,axis=1)<.065)*(sV[:,0]*sg>.2)*(sV[:,1]>.9); base+=ARM*on*.0038*(.62+.38*S3(t,.004,.05))*S3(t,-.02,.02)*(1-S3(t,.07,.175))
for a_,sg in(('l',1),('r',-1)):   # behind the knee: two cords with a hollow between them, above it; the calf begins below
    kn_=np.array(B[ix['calf_'+a_],:3,3]); q=sV-kn_; bh=S3(-sN[:,2],.1,.5)*(sV[:,0]*sg>0)*(np.abs(q[:,1])<.14); base+=bh*(.0030*G1(q[:,1]-.030,.034)*(G1(q[:,0]-.027,.008)+G1(q[:,0]+.027,.008))-.0032*G1(q[:,1]-.012,.030)*G1(q[:,0],.017))
    hp_,an_=[np.array(B[ix[k+a_],:3,3]) for k in('thigh_','foot_')]; leg_=(sV[:,0]*sg>0)*(sV[:,1]<.80); sid=S3(np.abs(sN[:,0]),.35,.8)*S3(-sN[:,2],-.35,.15)+S3(-sN[:,2],.3,.8)*.6; sid=np.minimum(sid,1); dy=q[:,1]   # pressed together, thigh and calf leave one line: the thigh lies over the edge of the calf
    fd=leg_*sid*(.0075*S3(dy,-.004,.024)*(1-S3(dy,.13,.21))-.0080*S3(-dy,-.010,.014)*(1-S3(-dy,.13,.22)))
    for kk,g in(('98',.3),('128',.8),('141',1.),('153',1.)): SC[f'knee_{a_}_{kk}']=fd*g
for s_ in(1,-1):   # a woman's shoulders: caps not square, a line that falls from neck to shoulder, the back narrow under the arms
    base-=CAPW*.0070*S3(sN[:,1],.25,.8)*bump([s_*.155,1.385,-.01],[.040,.050,.07]); base-=CAPW*.0050*S3(np.abs(sN[:,0]),.2,.7)*bump([s_*.150,1.225,-.02],[.045,.075,.07])
base=.4*base+.6*(AcS@base); V1=sV+sN*base[:,None]; n0=nrmv(sV); n1=nrmv(V1); X[:,:3]=V1; X[:,3:6]=nr(sN+n1-n0)
for n,m in SC.items():
    j=K.index(n); a=slice(nx0+3*j,nx0+3*j+3); b=slice(nx0+ns+3*j,nx0+ns+3*j+3); old=X[:,a].astype(float); new=old+X[:,3:6]*m[:,None]; X[:,b]+=nrmv(V1+new)-nrmv(V1+old); X[:,a]=new
# along the upper arm the bends run into one another evenly: no steps on its under side
Y=X[:,6:].astype(float); m=np.zeros(len(sV))
for a_ in 'lr':
    p0,p1=np.array(B[ix['upperarm_'+a_],:3,3]),np.array(B[ix['lowerarm_'+a_],:3,3]); ax=p1-p0; t=((sV-p0)@ax)/(ax@ax); r=np.linalg.norm(sV-p0-t[:,None]*ax,axis=1); m=np.maximum(m,S3(t,.34,.60)*(1-S3(t,.80,.93))*(1-S3(r,.062,.078))*(sV[:,0]*np.sign(p0[0])>.165))
k=np.where(m>0)[0]; Ak=AcS[k]; mk_=m[k][:,None]*.8
for _ in range(60): Y[k]+=mk_*(Ak@Y-Y[k])
X[k,6:]=Y[k]
# the dent in the armpit of a raised arm, filled so that the skin around runs on through it (armpit.npz, measured in the pose itself by armpit.py)
if os.path.exists('armpit.npz') and os.environ.get('PITFIX','1')=='1':
    az_n=np.load('armpit.npz'); dq,iq=cKDTree(az_n['R']).query(V1,k=4); wq=1/(dq+.0005)**2; wq/=wq.sum(1,keepdims=True); wq*=(dq[:,:1]<.012)
    for a_ in 'lr':
        D_=(az_n[a_][iq]*wq[...,None]).sum(1)
        for kk,g in((110,.4),(130,1.),(148,1.),(165,1.),(180,1.)):
            n=f'shoulder_{a_}_side_{kk}'
            if n in K: j=K.index(n); a=slice(nx0+3*j,nx0+3*j+3); b=slice(nx0+ns+3*j,nx0+ns+3*j+3); old=X[:,a].astype(float); new=old+D_*g; X[:,b]+=nrmv(V1+new)-nrmv(V1+old); X[:,a]=new
if os.path.exists('armpit_n.npz') and os.environ.get('PITFIX','1')=='1':
    az_n=np.load('armpit_n.npz'); dq,iq=cKDTree(az_n['R']).query(V1,k=4); wq=1/(dq+.0005)**2; wq/=wq.sum(1,keepdims=True); T_=nr((az_n['N'][iq]*wq[...,None]).sum(1))
    for a_ in 'lr':
        sg=1 if B[ix['upperarm_'+a_]][0][3]>0 else -1; mk_=(np.exp(-(np.linalg.norm(V1-np.array([sg*.1650,1.268,.018]),axis=1)/.042)**4)*(dq[:,0]<.010))[:,None]; print('light in the armpit',a_,(mk_>.1).sum())
        No=X[:,3:6].astype(float).copy(); Nn=nr(No*(1-mk_)+T_*mk_); hi=[f'shoulder_{a_}_side_{kk}' for kk in(130,148,165,180)]   # hidden while the arm hangs, so the raised arm's light is its normal state
        for j,n in enumerate(K):
            b=slice(nx0+ns+3*j,nx0+ns+3*j+3)
            if n in hi: X[:,b]=X[:,b]*(1-mk_)+(T_-Nn)/.95*mk_
            elif n.startswith(f'shoulder_{a_}_side') and mk_.max()>0: X[:,b]=X[:,b]+(No-Nn)
        X[:,3:6]=Nn
X[:,6:6+nw]=np.maximum(X[:,6:6+nw],0); X[:,6:6+nw]/=X[:,6:6+nw].sum(1,keepdims=True)
print('girth cm before',girths(sV),'after',girths(V1),'height',(sV[:,1].max()-sV[:,1].min()).round(3)); full=V1.copy(); print('sculpted mm',np.abs(base).max()*1000,{n:(np.abs(m).max()*1000).round(1) for n,m in SC.items() if '_l_' in n})
