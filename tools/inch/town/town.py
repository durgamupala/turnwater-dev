# town.py OUT.blend : both towns, the gorge, the bridge, the hill with the gun and the land around, from plan.py, in map metres
import bpy,sys,os,math,numpy as np,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','kitchen'))
import shapes;from shapes import Part,MAT;import plan
from ground import height,NEAR,FAR_
W=os.environ.get('W','/home/user/w');X=W+'/ph/tex/';R=random.Random(5)
GAME=bool(os.environ.get('GAME'))   # the lighter one for the flight: what is never nearer than 60 metres has flat windows, lamps are put in by the game
LOW=False
bpy.ops.wm.read_factory_settings(use_empty=True)
def ph(n,size,**k): d=dict(col=X+n+'_col.jpg',nor=X+n+'_nor.jpg',arm=X+n+'_arm.jpg',size=size,bump=1.2);d.update(k);return d
MAT.update({'stoneA':ph('stone_wall_03',2.6),'stoneB':ph('rustic_stone_wall',2.0),'stoneC':ph('medieval_blocks_02',2.8,tint=(.68,.84,.9)),'plasA':ph('worn_plaster_wall',4),'plasB':ph('yellow_plaster',4),'plasC':ph('white_rough_plaster',4),'brick':ph('brick_wall_006',2.4),
 'roofA':ph('clay_roof_tiles_02',2.6,bump=1.6),'roofB':ph('clay_roof_tiles_03',2.6,bump=1.6),'roofC':ph('roof_slates_02',2.6,bump=1.4),'roofD':ph('grey_roof_tiles',2.6,bump=1.4),
 'wood':ph('weathered_planks',1.6),'sill':dict(tint=(.42,.4,.37),rough=.85),'frame':dict(tint=(.62,.6,.55),rough=.55),'glass':dict(tint=(.012,.015,.02),rough=.06),'lit':dict(tint=(.02,.015,.01),rough=.3,emit=(1,.58,.25),power=0),'iron':dict(tint=(.03,.032,.034),rough=.5,metal=.6),'pot':dict(tint=(.42,.2,.12),rough=.85),'lead':dict(tint=(.2,.21,.22),rough=.6),'flame':dict(tint=(.02,.015,.01),emit=(1,.62,.28),power=0),'clock':dict(tint=(.75,.73,.68),rough=.5)})
# every face carries its own tint, so that ten pictures make a hundred houses
class P(Part):
    def __init__(s): super().__init__();s.C=[];s.tint=(1,1,1)
    def add(s,V,F,UV,mat,smooth=False,at=(0,0,0),rot=None):
        s.C+= [s.tint]*len(F)
        if s.fr is not None:   # local house metres -> map
            V=np.asarray(V,float)
            if rot is not None: V=V@np.asarray(rot).T
            V=V+np.asarray(at,float);rot,at=s.fr
        return super().add(V,F,UV,mat,smooth,at,rot)
    fr=None
    def quad(s,a,b,c,d,mat,uv=None):
        q=np.array([a,b,c,d],float);z=MAT.get(mat,{}).get('size',1);u=np.linalg.norm(q[1]-q[0]);v=np.linalg.norm(q[3]-q[0]);o=(R.random()*3,R.random()*3) if uv is None else uv
        n=(q[1]-q[0])/max(u,1e-9);t=(q[3]-q[0])-((q[3]-q[0])@n)*n;t/=max(np.linalg.norm(t),1e-9)
        return s.add(q,[[0,1,2,3]],[[(o[0]+(p-q[0])@n/z,o[1]+(p-q[0])@t/z) for p in q]],mat)
    def tri(s,a,b,c,mat,uv):
        q=np.array([a,b,c],float);z=MAT.get(mat,{}).get('size',1);n=(q[1]-q[0])/np.linalg.norm(q[1]-q[0]);t=(q[2]-q[0])-((q[2]-q[0])@n)*n;t/=np.linalg.norm(t)
        return s.add(q,[[0,1,2]],[[(uv[0]+(p-q[0])@n/z,uv[1]+(p-q[0])@t/z) for p in q]],mat)
    def bx(s,x0,x1,y0,y1,z0,z1,mat,sides='xXzZY'):   # a box without the faces nobody sees
        f={'x':[(x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0)],'X':[(x1,y0,z1),(x1,y0,z0),(x1,y1,z0),(x1,y1,z1)],'z':[(x1,y0,z0),(x0,y0,z0),(x0,y1,z0),(x1,y1,z0)],'Z':[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],'Y':[(x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(x0,y1,z0)],'y':[(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)]}
        for k in sides: s.quad(*f[k],mat)
        return s
    def make(s,name,**k):
        o=super().make(name,**k);a=o.data.color_attributes.new('Col','FLOAT_COLOR','CORNER');n=[p.loop_total for p in o.data.polygons];c=np.repeat(np.c_[np.array(s.C),np.ones(len(s.C))],n,0).astype('f4');a.data.foreach_set('color',c.ravel())
        for m in o.data.materials: tinted(m)
        return o
def tinted(m):
    t=m.node_tree
    if 'TINT' in t.nodes: return
    b=t.nodes['Principled BSDF'];a=t.nodes.new('ShaderNodeVertexColor');a.name='TINT';a.layer_name='Col';x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;s=b.inputs['Base Color']
    if s.links: t.links.new(s.links[0].from_socket,x.inputs[6])
    else: x.inputs[6].default_value=s.default_value
    t.links.new(a.outputs[0],x.inputs[7]);t.links.new(x.outputs[2],s)
    if m.name=='lit': t.links.new(a.outputs[0],b.inputs['Emission Color'])
walls=['stoneA','stoneB','stoneC','plasA','plasB','plasC','brick'];WT={'b':[4,4,3,3,1,2,1],'h':[3,3,3,3,2,2,1]};roofs=['roofA','roofB','roofC','roofD'];RT=[4,4,3,2]
shut=[(.16,.24,.2),(.2,.26,.32),(.35,.3,.22),(.42,.4,.34),(.22,.16,.11),(.3,.33,.3)]
def rc(lo,hi): return R.uniform(lo,hi)
def warm(): k=rc(.35,1);return (k,k*rc(.8,1),k*rc(.6,1))
LIT=[]
def window(p,x,y,w,h,z,on,sh=None):   # in a front that looks to +z, at height y, middle x
    t=p.tint;p.tint=warm() if on else (1,1,1);p.quad((x-w/2,y,z+.012),(x+w/2,y,z+.012),(x+w/2,y+h,z+.012),(x-w/2,y+h,z+.012),'lit' if on else 'glass')
    k=rc(.7,1.1);p.tint=(k,k,k)
    if LOW:
        a,b=w/2+.05,h+.05
        for x0,x1,y0,y1 in((-a,-w/2+.03,0,b),(w/2-.03,a,0,b),(-.03,.03,0,h),(-w/2,w/2,h-.03,b),(-w/2,w/2,h*.62-.02,h*.62+.02),(-a-.07,a+.07,-.1,0)): p.quad((x+x0,y+y0,z+.03),(x+x1,y+y0,z+.03),(x+x1,y+y1,z+.03),(x+x0,y+y1,z+.03),'frame')
        if sh:
            p.tint=sh
            for s in(-1,1): a=x+s*(w/2+.06);b=a+s*w*.5;p.quad((min(a,b),y,z+.03),(max(a,b),y,z+.03),(max(a,b),y+h,z+.03),(min(a,b),y+h,z+.03),'wood')
        p.tint=t;return
    for a,b in((-w/2-.05,-w/2+.03),(w/2-.03,w/2+.05),(-.025,.025)): p.bx(x+a,x+b,y,y+h,z,z+.05,'frame','xXZ')
    for a,b in((h-.03,h+.05),(h*.62-.02,h*.62+.02)): p.bx(x-w/2-.05,x+w/2+.05,y+a,y+b,z,z+.05,'frame','yYZ')
    p.bx(x-w/2-.12,x+w/2+.12,y-.09,y,z,z+.13,'sill','xXYyZ');p.bx(x-w/2-.14,x+w/2+.14,y+h+.05,y+h+.25,z,z+.045,'sill','xXYyZ')
    if sh:
        p.tint=sh
        for s in(-1,1): a=x+s*(w/2+.06);b=a+s*w*.5;p.bx(min(a,b),max(a,b),y-.02,y+h+.03,z,z+.05,'wood','xXYZ')
    p.tint=t
def house(p,h):
    global LOW
    x0,x1,z0,z1=h['r'];LOW=GAME and math.hypot((x0+x1)/2-12.8,(z0+z1)/2-10)>34;f=h['f'];yaw={'+z':0,'+x':math.pi/2,'-z':math.pi,'-x':-math.pi/2}[f];c,s=math.cos(yaw),math.sin(yaw);p.fr=(np.array([[c,0,s],[0,1,0],[-s,0,c]]),((x0+x1)/2,0,(z0+z1)/2))
    w,d=(x1-x0,z1-z0) if f[1]=='z' else (z1-z0,x1-x0);e=h['e'];wm=R.choices(walls,WT.get(h['town'],WT['b']))[0];rm=R.choices(roofs,RT)[0];k=rc(.72,1.05);g=rc(-.04,.04);wt=(k*(1+g)*(.8 if wm=='brick' else .95),k,k*(1-g*1.5));k=rc(.6,1.05);g=rc(0,1);rt=(k*(.74+.1*g),k*(.95-.05*g),k*(1.05-.12*g))
    a,b,D=-w/2,w/2,d/2;pitch=rc(.72,.95) if d<20 else .7;rise=D*pitch;p.tint=wt;y0=-.4
    p.bx(a,b,y0,e,-D,D,wm,'xXzZ')
    o=(R.random(),R.random());p.tri((b,e,D),(b,e,-D),(b,e+rise,0),wm,o);p.tri((a,e,-D),(a,e,D),(a,e+rise,0),wm,o)
    p.tint=(.8,.8,.8);p.bx(a-.02,b+.02,y0,.45,-D-.03,D+.03,'stoneC','xXzZY')
    # roof: two slabs with real thickness, ridge tiles, gutter
    ov,th=.32,.13;side=.14 if h['free'] else .015;L=math.hypot(D+ov,(D+ov)*pitch);p.tint=rt;yr=e+rise+.1
    for sg in(1,-1):
        A=(a-side,yr,0);B=(b+side,yr,0);zc=sg*(D+ov);yc=e-ov*pitch+.1;C=(b+side,yc,zc);E=(a-side,yc,zc)
        up=lambda q:(q[0],q[1]+th,q[2]);u=(R.random(),R.random())
        if sg>0: p.quad(up(E),up(C),up(B),up(A),rm,u);p.quad(E,C,up(C),up(E),'sill');p.quad(E,A,B,C,'wood')
        else: p.quad(up(C),up(E),up(A),up(B),rm,u);p.quad(C,E,up(E),up(C),'sill');p.quad(C,B,A,E,'wood')
        for q,r_,m in((A,E,1),(B,C,-1)): p.quad(*( (q,r_,up(r_),up(q)) if m*sg>0 else (r_,q,up(q),up(r_)) ),'sill')
        t=p.tint;p.tint=(.8,.8,.8);LOW or p.tube([(a-side,yc+.03,zc+sg*.07),(b+side,yc+.03,zc+sg*.07)],.07,'lead',5,False);LOW or p.tube([(b-.12,yc,zc+sg*.02),(b-.12,yc-.35,sg*(D+.07)),(b-.12,.2,sg*(D+.07))],.045,'lead',5,False);p.tint=t
    p.tube([(a-side,yr+th-.02,0),(b+side,yr+th-.02,0)],.13,rm,4 if LOW else 7,not LOW)
    # chimneys
    for q in R.sample([a+.6,b-.6,rc(a+1.5,b-1.5)],R.choice([1,1,2])):
        z=rc(-.6,.6);tp=yr+rc(.9,1.5);p.tint=wt;p.bx(q-.34,q+.34,e+rise*.6,tp,z-.45,z+.45,'brick' if R.random()<.5 else wm);p.tint=(.8,.8,.8);p.bx(q-.4,q+.4,tp,tp+.1,z-.51,z+.51,'sill','xXzZYy');p.tint=(rc(.7,1.1),)*3
        for j in(-.22,.22): p.lathe([(.12,0),(.1,.36),(.125,.38),(.125,.42)],'pot',4 if LOW else 7,at=(q,tp+.1,z+j));
        CHIM.append(tuple(p.fr[0]@np.array([q,tp+.5,z])+np.array(p.fr[1])))
    # windows and doors: front and back; a free house also at the sides
    fl=max(1,int(round((e-.3)/2.9)));fh=(e-.35)/fl;n=max(2,int(round(w/2.5)));sh=R.choice(shut) if R.random()<.55 else None;live=R.random()<.8;on=lambda q: live and R.random()<q
    for back in(0,1):
        m=p.fr
        if back: r=p.fr[0]@np.array([[-1,0,0],[0,1,0],[0,0,-1]]);p.fr=(r,m[1])
        door=None if back and R.random()<.4 else R.randrange(n)
        for j in range(fl):
            for i in range(n):
                x=a+w*(i+.5)/n;ww,hh=.95,min(1.55,fh-1.25);y=.35+j*fh+.85
                if j==0 and i==door:
                    p.tint=R.choice(shut);p.bx(x-.55,x+.55,.12,2.3,D,D+.05,'wood','xXYZ');p.tint=(.9,.9,.9);p.bx(x-.72,x-.55,.05,2.4,D,D+.09,'sill','xXYZ');p.bx(x+.55,x+.72,.05,2.4,D,D+.09,'sill','xXYZ');p.bx(x-.72,x+.72,2.3,2.55,D,D+.12,'sill','xXYyZ');p.bx(x-.8,x+.8,-.1,.14,D,D+.55,'sill','xXYZ')
                    if on(.4): p.tint=warm();p.quad((x-.45,2.32,D+.125),(x+.45,2.32,D+.125),(x+.45,2.5,D+.125),(x-.45,2.5,D+.125),'lit')
                    p.tint=wt
                elif back and R.random()<.3: pass
                else: window(p,x,y,ww,hh,D,on(.42 if j==0 else .26),sh if not back else None)
        p.fr=m
    if h['free']:
        for sg in(0,1):
            m=p.fr;c=1 if sg else -1;r=m[0]@np.array([[0,0,c],[0,1,0],[-c,0,0]]);p.fr=(r,m[1])
            for q in(-d/4,d/4):
                for j in range(fl):
                    if R.random()<.45: window(p,q,.35+j*fh+.85,.85,min(1.45,fh-1.3),w/2,on(.25))
            if rise>2.8: window(p,0,e+.45,.75,1.0,w/2,on(.3))
            p.fr=m
    p.fr=None
CHIM=[];p=P()
for h in plan.H: house(p,h)
o=p.make('houses');print('houses tris',sum(len(q.vertices)-2 for q in o.data.polygons))
# churches
def church(p,c,wm,rm):
    x0,x1,z0,z1=c['nave'];tx0,tx1,tz0,tz1=c['tower'];H=c['h'];e=9.5;rz=(z0+z1)/2;p.tint=(.9,.88,.84);hz=(z1-z0)/2;yr=e+hz*1.05
    p.bx(x0,x1,-.4,e,z0,z1,wm,'xXzZ')
    for x,s in((x0,1),(x1,-1)): p.tri(*((x,e,z0),(x,e,z1),(x,yr,rz)) if s>0 else ((x,e,z1),(x,e,z0),(x,yr,rz)),wm,(.3,.2))
    p.tint=(.7,.7,.72)
    p.quad((x0-.2,e-.2,z1+.35),(x1+.2,e-.2,z1+.35),(x1+.2,yr+.12,rz),(x0-.2,yr+.12,rz),rm);p.quad((x1+.2,e-.2,z0-.35),(x0-.2,e-.2,z0-.35),(x0-.2,yr+.12,rz),(x1+.2,yr+.12,rz),rm)
    p.tint=(.95,.92,.88)
    for i in range(5):
        x=x0+(x1-x0)*(i+.5)/5
        for z,s in((z1,1),(z0,-1)):
            if tx0-1<x<tx1+1 and tz0-1<z<tz1+1: continue
            p.bx(x+1.9,x+2.7,-.4,7.2,min(z,z+s*.9),max(z,z+s*.9),wm);q=[(x-.7,2.4,z+s*.02),(x+.7,2.4,z+s*.02),(x+.7,7.4,z+s*.02),(x-.7,7.4,z+s*.02)];p.quad(*(q if s>0 else [q[1],q[0],q[3],q[2]]),'glass')
    y=H*.70;p.bx(tx0,tx1,-.4,y,tz0,tz1,wm);cx,cz=(tx0+tx1)/2,(tz0+tz1)/2;hw=(tx1-tx0)/2
    for h in(H*.24,H*.47,y-.35): p.bx(tx0-.14,tx1+.14,h,h+.32,tz0-.14,tz1+.14,'sill','xXzZYy')
    for sx in(-1,1):
        for sz in(-1,1): p.bx(cx+sx*hw-.45,cx+sx*hw+.45,-.4,H*.62,cz+sz*hw-.45,cz+sz*hw+.45,wm)
    for r in range(4):   # belfry openings with slats, clock faces
        a=r*math.pi/2;p.fr=(np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]),(cx,0,cz))
        for q in(-1.05,1.05):
            p.tint=(1,1,1);p.quad((q-.6,y-5.2,hw+.02),(q+.6,y-5.2,hw+.02),(q+.6,y-1.6,hw+.02),(q-.6,y-1.6,hw+.02),'glass');p.tint=(.4,.4,.42)
            for j in range(7): p.bx(q-.6,q+.6,y-5.1+j*.5,y-4.95+j*.5,hw,hw+.12,'wood','yYZ')
        p.tint=(1,1,1);p.lathe([(0,0),(1.05,0)][::-1],'clock',28,at=(0,y-7.2,hw+.1),rot=[[1,0,0],[0,0,-1],[0,1,0]]);p.tube([(1.1*math.cos(t),y-7.2+1.1*math.sin(t),hw+.1) for t in np.linspace(0,2*math.pi,29)],.09,'iron',5,False)
        for t,l in((.9,.6),(2.5,.9)): p.tube([(0,y-7.2,hw+.14),(l*math.cos(t),y-7.2+l*math.sin(t),hw+.14)],.045,'iron',4)
        for k in range(12): t=k*math.pi/6;p.tube([(.82*math.cos(t),y-7.2+.82*math.sin(t),hw+.12),(.97*math.cos(t),y-7.2+.97*math.sin(t),hw+.12)],.03,'iron',4,False)
        p.fr=None
    p.tint=(.7,.72,.74);k=8;ap=(cx,H-.9,cz);base=[(cx+hw*1.08*q[0],y+.0,cz+hw*1.08*q[1]) for q in((-1,1),(1,1),(1,-1),(-1,-1))];mid=[(cx+hw*.62*math.cos(t),y+2.6,cz+hw*.62*math.sin(t)) for t in(3*math.pi/4,math.pi/4,-math.pi/4,-3*math.pi/4)]
    for i in range(4): j=(i+1)%4;p.quad(base[i],base[j],mid[j],mid[i],rm);p.tri(mid[i],mid[j],ap,rm,(.1,.4))
    p.tint=(1,1,1);p.tube([(cx,H-1.1,cz),(cx,H-.02,cz)],.05,'iron',5);p.tube([(cx-.3,H-.4,cz),(cx+.3,H-.4,cz)],.04,'iron',5)
p=P();church(p,plan.CH,'stoneC','roofC');o=p.make('air_tower_mesh');p=P();church(p,plan.HCH,'stoneA','roofC');p.make('halden_church')
# town wall, garden walls, railings along both edges, bridge, lamps
p=P();p.tint=(.85,.84,.82);p.bx(-10,-9,-.4,5.5,-20,20,'stoneC');[p.bx(-10,-9,5.5,6.1,z,z+1.1,'stoneC') for z in np.arange(-20,19,2.2)]
def gw(x0,x1,z0,z1,h=1.7,m='stoneB'): p.tint=(rc(.75,1),)*3;p.bx(x0,x1,-.4,h,z0,z1,m);p.bx(x0-.05,x1+.05,h,h+.09,z0-.05,z1+.05,'sill')
gw(1.8,20,41.7,42.1,1.5);gw(20,20.4,16.6,42.1,1.8);gw(6.4,6.8,16.6,41.7,1.6);gw(55,65,-31.3,-31);gw(65,65.3,-31,-17);gw(5.7,6,-30,-19);gw(10,50,-25,-24.7,2.2)
for h in plan.H:   # back gardens
    x0,x1,z0,z1=h['r']
    if h.get('home') or h['f'][1]!='z' or R.random()<.35 or -56<z0<20 and h['town']=='b' and abs(z0)<45: continue
    b=(z1 if h['f']=='-z' else z0);s=1 if h['f']=='-z' else -1;q=b+s*rc(9,12)
    if not plan.free(x0+1,q,1.2) or not plan.free(x1-1,q,1.2) or not plan.free((x0+x1)/2,q,1.2): continue
    gw(x0,x1,q,q+.3,rc(1.1,1.7));gw(x0,x0+.3,min(b,q),max(b,q),rc(1.1,1.7))
p.make('walls')
p=P();p.tint=(1,1,1)
for zc,x0,x1 in((111.2,-150,160),(149,-190,235)):
    for x in np.arange(x0,x1,6.0 if GAME else 3.0):
        if -44.6<x<-35.4: continue
        p.bx(x-.09,x+.09,-.3,1.15,zc-.09,zc+.09,'iron')
    for y in(.55,1.08):
        for a,b in((x0,-44),(-36,x1)): p.bx(a,b,y,y+.05,zc-.025,zc+.025,'iron','zZYy')
# the bridge: three arches over the gorge
def arch():
    X0,X1=-43.6,-36.4;n=48;zs=np.linspace(107,151,n*3+1);p.tint=(.9,.88,.84)
    def under(z):
        for a,b,k in((109.5,121,13),(122.8,137.2,17),(139,150.5,13)):
            if a<z<b: t=(z-(a+b)/2)/((b-a)/2);return -1.3-k*.6*(1-math.sqrt(max(0,1-t*t)))-(0 if abs(t)<.97 else 0)
        return -60
    U=[under(z) for z in zs]
    for i in range(len(zs)-1):
        a,b=zs[i],zs[i+1];ua,ub=U[i],U[i+1]
        if min(ua,ub)<-59: ua=ub=-60
        p.quad((X1,ua,b),(X1,ua,a),(X1,.0,a),(X1,.0,b),'stoneC',(b/3.4,ua/3.4)) if ua==ub else p.add([(X1,ub,b),(X1,ua,a),(X1,0,a),(X1,0,b)],[[0,1,2,3]],[[(-b/3.4,ub/3.4),(-a/3.4,ua/3.4),(-a/3.4,0),(-b/3.4,0)]],'stoneC')
        p.add([(X0,ua,a),(X0,ub,b),(X0,0,b),(X0,0,a)],[[0,1,2,3]],[[(a/3.4,ua/3.4),(b/3.4,ub/3.4),(b/3.4,0),(a/3.4,0)]],'stoneC')
        if ua>-59: p.quad((X0,ua,a),(X1,ua,a),(X1,ub,b),(X0,ub,b),'stoneC')
    for z in(121,122.8,137.2,139): s=1 if z in(122.8,139) else -1;q=[(X0,-60,z),(X1,-60,z),(X1,-9,z),(X0,-9,z)];p.quad(*(q if s<0 else [q[1],q[0],q[3],q[2]][::1]),'stoneC')
    for x0,x1 in((X0,X0+.5),(X1-.5,X1)): p.bx(x0,x1,0,1.05,107,151,'stoneB');p.bx(x0-.06,x1+.06,1.05,1.18,107,151,'sill')
    p.bx(X0+.5,X1-.5,-.1,.06,107,151,'stoneB','Y')
arch();p.tint=(1,1,1)
for x in(-42.2,-37.8): p.bx(x-.35,x+.35,0,3.2,107.6,108.4,'stoneC');p.lathe([(.0,.55),(.3,.3),(.42,0)][::-1],'sill',10,at=(x,3.2,108))
for x in np.arange(-41.8,-38.1,.17): p.bx(x-.012,x+.012,.1,2.5,107.99,108.015,'iron','xXzZ')
for y in(.3,1.4,2.45): p.bx(-41.85,-38.15,y,y+.05,107.98,108.03,'iron','zZYy')
p.make('bridge')
p=P()
for x,z in ([(0,0)] if GAME else plan.L):
    p.tint=(1,1,1);p.lathe([(.16,0),(.15,.35),(.07,.5),(.05,1.6),(.045,3.0)],'iron',6,at=(x,0,z));p.bx(x-.2,x+.2,2.86,2.89,z-.02,z+.02,'iron','zZYy')
    p.lathe([(.09,0),(.17,.34)],'flame',6,at=(x,3.02,z),smooth=False);p.lathe([(.2,.34),(.05,.52),(0,.6)],'iron',6,at=(x,3.02,z),smooth=False)
p.make('lamps')
# the gun on the hill, seen through the window from 600 metres
gx,gy,gz=35,63,608;p=P();p.tint=(1,1,1);b=height(gx,gz);p.lathe([(4.2,0),(4.2,.9),(3.4,1.1),(0,1.1)],'sill',24,at=(gx,b-.3,gz));p.bx(gx-1.5,gx-1.0,b+.7,b+3.2,gz-1.8,gz+2.4,'iron','xXzZYy');p.bx(gx+1.0,gx+1.5,b+.7,b+3.2,gz-1.8,gz+2.4,'iron','xXzZYy')
s=math.sin(.62);c=math.cos(.62);q=lambda t:(gx,b+2.7+t*s,gz-t*c);p.tube([q(-2.2),q(-.6),q(2.6),q(2.7),q(5.6),q(5.7),q(9.6),q(9.7),q(10)],[.62,.66,.56,.44,.38,.31,.24,.3,.3],'iron',18);p.bx(gx-1.6,gx+1.6,b+1.2,b+3.6,gz-2.2,gz-2.0,'iron','xXzZYy')
for x,z,w in((44,622,1.6),(27,618,1.4),(50,612,1.2)): p.tint=(.5,.5,.45);y=height(x,z);p.bx(x-w,x+w,y-.3,y+1.6,z-w,z+w,'wood')
for t in np.linspace(0,2*math.pi,46)[:-1]: x,z=gx+9*math.cos(t),gz+8*math.sin(t);p.tint=(.8,.75,.62);y=height(x,z);[p.lathe([(0,0),(.55,.05),(.6,.2),(.5,.36),(0,.4)],'sill',7,at=(x+R.uniform(-.2,.2),y-.1+j*.36,z)) for j in range(3 if math.sin(t)>-.75 else 1)]
p.make('gun')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'land.py')).read())
import json;json.dump(dict(chim=[[round(float(v),2) for v in c] for c in CHIM],lamps=plan.L,trees=plan.T),open(W+'/town/spots.json','w'))
print('all tris',sum(len(q.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for q in o.data.polygons));bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]))
