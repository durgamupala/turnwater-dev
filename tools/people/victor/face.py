# face.py : a softer, older head out of Adam's: form (jowls, a heavier chin and nose, fuller hair combed back from a hairline that has gone back), picture (folds and lines, shaved clean, silver at the temples)
from scipy.interpolate import RBFInterpolator
AB='/tmp/victor/'; PORT=os.environ.get('PORT',WK+'bram_p2.jpg')
# ---------- picture
KS=2048/1100; hp=[p for p in parts if p['name']=='adam_head'][0]; C0=cv2.imdecode(np.frombuffer(hp['col'],'u1'),1).astype('f4'); n_px=C0.shape[0]; yy,xx=np.mgrid[:n_px,:n_px].astype('f4')/KS*(2048/n_px); HM0=cv2.resize(np.load('/home/user/face/hair_map.npy').astype('f4'),(n_px,n_px)); gb=lambda a,s:cv2.GaussianBlur(a,(0,0),s); rf_=np.random.default_rng(4)
face_=(yy<800); skinL=C0.copy()
# clean shaven: the dark points out, then the grey cast
jaw=((ss(yy,560,610)*(1-ss(yy,800,840))*ss(xx,150,175)*(1-ss(xx,925,950)))*(1-np.exp(-(((xx-553)/118)**4+((yy-676)/33)**4)))).astype('f4'); cl_=cv2.erode(cv2.dilate(C0,np.ones((9,9))),np.ones((9,9))); cl_=gb(cl_,1.4); c1=C0*(1-.8*jaw[...,None])+cl_*.8*jaw[...,None]
ref=np.median(C0[int(500*KS):int(545*KS),int(330*KS):int(420*KS)].reshape(-1,3),0); low=gb(c1,26); fix=(ref*np.array([1.03,.97,.92])/np.maximum(low,20)); wj=(jaw*.88)[...,None]; c1=c1*(1+(np.clip(fix,.8,1.7)-1)*wj)
# the hairline has gone back: more at both corners. The skin of the forehead goes on there
hl=np.interp(np.abs(xx-553),[0,60,130,205,262,300,330],[148,146,138,132,166,228,242]).astype('f4'); nz=gb(rf_.standard_normal((n_px,n_px)).astype('f4'),1.2); nz=cv2.resize(nz[:n_px//12],(n_px,n_px),interpolation=cv2.INTER_LINEAR); nz/=nz.std(); front_=(np.abs(xx-553)<322)&(yy<330)&(yy>40); bare=ss(yy-hl+nz*5.,-7,9)*front_*np.clip(1-ss(np.abs(xx-553),296,322),0,1); lum=gb(c1,1.).mean(2); isd=np.clip(gb(((lum<112)&(yy<325)).astype('f4'),5)*1.6,0,1)
srcy=np.clip(262+(262-yy)*.28+6*np.sin(xx/37),215,292); my=(srcy*KS).astype('f4'); mx=(np.clip(553+(xx-553)*.86,335,770)*KS).astype('f4'); fs=cv2.remap(c1,mx,my,cv2.INTER_LINEAR); wb_=(bare*np.maximum(isd,HM0*1.)).clip(0,1)[...,None]; c1=c1*(1-wb_)+fs*wb_; HMN=HM0*(1-np.clip(bare,0,1))
# lines and folds of a man of fifty: read off an invented portrait of that age (only the light and dark, never the features), and a few drawn
br=cv2.imread(PORT).astype('f4').mean(2); a_=np.array([[330,313,412,405],[655,313,702,405],[400,325,462,425],[590,325,638,425],[262,325,342,410],[735,325,765,410],[490,548,552,592],[395,525,490,575],[590,525,622,575],[485,300,552,400],[395,685,455,674],[590,685,655,674],[490,935,552,790],[150,740,195,740],[830,740,910,740],[115,500,235,520],[880,500,868,520],[330,200,410,318],[650,200,700,318],[490,100,552,235],[210,110,300,240],[790,110,800,240]],float); g_=np.stack(np.meshgrid(np.arange(180,930,10),np.arange(190,800,10)),-1).astype(float); R_=RBFInterpolator(a_[:,2:],a_[:,:2],kernel='thin_plate_spline',smoothing=3.)(g_.reshape(-1,2)).reshape(g_.shape); up=lambda q:cv2.remap(q.astype('f4'),((xx-180)/10).astype('f4'),((yy-190)/10).astype('f4'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); bx,by_=up(R_[...,0]),up(R_[...,1])
B4=cv2.resize(br,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); sx=2*(210+bx*.42); sy=2*(230+by_*.42); lo=gb(B4,17); rt=np.log((gb(B4,1.1)+6)/(lo+6)); rt=cv2.remap(rt,sx.astype('f4'),sy.astype('f4'),cv2.INTER_CUBIC)
mt=1-ss(np.hypot((bx-490)/265,(by_-665)/150),.90,1.10); eye_=np.maximum(1-ss(np.hypot((bx-330)/88,(by_-316)/40),.9,1.15),1-ss(np.hypot((bx-655)/88,(by_-316)/40),.9,1.15)); brow=np.maximum(1-ss(np.hypot((bx-315)/135,(by_-222)/46),.9,1.2),1-ss(np.hypot((bx-665)/135,(by_-222)/46),.9,1.2)); no2=(np.hypot((bx-490)/110,(by_-520)/60)<1).astype('f4'); keep_=(1-mt)*(1-eye_)*(1-brow)*(1-gb(no2,6)*.6)*ss(by_,88,112)*(1-ss(by_,880,915))*(1-ss(yy,330,300)*0)*(1-ss(np.abs(xx-553),185,215)*(1-ss(yy,330,365)))*(1-np.maximum(1-ss(np.hypot((bx-255)/75,(by_-775)/70),.8,1.2),1-ss(np.hypot((bx-735)/75,(by_-775)/70),.8,1.2)))*ss(bx,150,185)*(1-ss(bx,800,835)); rt=np.clip(rt,-.34,.16)*keep_
ln=np.zeros((n_px,n_px),'f4')
def line(pts,w,a,soft=0.):   # a fold: dark in the middle, runs out at both ends
    pts=np.array(pts,float); t=np.linspace(0,1,120); k=np.linspace(0,1,len(pts)); from scipy.interpolate import make_interp_spline as mis; q=mis(k,pts,k=min(3,len(pts)-1))(t); d=np.full((n_px,n_px),9e9,'f4')
    global ln; x0,y0=(q.min(0)-6*w-4); x1,y1=(q.max(0)+6*w+4); b=(slice(int(max(0,y0)*KS),int(y1*KS)),slice(int(max(0,x0)*KS),int(x1*KS))); X_=np.stack([xx[b],yy[b]],-1); dd,i=cKDTree(q).query(X_.reshape(-1,2)); dd=dd.reshape(X_.shape[:2]); e_=np.sin(np.pi*np.clip(t[i],.02,.98)).reshape(dd.shape)**.7; v=np.exp(-(dd/w)**2)*e_*a-.32*a*e_*np.exp(-((dd-2.3*w)/(1.5*w))**2); ln[b]+=v
for s_ in(1,-1):
    X_=lambda p:[[553+s_*(x-553),y] for x,y in p]
    line(X_([[486,556],[462,592],[436,634],[424,676],[428,704]]),5.5,.30); line(X_([[486,556],[462,592],[436,634],[424,676]]),14,.13); line(X_([[448,694],[440,722],[444,752]]),5,.17); line(X_([[462,440],[430,462],[388,468],[350,452]]),6,.22); line(X_([[455,436],[420,452],[380,456]]),2.6,.13); line(X_([[338,420],[312,428],[290,444]]),2.2,.20); line(X_([[336,408],[310,406],[286,410]]),2.2,.17); line(X_([[340,432],[318,446],[304,466]]),2.0,.14); line(X_([[533,372],[530,345],[536,322]]),3.2,.20); line(X_([[380,560],[362,600],[352,650]]),7,.07)
for y_,a in((222,.15),(248,.17),(275,.13)): line([[360,y_+8],[440,y_-3],[520,y_+3],[590,y_+1],[670,y_-4],[745,y_+7]],2.6,a)
line([[500,776],[553,768],[606,776]],6,.12)
# the lines are relief, not paint: in the picture only the fine half of the portrait's light and dark and a breath of the drawn folds; the full depth goes into the normals
fine_=rt-gb(rt,7); off_=(1-np.clip(HMN*1.4,0,1))*(yy<800); al=(fine_*.5+rt*.20-ln*.34)*off_; rel=(fine_*.75+rt*.55-ln*1.9)*off_
c1=c1*np.exp(al[...,None]*np.array([1.18,1.05,.82],'f4'))
for _ in range(16): x,y=rf_.uniform(270,830),rf_.choice([rf_.uniform(200,300),rf_.uniform(480,620)]); r_=rf_.uniform(2,6); c1*=1-(np.exp(-((xx-x)**2+(yy-y)**2)/r_**2)*rf_.uniform(.04,.12))[...,None]*np.array([1.2,1.,.7])
# one skin: the forehead was orange beside a greyer jaw
skm=((yy<790)*(xx>205)*(xx<900)).astype('f4')*(1-np.clip(HMN*1.5,0,1))*np.clip((gb(c1.mean(2),3)-85)/25,0,1); skm*=1-np.exp(-(((xx-553)/112)**4+((yy-676)/34)**4)); skm=gb(skm,5); L40=gb(c1*skm[...,None],34)/np.maximum(gb(skm,34),.03)[...,None]; tone_=np.array([112,143,186.]); tone_=np.stack([tone_*(1+0*0)]*1)[0]; c1=c1*(1+(np.clip(tone_/np.maximum(L40,30),.72,1.4)**.72-1)*skm[...,None])
# less patchy: the colour (not the light) of the skin runs softly, and blots of the size of a fingertip go
sm_=skm[...,None]; Lc=c1.mean(2,keepdims=True); ch=c1/np.maximum(Lc,8); chb=gb(ch*sm_,9)/np.maximum(gb(skm,9),.05)[...,None]; ch=ch*(1-.75*sm_)+chb*.75*sm_; Lb=Lc[...,0]; band=(gb(Lb,7)-gb(Lb*skm,30)/np.maximum(gb(skm,30),.05))*skm; eyeb=1-np.exp(-((np.abs(np.abs(xx-553)-150)/95)**4+((yy-410)/60)**4)); Lb=Lb-.5*band*eyeb*(1-np.exp(-(((xx-553)/75)**4+((yy-520)/110)**4))); c1=ch*Lb[...,None]
# brows: thinner, with grey in them
bm=((yy>300)&(yy<385)&(np.abs(np.abs(xx-553)-150)<100)).astype('f4'); dk=np.clip((105-lum)/60,0,1)*gb(bm,4); fl=gb(c1*(1-dk[...,None]),12)/np.maximum(gb(1-dk,12),.05)[...,None]; thin_=dk*(.46+.40*(1-ss(yy-(322-.05*np.abs(xx-553)),-6,10))); c1=c1*(1-thin_[...,None])+fl*thin_[...,None]; hs=np.clip(gb(rf_.standard_normal(lum.shape).astype('f4'),.8)*3.5,0,1); c1+=(dk*hs*46)[...,None]*np.array([1.02,1.,.96])
# hair: salt and pepper on top, silver over the ears
hx=np.abs(xx-553); W_=np.clip(HMN*1.3,0,1)*(yy<760); W_=np.maximum(W_,np.clip((112-gb(c1.mean(2),3))/45,0,1)*ss(hx,276,290)*(1-ss(hx,352,362))*(yy>290)*(yy<520)); side=np.clip(ss(hx,235,300)*(1-ss(hx,405,480))+.55*ss(hx,405,480),0,1); side=side*ss(yy,95,215); L1=c1.mean(2); hi=L1-gb(L1,5); st_r=cv2.resize(gb(rf_.standard_normal((n_px//10,n_px)).astype('f4'),1.),(n_px,n_px)); st_r/=st_r.std(); top_t=.10+.10*np.clip(st_r,0,2); base=gb(L1,1.2)+ (side*(92+19*st_r)+ (1-side)*(9+8*np.clip(st_r,-1,2))) + hi*(.45+.25*side); sil=np.stack([base*.90,base*.945,base*1.0],-1); c1=c1*(1-W_[...,None])+sil*W_[...,None]
c1=c1*np.array([.95,1.,.985]); c1=c1.clip(0,255); cv2.imwrite(WK+'face_col.png',c1.astype('u1')); hp['col']=cv2.imencode('.jpg',c1.astype('u1'),[1,94])[1].tobytes()
nm0=cv2.imdecode(np.frombuffer(hp['nrm'],'u1'),1).astype('f4'); hgt=cv2.resize(gb(rel.astype('f4'),1.0),(nm0.shape[1],)*2)*7.; gx_,gy_=cv2.Sobel(hgt,5,1,0,ksize=3)/8,cv2.Sobel(hgt,5,0,1,ksize=3)/8; nn=nm0/127.5-1; nn[...,2]-=gx_*2.2; nn[...,1]+=gy_*2.2; jw=cv2.resize(jaw,(nm0.shape[1],)*2)[...,None]*.5; nn[...,:2]=nn[...,:2]*(1-jw)+gb(nn[...,:2],2)*jw; hr_=cv2.resize(W_.astype('f4'),(nm0.shape[1],)*2)[...,None]; nn[...,:2]*=1-.80*hr_; nn/=np.linalg.norm(nn,axis=-1,keepdims=True); hp['nrm']=cv2.imencode('.png',((nn+1)*127.5).clip(0,255).astype('u1'))[1].tobytes()
if hp.get('mr'): mr_=cv2.imdecode(np.frombuffer(hp['mr'],'u1'),1).astype('f4'); wh=cv2.resize(W_.astype('f4'),(mr_.shape[1],mr_.shape[0])); mr_[...,1]=np.maximum(mr_[...,1],205*wh); hp['mr']=cv2.imencode('.jpg',mr_.clip(0,255).astype('u1'),[1,93])[1].tobytes()
HMN=np.maximum(HMN,W_*.6*(np.abs(hx-319)<45)*(yy>290)*(yy<520))   # single hairs on the sideburns too
# ---------- form
EY=np.abs(eyes_[0]); 
def form(P):
    P=np.asarray(P,float); a=np.abs(P[:,0]); s=np.sign(P[:,0]); D=np.zeros_like(P)
    def b(c,sg,v): w=np.exp(-(((a-c[0])/sg[0])**2+((P[:,1]-c[1])/sg[1])**2+((P[:,2]-c[2])/sg[2])**2)); D[:,0]+=s*v[0]*w; D[:,1]+=v[1]*w; D[:,2]+=v[2]*w
    b((.056,1.500,.070),(.026,.024,.034),(.0085,-.0045,.001)); b((.050,1.545,.090),(.022,.022,.028),(.0045,-.0025,.0028)); b((.0,1.462,.080),(.036,.018,.036),(0,-.0095,.0045)); b((.0,1.484,.128),(.022,.014,.022),(0,.0015,-.0030))
    b((.0,1.548,.146),(.011,.013,.018),(0,-.0042,.0034)); b((.015,1.549,.126),(.009,.010,.014),(.0034,-.0012,.0010)); b((.0,1.580,.137),(.008,.012,.014),(0,0,.0032)); b((.034,1.625,.112),(.022,.010,.020),(.0010,-.0036,.0012)); b((.028,1.577,.118),(.014,.007,.014),(0,-.0008,.0016))
    D[:,0]+=P[:,0]*.030*ss(P[:,1],1.47,1.50)*(1-ss(P[:,1],1.62,1.66)); D[:,2]-=.004*ss(P[:,1],1.630,1.70)*ss(P[:,2],.06,.12)
    ed=np.linalg.norm((np.c_[a,P[:,1:]]-EY)/[1.35,1.,1.2],axis=1); return P+D*ss(ed,.0125,.0215)[:,None]
uvH=h0['uv']%1; hmv=HMN[(uvH[:,1]*(n_px-1)).astype(int),(uvH[:,0]*(n_px-1)).astype(int)]
Fh_=h0['F']; _,wk,wi=np.unique((P2_*1e5).round().astype(int),axis=0,return_index=True,return_inverse=True); wi=wi.ravel(); Ah=adj(wi[Fh_],len(wk)); hv_=np.clip(hmv,0,1); acc_=np.zeros(len(wk)); cn_=np.zeros(len(wk)); np.add.at(acc_,wi,hv_); np.add.at(cn_,wi,1); vol=acc_/cn_
for _ in range(9): vol=np.minimum(Ah@vol,vol+.02)
vol=vol[wi]
def hairform(P,N): # combed back from a parting on his left: full on top, close over the ears
    y=P[:,1]; t=ss(y,1.625,1.700); part_=1-.5*np.exp(-((P[:,0]-.036)/.0045)**2)*ss(P[:,2],-.02,.03); return (vol**1.3*(.0030+.0125*t+.004*t*np.clip((P[:,2]-.04)/.05,0,1))*part_*(1-.35*ss(-P[:,2],.05,.09)))[:,None]*N
Pn_=form(P2_); Pn_=Pn_+hairform(P2_,N2_); nA=nrm(P2_[wk],wi[Fh_])[wi]; nB=nrm(Pn_[wk],wi[Fh_])[wi]; N2_=nr(N2_+(nB-nA)); P2o=P2_; P2_=Pn_; T0=cKDTree(P2o)
dd,ii=T0.query(hp['V']); hp['V']=P2_[ii]+(hp['V']-P2o[ii]); hp['N']=nr(hp['N']+(nB-nA)[ii]); print('head form, most mm',(np.linalg.norm(P2_-P2o,axis=1).max()*1000).round(1),'off',dd.max())
for p in parts:
    if p['name'] in('adam_lash',): p['V']=form(p['V'])
    if p['name']=='adam_head':   # a scanned smile sits askew: both halves alike
        t_mir=cKDTree(P2o); V0m=p['V']-P2_[ii]+P2o[ii]; mi=cKDTree(V0m).query(V0m*[-1,1,1])[1]; front_v=(V0m[:,2]>.03)[:,None]
        for k_,nme in enumerate(p['mnames']):
            if nme in('smile','laugh','mouth_open','pucker','press','sneer','worry','frown'): 
                for key in('morph','mnorm'): d_=p[key][k_]; p[key][k_]=np.where(front_v,.5*(d_+d_[mi]*[-1,1,1]),d_)
    if p['name']=='adam_eyes':
        im=cv2.imdecode(np.frombuffer(p['col'],'u1'),1); h_=cv2.cvtColor(im,cv2.COLOR_BGR2HSV).astype('f4'); w_=((h_[...,0]<25)&(h_[...,1]>70)).astype('f4'); w_=gb(w_,1.5)[...,None]; g2=im.astype('f4').mean(2,keepdims=True)*np.array([1.05,1.22,1.12])*1.25; p['col']=cv2.imencode('.jpg',(im*(1-w_*.75)+g2*w_*.75).clip(0,255).astype('u1'),[1,95])[1].tobytes()
EARS=[P2_[eg&(P2_[:,0]*s_>0)] for s_ in(1,-1)]
import specs as GE; hV,hF=hp['V'],hp['F']; ears=EARS; ig=names.index('Head'); wo=lambda n:np.eye(len(names))[np.full(n,ig)]
GL=GE.glasses(BB[74:76,:3,3],hV,hF,ears,rl=.0190,wire=.00080)
for (v_g,n_g,f_g),nm_g,kw in zip(GL[:2],('adam_glasses','adam_glass'),(dict(col=flat((186,152,92)),rough=.28,metal=.75),dict(col=flat((235,240,240)),rough=.04,blend=[1,1,1,.10]))): m=surf(v_g,f_g,wo(len(v_g)),N=n_g); part(m,nm_g,v_g[:,:2]*0+.5,kw.pop('col'),**kw)
exec(open(HERE+'facegl.inc.py').read())
# ---------- single hairs over the photographed ones
hs_=open(HERE+'hair.inc.py').read(); i1=hs_.index('# hair gives way'); hs_=hs_.replace("HM=np.load('/home/user/face/hair_map.npy')","HM=cv2.resize(HMN,(1024,1024))").replace("[po+pd*t for t in np.linspace(0,.150,60)]","[np.array([[9.,9.,9.]])]").replace("sv=shade()","sv=grey(pts[0])").replace("np.linspace(1.3,6.2,Ht)","np.linspace(1.3,13.,Ht)")
hs_=hs_.replace("[.0018,.0036,.0066,.0088,.0095]","[.0022,.0046,.0100,.0170,.0190]").replace("d=a*(1-.75*low)","d=np.array([-.45,.05,-1.])*(1-.8*low)").replace("+np.array([.35,-.2,.6])*f","+np.array([-.35,.35,-.7])*f*(1-low)")   # combed back, not forward
def grey(p): t=float(ss(abs(p[0]),.052,.070)*(1-ss(p[1],1.655,1.69))); return float(np.clip(rq.beta(1.5,5)*.35 if rq.random()>.12+.72*t else rq.uniform(.45,.95),.02,.97))
TUFTS,SINGLES,SEG,HAIRW=0,1350,3,2.7; hs_=hs_.replace('0,.45,1.05,False','0,.20,.9,False'); exec(hs_)
