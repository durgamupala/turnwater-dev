"""Title letterings for An Inch. Every letter is drawn here from points and curves; no font is used."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union as U
from shapely import affinity as af
rng=np.random.default_rng(7)

# ---------- letter shapes, cap height 0..100, y down ----------
def rr(x0,y0,x1,y1,r): return box(x0+r,y0+r,x1-r,y1-r).buffer(r,quad_segs=24) if r>0 else box(x0,y0,x1,y1)
def block(ch,w,s,t=None,r=0,bar=46,apex=None):
    """heavy poster letter: w wide, s upright thickness, t level thickness, r corner radius of C"""
    t=t or s*.9
    if ch=='I': return box(0,0,s,100)
    if ch=='H': return U([box(0,0,s,100),box(w-s,0,w,100),box(0,bar,w,bar+t)])
    if ch=='N':
        k=s*1.12
        return U([box(0,0,s,100),box(w-s,0,w,100),Polygon([(0,0),(k,0),(w,100),(w-k,100)])])
    if ch=='A':
        ap=apex or s*1.25; c=w/2; k=s*1.03
        out=Polygon([(0,100),(c-ap/2,0),(c+ap/2,0),(w,100)])
        m=(c-ap/2)/100
        top=ap and 2+ (k-ap/2)/m if k>ap/2 else 12
        inn=Polygon([(k,100),(c,max(top,8)),(w-k,100)])
        y0=68
        return U([out.difference(inn),out.intersection(box(0,y0,w,y0+t))])
    if ch=='C':
        o=rr(0,0,w,100,r); i=rr(s,t,w-s,100-t,max(r-s*.8,1.5))
        return o.difference(i).difference(box(w-s-1,34,w+2,66))
def flare(s,e,y0=0,y1=100,n=60):
    """upright with hollowed sides, opening out at both ends like a cut inscription"""
    y=np.linspace(0,1,n); k=np.abs(2*y-1)**3.2*e
    L=[(-s/2-a,y0+(y1-y0)*b) for a,b in zip(k,y)]; R=[(s/2+a,y0+(y1-y0)*b) for a,b in zip(k,y)]
    return Polygon(L+R[::-1])
def leg(x0,y0,x1,y1,s,e):
    h=np.hypot(x1-x0,y1-y0); g=flare(s,e,-6,h+6)
    g=af.rotate(g,-np.degrees(np.arctan2(x1-x0,y1-y0)),origin=(0,0)); g=af.translate(g,x0,y0)
    return g.intersection(box(-99,0,300,100))
def roman(ch,s=19,e=5.5,thin=10):
    if ch=='I': return af.translate(flare(s,e),s/2+e,0)
    if ch=='H':
        w=78;a=s/2+e
        return U([af.translate(flare(s,e),a,0),af.translate(flare(s,e),w-a,0),af.rotate(af.translate(flare(thin,1.5,-(w-2*a)/2,(w-2*a)/2),w/2,49),90,origin=(w/2,49))])
    if ch=='N':
        w=84;a=thin/2+4.5
        return U([af.translate(flare(thin+1,4.5),a,0),af.translate(flare(thin+1,4.5),w-a,0),Polygon([(0,0),(25,0),(w,100),(w-25,100)])])
    if ch=='A':
        w=88; top=(w/2-2,-1)
        l=leg(top[0]+3,0,8,100,thin+.5,4).difference(Polygon([(-9,-9),(top[0]-9.5,-9),(top[0]-9.5,0),(top[0]-22,38),(-9,38)])); r_=leg(top[0],0,w-10,100,s+.5,4.5)
        bar=box(20,64,66,70.5).intersection(Polygon([(44,0),(8,100),(w-10,100)]))
        return U([l,r_,bar])
    if ch=='C':
        o=af.scale(Point(50,50).buffer(1,quad_segs=90),50,51.5); i=af.scale(Point(54,50).buffer(1,quad_segs=90),35.5,42)
        return o.difference(i).intersection(box(-5,-5,83,105)).difference(box(70,30,90,70))
def word(gs,gaps):
    x=0;out=[]
    for g,k in zip(gs,gaps):
        b=g.bounds; g=af.translate(g,x-b[0],0); out.append(g); x=g.bounds[2]+k
    return out

# ---------- picture tools ----------
SS=2
def raster(g,W,H,sc,ox,oy):
    im=Image.new('L',(W*SS,H*SS),0); d=ImageDraw.Draw(im)
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        if p.geom_type!='Polygon' or p.is_empty: continue
        f=lambda c:[((x*sc+ox)*SS,(y*sc+oy)*SS) for x,y in c]
        d.polygon(f(p.exterior.coords),fill=255)
        for h in p.interiors: d.polygon(f(h.coords),fill=0)
    return np.asarray(im,np.float32)/255
def down(a): return np.asarray(a.reshape(a.shape[0]//SS,SS,a.shape[1]//SS,SS,*a.shape[2:]).mean((1,3)))
def noise(h,w,cells,oct=5,stretch=(1,1)):
    n=np.zeros((h,w),np.float32);a=1
    for o in range(oct):
        c=(max(2,int(cells*2**o*stretch[0])),max(2,int(cells*2**o*w/h*stretch[1])))
        r=Image.fromarray(rng.random(c).astype(np.float32)).resize((w,h),Image.BICUBIC); n+=a*(np.asarray(r)-.5); a*=.55
    return n/n.std()
def sm(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def shade(h,L):
    gy,gx=np.gradient(h); nrm=np.sqrt(gx**2+gy**2+1); L=np.array(L,float);L/=np.linalg.norm(L)
    return np.clip((-gx*L[0]-gy*L[1]+L[2])/nrm,0,1)
def finish(rgb,a,name,glow=None,shadow=1.0,sc=1):
    """rgb 0..1 and cover a, both at full size; glow is added light"""
    rgb=down(rgb);a=down(a)
    H,W=a.shape
    sh=nd.gaussian_filter(a,4*sc)*.55+nd.gaussian_filter(a,22*sc)*.75
    sh=np.clip(sh*shadow,0,.85); sh=np.roll(sh,int(4*sc),0)
    oa=a+(1-a)*sh; col=rgb*a[...,None]/np.maximum(oa,1e-4)[...,None]
    if glow is not None:
        g,gc=glow; g=down(g); ga=np.clip(g,0,1)*(1-a); c=np.array(gc)
        o2=ga+oa*(1-ga); col=(c*ga[...,None]+col*(oa*(1-ga))[...,None])/np.maximum(o2,1e-4)[...,None]; oa=o2
    im=np.dstack([np.clip(col,0,1),oa]); Image.fromarray((im*255+.5).astype(np.uint8),'RGBA').save(name)
def svg(gs,name,W,H):
    p=''
    for g,c in gs:
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type!='Polygon' or q.is_empty: continue
            for r in [q.exterior,*q.interiors]: p+=f'<path/>'if 0 else ''
            p+='<path fill="%s" fill-rule="evenodd" d="%s"/>'%(c,''.join('M'+'L'.join(f'{x:.2f} {y:.2f}' for x,y in r.coords)+'Z' for r in [q.exterior,*q.interiors]))
    open(name,'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}">{p}</svg>')

# ---------- 1. the stopped shell ----------
def one():
    s=15
    g=word([block('A',46,s,11),block('N',43,s),af.translate(box(0,38,s+3,100),0,0),block('N',43,s),block('C',41,s,13,r=17),block('H',43,s,13)],[6,24,8.5,7,7,0])
    sc=7.6;m=110;tw=g[-1].bounds[2];W,H=int(tw*sc+2*m),int(100*sc+2*m);W+=W%2
    G=U(g);M=raster(G,W,H,sc,m,m);h,w=M.shape
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);u=(xx/SS-m)/sc;v=(yy/SS-m)/sc
    d=nd.distance_transform_edt(M>.5)/SS
    worn=noise(h,w,9,6); edge=d<(1.5+1.3*worn)
    bev=np.minimum(d,7)*1.0+.25*worn*.6
    L=shade(nd.gaussian_filter(bev,1.2),(-.35,-.8,.75))
    base=np.array([.955,.925,.85])
    t=.80+.20*sm(-v,-100,0)
    rgb=base*(t*(.62+.50*L)*(1+.018*worn))[...,None]
    # ball
    I=g[2].bounds;cx=(I[0]+I[2])/2;R=13.2;cy=R-1.2
    rr_=np.hypot(u-cx,v-cy)/R; B=np.clip((1-rr_)*R*sc*SS+.5,0,1)
    nz=np.sqrt(np.clip(1-rr_**2,0,1));nx=(u-cx)/R;ny=(v-cy)/R
    def spot(l,p): l=np.array(l)/np.linalg.norm(l); return np.clip(2*(nx*l[0]+ny*l[1]+nz*l[2])*nz-l[2],0,1)**p
    dif=np.clip(-.45*nx-.7*ny+.55*nz,0,1)
    grit=noise(h,w,16,5)
    ball=np.array([.07,.075,.085])+dif[...,None]*np.array([.20,.22,.25])*(1+.10*grit[...,None])+spot((-.5,-.75,.9),26)[...,None]*np.array([1,.97,.9])*.95
    rim=sm(rr_,.80,.99); ball+=(rim*np.clip(ny+.25,0,1))[...,None]*np.array([1.0,.60,.20])*1.1+(rim*np.clip(-ny+.1,0,1))[...,None]*np.array([.55,.62,.72])*.7
    # warm light of the ball on top of the I
    lit=np.exp(-np.clip(v-38,0,99)/9)*((u>I[0]-.5)&(u<I[2]+.5)&(v>37))
    rgb=rgb*(1-.55*lit[...,None])+np.array([1,.66,.25])*.60*lit[...,None]
    rgb=rgb*(1-B[...,None])+ball*B[...,None]; a=np.maximum(M,B)
    # the inch of air: light pressed between shell and letter
    gl=np.exp(-((v-32)/5.5)**2-((u-cx)/10.5)**2)*.85
    finish(rgb,a,'one.png',glow=(gl,(1,.68,.28)))
    svg([(G,'#f3ecd9'),(Point(cx,cy).buffer(R,quad_segs=40),'#15171b')],'one.svg',tw,100)

# ---------- 2. cut in metal, the shell's path through it ----------
def two(line=False):
    big=word([roman(c) for c in 'INCH'],[7,7,7,0]); tw=big[-1].bounds[2]
    small=word([roman(c) for c in 'AN'],[7,0]); k=.30; sw=small[-1].bounds[2]*k
    small=[af.translate(af.scale(g,k,k,origin=(0,0)),tw/2-sw/2,-44) for g in small]
    rules=[box(0,-30.2,tw/2-sw/2-9,-28.4),box(tw/2+sw/2+9,-30.2,tw,-28.4)]
    top=45
    if line:
        small=word([roman(c) for c in 'AN'],[7,0]); big=[af.translate(g,small[-1].bounds[2]+34,0) for g in big]
        big=small+big; tw=big[-1].bounds[2]; small=[];rules=[];top=0
    sc=6.6;m=110;W,H=int(tw*sc+2*m),int((101+top)*sc+2*m);W+=W%2;H+=H%2;oy=m+top*sc
    cut=Polygon([(-20,77),(tw+20,24.5),(tw+20,27.6),(-20,78.4)])
    G=U(big).difference(cut); S=U(small+rules) if small else Polygon()
    M=raster(G,W,H,sc,m,oy);M2=raster(S,W,H,sc,m,oy);h,w=M.shape
    d=nd.distance_transform_edt(M>.5)/SS;d2=nd.distance_transform_edt(M2>.5)/SS
    n=noise(h,w,12,6);br=noise(h,w,40,3,(1,.05))
    hgt=nd.gaussian_filter((d+d2)*1.05,1.0)+.22*n
    L=shade(hgt,(-.45,-.75,.5));L2=shade(hgt,(.7,.55,.45))
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);u=(xx/SS-m)/sc;v=(yy/SS-oy)/sc
    steel=np.array([.93,.90,.84]);
    rgb=steel*((.24+1.08*L**1.15)*(1+.035*br+.03*n))[...,None]+np.array([.55,.36,.17])*(.34*L2**2)[...,None]
    dist=(v-(77.7-(u+20)*(51.9/(tw+40))))  # from the cut's middle
    hot=np.exp(-np.abs(dist)/3.2)*(M>.3)*(.35+.65*sm(u,0,tw))
    rgb=rgb*(1-.5*hot[...,None])+np.array([1,.56,.16])*hot[...,None]*.95
    gl=np.exp(-(dist/2.0)**2)*.55*sm(u,-12,tw*.9)*(1-sm(u,tw+2,tw+12))+np.exp(-(dist/.45)**2)*.95*sm(u,-12,tw*.6)*(1-sm(u,tw+6,tw+14))
    finish(rgb,np.maximum(M,M2),'two_line.png' if line else 'two.png',glow=(gl,(1,.72,.34)))
    svg([(af.translate(U([G,S]),0,top),'#ece5d6')],'two_line.svg' if line else 'two.svg',tw,101+top)

# ---------- 3. the measure ----------
def three():
    s=23
    big=word([block('I',s,s),block('N',62,s),block('C',58,s,19,r=9),block('H',62,s,19,bar=36)],[7,7,7,0]);tw=big[-1].bounds[2]
    k=.36; sm_=word([block('A',66,s,15),block('N',62,s)],[6,0]); sm_=[af.translate(af.scale(g,k,k,origin=(0,0)),0,-45) for g in sm_]
    aw=sm_[-1].bounds[2]
    G=U(big); ticks=[]
    N=32; x0=0
    for i in range(1,N):
        x=tw*i/N; l=30 if i%16==0 else 22 if i%8==0 else 16 if i%4==0 else 10
        t_=box(x-.62,100-l,x+.62,101)
        if G.buffer(.01).contains(box(x-2.2,100-l,x+2.2,99.9)): ticks.append(t_)
    T=U(ticks); rail=box(aw+8,-12.2,tw,-9)
    S=U(sm_+[rail]); G2=G.difference(T)
    sc=8;m=110;W,H=int(tw*sc+2*m),int(146*sc+2*m);W+=W%2;H+=H%2;oy=m+45*sc
    Ms=raster(U([G,S]),W,H,sc,m,oy);M=raster(U([G2,S]),W,H,sc,m,oy);h,w=M.shape
    d=nd.distance_transform_edt(Ms>.5)/SS;dt=nd.distance_transform_edt(M>.5)/SS
    n=noise(h,w,7,7);fine=noise(h,w,60,3);br=noise(h,w,50,3,(1,.03))
    hgt=nd.gaussian_filter(np.minimum(d,11)*1.0+np.minimum(dt,3)*1.0,1.1)+.35*n+.12*fine
    L=shade(hgt,(-.4,-.8,.7));R_=shade(hgt,(-.2,-.5,1.3))**28
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32);v=(yy/SS-oy)/sc;u=(xx/SS-m)/sc
    brass=np.array([.93,.68,.29]);dark=np.array([.30,.20,.10])
    wear=(1-.62*sm(.55*n+.022*(v-38)-.9*np.exp(-d/4),.35,2.1)-.10*sm(fine,0,2))[...,None]
    alb=dark*(1-wear)+brass*wear
    sweep=.84+.30*np.exp(-((u*.5+v*.9-70)/34)**2)
    rgb=alb*((.24+.98*L)*sweep*(1+.05*br))[...,None]+np.array([1,.88,.6])*(.30*R_*wear[...,0])[...,None]
    inn=(Ms>.5)&(M<.5); rgb[inn]=np.array([.07,.045,.025])
    finish(rgb,Ms,'three.png')
    svg([(af.translate(U([G2,S]),0,45),'#e9b44c')],'three.svg',tw,146)

# ---------- 4. painted by hand, with the kite ----------
def bez(*p,n=200):
    t=np.linspace(0,1,n)[:,None];p=np.array(p,float)
    while len(p)>1 and p.ndim==2: p=[(1-t)*p[i]+t*p[i+1] for i in range(len(p)-1)]; p=np.array(p); break
    while len(p)>1: p=np.array([(1-t)*p[i]+t*p[i+1] for i in range(len(p)-1)])
    return p[0]
def four():
    o=dict(A=0,N=77,I=181,N2=224,C=306,H=381)
    St=[]
    def st(ps,w,dry=.3): St.append((bez(*ps),w*1.28,dry))
    x=o['A'];st([(x+31,-3),(x+22,40),(x+1,103)],12,.35);st([(x+29,-2),(x+42,45),(x+56,102)],16,.45);st([(x+10,70),(x+30,64),(x+52,67)],9,.6)
    x=o['N'];st([(x+5,4),(x+7,50),(x+3,103)],14,.35);st([(x+4,2),(x+25,48),(x+50,99)],15,.4);st([(x+52,-5),(x+49,45),(x+51,101)],12,.45)
    x=o['I'];st([(x+8,-4),(x+10,50),(x+6,105)],18,.4)
    x=o['N2'];st([(x+5,1),(x+7,50),(x+4,102)],15,.35);st([(x+4,1),(x+24,50),(x+50,101)],15,.45);st([(x+53,-3),(x+50,45),(x+51,100)],12,.4)
    x=o['C'];st([(x+53,17),(x+36,-12),(x-4,6),(x+3,62),(x+6,112),(x+38,108),(x+56,84)],15,.5)
    x=o['H'];st([(x+6,-2),(x+8,50),(x+4,104)],15,.35);st([(x+52,-6),(x+50,48),(x+53,103)],15,.45);st([(x+2,53),(x+28,47),(x+54,48)],10,.5)
    tw=478;sc=5.6;m=110;top=62;W,H=int(tw*sc+2*m),int((104+top)*sc+2*m);W+=W%2;H+=H%2;oy=m+top*sc
    h,w=H*SS,W*SS;yy,xx=np.mgrid[0:h,0:w].astype(np.float32);u=(xx/SS-m)/sc;v=(yy/SS-oy)/sc
    A=np.zeros((h,w),np.float32);V=np.ones((h,w),np.float32)
    for P,wd,dry in St:
        x0,y0=P.min(0)-wd;x1,y1=P.max(0)+wd
        ix=slice(max(0,int((x0*sc+m)*SS)),min(w,int((x1*sc+m)*SS)));iy=slice(max(0,int((y0*sc+oy)*SS)),min(h,int((y1*sc+oy)*SS)))
        uu,vv=u[iy,ix],v[iy,ix];_,i=cKDTree(P).query(np.c_[uu.ravel(),vv.ravel()],workers=-1);i=i.reshape(uu.shape)
        D=np.gradient(P,axis=0);D/=np.linalg.norm(D,axis=1)[:,None];S=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        dx,dy=uu-P[i,0],vv-P[i,1]; c=D[i,0]*dy-D[i,1]*dx; al=D[i,0]*dx+D[i,1]*dy; s_=S[i]+al; tot=S[-1]
        f=s_/tot; half=wd/2*(.90+.16*np.sin(np.pi*np.clip(f,0,1))**.5+.10*np.clip(f,0,1))
        q=c/half
        nb,nl=256,256; br=rng.random((nb,nl)).astype(np.float32); br=nd.gaussian_filter(br,(1.1,16),mode='nearest');br=(br-br.mean())/br.std()
        fr=nd.gaussian_filter(rng.random(nb),1.2);fr=(fr-fr.mean())/fr.std()
        qi=np.clip((q*.5+.5)*(nb-1),0,nb-1);fi=np.clip(f*(nl-1),0,nl-1)
        b=nd.map_coordinates(br,[qi,fi],order=1,mode='nearest');e=np.interp(qi,np.arange(nb),fr)
        ends=sm(s_,-1.4+1.0*e,-.5+1.0*e)*(1-sm(s_,tot+.6+2.3*e,tot+1.6+2.3*e))
        side=1-sm(np.abs(q)+.035*b,.95,1.02)
        ink=sm(b+2.45-3.1*dry*sm(f,.25,1.05)-.9*np.abs(q)**6,-.25,.35)
        a=ends*side*ink
        V[iy,ix]=np.where(a>.4,.90+.05*b*.9+.05*np.clip(-q,-1,1),V[iy,ix]);A[iy,ix]=np.maximum(A[iy,ix],a)
    rgb=np.array([.985,.955,.89])*np.clip(V,.68,1.04)[...,None]
    # string from the bar of the H up to the kite
    kx,ky=452,-36
    hl=bez((o['H']+59,50),(o['H']+92,58),(486,28),(452,10),(kx+6,ky+20),n=900)
    dd,_=cKDTree(hl).query(np.c_[u.ravel(),v.ravel()],workers=-1,distance_upper_bound=12);dd=dd.reshape(u.shape)
    sa=np.clip((.75-dd)*sc*SS+.5,0,1)
    rgb=rgb*(1-sa[...,None])+np.array([.80,.17,.12])*sa[...,None];A=np.maximum(A,sa)
    kite=np.array([(0,-21),(13,-5),(0,21),(-13,-5)],float)
    def R(p,a=-16): a=np.radians(a);return np.asarray(p)@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])+(kx,ky)
    c0=(0,-5)
    for tri,col in [((0,1),(.93,.21,.15)),((1,2),(.80,.13,.10)),((2,3),(.69,.09,.08)),((3,0),(.87,.16,.12))]:
        M=raster(Polygon([*R([kite[tri[0]],kite[tri[1]],c0])]).buffer(.12),W,H,sc,m,oy);rgb=rgb*(1-M[...,None])+np.array(col)*M[...,None];A=np.maximum(A,M)
    sp=U([LineString(R([kite[0],kite[2]])).buffer(.45),LineString(R([kite[1],kite[3]])).buffer(.45)]);M=raster(sp,W,H,sc,m,oy);rgb=rgb*(1-M[...,None])+np.array([1,.86,.62])*M[...,None]
    bows=[]
    for i in (330,530,730):
        p=hl[i];t=hl[i+4]-hl[i-4];t/=np.linalg.norm(t);q=np.array([-t[1],t[0]])
        bows.append(Polygon([p,p+q*4.6+t*2.2,p+q*4.6-t*2.2]));bows.append(Polygon([p,p-q*4.6+t*2.2,p-q*4.6-t*2.2]))
    M=raster(U(bows),W,H,sc,m,oy);rgb=rgb*(1-M[...,None])+np.array([.88,.18,.13])*M[...,None];A=np.maximum(A,M)
    finish(rgb,A,'four.png')
dict(one=one,two=two,three=three,four=four,line=lambda:two(True))[sys.argv[1]]()
