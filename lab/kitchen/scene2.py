# The kitchen, the second the shell stops. x right, y towards the window, z up, metres.
import sys,re;from L import *
from mathutils import noise as MN,Quaternion
R=random.Random(4);K='/tmp/lab/kitchen/';reset();sc=bpy.context.scene;CO=sc.collection
EYE=Vector((0,0,1.35));VF=math.radians(66)
def imp(path,loc=(0,0,0),rot=0,s=1,flip=False,drop=(),keep=None,lod='LOD0',rx=0,ry=0):
    b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=path);n=[o for o in bpy.data.objects if o not in b];e=bpy.data.objects.new('g',None);CO.objects.link(e)
    for o in n:
        if o.parent is None: o.parent=e
        if o.type=='MESH' and (('LOD' in o.name and lod not in o.name) or any(d in o.name for d in drop) or (keep and not any(k in o.name for k in keep))): o.hide_render=True;o.hide_viewport=True
    e.rotation_mode='XYZ';e.location=loc;e.rotation_euler=(rx,ry,math.radians(rot+(180 if flip else 0)));e.scale=(s,)*3;return e,n
MV=[];SWAP=[]            # what moves: object, where it rests, where it hangs, when it starts, extra turns; and what is whole only before the blow
def mover(o,M0,M1,t0=0,sp=0,ax=None): MV.append((o,M0.copy(),M1.copy(),t0,sp,ax))
def TR(loc,e=(0,0,0),s=1): return Matrix.Translation(loc)@Euler(e).to_matrix().to_4x4()@Matrix.Scale(s,4)
U=lambda n,*a,**k: imp(K+'u/'+n+'.glb',*a,**k)
P=lambda n,*a,**k: imp(B+f'ph/{n}/{n}.gltf',*a,**k)
def plane(a,b,c,d,mat,name='q',uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata([a,b,c,d],[],[(0,1,2,3)]);me.materials.append(mat);return obj(name,me)
def boxo(c,s,mat,name='b',bevel=.004,r=None):
    m=MB();m.box(c,s,0,r);return m.mesh(name,[mat],bevel=bevel)
# ---------- what it is made of
wall=ph('wall','white_plaster_rough_01',1.6,tint=(1.0,.94,.86),dirt=.16,bump=.006,big=1.1,grime=(.42,.35,.25));wall2=ph('wall2','white_plaster_rough_01',1.9,dirt=.2,bump=.006,big=.8,tint=(.95,.89,.78),grime=(.42,.34,.24))
wood=ph('wood','oak_wood_planks',1.3,tint=(.62,.47,.34),dirt=.5,bump=.003,big=1.5);paintw=ph('paintw','wood_peeling_paint_weathered',1.1,tint=(1.0,.97,.9),dirt=.35,bump=.0015,big=2);sill=ph('sill','wood_table_worn',1.1,dirt=.3,bump=.002,big=2)
def simple(n,c,r,m=0,**k): q=N(n);q.set(Base_Color=c,Roughness=r,Metallic=m,**k);return q
def shellmat():
    m=N('steel');co=m.coord(1);sz=m.n('ShaderNodeSeparateXYZ');m.l(co,sz.inputs[0]);zz=sz.outputs[2];n1=m.noise(m.coord((9,9,5)),6,6,.62);n2=m.noise(co,90,3,.7);soot=m.noise(m.coord((60,60,5)),1,5,.6);turn=m.noise(m.coord((2,2,2600)),1,1,.5)
    c=m.mix(m.ramp(n1,.35,.68),(.235,.232,.228),(.285,.278,.265));heat=m.ramp(zz,.055,.120,1,0);c=m.mix(m.math('MULTIPLY',heat,m.ramp(n1,.3,.6,.25,.7)),c,(.13,.115,.15))           # blued by the barrel's heat near the band
    chip=m.ramp(n2,.36,.44)
    for a,b,q in((.158,.170,(.36,.022,.012)),(.0665,.0690,(.07,.06,.05))): c=m.mix(m.math('MULTIPLY',chip,m.math('MULTIPLY',m.ramp(zz,a,a+.0005),m.ramp(zz,b,b+.0005,1,0))),c,q)
    s_=m.math('MULTIPLY',m.ramp(soot,.42,.66),m.ramp(zz,.05,.21,.85,.12));c=m.mix(s_,c,(.030,.026,.022));sc_=m.ramp(m.noise(m.coord((420,420,7)),1,2,.5),.69,.73,0,.5);c=m.mix(sc_,c,(.50,.48,.45))
    rr=m.math('ADD',m.ramp(n1,.3,.7,.27,.36),m.math('MULTIPLY',s_,.35));m.set(Base_Color=c,Metallic=m.math('SUBTRACT',1,m.math('MULTIPLY',s_,.6)),Roughness=rr,Normal=m.bump(turn,.00004,.5));return m.m
def brass(name,c=(.62,.40,.14),r=.24):
    m=N(name);n=m.noise(m.coord(1),38,5,.7);m.set(Base_Color=m.mix(m.ramp(n,.45,.7),c,(c[0]*.35,c[1]*.30,c[2]*.35)),Metallic=1,Roughness=m.ramp(n,.3,.7,r,r+.25));return m.m
edge=N('gedge');edge.set(Base_Color=(.86,.97,.93),Roughness=.06,IOR=1.45,Transmission_Weight=.35);GE=edge.m
gl=N('glass');gl.set(Base_Color=(.94,.985,.97),Roughness=.0,IOR=1.5,Transmission_Weight=1);GL=gl.m
q=N('thin');t_=q.n('ShaderNodeBsdfTransparent');t_.inputs[0].default_value=(.95,.98,.97,1);g_=q.n('ShaderNodeBsdfGlossy');g_.inputs['Roughness'].default_value=.02;fr=q.n('ShaderNodeFresnel');fr.inputs[0].default_value=1.45;mm=q.n('ShaderNodeMixShader');q.l(q.math('MULTIPLY',fr.outputs[0],.30),mm.inputs[0]);q.l(t_.outputs[0],mm.inputs[1]);q.l(g_.outputs[0],mm.inputs[2]);q.l(mm.outputs[0],[k for k in q.t.nodes if k.type=='OUTPUT_MATERIAL'][0].inputs[0]);GP=q.m
def linen():
    m=N('linen');co=m.coord(1,False);w1=m.noise(m.coord((1150,30,1),False),1,2,.6);w2=m.noise(m.coord((30,1150,1),False),1,2,.6);w=m.math('ADD',w1,w2);sep=m.n('ShaderNodeSeparateXYZ');m.l(co,sep.inputs[0])
    c=m.mix(m.ramp(w,.75,1.25),(.80,.74,.62),(.92,.87,.77));v=sep.outputs[1]
    for a,b in((.055,.072),(.085,.091),(.099,.103)): c=m.mix(m.math('MULTIPLY',m.ramp(v,a,a+.001),m.ramp(v,b,b+.001,1,0)),c,(.42,.055,.04))
    d=m.n('ShaderNodeBsdfDiffuse');t=m.n('ShaderNodeBsdfTranslucent');x=m.n('ShaderNodeMixShader');x.inputs[0].default_value=.45;m.l(c,d.inputs[0]);m.l(c,t.inputs[0]);m.l(d.outputs[0],x.inputs[1]);m.l(t.outputs[0],x.inputs[2]);b=m.bump(w,.0006,.7);m.l(b,d.inputs['Normal']);out=[q for q in m.t.nodes if q.type=='OUTPUT_MATERIAL'][0];m.l(x.outputs[0],out.inputs[0]);return m.m
# ---------- the room
Y=3.0;W0,W1,Z0,Z1=-.62,.40,1.03,2.32;T=.34;XL,XR,ZC=-2.4,.86,2.62
m=MB()
for c,s in(((XL+W0)/2,(W0-XL)),((W1+XR)/2,(XR-W1))): m.box((c,Y+T/2,ZC/2),(s,T,ZC))
m.box(((W0+W1)/2,Y+T/2,Z0/2),(W1-W0,T,Z0));m.box(((W0+W1)/2,Y+T/2,(Z1+ZC)/2),(W1-W0,T,ZC-Z1));m.mesh('back',[wall])
m=MB();m.box((XR+.1,1,ZC/2),(.2,4.6,ZC));m.box((XL-.1,1,ZC/2),(.2,4.6,ZC));m.box(((XL+XR)/2,-1.6,ZC/2),(XR-XL,.2,ZC));m.mesh('sides',[wall2]);boxo(((XL+XR)/2,.9,-.05),(XR-XL,5,.1),wood,'floor');boxo(((XL+XR)/2,.9,ZC+.05),(XR-XL,5,.1),wall2,'ceil')
for y in(.75,1.95): boxo(((XL+XR)/2,y,ZC-.09),(XR-XL,.15,.2),sill,'beam',.012)
boxo(((W0+W1)/2,Y+.12,Z0-.005),(W1-W0+.10,.36,.035),sill,'sill',.006)
# the frame: two wide, three high; the shell came through the middle, on the right
fy=Y+.23;cx=(W0+W1)/2;f=.045;m=MB()
for x in(W0+f/2,W1-f/2): m.box((x,fy,(Z0+Z1)/2),(f,.06,Z1-Z0))
for z in(Z0+f/2+.01,Z1-f/2): m.box((cx,fy,z),(W1-W0,.06,f+.01))
zs=[Z0+f+(Z1-Z0-2*f)*i/3 for i in range(4)];b=.026
m.box((cx,fy,(zs[2]+zs[3])/2),(b,.04,zs[3]-zs[2]));m.box((cx,fy,zs[0]+.09),(b,.04,.18))
m.box((cx,fy,zs[2]),(W1-W0-2*f,.04,b));m.box((W0+f+.115,fy,zs[1]),(.23,.04,b),0,Euler((0,-.05,0)));m.box((W1-f-.04,fy,zs[1]),(.08,.04,b),0,Euler((0,.12,0)));m.mesh('frame',[paintw],bevel=.003)
def splinter(a,b,w,mat,seed):   # a broken end: long thin teeth
    r=random.Random(seed);m=MB();d=(Vector(b)-Vector(a));
    for i in range(9): o=Vector((r.uniform(-1,1)*w*.4,r.uniform(-1,1)*w*.5,r.uniform(-1,1)*w*.4));m.cyl(Vector(a)+o,Vector(a)+o+d*r.uniform(.4,1),w*.17,.0006,4,0,smooth=False)
    return m.mesh('spl',[mat])
raw=simple('raw',(.55,.37,.20),.75).m
splinter((cx,fy,zs[0]+.17),(cx+.03,fy-.06,zs[0]+.30),b,raw,1);splinter((cx,fy,zs[2]),(cx+.02,fy-.05,zs[2]-.15),b,raw,2);splinter((W1-f-.075,fy,zs[1]-.005),(W1-f-.20,fy-.06,zs[1]+.02),b,raw,3);splinter((W0+f+.225,fy,zs[1]+.01),(W0+f+.36,fy-.05,zs[1]+.03),b,raw,5)
BAR_=[]
for (x,y,z),ro,L_ in(((.13,2.45,1.80),(.5,.9,.4),.26),((-.24,2.15,1.60),(.2,-.6,1.1),.20),((.24,1.75,1.50),(1.1,.3,.2),.14)):      # pieces of the bars, on their way in
    m0=set(bpy.data.objects);boxo((0,0,0),(b,.035,L_),paintw,'BAR',.003);splinter((0,0,L_/2-.004),(.01,0,L_/2+.07),b,raw,int(x*100));splinter((0,0,-L_/2+.004),(-.01,0,-L_/2-.06),b,raw,int(x*100)+1)
    k=len(BAR_);h_=[(cx,fy,zs[1]+.08,0),(cx+.17,fy,zs[1],1.57),(cx,fy,zs[1]-.12,0)][k];BAR_.append(1)
    for o in [o for o in bpy.data.objects if o not in m0]: mover(o,TR(h_[:3],(0,h_[3],0)),TR((x,y,z),ro))
b0_=set(bpy.data.objects);boxo((cx,fy,(zs[0]+zs[2])/2),(b,.04,zs[2]-zs[0]),paintw,'WH',.003);boxo((cx,fy+.0005,zs[1]),(W1-W0-2*f,.04,b),paintw,'WH',.003);SWAP+=[o for o in bpy.data.objects if o not in b0_]
BARS=[]
# panes
def poly(pts,y,mat,th=.0028,M=None,name='pane'):
    k=len(pts);v=[Vector((p[0],s,p[1])) for s in(-th/2,th/2) for p in pts];v=[(M@q if M else q+Vector((0,y,0))) for q in v];me=bpy.data.meshes.new(name);me.from_pydata(v,[],[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,k+i,k+(i+1)%k,(i+1)%k) for i in range(k)]);me.materials.append(mat);me.materials.append(GE);me.polygons.foreach_set('material_index',[0,0]+[1]*k);me.validate();o=obj(name,me);return o
xs=[(W0+f,cx-b/2),(cx+b/2,W1-f)];HIT=(.10,1.62);BR={(1,1),(1,0),(0,1),(1,2)};hole=Vector((HIT[0],fy,HIT[1]));aim=Vector((.0,.30,1.31))
def clip(P,p,q):    # the part of P nearer to p than to q
    m_=(p+q)/2;d=q-p;out=[]
    for a,c in zip(P,P[1:]+P[:1]):
        u,v_=(a-m_)@d,(c-m_)@d
        if u<=0: out.append(a)
        if u*v_<0: out.append(a+(c-a)*u/(u-v_))
    return out
def target():
    while 1:
        t=R.random()**.8;p=hole.lerp(aim,t*.93);sp=(.06+.62*t**.75);q=p+Vector((R.gauss(0,.5),R.gauss(0,.35),R.gauss(0,.5)))*sp*.62
        if q.y>1.9 and R.random()<.5: continue
        if q.y<.42 or q.z<.95 or q.y>Y+.1: continue
        d=q-EYE;sx,sz=d.x/d.y,d.z/d.y
        if -.30<sx<.32 and -.42<sz<.03 and q.y<.8: continue
        if sz<-.36 or (-.02<sx<.31 and .17<sz<.42): continue      # the table's front and the gun on the hill stay clear
        return q
n=0
for i in(0,1):
    for j in range(3):
        x0,x1=xs[i];a,c=zs[j]+(b/2 if j else 0),zs[j+1]-(b/2 if j<2 else 0);y_=fy+R.uniform(-.002,.002);o=poly([(x0,a),(x1,a),(x1,c),(x0,c)],y_,GP)
        if (i,j) not in BR: continue
        SWAP.append(o);hp=np.array(HIT);S_=[]
        while len(S_)<118:
            if R.random()<.55: g_=abs(R.gauss(0,.16))+.01;t=R.uniform(0,6.283);p=hp+np.array([math.cos(t),math.sin(t)])*g_
            else: p=np.array([R.uniform(x0,x1),R.uniform(a,c)])
            if x0<p[0]<x1 and a<p[1]<c and all(np.hypot(*(p-q))>.012 for q in S_): S_.append(p)
        for k,p in enumerate(S_):
            C_=[np.array(v) for v in((x0,a),(x1,a),(x1,c),(x0,c))]
            for k2,q in enumerate(S_):
                if k2!=k and C_: C_=clip(C_,p,q)
            if len(C_)<3: continue
            g_=sum(C_)/len(C_);rim=any(abs(v[0]-x0)<1e-6 or abs(v[0]-x1)<1e-6 or abs(v[1]-a)<1e-6 or abs(v[1]-c)<1e-6 for v in C_);D=np.hypot(*(g_-hp))
            pts=[tuple((v-g_)*.985) for v in C_]
            if rim and D>.11 and R.random()<.80: o=poly(pts,0,GP,.0028,TR((g_[0],y_,g_[1])),'tooth');continue
            q=target();ro=(R.uniform(0,6.3),R.uniform(0,6.3),R.uniform(0,6.3));big=max(np.hypot(*v) for v in pts);kk=min(1,.095*(q.y-.10)/max(big,1e-4)) if q.y<1.3 else 1     # nothing near the eye may fill the view
            o=poly(pts,0,GL,.0030,Matrix(),'shard');mover(o,TR((g_[0],y_,g_[1])),TR(q,ro,max(kk,.22)),0,R.uniform(-1.4,1.4),Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized());n+=1
print('pieces of glass',n)
m=MB()
for i in range(90):  # wood splinters
    t=R.random();p=hole.lerp(aim,t*.8)+Vector((R.gauss(0,.4),R.gauss(0,.3),R.gauss(0,.4)))*(.08+.5*t)
    if p.y<.55: continue
    d=Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized();L_=R.uniform(.008,.05);m.cyl(p,p+d*L_,R.uniform(.0008,.003),.0004,4,R.choice((0,0,1)),smooth=False)
BITS=m.mesh('bits',[raw,paintw])
# ---------- the shell
def shell():
    r=.0345;pr=[(0,0),(.030,0),(.0325,.004),(.0330,.034),(r-.0008,.036)]
    for z in np.linspace(.0375,.0495,9): pr.append((r+.0018-.0006*(abs(z-.0435)>.0055),z))
    pr+=[(r-.0004,.0505),(r-.0004,.062),(r-.0011,.0628),(r-.0011,.0640),(r-.0002,.0648),(r-.0002,.150)]
    og=.115;Rg=(og*og+(r-.013)**2)/(2*(r-.013))
    for i in range(1,17): z=og*i/16;pr.append((r-(Rg-math.sqrt(Rg*Rg-z*z)),.150+z))
    st=pr;m=MB();idx=[i for i,(q,z) in enumerate(st) if .0374<z<.0496];a,b_=idx[0],idx[-1]
    m.lathe(st[:a+1],n=96,m=0);m.lathe(st[b_:],n=96,m=0)
    # copper band cut by the rifling
    n=144;v=[];rows=st[a:b_+1]
    for q,z in rows:
        for i in range(n): t=2*math.pi*i/n;g=.0009 if ((i+int((z-.0375)*330))%6)<2 else 0;v.append((math.cos(t)*(q-g),math.sin(t)*(q-g),z))
    m.add(v,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(rows)-1) for i in range(n)],1,False)
    fz=[(.0132,.265),(.0150,.2655),(.0152,.268),(.0150,.2745),(.0143,.2755),(.0143,.2765),(.0150,.2772),(.0140,.286),(.0122,.294),(.0098,.3005),(.0070,.3045),(.0066,.3047),(.0066,.3065),(.0052,.3085),(.0,.3090)];m.lathe(fz,n=96,m=2)
    for i in range(60): t=2*math.pi*i/60;m.box((math.cos(t)*.01505,math.sin(t)*.01505,.2712),(.0006,.0005 if i%5 else .0008,.0025 if i%5 else .0048),3,Euler((0,0,t)))
    for t in(.6,.6+math.pi): m.cyl((math.cos(t)*.0120,math.sin(t)*.0120,.2905),(math.cos(t)*.0136,math.sin(t)*.0136,.2912),.0022,n=16,m=3)
    o=m.mesh('SHELL',[shellmat(),brass('copper',(.60,.25,.12),.30),brass('brass'),simple('dark',(.02,.015,.01),.6).m]);s=o.modifiers.new('e','EDGE_SPLIT');s.split_angle=.6;return o
S=shell();nose=Vector((.040,.235,1.35-.070));tail=Vector((-.085,.515,1.35-.050));dr=(nose-tail).normalized();S.rotation_mode='QUATERNION';S.rotation_quaternion=dr.to_track_quat('Z','Y')@Quaternion((0,0,1),.9) if False else dr.to_track_quat('Z','Y');S.location=nose-dr*.309
M1=Matrix.Translation(S.location)@S.rotation_quaternion.to_matrix().to_4x4();gm=Vector((1.08,46.9,14.16));SD=(hole-gm).normalized();M0=Matrix.Translation(hole-SD*.15)@SD.to_track_quat('Z','Y').to_matrix().to_4x4()
# ---------- furniture
from mathutils import Quaternion
U('sink_unit',(.27,Y-.36,-.02),0)
tb,tn=U('dining_table',(-.05,1.32,0),0,drop=('glass','plate','cutlery','mug'))
board=ph('board','wood_table_worn',.95,tint=(1.5,1.32,1.12),dirt=.05,bump=.0025,big=2)
boxo((-.05,1.32,.757),(1.66,.96,.014),board,'top',.005)
U('kitchen_dresser',(-1.46,Y-.30,0),0)
# shelf with the radio nobody remembers buying
boxo((XR-.21,2.40,1.41),(.42,1.05,.032),sill,'shelf',.004)
for y in(1.95,2.8): boxo((XR-.02,y,1.31),(.03,.03,.18),sill,'br',.003);boxo((XR-.17,y,1.38),(.32,.026,.026),sill,'br2',.003)
U('valve_radio',(.55,2.36,1.427),-24,.80);P('jug_01',(.74,2.02,1.427),30,.9);P('brass_pot_01',(XR-.13,2.62,1.04),0,.0001)
# curtains, thrown inwards
CUR=[]
def curtain(x0,x1,side,seed,g=1,only=False):
    n,k=90,120;r=random.Random(seed);ph_=[r.uniform(0,6.3) for _ in range(6)];v=[];uv=[]
    for j in range(k+1):
        t=j/k
        for i in range(n+1):
            u=i/n;hang=t**1.25;gust=hang*(.62+.20*math.sin(u*2.2+ph_[0]))*(.55+.45*(1-u if side<0 else u) if False else 1)
            fold=.028*(1-.25*t)*math.sin(u*2*math.pi*5.5+ph_[1]+1.1*math.sin(t*3+ph_[2]))+.012*math.sin(u*31+ph_[3]+t*5)
            x=x0+(x1-x0)*u+g*side*hang*(.10+.10*math.sin(t*4+ph_[4]))+.03*g*t*math.sin(t*7+u*5+ph_[5]);y=Y-.05-g*gust*.62-fold*(1-.2*t)-.03*g*math.sin(t*9+u*6)*t;z=2.42-1.32*(t-.20*g*t**2.2)+.05*g*hang*math.sin(u*7+ph_[2])*t
            v.append((x,y,z));uv.append((u*.55,1.3*(1-t)))
    if only: return v
    f_=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(k) for i in range(n)];me=bpy.data.meshes.new('curtain');me.from_pydata(v,[],f_);l=me.uv_layers.new();[setattr(l.data[q],'uv',uv[p.vertices[a]]) for p in me.polygons for a,q in enumerate(p.loop_indices)];me.materials.append(LIN);me.polygons.foreach_set('use_smooth',[True]*len(f_));CUR.append((me,(x0,x1,side,seed)));return obj('curtain',me)
LIN=linen();curtain(W0-.20,W0+.12,-1,3);curtain(W1-.10,W1+.22,1,8);m=MB();m.cyl((W0-.24,Y-.06,2.43),(W1+.22,Y-.06,2.43),.009,m=0);m.ico((W0-.25,Y-.06,2.43),.018);m.ico((W1+.23,Y-.06,2.43),.018);m.mesh('rod',[brass('rodb',r=.3)])
# breakfast, lifted off the table by the blow
TZ=.765
def cloth(x0,x1,y0,y1,z):
    n,k=120,90;v=[];uv=[]
    for j in range(k+1):
        for i in range(n+1):
            u,t=i/n,j/k;x=x0+(x1-x0)*u;y=y0+(y1-y0)*t;e=max(0,.12-u)/.12;h=.0*e**2*(1+.5*math.sin(t*9))+.0045*(1+math.sin(u*24+3*math.sin(t*4)+t*9))*(.4+.6*MN.noise(Vector((u*4,t*4,2)))**2)+.02*max(0,MN.noise(Vector((u*2.3,t*2.6,7)))-.12);v.append((x+.02*math.sin(t*6),y+.015*math.sin(u*7),z+.001+h));uv.append((t*.5,u*.9+.045))
    f_=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(k) for i in range(n)];me=bpy.data.meshes.new('cloth');me.from_pydata(v,[],f_);l=me.uv_layers.new();[setattr(l.data[q],'uv',uv[p.vertices[a]]) for p in me.polygons for a,q in enumerate(p.loop_indices)];me.materials.append(LIN);me.polygons.foreach_set('use_smooth',[True]*len(f_));return obj('cloth',me)
cloth(-.62,.40,.86,1.20,TZ)
ink=simple('ink',(.03,.035,.07),.8).m;red=simple('redp',(.42,.02,.012),.35).m
def pagemat(f):
    m=N('page');t=m.n('ShaderNodeTexImage');t.image=bpy.data.images.load(K+f);m.l(m.coord(1,False),t.inputs[0]);m.set(Base_Color=t.outputs[0],Roughness=.85,Subsurface_Weight=.12,Subsurface_Radius=(.01,.008,.005),Subsurface_Scale=.1);return m.m
def note(c,rot):
    M=Matrix.Translation(c)@Matrix.Rotation(rot,4,'Z');n=36;edge_=simple('pedge',(.72,.63,.47),.9).m;cov=simple('cover',(.10,.020,.016),.6).m
    prof=lambda u,q:.0105*q*min(1,u*9)**.5*(1-.30*u)+.004*math.sin(min(1,u*1.7)*math.pi)*q     # the block of pages, thick by the fold
    m=MB();m.box(M@Vector((0,0,.0012)),(.224,.160,.0024),0,Euler((0,0,rot)));m.mesh('cover',[cov],bevel=.001)
    for s_ in(-1,1):
        v=[];f_=[];m=MB()
        for i in range(n+1):
            u=i/n;x=s_*u*.105;h=.0026+prof(u,1);v+=[M@Vector((x,y,z)) for y,z in((-.075,.0026),(-.075,h),(.075,h),(.075,.0026))]
        for i in range(n):
            for a in range(3): q=(4*i+a,4*i+4+a,4*i+5+a,4*i+1+a);f_.append(q if s_>0 else q[::-1])
        e=4*n;f_.append((e,e+1,e+2,e+3));m.add(v,f_,0);m.mesh('block',[edge_])
        for L_,lift in((0,.0),(1,.018),(2,.050)):
            if s_<0 and L_>0 and L_!=1: continue
            if L_ and s_<0: lift=.010
            V=[];F_=[];UVs=[];k=14
            for i in range(n+1):
                for j_ in range(k+1):
                    u=i/n;w=j_/k;cur=lift*(max(0,u-.25)/.75)**2.1*(.35+.65*(1-w if s_>0 else w))+.0012*math.sin(u*7+w*4)*(L_>0)*u;V.append(M@Vector((s_*u*.105*(1-(.10*lift/.05)*u**2),-.075+.15*w,.0031+prof(u,1)+.0004*L_+cur)));UVs.append((u if s_>0 else 1-u,w))
            F_=[(i*(k+1)+a,(i+1)*(k+1)+a,(i+1)*(k+1)+a+1,i*(k+1)+a+1) for i in range(n) for a in range(k)];me=bpy.data.meshes.new('leaf');me.from_pydata(V,[],F_);l=me.uv_layers.new();[setattr(l.data[z],'uv',UVs[p.vertices[a]]) for p in me.polygons for a,z in enumerate(p.loop_indices)];me.materials.append(pagemat('page1.png' if s_<0 else 'page2.png'));me.polygons.foreach_set('use_smooth',[True]*len(F_));obj('leaf',me)
note(Vector((.075,.985,TZ+.009)),-.13);m=MB();m.cyl((-.16,.94,TZ+.014),(-.075,1.05,TZ+.014),.0036,n=6,m=0,smooth=False);m.cyl((-.16,.94,TZ+.014),(-.168,.93,TZ+.014),.0036,.0005,6,1);m.mesh('pencil',[red,raw])
m=MB()
for i in range(150): x,y=R.gauss(.12,.22),R.uniform(.90,1.6);m.ico((x,y,TZ+.010+(R.random()**3)*.05),R.uniform(.0008,.0028),0,5,4)
CRUMB=m.mesh('crumbs',[simple('crumb',(.50,.29,.11),.9).m])
def lifted(name,l0,r0,l1,e1,sc_,t0):
    e,_=P(name,l1,0,sc_);mover(e,TR(l0,(0,0,math.radians(r0)),sc_),TR(l1,e1,sc_),t0)
lifted('croissant',(.27,1.14,TZ+.006),40,(.27,1.12,TZ+.14),(.5,.3,math.radians(40)),1.1,.30);lifted('food_apple_01',(-.345,1.585,TZ+.022),20,(-.33,1.42,TZ+.17),(.7,0,.35),1,.34);lifted('food_apple_01',(-.445,1.625,TZ+.022),80,(-.45,1.62,TZ+.06),(1.7,0,1.4),1,.36);lifted('wooden_bowl_01',(-.40,1.60,TZ),0,(-.40,1.60,TZ+.03),(0,-.35,0),1,.36)
POT={}
def fly(name,rot,to,sc_=1,rest=None,rz=0,t0=.3):
    e,q=P('tea_set_01',(0,0,0),0,1,keep=(name,));o=[k for k in q if k.type=='MESH' and k.name.startswith(name) and not (name.endswith('teapot_01') and 'lid' in k.name)][0]
    for k in q:
        if k.type=='MESH' and k is not o: k.hide_render=True
    e.scale=(sc_,)*3;bpy.context.view_layer.update();ctr=sum((e.matrix_world.inverted()@o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8;e.rotation_euler=rot;bpy.context.view_layer.update();M1_=Matrix.Translation(Vector(to)-e.matrix_world.to_3x3()@ctr)@Euler(rot).to_matrix().to_4x4()@Matrix.Scale(sc_,4);zlo=min((e.matrix_world.inverted()@o.matrix_world@Vector(c)).z for c in o.bound_box)
    if rest is None: M0_=POT['M']      # the lid sits where the pot has it
    else: rm_=Matrix.Rotation(rz,4,'Z');q_=rm_@(ctr*sc_);M0_=Matrix.Translation((rest[0]-q_.x,rest[1]-q_.y,TZ-zlo*sc_))@rm_@Matrix.Scale(sc_,4);POT['M']=M0_
    mover(e,M0_,M1_,t0)
fly('tea_set_01_cup_small_02',(-.5,.55,1),(-.07,1.30,TZ+.10),1,(-.07,1.30),1,.33);fly('tea_set_01_teapot_01',(.25,.42,2.5),(.38,1.50,TZ+.15),1,(.39,1.47),2.5,.36);fly('tea_set_01_teapot_01_lid',(.7,.5,.3),(.33,1.38,TZ+.36),1,None,0,.34)
milk=N('milk');milk.set(Base_Color=(.93,.90,.83),Roughness=.18,Subsurface_Weight=.3,Subsurface_Radius=(.01,.008,.006),Subsurface_Scale=.5)
TEA=[]
def splash(path,seed,r0,n=70,mat=None):
    mb=bpy.data.metaballs.new('sp');mb.resolution=.005;mb.render_resolution=.0035;mb.threshold=.55;o=obj('sp',mb);r=random.Random(seed);C=[Vector(p) for p in path]
    for i in range(n):
        t=i/n*(len(C)-1);a=int(t);p=C[a].lerp(C[a+1],t-a);j=(t/len(C))**2.2*.026;e=mb.elements.new();e.co=p+Vector((MN.noise((t*3.1,seed,0))*j*2,MN.noise((t*3.1,seed,5))*j*2,MN.noise((t*3.7,seed,9))*j*2))+Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1)))*.0018;e.radius=r0*(1.15-.7*i/n)*r.uniform(.7,1.25)
    for i in range(20): p=C[-1]+Vector((r.gauss(0,.05),r.gauss(0,.05),r.gauss(.01,.05)));e=mb.elements.new();e.co=p;e.radius=.0035+.008*r.random()**3
    mb.materials.append(mat or milk.m);TEA.append((o,[(e.co.copy(),e.radius) for e in mb.elements]));return o
fly('tea_set_01_cup_small_01',(.55,-.75,.4),(-.23,1.02,TZ+.24),1,(-.24,1.06),.4,.28)
tea=N('tea');tea.set(Base_Color=(.96,.66,.30),Roughness=.0,IOR=1.33,Transmission_Weight=1)
splash([(-.262,1.00,TZ+.262),(-.30,1.0,TZ+.315),(-.315,.985,TZ+.38),(-.285,.97,TZ+.44),(-.235,.96,TZ+.475)],5,.0135,210,tea.m);splash([(-.262,1.00,TZ+.262),(-.335,.98,TZ+.285),(-.39,.95,TZ+.33),(-.42,.93,TZ+.39)],9,.0115,190,tea.m)
ee,eg=U('fridge_c_eggs',(0,0,0),0);bpy.context.view_layer.update();E0=TR((.07,1.46,TZ+.002),(0,0,.35));E1=TR((.07,1.46,TZ+.045),(-.12,.30,.35))
EG=[]
for c_ in((.66,.36,.19),(.80,.55,.36),(.86,.74,.58)): z_=N('egg');z_.set(Base_Color=z_.mix(z_.ramp(z_.noise(z_.coord(1),300,4,.7),.55,.75,0,.5),c_,tuple(v*.72 for v in c_)),Roughness=.42,Subsurface_Weight=.15,Subsurface_Radius=(.01,.004,.002));EG.append(z_.m)   # warm brown and cream: the grey ones read as stones
for o in eg:
    rm=re.search(r'_egg(\d+)_LOD0',o.name)
    if o.type=='MESH' and rm: k=int(rm.group(1));o.data.materials.clear();o.data.materials.append(EG[k%3]);L0=o.matrix_world.copy();M1_=E1@L0;M1_.translation+=Vector(((-.05,.06,-.02,.10,.02)[k%5],(-.05,.0,.03,-.03,.05)[k%5],(.07,.11,.03,.045,.15)[k%5]));o.parent=None;mover(o,E0@L0,M1_@Matrix.Rotation(.6*k,4,'X'),.32)
mover(ee,E0,E1,.36)
P('potted_plant_04',(W0+.17,Y+.02,Z0+.012),40,1.0);pl,_=P('potted_plant_04',(0,0,0),0,.9);mover(pl,TR((W1-.13,Y+.02,Z0+.012),(0,0,3.3),.9),TR((W1-.13,Y-.02,Z0+.06),(-.35,0,3.3),.9),.02)
# things hanging from the beam
for x,n_,s in((-.55,'brass_pot_01',.75),): P(n_,(x,1.95,2.18),20,s,ry=.12)
# ---------- outside
gr=ph('gr','leafy_grass',3.2,tint=(.75,.85,.50),dirt=.25,bump=.02,big=.12);hillm=N('hill');co=hillm.coord(1/5);c=hillm.tex('grass_ground/diff.jpg',co);c=hillm.mix(1,c,(.95,1.12,.55),'MULTIPLY');c=hillm.mix(hillm.ramp(hillm.noise(hillm.coord(1),.10,6,.65),.42,.62,0,.8),c,(.23,.20,.075));hillm.set(Base_Color=c,Roughness=.95,Normal=hillm.bump(hillm.noise(hillm.coord(1),1.3,6,.7),.35,1))
GX,GY,GZ=2.35,52,11.9

def ground(x,y):
    h=GZ*math.exp(-((x-GX-3)/ (30 if x>GX else 24))**2-((y-GY-3)/ (24))**2)*1.02
    h+=.6*MN.noise(Vector((x*.06,y*.06,1)))*min(1,y/25)+.10*MN.noise(Vector((x*.5,y*.5,4)))
    return h-.35-max(0,1-(y-3)/12)*.0
xs_=np.linspace(-75,75,260);ys_=np.concatenate([np.linspace(3.36,20,60),np.linspace(20.4,72,170),np.linspace(73,130,30)]);v=[(x*min(1,(y+4)/40),y,ground(x*min(1,(y+4)/40),y)) for y in ys_ for x in xs_];n=len(xs_);me=bpy.data.meshes.new('ground');me.from_pydata(v,[],[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(len(ys_)-1) for i in range(n-1)]);me.materials.append(hillm.m);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));obj('ground',me)
gun,_=U('town_field_gun',(GX,GY,ground(GX,GY)-.08),-14,1.9)
hide=bpy.data.collections.new('src')
def lib(name,k=None): e,n=P(name,(0,0,-500));return [o for o in n if o.type=='MESH']
def scatter(src,pts):
    for (x,y,s) in pts:
        o=R.choice(src);q=bpy.data.objects.new('i',o.data);CO.objects.link(q);bpy.context.view_layer
        q.matrix_world=Matrix.Translation((x,y,ground(x,y)-.02))@Matrix.Rotation(R.uniform(0,6.3),4,'Z')@Matrix.Scale(s,4)@o.matrix_basis.to_3x3().to_4x4()
g1=lib('grass_medium_01')
scatter(g1,[(x,y,R.uniform(1.0,2.0)) for x,y in((R.uniform(-9,9),4+R.random()**1.6*20) for _ in range(1500))]);scatter(g1,[(GX+R.gauss(0,9),GY-R.uniform(-1,16),R.uniform(.6,1.0)) for _ in range(5000)])
t1=lib('tree_small_02');t2=lib('island_tree_02');sh=lib('shrub_02')
scatter(t1,[(-6.6,25,1.15),(9.5,33,1.4),(-17,50,1.6),(14,66,1.5)]);scatter(t2,[(5.2,19,.95),(-13,40,1.5),(17,52,1.7),(-20,62,1.7)]);scatter(sh,[(R.uniform(-16,16),R.uniform(14,52),R.uniform(.7,1.4)) for _ in range(20)])
for i in range(-3,3): U('town_stone_wall_straight',(i*4+.2,11.2,ground(i*4+2,11.2)-.1),0)
U('town_house_a_lod1',(-9.8,36,ground(-9.8,36)-.1),35)
# ---------- light
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;t=w.node_tree;e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(B+'ph/golden_gate_hills/golden_gate_hills_4k.hdr');mp=t.nodes.new('ShaderNodeMapping');tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Generated'],mp.inputs[0]);t.links.new(mp.outputs[0],e.inputs[0]);mp.inputs['Rotation'].default_value=(0,0,math.radians(-201.6));bg=t.nodes['Background'];t.links.new(e.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.25
def light(kind,n,loc,to,e_,c,**k):
    l=bpy.data.lights.new(n,kind);l.energy=e_;l.color=c;[setattr(l,a,b_) for a,b_ in k.items()];o=bpy.data.objects.new(n,l);CO.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
light('SUN','sun',(-.17*9,9,1.3+.315*9),(0,0,1.3),16,(1,.74,.46),angle=.010)
p=light('AREA','sky',(cx,Y+.45,(Z0+Z1)/2),(cx,0,1.2),110,(.80,.90,1),shape='RECTANGLE',size=1.0,size_y=1.25);p.visible_camera=False;p.visible_glossy=False;p.visible_transmission=False
p=light('AREA','rim',(-.75,1.05,1.95),(-.02,.38,1.29),5.5,(1,.78,.5),shape='DISK',size=.16);p.visible_camera=False
p=light('AREA','door',(-1.2,-1.35,1.5),(0,.4,1.2),62,(1,.86,.70),shape='RECTANGLE',size=.9,size_y=1.9);p.visible_camera=False
c=camera();c.location=EYE;c.data.angle=VF;c.data.clip_start=.01;c.rotation_euler=(math.radians(90-1.5),0,0);c.data.dof.use_dof=True;c.data.dof.focus_distance=.36;c.data.dof.aperture_fstop=1
c.data.dof.aperture_fstop=(c.data.lens/1000)/(2*.00055)
v=sc.view_layers[0];v.use_pass_z=True;v.use_pass_object_index=True;S.pass_index=1
dust=N('dust');vo=dust.n('ShaderNodeVolumeScatter');vo.inputs['Density'].default_value=.0085;vo.inputs['Anisotropy'].default_value=.62;vo.inputs['Color'].default_value=(1,.95,.88,1);ou=[q for q in dust.t.nodes if q.type=='OUTPUT_MATERIAL'][0];dust.t.links.remove(ou.inputs[0].links[0]);dust.l(vo.outputs[0],ou.inputs[1]);boxo(((XL+XR)/2,1.72,1.31),(XR-XL-.01,2.54,2.6),dust.m,'AIR',0)
from bpy_extras.object_utils import world_to_camera_view as W2C
bpy.context.view_layer.update();mz=[o for o in bpy.data.objects if o.name.startswith('muzzle')];print('MUZZLE',[(o.matrix_world.translation[:],W2C(sc,c,o.matrix_world.translation)[:]) for o in mz])
BC=np.empty(len(BITS.data.vertices)*3);BITS.data.vertices.foreach_get('co',BC);BC=BC.reshape(-1,3);KC=np.empty(len(CRUMB.data.vertices)*3);CRUMB.data.vertices.foreach_get('co',KC);KC=KC.reshape(-1,3);HO=np.array(hole)
for o in[S]+[m_[0] for m_ in MV]: o.rotation_mode='QUATERNION'
def pose(q,key=None):
    """q=1: the second time stops. q=0: the shell is in the window. Below 0 it is outside and the room is whole"""
    ez=lambda t0:max(0,(q-t0)/(1-t0))
    def put(o,M):
        l,r_,s_=M.decompose();o.location=l
        if o.rotation_quaternion.dot(r_)<0: r_=-r_
        o.rotation_quaternion=r_;o.scale=s_
        if key is not None: [o.keyframe_insert(p,frame=key) for p in('location','rotation_quaternion')]
    for o,A,C_,t0,sp,ax in MV:
        t=ez(t0);t=t**.85 if t0==0 else t;l0,r0,s0=A.decompose();l1,r1,s1=C_.decompose();r_=r0.slerp(r1,min(t,1))
        if ax: r_=Quaternion(ax,sp*(t-1)*(4 if t<=1 else 9)*min(1,t*3))@r_
        k_=.0 if t0==0 else .10*t*(1-t)*4;put(o,Matrix.Translation(l0+(l1-l0)*t+Vector((0,0,k_*.35)))@r_.to_matrix().to_4x4()@Matrix.Diagonal((*s0.lerp(s1,min(1,t)),1)))
    if q>=0: t=q**.9;l0,r0,_=M0.decompose();l1,r1,_=M1.decompose();put(S,Matrix.Translation(l0+(l1-l0)*t)@(r0.slerp(r1,min(1,t))@Quaternion((0,0,1),(q-1)*22)).to_matrix().to_4x4())
    else: l0=hole.lerp(gm,min(1,-q));put(S,Matrix.Translation(l0)@M0.to_quaternion().to_matrix().to_4x4()@Matrix.Rotation(q*60,4,'Z'))
    whole=q<=0
    for o in SWAP: o.hide_render=not whole
    for o in bpy.data.objects:
        if o.name.startswith(('tooth','shard','BAR','spl','bits')): o.hide_render=whole
    g=max(0,min(1.02,(q+.35)/1.35))**.8 if q<1 else 1+(q-1)*.8
    for me,a_ in CUR: me.vertices.foreach_set('co',np.array(curtain(*a_,g=g,only=True)).ravel());me.update()
    BITS.data.vertices.foreach_set('co',(HO+(BC-HO)*max(0,q)).ravel());BITS.data.update();c_=KC.copy();c_[:,2]=TZ+.008+(KC[:,2]-TZ-.008)*ez(.3);CRUMB.data.vertices.foreach_set('co',c_.ravel());CRUMB.data.update();CRUMB.hide_render=ez(.3)<=0
    for o,E_ in TEA:
        t=ez(.38);o.hide_render=t<.06;a0=E_[0][0]
        if o.hide_render: continue
        for (co,rd),e_ in zip(E_,o.data.elements): e_.co=a0+(co-a0)*t;e_.radius=rd*min(1.0,.55+.45*t)
bpy.data.objects['shard.300'].data.clear_geometry()   # it hung edge-on in the sky beside the gun and read as a black tent
if __name__=='__main__':
    pose(1);bpy.ops.wm.save_as_mainfile(filepath=B+'r/kitchen.blend',compress=False);print('SAVED',len(bpy.data.objects))
