# Rosa: Bram's clothes made into a woman's overalls and shirt, the new woman's head made 47, grey-black hair and a plait round the head
import sys; from load import *; from rend import *; import open3d as o3d
rng=np.random.default_rng(4); S=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); G=lambda x,r:np.exp(-(x/r)**2)
lin=lambda c:np.where(c<=.04045,c/12.92,((np.maximum(c,0)+.055)/1.055)**2.4); srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
b=bram['bram_body']; fc,vc=comps(b['P'],b['F']); P=b['P'].copy(); jn=b['joints']; J0={n:np.array(m)[12:15] for n,m in zip(jn,b['jw'])}
keep=np.isin(fc,[0,1,2,3,4,5,7,8,9,10,12,24,25,26,27,28,29,30,31]); F=b['F'][keep]; fk=fc[keep]
ray=lambda Fs,PP:(lambda s:(s.add_triangles(o3d.core.Tensor(PP.astype('f4')),o3d.core.Tensor(Fs.astype('u4'))),s)[1])(o3d.t.geometry.RaycastingScene())
def cast(s,o,d): r=s.cast_rays(o3d.core.Tensor(np.concatenate([o,d],1).astype('f4'))); return r['t_hit'].numpy()
# waistcoat: its armholes lie down on the shirt
s1=ray(b['F'][fc==1],P); v2=np.unique(b['F'][fc==2]); 
near=s1.compute_closest_points(o3d.core.Tensor(P[v2].astype('f4'))); q=near['points'].numpy(); nf=near['primitive_normals'].numpy(); dv=P[v2]-q; l=np.linalg.norm(dv,axis=1); arm=S(.17,.215,np.abs(P[v2,0]))*S(1.12,1.2,P[v2,1])
tgt=q+dv/np.maximum(l,1e-5)[:,None]*np.minimum(l,.004)[:,None]; P[v2]+=(tgt-P[v2])*arm[:,None]
# her own trunk: less belly, a waist, bust under the cloth, hips
trunk=np.isin(vc,[1,2,5,12,24]); x,y,z=P.T
belly=G(y-1.08,.10)*S(.03,.16,z); z2=z-.045*belly; bust=np.maximum(G(np.abs(x)-.088,.075),0)*G(y-1.255,.068)*S(.02,.12,z)*S(.24,.17,np.abs(x)); z2=z2+.034*bust
x2=x*(1-.055*G(y-1.12,.07)*(np.abs(x)<.32))*(1+.05*G(y-.93,.09)*(np.abs(x)<.32)); z2=z2-.012*G(y-.93,.09)*S(0,-.08,z)
P[trunk,0]=x2[trunk]; P[trunk,2]=z2[trunk]
# the apron's bib becomes the bib of the overalls: below the waist it lies on the trousers and ends there
v5=np.unique(b['F'][fc==5]); base=ray(b['F'][np.isin(fc,[1,2])],P); p=P[v5]; o=p.copy(); o[:,2]=1; t=cast(base,o,np.tile([0,0,-1.],(len(p),1))); hz=1-t; hz[~np.isfinite(hz)]=-9; k=S(1.13,1.05,p[:,1]); lay=np.maximum(hz+.005,-1); nz=np.where(hz>-1,p[:,2]*(1-k)+lay*k,p[:,2]); nz=np.maximum(nz,np.where(hz>-1,hz+.004,-9)); P[v5,2]=nz
cy=P[:,1]; f5=fk==5; F=F[~(f5&(cy[F].min(1)<.955))]; fk=fk[~(f5&(cy[b['F'][keep]].min(1)<.955))]
# the waistcoat's lower edge goes in to the trousers, and what the bib hides goes
tr=b['F'][fc==1]; tr=tr[P[tr][...,1].max(1)<1.012]; st_=ray(tr,P); v=v2[P[v2,1]<1.10]; o=P[v].copy(); axis=np.array([0,0,.02]); d0=np.stack([o[:,0],0*o[:,0],o[:,2]-.02],1); L1=np.linalg.norm(d0,axis=1); d0/=L1[:,None]; yq=np.minimum(o[:,1],.995); oo=np.stack([0*yq,yq,0*yq+.02],1)+d0*.6; rr=.6-cast(st_,oo,-d0); ok=np.isfinite(rr); kk=S(1.10,1.02,o[:,1])*ok; rr[~ok]=0; nl=L1*(1-kk)+(rr+.006+.25*np.maximum(o[:,1]-1.0,0))*kk; P[v,0]=d0[:,0]*nl; P[v,2]=.02+d0[:,2]*nl; low=v[ok[:len(v)]]; P[low,1]-=.02*S(1.05,1.0,P[low,1])
v=np.unique(b['F'][fc==1]); v=v[(P[v,1]>1.0)&(P[v,1]<1.13)]; d1=np.stack([P[v,0],P[v,2]-.02],1); P[v,0]*=.90; P[v,2]=.02+(P[v,2]-.02)*.86
base=ray(b['F'][fc==2],P); base2=ray(np.concatenate([tr,b['F'][fc==2]]),P); p=P[v5]; o=p.copy(); o[:,2]=1; hz=1-cast(base2,o,np.tile([0,0,-1.],(len(p),1))); ok=np.isfinite(hz); k=S(1.20,1.10,p[:,1]); P[v5]=np.stack([p[:,0],p[:,1],np.where(ok,p[:,2]*(1-k)+(np.where(ok,hz,0)+.006)*k,p[:,2])],1); P[v5,2]=np.where(ok&(p[:,1]>1.10),np.maximum(P[v5,2],np.where(ok,hz,0)+.006),P[v5,2])
# ---- the overalls above the waist: one clean piece laid round what she wears, its upper edge cut as bib, sides and back
NT,NY=120,30; th=np.linspace(-np.pi,np.pi,NT+1); ax0=np.array([0,0,.015]); ds=np.stack([np.sin(th),0*th,np.cos(th)],1); ys=np.linspace(.885,1.36,68)
# Bram's trousers have no front under his apron: each leg gets one, from side to side, as round as the leg
import scipy.ndimage as nd
LG=[]; LN,LY=48,34; lth=np.linspace(-np.pi,np.pi,LN+1); lds=np.stack([np.sin(lth),0*lth,np.cos(lth)],1)
for g,sd in ((1,'l'),(-1,'r')):
    A0,A1=J0['thigh_'+sd],J0['calf_'+sd]; yl=np.linspace(.40,1.0,LY); ctrs=np.array([A1+(A0-A1)*np.clip((yv-A1[1])/(A0[1]-A1[1]),-.4,1.15)*[1,0,1]+[0,0,.012] for yv in yl]); ctrs[:,1]=yl; ctrs[:,0]=np.interp(yl,[.4,.8,1.0],[ctrs[0,0],g*.112,g*.10]); 
    sidef=tr[(P[tr][...,0].mean(1)*g>-.004)]; rl=ray(sidef,P); RR=np.stack([cast(rl,np.repeat(c[None],LN+1,0),lds) for c in ctrs]); RR[(~np.isfinite(RR))|(RR>.21)|(RR<.045)]=np.nan
    ok=np.isfinite(RR)
    fill=np.zeros_like(RR)
    for i in range(LY):
        o_=ok[i,:-1]; ix=np.where(o_)[0]; v_=RR[i,ix]; fill[i,:-1]=np.interp(np.arange(LN),np.r_[ix-LN,ix,ix+LN],np.r_[v_,v_,v_]) if len(ix)>3 else np.nan; fill[i,-1]=fill[i,0]
    bad_=np.isnan(fill[:,0]); 
    for i in np.where(bad_)[0]: fill[i]=fill[np.where(~bad_)[0][np.argmin(np.abs(np.where(~bad_)[0]-i))]]
    sm=nd.gaussian_filter(fill,(2.5,2.0),mode=('nearest','wrap')); hole=~ok; near_=nd.gaussian_filter(hole.astype(float),(1,1.5),mode=('nearest','wrap')); w_=np.clip(near_*2,0,1); frn=np.clip(np.cos(lth),0,1); RRR=fill*(1-w_)+(sm+.007*frn*np.interp(yl,[.45,.6,.95],[0,1,1])[:,None])*w_+.0018
    rngf=np.random.default_rng(7+g); RRR+=w_*.0022*np.sin(lth*5+yl[:,None]*38+3*np.sin(yl[:,None]*17+g))
    PP_=(ctrs[:,None]+lds[None]*RRR[...,None]); show=nd.binary_dilation(hole,iterations=2)&(np.cos(lth)>-.35)[None]; ix_=np.arange(LY*(LN+1)).reshape(LY,LN+1); ce=(show[:-1,:-1]|show[1:,1:]|show[1:,:-1]|show[:-1,1:]); a_,b_,c__,d_=ix_[:-1,:-1][ce],ix_[:-1,1:][ce],ix_[1:,:-1][ce],ix_[1:,1:][ce]; LF=np.concatenate([np.stack([a_,b_,c__],1),np.stack([b_,d_,c__],1)]); LG.append((PP_,LF)); print('leg',sd,hole.mean().round(2),len(LF))
trF=np.concatenate([tr]+[f_+len(P)+k*len(LG[0][0].reshape(-1,3)) for k,(p_,f_) in enumerate(LG)]); trP=np.concatenate([P]+[p_.reshape(-1,3) for p_,_ in LG]); trR=ray(trF,trP)
under=ray(b['F'][np.isin(fc,[1,2,5])],P); R=np.zeros((68,NT+1))
for i,yv in enumerate(ys):
    o=ax0+ds*.7; o[:,1]=yv; t1=.7-cast(under if yv>1.075 else ray2 if False else trR,o,-ds); t1[~np.isfinite(t1)]=0; R[i]=t1
R[:,-1]=R[:,0]; import scipy.ndimage as nd
R=np.where((R<.09)|(R>.42),np.nan,R); R=np.where(np.isnan(R),np.nanmedian(R,axis=0)[None],R)
fr_=np.abs(th)<1.0; i0=np.argmin(np.abs(ys-.90)); i1=np.argmin(np.abs(ys-1.15)); 
for j in range(NT+1): # between hip and ribs no belly hangs over: at most a soft bow
    a=np.linspace(0,1,i1-i0+1); cap_=R[i0,j]*(1-a)+R[i1,j]*a+.010*np.sin(np.pi*a); R[i0:i1+1,j]=np.minimum(np.maximum(R[i0:i1+1,j],cap_-.012),cap_)
R=nd.gaussian_filter(R,(2.2,1.6),mode=('nearest','wrap'))
hx=np.abs(np.sin(th))*.20; front=np.cos(th)>0
topf=1.325-(1.325-1.105)*S(.105,.165,hx); topb=1.255-(1.255-1.105)*S(.06,.185,hx); top_=np.where(front,topf,topb)
OP=np.zeros((NY,NT+1,3)); OA=np.zeros((NY,NT+1,2))
from scipy.interpolate import RegularGridInterpolator as RG
Ri=RG((ys,np.arange(NT+1)),R)
for i in range(NY):
    yv=.898+(top_-.898)*(i/(NY-1)); rr=Ri(np.stack([yv,np.arange(NT+1)],1))+.0055+(.002 if i<NY-1 else -.003); 
    if i==0: rr-=.0045
    OP[i]=ax0*[1,0,1]+ds*rr[:,None]; OP[i,:,1]=yv
q=lambda i,j:i*(NT+1)+j; ii=np.arange(NY*(NT+1)).reshape(NY,-1); OF=np.concatenate([np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,:-1]],-1).reshape(-1,3),np.stack([ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1).reshape(-1,3)])
# what lies under it goes
c_=P[F].mean(1); ang=np.arctan2(c_[:,0],c_[:,2]-ax0[2]); jj=(ang+np.pi)/(2*np.pi)*NT; tp=np.interp(jj,np.arange(NT+1),top_); trunkf=np.isin(fk,[1,2])&(np.abs(c_[:,0])<.33); hid=trunkf&(c_[:,1]>.915)&(c_[:,1]<tp-.022); drop5=np.isin(fk,[5,12,24]); F=F[~(hid|drop5)]; fk=fk[~(hid|drop5)]
ps=P[np.unique(F[np.isin(fk,[1,2])])]; vi=np.unique(F[np.isin(fk,[1,2])]); an_=np.arctan2(ps[:,0],ps[:,2]-ax0[2]); jj=(an_+np.pi)/(2*np.pi)*NT; tp=np.interp(jj,np.arange(NT+1),top_); m=(ps[:,1]>.905)&(ps[:,1]<tp+.004)&(np.abs(ps[:,0])<.33); rn_=np.hypot(ps[:,0],ps[:,2]-ax0[2]); lim=Ri(np.stack([np.clip(ps[:,1],.885,1.36),jj],1))-.002; f_=np.where(m,np.minimum(1,lim/np.maximum(rn_,1e-3)),1); P[vi,0]*=f_; P[vi,2]=ax0[2]+(P[vi,2]-ax0[2])*f_
# ---- where each point of the picture lies on the body
def places(uv,F,PP,W,H,extra=None):
    pos=np.full((H,W,3),np.nan,'f4'); com=np.full((H,W),-1,int); U=uv*[W,H]
    for t,f in enumerate(F):
        a,b1,c=U[f]; x0,y0=np.floor(np.minimum(np.minimum(a,b1),c)-1.5).astype(int); x1,y1=np.ceil(np.maximum(np.maximum(a,b1),c)+1.5).astype(int); x0=max(x0,0);y0=max(y0,0); gx,gy=np.meshgrid(np.arange(x0,min(W,x1)),np.arange(y0,min(H,y1))); d=(b1[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b1[1]-a[1])
        if abs(d)<1e-9 or gx.size==0: continue
        w1=((gx+.5-a[0])*(c[1]-a[1])-(c[0]-a[0])*(gy+.5-a[1]))/d; w2=((b1[0]-a[0])*(gy+.5-a[1])-(gx+.5-a[0])*(b1[1]-a[1]))/d; e=.35/max(abs(d)**.5,.3); ok=(w1>-e)&(w2>-e)&(w1+w2<1+e)
        pos[gy[ok],gx[ok]]=(1-w1[ok]-w2[ok])[:,None]*PP[f[0]]+w1[ok][:,None]*PP[f[1]]+w2[ok][:,None]*PP[f[2]]; com[gy[ok],gx[ok]]=extra[t] if extra is not None else 0
    return pos,com
W=2048; T=cv2.resize(img('bram_bram_body_map.png'),(W,W),interpolation=cv2.INTER_CUBIC).astype(float)/255; pos,com=places(b['uv'],F,P,W,W,fk); X,Y,Z=[np.nan_to_num(pos[...,i],nan=-5) for i in range(3)]
def noise(p,f,o=4,seed=0):  # soft noise in space
    r=np.random.default_rng(seed); s=np.zeros(p.shape[:-1]); a=1.
    for k in range(o):
        for _ in range(5): d=r.normal(size=3); d/=np.linalg.norm(d); s+=a*np.sin((p@d)*f*2**k*6.283+r.uniform(0,6.28)+1.7*np.sin((p@np.roll(d,1))*f*2**k*4+r.uniform(0,6)))
        a*=.55
    return s/6
Pn=np.nan_to_num(pos,nan=0.); L=lin(T)@np.array([.3,.59,.11]); n1=noise(Pn,5,4,1); n2=noise(Pn,22,3,2); n3=noise(Pn,2.2,3,3)
isshirt=(com==1)&(Y>=1.0)|(com==2); skin=np.isin(com,[0,31]); shoe=np.isin(com,[3,26])|np.isin(com,[4,25]); aX=np.abs(X)
# shirt: a man's, washed grey-blue-white with a thin stripe; overalls: worn dark blue-grey drill
fold=np.clip(np.where(com==2,1+.05*n1,(L/np.median(L[(com==1)&(Y>1.1)]))**.8),.35,1.35)
shirt=np.array([.40,.385,.34])*fold[...,None]*(1+.05*n2)[...,None]; st=(np.abs(((X*np.cos(.0))/.014)%1-.5)<.09)&(np.abs(X)<.3); pass
Lt=np.where((com==1)&(Y<1.0),np.clip((L+.004)/(np.median(L[(com==1)&(Y<1.0)])+.004),.7,1.4)**.2,np.where(com==5,np.clip(L/1,.6,1.4)**.7,1))
wear=np.clip(G(Y-.50,.10)*S(.03,.1,Z)*.8+G(Y-.90,.08)*S(-.03,-.1,Z)*.5+.25*n1,0,1); blue=np.array([.055,.072,.098]); over=blue*(Lt*(1+.10*n2+.12*n1))[...,None]*(1+.9*wear)[...,None]
over*=(1-.12*(np.sin((X+Y*.6)*2600)>0))[...,None]
band=Y<1.105; bib=(Z>.05)&(aX<.150-.10*(Y-1.1))&(Y<1.325); back=(Z<=.05)&(aX<np.clip(.23-.62*(Y-1.10),.075,.3))&(Y<1.34); strapx=np.abs(aX-np.interp(Y,[1.30,1.50],[.062,.092])); strapb=(Z<=.075)&(Y>=1.30)&(strapx<.020); strapf=(Z>.05)&(Y>1.30)&(np.abs(aX-.092)<.018)
ov=((com==1)&~isshirt)|np.isin(com,[7,8,9,10,27,28,29,30])
C=lin(T); C[isshirt]=shirt[isshirt]; C[ov]=over[ov]
# seams: hem of the bib, waistband, sides, a pocket
def line(d,w=.0016): return np.clip(1-np.abs(d)/w,0,1)
tuck=0*Y; leg=(com==1)&(Y<1.0); tuck=tuck+leg*line(Z-.012,.002)*(aX>.16); C*=np.where(ov,1-.5*np.clip(tuck,0,1),1)[...,None]

# oil: thighs, belly, bib, shirt cuffs; dark, warm, soft edged
oil=np.clip(S(.30,.75,n3+.45*n1+.75*G(Y-.80,.14)*S(0,.1,Z)+.25*G(Y-1.17,.10)*S(.05,.12,Z)-.25),0,1)*.75; spots=S(.72,.85,noise(Pn,16,2,9)+.25*G(Y-1.0,.3)*S(0,.1,Z))*.6; m=np.maximum(oil,spots)*np.where(ov,1,.55*isshirt); m*=(Y<1.42); C=C*(1-m[...,None])+np.array([.016,.014,.012])*m[...,None]*np.where(isshirt&~ov,3.0,1)[...,None]
# skin of the arms and hands: her brown, tanned and used; burns on both forearms
sk=np.array([.46,.235,.135]); med=np.median(C[skin],axis=0); ks=np.clip(C/med,.3,1.8)**.85*sk; ks=ks*(1+.07*n2+.06*n1)[...,None]
wr=S(.80,.72,aX); u=(aX-.555)/.15; bm=S(.05,.30,noise(Pn+[0,0,0],14,3,21)+1.25*np.where(X>0,G(aX-.625,.045)*S(-.01,.03,Y-1.375),G(aX-.60,.055)*S(-.01,.03,Y-1.385))-.55)*S(.70,.66,aX); rim=np.clip(4*bm*(1-bm),0,1); mot=noise(Pn,60,2,31)
burn=np.array([.52,.29,.215])*(1+.22*mot)[...,None]; ks=ks*(1-.85*bm[...,None])+burn*.85*bm[...,None]; ks*=(1-.38*rim)[...,None]; grime=S(.2,.9,noise(Pn,28,3,41)+.5*S(.70,.80,aX)-.1)*.42; ks=ks*(1-grime[...,None])+np.array([.05,.035,.026])*grime[...,None]; C[skin]=ks[skin]
C[shoe]=(np.array([.045,.032,.024])*np.clip(L/np.median(L[shoe]),.5,2)[...,None]**.5*(1+.25*n1)[...,None])[shoe]
none=com<0; body_t=(srgb(np.clip(C,0,1))*255); known=~none
for _ in range(10):
    kf=known.astype('f4'); s=cv2.blur(body_t*kf[...,None],(3,3)); w=cv2.blur(kf,(3,3)); g=~known&(w>.01); body_t[g]=s[g]/w[g][:,None]; known|=g
body_t[~known]=body_t[ov].mean(0); body_t=np.clip(body_t,0,255).astype('u1')
nor=cv2.resize(img('bram_bram_body_normalMap.png'),(W,W)); nor[com==2]=[128,128,255] if False else nor[com==2]
# ---- head
h=her['woman_head']; sc=np.array([1.075,1.03,1.05]); off=J0['Head']+[0,-.006,.002]; h0=np.array([0,1.549,.046]); fit=lambda p:(p-h0)*sc+off
def age(p):  # in her own measures: fuller lower face, broader nose, heavy lids stay in the picture
    x,y,z=p.T.copy(); s=np.sign(x); a=np.abs(x); front=S(.03,.09,z)
    x+=s*.0055*G(y-1.497,.022)*S(.02,.05,a)*S(-.01,.05,z)+s*.003*G(y-1.53,.02)*S(.03,.06,a)*front; y-=.0035*G(y-1.497,.017)*G(a-.045,.022)*front; x+=x*.16*G(a-.012,.012)*G(y-1.533,.012)*S(.12,.135,z); z+=.0025*G(a,.012)*G(y-1.555,.010)*S(.12,.13,z); z+=.004*G(a,.03)*G(y-1.468,.013)*S(.06,.1,z) # under the chin
    x+=s*.006*S(1.49,1.46,y)*S(.02,.05,a)*(a<.09); return np.stack([x,y,z],1)
def morph(q,k): return q['m'].get(k,np.zeros_like(q['P']))
names=['blink_L','blink_R','brow_up_L','brow_up_R','mouth_open','smile','worry']; rest={'blink_L':.10,'blink_R':.13,'cheek_L':.15,'cheek_R':.15,'frown':.12,'press':.1}
def headpart(k,neck=False):
    q=her[k]; p=q['P'].copy()
    for a,w in rest.items(): p+=w*morph(q,a)
    if k=='woman_teeth': # a corner of one upper front tooth is gone
        global teeth0; teeth0=p.copy(); tz=p[:,2]>.118; up=(p[:,1]>1.499)&(p[:,1]<1.506); c=(np.abs(p[:,0]-.0062)<.0026)&tz&(p[:,1]>1.497)&(p[:,1]<1.5045); p[c,1]=np.maximum(p[c,1],1.5045)
    f=q['F']; p1=fit(age(p) if k in('woman_head','woman_skin') else p); 
    if k=='woman_skin': ok=(np.abs(q['P'][f][...,0]).max(1)<.115)&(q['P'][f][...,1].min(1)>1.375); f=f[ok]
    return dict(P=p1,F=f,uv=q['uv'],J=q['J'],K=q['K'],joints=q['joints'],m={n:(q['m'][n]*sc*(.9 if n.startswith('blink') else 1) if n in q['m'] else np.zeros_like(p)) for n in names})
parts=[headpart(k) for k in ('woman_head','woman_skin','woman_eyes','woman_teeth','woman_lash')]
# the pictures of the head: older, browner, lines where a loud woman has them
A=2048; ht=img('her_woman_head_map.png').astype('f4'); hn=cv2.resize(img('her_woman_head_normalMap.png'),(A,A)).astype('f4'); H=np.zeros((A,A),'f4'); D=np.zeros((A,A),'f4')
def curve(pts,w,d,taper=True):
    p=np.array(pts,float)*A/640; t=np.linspace(0,1,len(p)); u=np.linspace(0,1,160); c=np.stack([np.interp(u,t,p[:,0]),np.interp(u,t,p[:,1])],1)
    if len(p)>2: 
        from scipy.interpolate import CubicSpline; c=CubicSpline(t,p)(u)
    M=np.zeros((A,A),'f4')
    for i in range(159): cv2.line(M,tuple(int(v*16) for v in c[i]),tuple(int(v*16) for v in c[i+1]),float(np.sin(np.pi*(.08+.86*(i/159)))**.7 if taper else 1),max(1,int(w)),cv2.LINE_AA,4)
    global H,D; soft=cv2.GaussianBlur(M,(0,0),w*.8); H-=d*soft; D+=d*soft
for sg in (0,1):
    mx=lambda x:x if sg==0 else 652-x
    curve([(mx(277),318),(mx(262),340),(mx(253),368),(mx(254),398)],8,1.7); curve([(mx(268),404),(mx(262),424),(mx(263),444)],6,1.0)
    for a in ([(190,228),(176,220),(163,208)],[(189,234),(172,234),(157,230)],[(191,241),(176,249),(163,257)],[(193,247),(181,260),(172,272)]): curve([(mx(x),y) for x,y in a],3,.75)
    curve([(mx(205),262),(mx(228),274),(mx(255),272),(mx(274),258)],6,1.1); curve([(mx(200),272),(mx(226),290),(mx(254),287)],5,.4); curve([(mx(318),186),(mx(316),200),(mx(320),214)],4,.7)
    curve([(mx(220),292),(mx(206),320),(mx(210),350)],8,.25)
for y,d in ((128,.6),(143,.8),(158,.7),(171,.45)): curve([(222,y+7),(262,y-1),(300,y+2),(326,y+4),(352,y+2),(392,y-1),(428,y+7)],3.4,d)
for x in np.linspace(292,362,9): curve([(x,371-abs(x-327)*.05),(x+(x-327)*.06,381)],2,.35)
for y in (500,524): curve([(20,y),(120,y+6),(200,y+3),(300,y+6),(390,y)],5,.5)
lum=ht@np.array([.3,.59,.11],'f4'); yy,xx=np.mgrid[0:A,0:A]/(A/640); hairm=S(78,40,cv2.GaussianBlur(lum,(0,0),3))*(yy<360)*(1-S(.2,.6,((xx-326)/100)**2*0+((yy>205)&(xx>150)&(xx<505)))); brow=(yy>180)&(yy<222)&(xx>180)&(xx<465)
fine=lum-cv2.GaussianBlur(lum,(0,0),5); 
Lh=lin(ht/255); tone=np.array([.80,.745,.70]); Lh*=tone; g0=cv2.GaussianBlur(rng.normal(size=(A,A)).astype('f4'),(0,0),7); g1=cv2.GaussianBlur(rng.normal(size=(A,A)).astype('f4'),(0,0),34); g0/=g0.std(); g1/=g1.std()
age_s=S(1.9,2.9,g0)*.14+.05*g1; Lh*=(1-np.clip(age_s,-.08,.35)*(1-hairm))[...,None]*np.array([1,1,1]); Lh*=np.exp(-.62*np.clip(D,0,1.4))[...,None]*np.array([1,.96,.92])**np.clip(D,0,1)[...,None]
# sun on nose and cheeks, dark under the eyes
for cx in (237,412): e=np.exp(-(((xx-cx)/38)**2+((yy-266)/13)**2)); Lh*=(1-.24*e)[...,None]*np.array([1,.97,1.0])
for cx,cy in ((205,310),(447,310),(326,290)): e=np.exp(-(((xx-cx)/42)**2+((yy-cy)/34)**2)); Lh=Lh*(1+e[...,None]*np.array([.05,-.05,-.07]))
strand=cv2.GaussianBlur(rng.normal(size=(A,A)).astype('f4'),(0,0),1.2); strand/=strand.std(); gr=np.clip(.30+.055*fine+.12*g0,0,1); grey=np.array([.15,.142,.132])*np.clip(.55+.09*fine,.15,2.2)[...,None]; temple=np.exp(-((xx-135)/45)**2)+np.exp(-((xx-517)/45)**2); kk=(hairm*np.clip(.18+.22*temple+.10*g0,0,.6))[...,None]; Lh=Lh*(1-kk)+grey*kk
bm=(brow&(lum<105)); Lh[bm]=Lh[bm]*.8+.035*(strand[bm][:,None]>.6)
ht=srgb(np.clip(Lh,0,1))*255
gy,gx=np.gradient(cv2.GaussianBlur(H,(0,0),1.2)); hn[...,0]-=np.clip(gx*1100,-75,75); hn[...,1]+=np.clip(gy*1100,-75,75); hn=np.clip(hn,0,255)
# one picture for the whole face: head 1536 left above, chest beside it, eyes, teeth, lashes
FA=np.zeros((A,A,3)); FN=np.full((A,A,3),[128,128,255.]); boxes=[(0,0,1536,1536),(0,1536,512,512),(1536,0,512,512),(1536,512,256,1536),(1792,512,64,64)]
sk_t=lin(img('her_woman_skin_map.png')/255.)*tone; ims=[ht,srgb(sk_t)*255,img('her_woman_eyes_map.png')*np.array([.95,.93,.88]),img('her_woman_teeth_map.png')*np.array([.93,.88,.76]),np.full((8,8,3),[16,12,10.])]; nms=[hn,img('her_woman_skin_normalMap.png'),None,None,None]
out=[]
for (x,y,w,hh),im,nm,p in zip(boxes,ims,nms,parts):
    FA[y:y+hh,x:x+w]=cv2.resize(np.asarray(im,'f4'),(w,hh),interpolation=cv2.INTER_AREA)
    if nm is not None: FN[y:y+hh,x:x+w]=cv2.resize(np.asarray(nm,'f4'),(w,hh),interpolation=cv2.INTER_AREA)
    p['uv']=(np.clip(p['uv'],.002,.998)*[w,hh]+[x,y])/A
def joinp(L):
    n=0;o={k:[] for k in('P','F','uv','J','K')};o['m']={k:[] for k in names}
    for p in L:
        use,inv=np.unique(p['F'],return_inverse=True); o['F'].append(inv.reshape(-1,3)+n); n+=len(use)
        for k in('P','uv','J','K'): o[k].append(p[k][use])
        for k in names: o['m'][k].append(p['m'][k][use])
    return {k:np.concatenate(v) if k!='m' else {a:np.concatenate(c) for a,c in v.items()} for k,v in o.items()}
face=joinp(parts); hj=her['woman_head']['joints']
to=[]
for n in hj:
    m={'eye_l':'Head','eye_r':'Head','pony_1':'Head','pony_2':'Head','pony_3':'Head','shoulder_l':'clavicle_l','shoulder_r':'clavicle_r','armroll_l':'clavicle_l','armroll_r':'clavicle_r','upperarm_l':'clavicle_l','upperarm_r':'clavicle_r'}.get(n,n); to.append(jn.index(m) if m in jn else jn.index('spine_03'))
face['J']=np.array(to)[face['J']]
# ---- hair: her own swept-back hair turned grey-black, and a thick plait laid round the head and pinned
hc=her['woman_hair_cap']; hp=fit(hc['P']); head_s=ray(np.concatenate([face['F'],hc['F']+len(face['P'])]),np.concatenate([face['P'],hp])); ctr=fit(np.array([[0,1.60,.035]]))[0]
n=150; an=np.linspace(0,2*np.pi,n,endpoint=False); tilt=np.radians(34); e1=np.array([1,0,0.]); e2=np.array([0,np.sin(tilt),np.cos(tilt)]); up=np.cross(e2,e1); up*=np.sign(up[1]); c0=ctr+up*.030; d=np.sin(an)[:,None]*e1+np.cos(an)[:,None]*e2; r=cast(head_s,c0+d*.4,-d); r=.4-r; r=np.array([np.median(np.take(r,range(i-4,i+5),mode='wrap')) for i in range(n)]); r=np.array([np.mean(np.take(r,range(i-5,i+6),mode='wrap')) for i in range(n)])
fr=c0+d*(r+.004)[:,None]; tan=np.roll(fr,-1,0)-np.roll(fr,1,0); ln=np.linalg.norm(np.roll(fr,-1,0)-fr,axis=1).sum(); tan/=np.linalg.norm(tan,axis=1)[:,None]; side=np.cross(tan,d); side/=np.linalg.norm(side,axis=1)[:,None]; per=round(ln/.052); print('plait',ln,per)
def plait(n,SD,q):
  BP=[];BF=[];BU=[];cnt=0; fr_,d_,side_,an_=fr[::q][:n],d[::q][:n],side[::q][:n],an[::q][:n]
  for k in range(3):
    ph=an_*per+2*np.pi*k/3; cc_=fr_+side_*(.0125*np.sin(ph))[:,None]+d_*(.0052*np.sin(2*ph))[:,None]; tt=np.roll(cc_,-1,0)-np.roll(cc_,1,0); tt/=np.linalg.norm(tt,axis=1)[:,None]; a1=np.cross(tt,d_); a1/=np.linalg.norm(a1,axis=1)[:,None]; a2=np.cross(a1,tt); R=.0092*(1+.10*np.sin(2*ph+1))
    for j in range(SD+1): w=2*np.pi*j/SD; BP.append(cc_+a1*(R*1.12*np.cos(w))[:,None]+a2*(R*.85*np.sin(w))[:,None]); BU.append(np.stack([np.full(n,.52+.46*(j/SD*.33+k*.33)),.02+.96*np.abs(((an_/(2*np.pi)*per/2)%1)*2-1)],1))
    for j in range(SD):
        a=np.arange(n);c=(a+1)%n;i0=cnt+j*n;i1=cnt+(j+1)*n; BF+= [np.stack([i0+a,i0+c,i1+a],1),np.stack([i0+c,i1+c,i1+a],1)]
    cnt+=(SD+1)*n
  return np.concatenate(BP),np.concatenate(BF),np.concatenate(BU)
BP,BF,BU=plait(150,7,1); lp=plait(75,6,2)
hw,hh=512,1024; ca=cv2.resize(img('her_woman_hair_cap_map_a.png')[...,0],(hw//2,hh)).astype(float); cl=cv2.resize(img('her_woman_hair_cap_map.png'),(hw//2,hh)).astype(float)@[.3,.59,.11]
def strands(w,h,seed,g):
    r=np.random.default_rng(seed); a=np.zeros((h,w)); base=r.random(w); base=np.where(base<g,r.uniform(.35,.95,w),r.uniform(0,.13,w)); wob=(3*np.sin(np.linspace(0,7,h)+seed)).astype(int)
    for i in range(h): a[i]=np.roll(base,wob[i])
    return cv2.GaussianBlur(a,(3,1),.6)*(1+.15*cv2.GaussianBlur(r.normal(size=(h,w)),(1,31),0))
HT=np.zeros((hh,hw,4)); g_=np.concatenate([strands(hw//2,hh,1,.24)*.62,strands(hw//2,hh,2,.30)],1); g_[:, :hw//2]*=.75+.5*np.clip(cl/ max(cl.mean(),1),0,2)*.5; HT[...,:3]=srgb(np.clip(np.array([.014,.012,.011])+g_[...,None]*np.array([.24,.228,.212]),0,1))*255; HT[...,3]=255; HT[:,:hw//2,3]=ca
hair=dict(P=np.concatenate([hp,BP]),F=np.concatenate([hc['F'],BF+len(hp)]),uv=np.concatenate([hc['uv']*[.5,1],BU])); hair['J']=np.zeros((len(hair['P']),4),int); hair['J'][:,0]=jn.index('Head'); hair['K']=np.zeros((len(hair['P']),4)); hair['K'][:,0]=1
hcf,_=comps(hc['P'],hc['F']); un=np.unique(hcf); pick=np.random.default_rng(3).random(un.max()+1)<.22; hF=hc['F'][pick[hcf]]; print('strands',len(un),len(hF)); hair1=dict(P=np.concatenate([hp,lp[0]]),F=np.concatenate([hF,lp[1]+len(hp)]),uv=np.concatenate([hc['uv']*[.5,1],lp[2]])); us,iv=np.unique(hair1['F'],return_inverse=True); hair1=dict(P=hair1['P'][us],F=iv.reshape(-1,3),uv=hair1['uv'][us]); hair1['J']=np.zeros((len(us),4),int); hair1['J'][:,0]=jn.index('Head'); hair1['K']=np.zeros((len(us),4)); hair1['K'][:,0]=1
# ---- a rag over her left shoulder: a long strip that lies on what is under it
def strip(cen_x,half,front,backl,off_,surf,m_,k_,wav=0):
    RP=[]; u=np.linspace(-1,1,m_)
    for i in range(k_):
        s0=i/(k_-1)*2-1; xc=cen_x(s0)
        for j in range(m_):
            xx_=xc+u[j]*(half+wav*np.sin(i*.31))
            if abs(s0)<.42: a=s0/.42*np.pi/2; e_=np.array([0,np.cos(a),np.sin(a)]); o_=np.array([xx_,1.40,.01])+e_*.45; d_=-e_
            else: zz=np.sign(s0); yh=1.40-(abs(s0)-.42)/.58*(front if zz>0 else backl); o_=np.array([xx_,yh,.01+zz*.45]); d_=np.array([0,0,-zz])
            t_=cast(surf,o_[None],d_[None])[0]; t_=t_ if np.isfinite(t_) and t_<.45 else .40; RP.append(o_+d_*(t_-off_-wav*.35*np.sin(u[j]*5+i*.25)**2))
    RP=np.array(RP).reshape(k_,m_,3)
    for _ in range(3): RP[1:-1]=.5*RP[1:-1]+.25*(RP[2:]+RP[:-2])
    ix=np.arange(k_*m_).reshape(k_,m_); return RP.reshape(-1,3),np.concatenate([np.stack([ix[:-1,:-1],ix[1:,:-1],ix[:-1,1:]],-1).reshape(-1,3),np.stack([ix[1:,:-1],ix[1:,1:],ix[:-1,1:]],-1).reshape(-1,3)]),np.stack([np.repeat(np.linspace(0,1,k_),m_),np.tile(np.linspace(.01,.99,m_),k_)],1)
allF=np.concatenate([F,OF+len(P)]); allP=np.concatenate([P,OP.reshape(-1,3)]); sh0=ray(allF,allP)
ST=[strip(lambda s0,g=g:g*(np.interp(s0,[-1,-.4,.3,1],[.062,.088,.100,.090])),.0185,.105,.185,.0105,sh0,5,40) for g in (1,-1)]
for p_,f_,u_ in ST: allF=np.concatenate([allF,f_+len(allP)]); allP=np.concatenate([allP,p_])
sh=ray(allF,allP); m_=14; k_=46; u=np.linspace(-1,1,m_); RP=[]; x0=.165
cen=np.array([x0,1.40,.01])
for i in range(k_):
    th=np.radians(-88+176*i/(k_-1)); 
    for j in range(m_):
        xx_=x0+u[j]*(.037+.010*np.sin(i*.31))+.006*np.sin(i*.5); dr=np.array([0,np.cos(th),np.sin(th)]); L0=.13+.02*abs(np.sin(th)); 
        s0=i/(k_-1)*2-1; zz=np.sign(s0); # over the top it goes round, then hangs straight down in front and behind
        if abs(s0)<.42: a=s0/.42*np.pi/2; o_=np.array([xx_,1.40,.01])+np.array([0,np.cos(a),np.sin(a)])*.45; d_=-np.array([0,np.cos(a),np.sin(a)])
        else: yh=1.40-(abs(s0)-.42)/.58*(.20 if zz>0 else .15); o_=np.array([xx_,yh,.01+zz*.45]); d_=np.array([0,0,-zz])
        t_=cast(sh,o_[None],d_[None])[0]; t_=t_ if np.isfinite(t_) and t_<.45 else .40; RP.append(o_+d_*(t_-.019-.004*np.sin(u[j]*5+i*.25)**2))
RP=np.array(RP).reshape(k_,m_,3); 
for _ in range(3): RP[1:-1]=.5*RP[1:-1]+.25*(RP[2:]+RP[:-2])
RP=RP.reshape(-1,3)
idx=np.arange(k_*m_).reshape(k_,m_); RF=np.concatenate([np.stack([idx[:-1,:-1],idx[1:,:-1],idx[:-1,1:]],-1).reshape(-1,3),np.stack([idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1).reshape(-1,3)]); RF=np.concatenate([RF])
# the rag's cloth: a quiet corner of the picture does not exist, so the body's picture gets a strip below
RU=np.stack([np.tile(np.linspace(.01,.99,m_),k_),np.repeat(np.linspace(0,1,k_),m_)],1); rag=np.full((256,2048,3),[.24,.20,.15]); gg=np.stack(np.meshgrid(np.arange(2048)/2048,np.arange(256)/256*.25),-1); g3=np.concatenate([gg,np.zeros((256,2048,1))],-1); rn=noise(g3,7,4,51); rag*=(1+.10*rn)[...,None]; ro=S(-.1,.8,noise(g3,5,4,52))*.8; rag=rag*(1-ro[...,None])+np.array([.035,.03,.026])*ro[...,None]; rag[:24]*=.6; rag[-24:]*=.6
# right half of the strip: the shoulder straps; under it the drill of the bodice, with its seams, a pocket, buttons and oil
def drill(P3,seed): 
    n_1=noise(P3,5,4,1); n_2=noise(P3,22,3,2); return blue*(1+.10*n_2+.13*n_1)[...,None]*(1-.10*(np.sin((P3[...,0]+P3[...,1]*.6)*2600)>0))[...,None]
sx=np.arange(1024)/1024; pv=np.stack(np.meshgrid(sx*.6,np.arange(256)/256*.037),-1); dr=drill(np.concatenate([pv,np.zeros((256,1024,1))],-1),0); vv_=np.arange(256)/256; dr*=(1-.45*(np.abs(vv_-.16)<.02)-.45*(np.abs(vv_-.84)<.02)-.3*((vv_<.06)|(vv_>.94)))[:,None,None]; rag[:,1024:]=dr
BH=640; gi=np.linspace(0,NY-1,BH); gj=np.linspace(0,NT,2048); OPi=np.stack([nd.map_coordinates(OP[...,c],np.meshgrid(gi,gj,indexing='ij'),order=1) for c in range(3)],-1); bod=drill(OPi,0); tv=(gi/(NY-1))[:,None]; bx,by_,bz=OPi[...,0],OPi[...,1],OPi[...,2]; tpg=np.interp(gj,np.arange(NT+1),top_)[None]; fz=bz>.05
ln_=lambda d,w=.0013:np.clip(1.2-np.abs(d)/w,0,1)
seam=ln_(by_-(tpg-.012))+ln_(by_-1.075)+ln_(by_-1.030)+fz*(ln_(np.abs(bx)-.055)*((by_>1.165)&(by_<1.255))+ln_(by_-1.165)*(np.abs(bx)<.055)+ln_(by_-1.255)*(np.abs(bx)<.055)*1.5+ln_(by_-1.240)*(np.abs(bx)<.055)+ln_(bx-.018)*((by_>1.165)&(by_<1.24)))+ln_(np.abs(bx)-.02,.0013)*0
bod*=(1+.5*np.clip(.2+.3*noise(OPi,5,4,1)+.6*G(by_-1.25,.05)*fz,0,1))[...,None]*(1-.55*np.clip(seam,0,1))[...,None]*(1-.35*S(.006,0,tpg-by_))[...,None]
for sx_ in (.090,-.090): e=np.hypot(bx-sx_,by_-1.300)*fz+9*(~fz); bod=np.where((e<.0085)[...,None],np.array([.16,.13,.085])*(1.2-e/.0085*.8)[...,None],bod); bod*=(1-.5*((e>.0085)&(e<.0105)))[...,None]
oo_=np.clip(S(.35,.95,noise(OPi,2.2,3,3)+.45*noise(OPi,5,4,1)+.45*G(by_-1.13,.06)*fz-.1),0,1)*.7; oo_=np.maximum(oo_,S(.75,.88,noise(OPi,16,2,9)+.2*fz)*.6); bod=bod*(1-oo_[...,None])+np.array([.016,.014,.012])*oo_[...,None]
def legpic(p_):
    q=np.stack([nd.map_coordinates(p_[...,c],np.meshgrid(np.linspace(0,LY-1,512),np.linspace(0,LN,1024),indexing='ij'),order=1) for c in range(3)],-1); X,Y,Z=q[...,0],q[...,1],q[...,2]; n1=noise(q,5,4,1); n2=noise(q,22,3,2); n3=noise(q,2.2,3,3); wear=np.clip(G(Y-.50,.10)*S(.03,.1,Z)*.8+.25*n1,0,1); o=blue*(1+.10*n2+.12*n1)[...,None]*(1+.9*wear)[...,None]*(1-.12*(np.sin((X+Y*.6)*2600)>0))[...,None]
    oil=np.clip(S(.30,.75,n3+.45*n1+.75*G(Y-.80,.14)*S(0,.1,Z)-.25),0,1)*.75; m=np.maximum(oil,S(.72,.85,noise(q,16,2,9)+.25*G(Y-1.0,.3)*S(0,.1,Z))*.6)[...,None]; return o*(1-m)+np.array([.016,.014,.012])*m
lgs=np.concatenate([legpic(LG[0][0]),legpic(LG[1][0])],1)
body_t2=np.concatenate([body_t,(srgb(np.clip(np.concatenate([rag,bod,lgs]),0,1))*255).astype('u1')]); nor2=np.concatenate([nor,np.full((256+BH+512,2048,3),[128,128,255],'u1')]); HH=2304+BH+512
buv=b['uv']*[1,2048/HH]; ruv=np.stack([RU[:,1]*.48+.005,(2048+12+RU[:,0]*232)/HH],1)
EP=[RP];EF=[RF];EU=[ruv];ne=len(RP)
for p_,f_,u_ in ST: EP.append(p_);EF.append(f_+ne);ne+=len(p_);EU.append(np.stack([.51+u_[:,0]*.48,(2048+4+u_[:,1]*248)/HH],1))
OU=np.stack([np.tile(np.arange(NT+1)/NT,NY)*.998+.001,(2304+1.5+np.repeat(np.arange(NY)/(NY-1),NT+1)*(BH-3))/HH],1); EP.append(OP.reshape(-1,3));EF.append(OF+ne);EU.append(OU);
nb=ne+OP[...,0].size
for k,(p_,f_) in enumerate(LG): EP.append(p_.reshape(-1,3));EF.append(f_+nb);nb+=p_[...,0].size;EU.append(np.stack([.5*k+.002+.496*np.tile(np.arange(LN+1)/LN,LY),(2304+BH+2+np.repeat(np.arange(LY)/(LY-1),LN+1)*508)/HH],1))
EP,EF,EU=map(np.concatenate,(EP,EF,EU))
# they hang on the bones as the cloth under them does, evened out so that nothing tears
from scipy.spatial import cKDTree
cand=np.unique(b['F'][np.isin(fc,[1,2])]); cand=cand[(np.abs(b['P'][cand,0])<.26)]; Wd=np.zeros((len(cand),len(jn))); [np.add.at(Wd,(np.arange(len(cand)),b['J'][cand,k]),b['K'][cand,k]) for k in range(4)]
for a_,n_ in enumerate(jn):
    if n_.startswith(('lowerarm','hand','hem','scarf')): Wd[:,a_]=0
def hang(E_,ca_,Wc): dd,ii_=cKDTree(P[ca_]).query(E_,24); w_=1/(dd+.012)**2; return (Wc[ii_]*w_[...,None]).sum(1)
nl_=LG[0][0][...,0].size; Ws=[hang(EP[:-2*nl_],cand,Wd)]
for k,g in enumerate((1,-1)):
    p_=EP[len(EP)-(2-k)*nl_:len(EP)-(1-k)*nl_]; q_=J0['calf_l'][1]; mm=(P[cand,0]*g>-.002)&(P[cand,1]<1.02); w0=hang(p_,cand[mm],Wd[mm]); ot='_r' if g>0 else '_l'
    for a_,n_ in enumerate(jn):
        if n_.endswith(ot): w0[:,a_]=0
    Ws.append(w0)
Ws=np.concatenate(Ws); top4=np.argsort(-Ws,1)[:,:4]; K4=np.take_along_axis(Ws,top4,1); K4/=K4.sum(1,keepdims=True)
use,inv=np.unique(F,return_inverse=True); use0=use; body=dict(P=np.concatenate([P[use],EP]),F=np.concatenate([inv.reshape(-1,3),EF+len(use)]),uv=np.concatenate([buv[use],EU]),J=np.concatenate([b['J'][use],top4]),K=np.concatenate([b['K'][use],K4]))
def normals(p):
    P,F=p['P'],p['F']; _,w=np.unique(np.round(P*1e4).astype(int),axis=0,return_inverse=True); w=w.ravel(); c=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); N=np.zeros((w.max()+1,3)); [np.add.at(N,w[F[:,i]],c) for i in range(3)]; N/=np.linalg.norm(N,axis=1)[:,None]+1e-15; return N[w]
# cloth keeps the old lights where nothing was bent: the new normals only where the points moved
for p in (body,face,hair,hair1): p['N']=normals(p)
face['N'][:]=normals(face)
cv2.imwrite('body.png',body_t2[...,::-1]); cv2.imwrite('body_n.png',nor2[...,::-1]); cv2.imwrite('face.png',np.clip(FA,0,255).astype('u1')[...,::-1]); cv2.imwrite('face_n.png',np.clip(FN,0,255).astype('u1')[...,::-1]); cv2.imwrite('hair.png',np.dstack([np.clip(HT[...,2::-1],0,255),HT[...,3]]).astype('u1'))
def sub(p,keep):
    us,iv=np.unique(p['F'][keep],return_inverse=True); return {k:(iv.reshape(-1,3) if k=='F' else {a:c[us] for a,c in v.items()} if k=='m' else v[us]) for k,v in p.items()}
nov=ne+OP[...,0].size; bmin=body['F'].min(1); isov=(bmin>=len(use0))&(bmin<len(use0)+nov); fl_=np.cumsum([0]+[len(q['F']) for q in parts]); fi=np.arange(len(face['F'])); _fu=face['uv'][face['F']].mean(1)*A/1536; inner=(_fu[:,0]>.605)&(_fu[:,0]<1)&(_fu[:,1]>.715)&(_fu[:,1]<1); print('inner',inner[:fl_[2]].sum()); PARTS=dict(body=sub(body,~isov),over=sub(body,isov),face=sub(face,(fi<fl_[2])&~inner),mouth=sub(face,(fi<fl_[2])&inner),eyes=sub(face,(fi>=fl_[2])&(fi<fl_[3])),teeth=sub(face,(fi>=fl_[3])&(fi<fl_[4])),lash=sub(face,fi>=fl_[4]),hair=hair,hair1=hair1)
json.dump(dict(joints=jn,jw=b['jw'],par=b['par'],parts={n:{k:(np.round(v,6).tolist() if k!='m' else {a:np.round(c,6).tolist() for a,c in v.items()}) for k,v in p.items()} for n,p in PARTS.items()}),open('rosa.json','w'))
for nm_,(p_,f_) in dict(rag=(RP,RF),strap=ST[0][:2],bod=(OP.reshape(-1,3),OF),leg=(LG[0][0].reshape(-1,3),LG[0][1])).items():
    n_=np.cross(p_[f_[:,1]]-p_[f_[:,0]],p_[f_[:,2]]-p_[f_[:,0]]); c_=p_[f_].mean(1)-[p_[:,0].mean() if nm_!='bod' else 0,1.2 if nm_ in('rag','strap') else 0,.01]; c_[:,0]*=nm_ in('bod','leg'); c_[:,1]*=nm_ in('rag','strap'); print(nm_,'outward',((n_*c_).sum(1)>0).mean().round(2))
print({n:len(p['F']) for n,p in (('body',body),('face',face),('hair',hair))})
Lp=[(body['P'],body['F'],body['uv'],body_t2),(face['P'],face['F'],face['uv'],np.clip(FA,0,255).astype('u1')),(hair['P'],hair['F'],hair['uv'],np.clip(HT,0,255).astype('u1'))]
sheet([rend(Lp,a,(0,.86,0),4.4,S=700) for a in (0,50,180)]+[rend(Lp,a,(0,1.18,0),2.1,S=700) for a in (0,50,180)],3,'e1.jpg'); sheet([rend(Lp,a,(0,1.60,.05),1.0,S=700) for a in (0,45,90,180)],2,'e2.jpg'); sheet([rend(Lp,a,(sx*.62,1.38,.02),.75,h=.5,S=600) for a,sx in ((20,1),(-20,-1))]+[rend(Lp,0,(0,1.15,.1),1.6,S=600)],3,'e3.jpg')
