# tailor.py : the suit on the host H: shirt front, collar, tie, waistcoat, jacket with rolled lapels, pockets, buttons, watch chain
rs=np.random.default_rng(52); az_=lambda V:np.arctan2(V[:,0],V[:,2]-NK[2]+.012); ZC=NK[2]-.012
YB=1.150                                     # where the lapel ends
def g(y): return np.interp(y,[.76,.86,1.00,1.10,YB,1.30,1.40,1.47],[.100,.082,.066,.056,.052,.061,.0705,.075])   # half the opening of the jacket
def wrinkle(V):   # wool worn by a man: shallow long folds, deeper in the crook of the elbow and under the arm
    o=np.zeros(len(V))
    for s_ in(1,-1):
        P=V*[s_,1,1]; k=P[:,0]>S0[0]-.02; dA=nr((E0-S0)[None])[0]; LU=np.linalg.norm(E0-S0); l=np.where((P-E0)@ua>0,LU+(P-E0)@ua,(P-S0)@dA); q=P-np.where(((P-E0)@ua>0)[:,None],E0+ua*((P-E0)@ua)[:,None],S0+dA*((P-S0)@dA)[:,None]); a=np.arctan2(q@e1,q@e2); r=np.random.default_rng(5 if s_>0 else 6)
        for _ in range(15): l0=LU+r.normal(0,.055); a0=r.normal(.2,.9); ln=r.uniform(.35,.8); tl=r.normal(0,.025); da=np.angle(np.exp(1j*(a-a0))); o+=k*r.uniform(.0014,.0032)*np.exp(-((l-l0-tl*da)/r.uniform(.007,.011))**2)*np.exp(-(da/ln)**2)
        for _ in range(7): l0=r.uniform(.06,.17); a0=r.normal(-.9,.5); da=np.angle(np.exp(1j*(a-a0))); o+=k*r.uniform(.0012,.0026)*np.exp(-((l-l0-.045*da)/.010)**2)*np.exp(-(da/.55)**2)
        for _ in range(6): l0=r.uniform(LU+.10,LU+.27); a0=r.uniform(-3,3); da=np.angle(np.exp(1j*(a-a0))); o+=k*r.uniform(.0008,.0018)*np.exp(-((l-l0-.03*da)/.010)**2)*np.exp(-(da/.7)**2)
    return np.minimum(o,.0065)
sho=lambda V:.007*ss(np.abs(V[:,0]),.10,.165)*(1-ss(np.abs(V[:,0]),.205,.27))*ss(H.N[:,1],.2,.8)   # the padded shoulder
JK=layer(lambda V:.0115+sho(V)+wrinkle(V)); WC=layer(.0052); SH=layer(.0008)
# the neckline is drawn in to his own neck; without it collar and knot stood off the throat
PNr=lambda V:V[:,1]-NKY(V[:,2]); hn_=[p for p in parts if p['name']=='adam_head'][0]; nF=np.array(hn_['F']); nk_=(hn_['V'][nF][...,1].max(1)<1.60); ff_=body.F[(limb[body.F].max(1)<.3)&(body.V[body.F][...,1].min(1)>1.30)]
T1=BVHTree.FromPolygons(hn_['V'].tolist(),nF[nk_].tolist()); T2b=BVHTree.FromPolygons(body.V.tolist(),ff_.tolist())
def skinr(al,y):   # from the middle of the neck straight out: where his skin is at that height
    d=(float(np.sin(al)),0.,float(np.cos(al))); o=(0.,float(y),float(ZC)); r=[h[3] for h in(T1.ray_cast(o,d,.16),T2b.ray_cast(o,d,.16)) if h[0] is not None]; return max(r) if r and max(r)<.105 else (min(r) if r else .062)
AT=np.linspace(-np.pi,np.pi,73); YT=np.linspace(1.40,1.53,27); SKR=cv2.GaussianBlur(np.array([[skinr(a,y) for a in AT] for y in YT]).astype('f4'),(0,0),1.1,borderType=cv2.BORDER_REPLICATE)
from scipy.interpolate import RegularGridInterpolator as RGI
_sk=RGI((YT,AT),SKR,bounds_error=False,fill_value=None); sk=lambda al,y:float(_sk((np.clip(y,1.40,1.53),np.angle(np.exp(1j*al))))[()])
def drawin(m,gap,a=-.045,b=-.006):
    pn=PNr(m.V); k=np.where((pn>a)&(np.hypot(m.V[:,0],m.V[:,2]-ZC)<.15)&(np.abs(m.V[:,0])<.125))[0]; q=m.V[k]-[0,0,ZC]; rr=np.hypot(q[:,0],q[:,2]); al=np.arctan2(q[:,0],q[:,2]); lim=np.array([sk(x,y) for x,y in zip(al,m.V[k][:,1])])+gap; c=np.maximum(rr-lim,0)*ss(pn[k],a,b); m.V[k]-=np.c_[q[:,0]/rr,0*rr,q[:,2]/rr]*c[:,None]; print('neckline drawn in, most mm',(c.max()*1000).round(1)); return recalc(m)
drawin(SH,.0045); drawin(WC,.0095); drawin(JK,.0165)
hJ,hW,hS=Host(JK),Host(WC),Host(SH); fr_=lambda m:m.V[:,2]>ZC+.018
PN=lambda V:np.where(np.abs(V[:,0])<.118,V[:,1]-NKY(V[:,2]),-9.)
# --- white shirt: only what the waistcoat leaves open, and the cuffs
f=np.minimum(np.minimum(.115-np.abs(SH.V[:,0]),SH.V[:,1]-1.18),np.where(SH.V[:,2]>ZC,1,-1)); f=np.minimum(f,-PN(SH.V)+.010); sh_v=clip(SH,f); WHITE=None; part(sh_v,'adam_shirt',shirt_uv(sh_v),*LIN)
def fold_collar():   # stand and fall in one: up inside, over, and down to two points
    n=64; out=[]; T_=np.linspace(0,1,n)
    for s_ in(1,-1):
        P=[]
        for t in T_:
            top=np.pi*(1-t)+.055*t; bot=np.pi*(1-t)+(.055+.40*ss(np.array(t),.55,1.))*t; up0=.013*ss(np.array(t),.45,1.); hi=.030-.004*t+up0; fall=np.interp(t,[0,.5,.8,1],[.040,.044,.060,.092]); r0=max(neckr(top*s_,.0),neckr(top*s_,.014),neckr(top*s_,.026))*(1-ss(np.array(t),.5,1.))+(max(neckr(top*s_,.024),neckr(top*s_,.034))+.001)*ss(np.array(t),.5,1.)
            row=[]
            for k,(l,h) in enumerate(((-.010,.0030),(.010,.0026),(hi-.003,.0026),(hi,.0040))): y_=float(NKY(np.array(np.cos(top)*.062+ZC)))+l; rr=sk(top*s_,y_)+h-.0006; x,z_=np.sin(top*s_)*rr,np.cos(top*s_)*rr+ZC; row.append([x,y_,z_]); ytop=y_
            for u in np.linspace(.08,1,7):
                a=top+(bot-top)*u; yy_=ytop-fall*u; rr=max(sk(a*s_,yy_),sk(top*s_,ytop)-.002)+.0066+.004*u; x,z_=np.sin(a*s_)*rr,np.cos(a*s_)*rr+ZC; q=np.array([x,yy_,z_])
                if PNr(q[None])[0]<.006:
                    c,n_=hS.near(q); d=(q-c)@n_; q=c+n_*(.0042 if d<.0042 or u>.5 else d)
                row.append(q.tolist())
            P.append(row)
        P=np.array(P); 
        for _ in range(9): P[1:-1,4:]=.5*P[1:-1,4:]+.25*(P[:-2,4:]+P[2:,4:])
        m=grid(P[:,::-1],bd,k=8); m=on(m.V,m.F,bd,k=8,s=.004); N=nrm(m.V,m.F); 
        # outward on the fall
        i=np.arange(len(m.V)).reshape(P.shape[:2]); mid_=i[20,1]; m.F=m.F if (N[mid_]@np.array([m.V[mid_][0],0,m.V[mid_][2]-ZC]))>0 else m.F[:,::-1]; m.N=nrm(m.V,m.F); uv=np.stack(np.meshgrid(np.linspace(0,2.4,n),np.linspace(0,1.1,P.shape[1]),indexing='ij'),-1).reshape(-1,2); b=back(m,.0012); e=edge(m,.0012); dd,ii=cKDTree(m.V).query(e.V); o=join([m,b,e]); o.uvv=np.r_[uv,uv,uv[ii]]; out.append(o)
    m=join(out); m.uvv=np.concatenate([o.uvv for o in out]); return m
cl=fold_collar(); part(cl,'adam_collar',cl.uvv,*LIN)
# --- the tie: a small tight knot, then flat down into the waistcoat
CZ=cl.V[(np.abs(cl.V[:,0])<.022)&(cl.V[:,2]>ZC)]
def cl_front(y): k=np.abs(CZ[:,1]-y)<.004; return CZ[k][:,2].max()+.0005 if k.any() else -9
VW=1.262
def tie():
    fr0=cl.V[(np.abs(cl.V[:,0])<.03)&(cl.V[:,2]>ZC)]; y0=float(fr0[:,1].max())-.0015; ys=np.r_[np.linspace(y0,y0-.040,7),np.linspace(y0-.0415,1.225,22)]; P=[]
    for i,y in enumerate(ys):
        if i<7: t=i/6; w=.0205-.0085*t; h=.012*np.sin(np.pi*(.22+.62*t)); flat_=.0055
        else: t=(i-7)/21; w=.0135+.019*min(1,t*1.15); h=.0028+.0022*np.exp(-t*7); flat_=.0045
        row=[]
        for u in np.linspace(-1,1,11): x=w*u; c=hS.front(x,y) if i>=5 else np.array([x,y,-9.]); zk=ZC+sk(0,y)*float(np.cos(np.arcsin(min(.9,abs(x)/.055))))+.0045 if i<7 else -9.; base=max(c[2],(hS.front(0,y)[2]-.002 if i>=5 else -9.),zk) ; e_=(1-abs(u)**(3 if i>=7 else 2.4)); dim=-.0022*np.exp(-(u/.22)**2)*(i>=7)*np.exp(-t*3); row.append([x,y,base+.0012+flat_*min(1,e_*3)+h*e_+dim])
        P.append(row)
    P=np.array(P); P[:7,:,2]=np.maximum(P[:7,:,2],P[:7,:,2].max(0)*.6+P[:7,:,2]*.4)
    for _ in range(5): P[1:-1,:,2]=.5*P[1:-1,:,2]+.25*(P[:-2,:,2]+P[2:,:,2])
    for i in range(7,len(P)):   # it goes down into the waistcoat, under its edges
        y=P[i,0,1]; hw=float(np.interp(y,[VW-.001,VW,1.30,1.36,1.43,1.5],[-.05,.0,.020,.043,.072,.08]))
        for j in range(11): x=P[i,j,0]; k=float(ss(np.array(hw-abs(x)),-.0005,.006)); P[i,j,2]=P[i,j,2]*k+(hS.front(x,y)[2]+.0016)*(1-k)
    m=grid(P,SH); uv=np.stack([P[...,0]/.05+.5+(P[...,1]-1.3)*0,(P[...,1])/.05],-1); uv[:7]=uv[:7]@np.array([[.9,.35],[-.35,.9]]); m.uvv=uv.reshape(-1,2); return m
def silk():
    n=512; im=np.zeros((n,n,3),'f4'); im[:]=(52,46,24); yy,xx=np.mgrid[:n,:n]; im*=(1+.10*np.sin((xx+yy)*2*np.pi/8))[...,None]; 
    for i in range(4):
        for j in range(4): cx,cy=i*128+64*(j%2)+32,j*128+64; d=np.hypot((xx-cx+n/2)%n-n/2,yy-cy); im+=(np.clip(7.5-d,0,1)*1.)[...,None]*np.array([70,84,84])
    return cv2.imencode('.jpg',im.clip(0,255).astype('u1'),[1,94])[1].tobytes()
tm=tie(); part(tm,'adam_tie',tm.uvv,silk(),rough=.46,two=True)
# --- waistcoat
VW=1.262; gw=lambda y:np.interp(y,[VW-.001,VW,1.30,1.36,1.43,1.5],[-.05,.0,.020,.043,.072,.08]); x_,y_,z_=WC.V.T; hem_w=.972-.030*np.exp(-((np.abs(x_)-.040)/.026)**2)+.0*x_
f=np.minimum(np.minimum(np.abs(x_)-np.where(z_>ZC,gw(y_),-1),y_-hem_w),np.minimum(.150-np.abs(x_),np.where(z_>ZC+.01,1,-1))); f=np.minimum(f,-PN(WC.V)+.0); w1=clip(WC,f)
lap=lambda m:.0016*ss(m.V[:,0],-.0135,-.0115)*(m.V[:,1]<VW+.02); w1.V=w1.V+w1.N*lap(w1)[:,None]; recalc(w1); w1=thick(w1,.0018); WC_=cv2.imdecode(np.frombuffer(WO[0],'u1'),1).astype('f4')*1.26; WCJ=cv2.imencode('.jpg',WC_.clip(0,255).astype('u1'),[1,92])[1].tobytes(); part(w1,'adam_waistcoat',wool(w1),WCJ,WO[1])
by=np.linspace(VW-.016,1.005,6); bw_=[]
for y in by: c=hW.front(0,y); _,n_=hW.near(c); bw_.append(button(c+n_*.0018,n_,np.array([0,1.,0]),WC,.0062,.0024))
# --- jacket
x_,y_,z_=JK.V.T; ax_=np.abs(x_); rc=.060; hy_=.782; gx=g(y_); corner=np.where((y_<hy_+rc)&(ax_<gx+rc),rc-np.hypot(ax_-gx-rc,y_-hy_-rc),ax_-gx); f=np.where(z_>ZC+.012,corner,.2); f=np.minimum(f,-PN(JK.V)+.006); f=np.minimum(f,y_-hy_); j1=clip(JK,f)
fj=j1.V[j1.F]; nearf=((fj[...,2].min(1)>ZC)&(np.abs(fj[...,0]).max(1)<.17)&(fj[...,1].max(1)<1.32))|(fj[...,1].max(1)<hy_+.06)|((np.abs(fj[...,0]).min(1)>.40)&(fj[...,1].max(1)<1.12)); lin=back(sub(j1,nearf),.0024); ed=edge(j1,.0024); jt=join([j1,lin,ed]); part(jt,'adam_jacket',wool(jt),*WO)
def lapels():
    out=[]
    for s_ in(1,-1):
        P=[]; ys=np.r_[np.linspace(YB-.012,1.33,24),np.linspace(1.335,1.415,26)]
        for y in ys: P.append(hJ.front(s_*g(y),y))
        p=P[-1]; a0=np.arctan2(abs(p[0]),p[2]-ZC); l0=float(p[1]-NKY(p[2])); r0=np.hypot(p[0],p[2]-ZC)
        for a in np.linspace(a0,np.pi,34)[1:]:
            k=ss(np.array(a),a0-.25,a0+1.0); l=l0*(1-k)+.015*k; rr=sk(a*s_,float(NKY(np.array(np.cos(a)*.066+ZC)))+.012)+.0150; r=r0*(1-k)+rr*k; x,zz=np.sin(a)*r*s_,np.cos(a)*r+ZC; P.append(np.array([x,float(NKY(np.array(zz)))+l,zz]))
        P=np.array(P); 
        for _ in range(40): P[1:-1]=.5*P[1:-1]+.25*(P[:-2]+P[2:])
        n=len(P); T_=nr(np.gradient(P,axis=0)); ny=len(ys); yq=np.r_[ys,np.full(n-ny,9.)]; tb=np.clip((np.arange(n)-ny)/(n-ny-1),0,1)
        # width: runs out at the button, widest at the peak, a notch, then the collar
        w=np.where(yq<1.372,.004+.084*ss(yq,YB-.012,1.345)**.75,np.interp(yq,[1.372,1.3755,1.384,1.415],[.088,.046,.050,.052])); w=np.where(np.arange(n)>=ny,.052-.004*tb,w); S_=np.r_[0,.05,.14,.28,.46,.64,.82,1.]; rows=[]
        for i in range(n):
            c,nn=hJ.near(P[i]); o_=np.cross(T_[i],nn); o_=nr(o_[None])[0]; o_=o_*np.sign(o_@np.array([s_,0,0]) if i<ny+6 else o_@np.array([P[i][0],-.12,P[i][2]-ZC])); row=[]
            up_=np.array([0,1.,0])*(.10 if i<ny and yq[i]<1.372 else 0)   # the top edge of the lapel climbs a little
            for s in S_:
                q=P[i]+nr((o_+up_*s)[None])[0]*w[i]*s; c,nq=hJ.near(q); h=np.interp(s,[0,.05,.14,.28,.6,1],[.0012,.0046,.0075,.0074,.0062,.0052])*(.35+.65*min(1,w[i]/.03)); d=(q-c)@nq; q=c+nq*h if (d<h or i<ny) else q-(d-h)*nq*np.interp(s,[0,.4,1],[0,.5,1]); row.append(q)
            rows.append(row)
        G_=np.array(rows); nk=int(np.argmin(np.abs(yq-1.374))); 
        for _ in range(8):
            for a_,b_ in((0,nk-1),(nk+3,n)): G_[a_+1:b_-1]=.5*G_[a_+1:b_-1]+.25*(G_[a_:b_-2]+G_[a_+2:b_])
        for _ in range(2): G_[1:-1,1:-1]=.5*G_[1:-1,1:-1]+.25*(G_[:-2,1:-1]+G_[2:,1:-1])
        i=np.arange(n*8).reshape(n,8); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); m=on(G_.reshape(-1,3),T2(q),JK,k=8,s=.004); c,nq=hJ.near(m.V[i[12,4]]); 
        if m.N[i[12,4]]@nq<0: m.F=m.F[:,::-1]; m.N=-m.N
        arc_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; uv=np.stack([np.repeat(arc_[:,None],8,1),w[:,None]*S_[None]],-1).reshape(-1,2)/TL; uv=uv@np.array([[0,1],[1,0]]); b=back(m,.0022); e=edge(m,.0022); dd,ii=cKDTree(m.V).query(e.V); o=join([m,b,e]); o.uvv=np.r_[uv,uv,uv[ii]]; out.append(o)
    m=join(out); m.uvv=np.concatenate([o.uvv for o in out]); return m
lp=lapels(); part(lp,'adam_lapel',lp.uvv,WCJ,WO[1])
# --- pockets, buttons, cuffs, chain
bits=[]; uvb=[]
def nj(p): return hJ.near(p)[0]
for s_ in(1,-1):
    pth=[nj([s_*x,.905-.10*(x-.10)*0+.010*(x-.12)/.07,z]) for x,z in zip(np.linspace(.112,.182,8),np.linspace(.115,.030,8))]; m=strip(JK,pth,.046,.0022,26,across=5,under=.0008,smooth=2); bits.append(m); uvb.append(m.uvp[:,::-1]/TL)
pth=[nj(hJ.front(x,1.278+.12*(x-.085))) for x in np.linspace(.092,.158,8)]; m=strip(JK,pth,.020,.0018,20,across=5,under=.0008,smooth=2); bits.append(m); uvb.append(m.uvp[:,::-1]/TL)
pk=join(bits); part(pk,'adam_pockets',np.concatenate(uvb),*WO)
bj=[]
for y in(1.135,1.045): c=hJ.front(-(g(y)+.016),y); _,n_=hJ.near(c); bj.append(button(c+n_*.0005,n_,np.array([0,1.,0]),JK,.0092,.0034))
for s_ in(1,-1):
    for d_ in(.012,.028,.044): l=CUFF-d_; q=(E0+ua*l+(e1*np.sin(2.35)+e2*np.cos(2.35))*.06)*[s_,1,1]; c,n_=hJ.near(q); bj.append(button(c+n_*.0003,n_,nr(ua*[s_,1,1]),JK,.0066,.0026))
bb=join(bw_+bj); part(bb,'adam_buttons',bb.V[:,:2]*0+.5,flat((46,42,40)),rough=.38)
cf=[]
for s_ in(1,-1):
    a=np.linspace(0,2*np.pi,37)[:-1]; pr=((CUFF-.03,.0050),(CUFF+.004,.0060),(CUFF+.0125,.0062),(CUFF+.0138,.0052),(CUFF+.0125,.0040),(CUFF-.02,.0036)); gs=[.45*girth(a,l)+.55*girth(a,l).mean() for l,_ in pr]; P=np.array([[(E0+ua*l+(e1*np.sin(b)+e2*np.cos(b))*(gg[i]+h))*[s_,1,1] for (l,h),gg in zip(pr,gs)] for i,b in enumerate(np.r_[a,a[0]]) for i in [i%36]]); m=grid(P,bd,k=10,s=.006); i=np.arange(P.shape[0]*6).reshape(-1,6); k0=i[9,1]; v_=m.V[k0]*[s_,1,1]-E0; v_=v_-ua*(v_@ua)
    if (m.N[k0]*[s_,1,1])@v_<0: m.F=m.F[:,::-1]; m.N=-m.N
    m.uvv=np.stack(np.meshgrid(np.linspace(0,3,37),np.linspace(0,.6,6),indexing='ij'),-1).reshape(-1,2); cf.append(m)
u_=np.concatenate([m.uvv for m in cf]); part(join(cf),'adam_cuff_l',u_,*LIN,two=True)
sys.path.insert(0,HERE); import specs as GE
ch=[]
cb=by[2]
for s_ in(1,-1):   # from the third button to both pockets, hanging
    p0=np.array([s_*.004,cb-.006]); p1=np.array([s_*.088,cb+.004]); t=np.linspace(0,1,130 if 1 else 9); xy=p0[None]*(1-t)[:,None]+p1[None]*t[:,None]; xy[:,1]-=.030*4*t*(1-t); C_=np.array([hW.front(x,y)+np.array([0,0,.0042]) for x,y in xy]); 
    for _ in range(6): C_[1:-1]=.5*C_[1:-1]+.25*(C_[:-2]+C_[2:])
    tb_=GE.tube(C_,.0013+.0006*np.abs(np.sin(np.arange(130)*np.pi/5)),6); m=on(np.asarray(tb_[0]),np.asarray(tb_[2]).astype(int),WC,k=4); m.N=np.asarray(tb_[1]); ch.append(m)
cm=join(ch); part(cm,'adam_chain',cm.V[:,:2]*0+.5,flat((176,150,96)),rough=.30,metal=.8)
