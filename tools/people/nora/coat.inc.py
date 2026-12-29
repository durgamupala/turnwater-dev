# The first morning: a wool coat with a skirt to the knee, a knitted scarf and mittens. Read by shape.py after everything else
IBM=np.array([(np.array(m).reshape(4,4).T@np.linalg.inv(g['maia_head']['M'])) for m in g['maia_head']['ibs']]); BP={n:np.linalg.inv(m)[:3,3] for n,m in zip(J,IBM)} # where the joints are in the pose the cloth is bound in
SC={k:S[k] for k in ('maia_head','maia_eyes','maia_teeth','maia_tongue','maia_inlip','maia_lash')}; SB=dict(S); S.clear(); S.update(SC); NB=dict(new_); keep_={k:NB[k] for k in ('nora_shell','nora_curls')}; new_.clear(); new_.update(keep_)
KNN=normals(kn['X'],kn['F']); T0={n:t for n,t in kn['T'].items()}; put('maia_knit',kn,kn['X']+KNN*.0050,T0)
nk_=g['maia_knit_neck']; NNK=normals(nk_['X'],nk_['F']); c_=nk_['X'].mean(0); q_=nk_['X']+NNK*.0045; q_[:,1]+=.004; put('maia_knit_neck',nk_,q_,nk_['T'])
hd_=g['maia_hands']; HX=hd_['X']; HN=normals(HX,hd_['F']); put('maia_hands',hd_,HX-HN*.0028,hd_['T']); HD=dense(hd_['j'],hd_['w']); HK=cKDTree(HX)
def near_w(P,k=10,s=.012): d_,i_=HK.query(np.asarray(P),k=k); q_=np.exp(-(d_/s)**2)+1e-9; return sparse((HD[i_]*(q_/q_.sum(1,keepdims=True))[:,:,None]).sum(1))
def loft(rings,uvs): # rings: n x m x 3, closed round
    n,m=rings.shape[:2]; V=rings.reshape(-1,3); F_=[]
    for i in range(n-1):
        for k in range(m-1): a=i*m+k; F_+=[[a,a+1,a+m+1],[a,a+m+1,a+m]]
    F_=np.array(F_); cc=rings.mean(1); nn_=np.cross(V[F_[:,1]]-V[F_[:,0]],V[F_[:,2]]-V[F_[:,0]]); o_=((V[F_].mean(1)-np.repeat(cc[:-1],2*(m-1),0))*nn_).sum(1).mean(); return V,(F_ if o_>0 else F_[:,::-1]),uvs
allm=dict(P=[],F=[],U=[],j=[],w=[]); alls=dict(P=[],F=[],U=[],j=[],w=[])
def more(A,V,F_,U_,jw_): n=sum(map(len,A['P'])); A['P'].append(V); A['F'].append(F_+n); A['U'].append(U_); A['j'].append(jw_[0]); A['w'].append(jw_[1])
th_=np.linspace(0,2*np.pi,19)
for s_ in 'lr':
    sd=1 if s_=='l' else -1; B=lambda n:BP[n+'_'+s_]; el,wr=B('lowerarm'),B('hand'); mine=np.sign(HX[:,0])==sd
    ax=wr-el; La=np.linalg.norm(ax); ax/=La; u_=np.cross(ax,[0,0,1.]); u_/=np.linalg.norm(u_); v_=np.cross(ax,u_)
    # sleeve to the wrist: as wide as the arm under it asks, and a turned hem
    R=[];U_=[]; arm=HX[mine]; kn_a=kn['X'][(np.sign(kn['X'][:,0])==sd)&(np.abs(kn['X'][:,0])>.2)]
    for i,t_ in enumerate([.24,.33,.48,.58,.68,.78,.88,.96,1.0,1.004,.99]):
        c_=el+ax*La*t_; h_=(arm-c_)@ax; q=arm[np.abs(h_)<.012]-c_; ru=max(np.percentile(np.abs(q@u_),96),.018) if len(q)>4 else .03; rv=max(np.percentile(np.abs(q@v_),96),.018) if len(q)>4 else .03; sl=[.017,.0165,.016,.0155,.015,.0145,.014,.0135,.013,.0115,.006][i]; ru=.35*ru+.65*.026; rv=.35*rv+.65*.026
        if i<3:
            q=kn_a[np.abs((kn_a-c_)@ax)<.016]-c_; ru=max(ru+sl,np.percentile(np.abs(q@u_),90)+.0035 if len(q)>3 else 0)-sl; rv=max(rv+sl,np.percentile(np.abs(q@v_),90)+.0035 if len(q)>3 else 0)-sl
        R.append([c_+u_*np.cos(a)*(ru+sl)*(1+.03*np.sin(a*3+i*1.7))+v_*np.sin(a)*(rv+sl)*(1+.03*np.sin(a*2+i)) for a in th_]); U_+=[[k/18*1.4,t_*2] for k in range(19)]
    V,F_,U_=loft(np.array(R),U_); more(alls,V,F_,U_,near_w(V))
    # mitten
    mt=B('middle_03'); mk=B('middle_01'); tipv=mt+(mt-B('middle_02'))*1.75; ax=(tipv-wr); Lm=np.linalg.norm(ax); ax/=Lm; u_=B('index_01')-B('pinky_01'); u_-=ax*(u_@ax); u_/=np.linalg.norm(u_); v_=np.cross(ax,u_); T1,T2,T3=B('thumb_01'),B('thumb_02'),B('thumb_03'); thp=T3+(T3-T2)*.95
    segd=lambda P,a,b:(lambda t:np.linalg.norm(P-(a+t[:,None]*(b-a)),axis=1))(np.clip(((P-a)@(b-a))/((b-a)@(b-a)),0,1)); isth=np.minimum(segd(arm,T2,T3),segd(arm,T3,thp))<.0105
    R=[];U_=[]; ho=arm[~isth]
    for i,t_ in enumerate([-.32,-.24,-.12,0,.12,.25,.4,.55,.7,.82,.92,1.0,1.05]):
        c_=wr+ax*Lm*min(t_,1.02); h_=(ho-c_)@ax; q=ho[np.abs(h_)<.010]-c_ if t_<.95 else ho[(ho-wr)@ax>Lm*.86]-c_; 
        if len(q)>5: a0,a1=np.percentile(q@u_,[2,98]); b0,b1=np.percentile(q@v_,[2,98])
        cu=(a0+a1)/2; cv=(b0+b1)/2; ru=(a1-a0)/2+.0048; rv=(b1-b0)/2+.0050; k_={11:.80,12:.12}.get(i,1.); rib=.0035 if i<3 else 0; ru=(ru+rib)*k_; rv=(max(rv,.012)+rib)*k_
        R.append([c_+u_*(cu+np.cos(a)*ru)+v_*(cv+np.sin(a)*rv) for a in th_]); U_+=[[k/18*1.6,t_*1.6] for k in range(19)]
    R=np.array(R); R[1:-2]=(R[:-3]+2*R[1:-2]+R[2:-1])/4; V,F_,U_=loft(R,U_); more(allm,V,F_,U_,near_w(V,16,.016))
    pts=[T1*.6+T2*.4,T2,(T2+T3)/2,T3,(T3+thp)/2,thp,thp+(thp-T3)*.22]; R=[];U_=[]
    for i,(c_,r_) in enumerate(zip(pts,[.0145,.0140,.0132,.0128,.0122,.0095,.0015])):
        a_=(pts[min(i+1,6)]-pts[max(i-1,0)]); a_/=np.linalg.norm(a_); uu=np.cross(a_,v_); uu/=np.linalg.norm(uu); vv=np.cross(a_,uu); R.append([c_+(uu*np.cos(a)+vv*np.sin(a))*r_ for a in th_]); U_+=[[k/18*.6,i*.12] for k in range(19)]
    V,F_,U_=loft(np.array(R),U_); more(allm,V,F_,U_,near_w(V,8,.008))
for n_,A in (('nora_sleeves',alls),('nora_mittens',allm)): piece(n_,np.vstack(A['P']),np.vstack(A['U']),np.vstack(A['F']),np.vstack(A['j']),np.vstack(A['w']))
# collar of the coat, wider; strip and four horn buttons
KD0=dense(kn['j'],kn['w']); KW=cKDTree(kn['X']); WD=KD0
Vc=np.array(NB['nora_collar']['P']).reshape(-1,3); ctr=np.array([0,1.10,.02]); d_=(Vc-ctr)*[1,0,1]; d_/=np.linalg.norm(d_,axis=1,keepdims=True); lv=np.arange(len(Vc))%nr; Vc=Vc+d_*np.where(lv>=5,.017,np.where(lv>=3,.0115,.009))[:,None]+np.where(lv>=5,-.004,.0015)[:,None]*[0,1,0]; Fc=np.array(NB['nora_collar']['F']).reshape(-1,3)
hh_=hf(Vc[:,0],Vc[:,2]); hh_=np.where(np.isnan(hh_),hn(Vc[:,0],Vc[:,2]),hh_); Vc[:,1]=np.where(lv>=5,np.maximum(Vc[:,1],np.minimum(hh_+.0125,1.125)),Vc[:,1]); piece('nora_coat_collar',Vc,NB['nora_collar']['uv'],Fc,*cloth_w(Vc))
Vs=np.array(NB['nora_strip']['P']).reshape(-1,3)*[1.7,1,1]+[0,0,.0052]; Vs[:,2]=[zz(x,y) for x,y in Vs[:,:2]]+np.tile(np.array(hs),30)+.0095; piece('nora_coat_strip',Vs,NB['nora_strip']['uv'],np.array(NB['nora_strip']['F']).reshape(-1,3),*cloth_w(Vs))
PP=[];FF=[]
for y in (1.035,.975,.915,.855): n_=np.array([0,zz(0,y-.008)-zz(0,y+.008),.016]); n_/=np.linalg.norm(n_); P,f_=disc(np.array([.004,y,zz(.004,y)+.0117]),n_,.0085,.0034); FF+=(f_+sum(map(len,PP))).tolist(); PP.append(P)
PP=np.vstack(PP); piece('nora_buttons',PP,PP[:,:2]*20,FF,*cloth_w(PP))
def wool(c,h,k): n_=cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),1.1)*1.6+cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),4)*2.4; b=cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),45); return np.array(c)*(1+k*.16*n_+.06*b/b.std())[:,:,None]
save=lambda n_,a:cv2.imwrite(O+n_,(np.clip(srgb(a),0,1)*255).astype(np.uint8)[:,:,::-1])
save('coat.png',wool([.155,.108,.062],1024,1)); save('mitten.png',wool([.115,.150,.180],512,1.3)); cv2.imwrite(O+'wool_n.png',nrm(cv2.GaussianBlur(rng.normal(0,1,(512,512)),(0,0),2.2)*1.5,.9)); 
json.dump(dict(old=S,new=new_,ib=[m.T.ravel().tolist() for m in IBM]),open(D+'new_coat.json','w'))
