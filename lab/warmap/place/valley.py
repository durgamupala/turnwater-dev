"""The whole valley at war as one Blender scene (metres). Every picture in the war map comes from it:
the view from above and the ground-level view of each place. Run: python valley.py [res=1] -> /tmp/lab/out/c_models/r/valley.blend"""
import sys; sys.path.insert(0,'/tmp/lab/out/c_models')
from env import *
A=dict(x.split('=') for x in sys.argv[1:]);RES=float(A.get('res',1));UN='/tmp/lab/un/'
reset();rnd=random.Random(4);R=rnd.random;rg=np.random.default_rng(5)
X0,X1,Y0,Y1=-440,440,-80,1240;SZ=1320
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
F1=sampler(fbm(1400,1,8,.5,5),X0,Y0,SZ);F2=sampler(fbm(1400,2,7,.55,24),X0,Y0,SZ);RID=1-np.abs(fbm(1400,3,8,.5,7))*5;F3=sampler(np.clip(RID,-1,1),X0,Y0,SZ)
rx=lambda y:95+48*np.sin(y/118+.4)+22*np.sin(y/53)
BRY,TOLY=800,955   # the rail bridge, the toll house on its rock
def height(x,y,fine=True):
    d=x-rx(y);ad=np.abs(d);n=F1(x.ravel(),y.ravel()).reshape(x.shape);f=F2(x.ravel(),y.ravel()).reshape(x.shape);r=F3(x.ravel(),y.ravel()).reshape(x.shape)
    base=9+n*26*np.clip(ad/120,0,1)+f*3
    flat=np.maximum(np.exp(-(((x+150)/120)**4+((y-390)/140)**4)),np.exp(-(((x+100)/190)**4+((y-170)/75)**4)));base=base*(1-flat)+(11+f*1.6)*flat
    up=ss(610,745,y+n*60);base=base+up*(58+n*22)
    side=np.maximum(ss(265,430,np.abs(x)+n*70),ss(1040,1230,y+n*80));base=base+side*(120+r*95)+side*f*26
    hw=8+up*7;bk=np.clip((ad-hw)/(26+up*26+n*30*up),0,1)
    cliff=np.clip((ad-hw-2+f*16*up+r*7*up)/(9+up*20),0,1);st=cliff+.10*np.sin(cliff*19)*up*cliff*(1-cliff)*4*.5
    z=-5+(base+5)*np.where(up>.05,bk**.7*(1-up)+st*up,bk**1.3)
    led=np.hypot((x-80)*.8,(y-680.5)*1.0);z=np.maximum(z,-5+(62+5)*np.clip((12-led+r*1.2)/2.5,0,1)**.7);isl=np.hypot(d*.95+f*8,(y-TOLY)*.75);iz=-5+(63+5)*np.clip((25-isl+r*3)/9,0,1)**.8;z=np.maximum(z,iz)
    return z
nx=int((X1-X0)/RES)+1;ny=int((Y1-Y0)/RES)+1;xs=np.linspace(X0,X1,nx);ys=np.linspace(Y0,Y1,ny);X,Y=np.meshgrid(xs,ys);Z=height(X,Y)
# the ground in front of the wall is torn up by shells
crat=[(rg.uniform(-250,70),rg.uniform(75,200),rg.uniform(1.6,5.5)) for _ in range(190)]+[(rg.uniform(-60,60),rg.uniform(60,270),rg.uniform(2,5)) for _ in range(30)]
mud=np.exp(-(((X+95)/175)**4+((Y-145)/75)**4))
for cx,cy,cr in crat:
    i0,i1=np.searchsorted(ys,[cy-cr*2.4,cy+cr*2.4]);j0,j1=np.searchsorted(xs,[cx-cr*2.4,cx+cr*2.4]);q=np.hypot(X[i0:i1,j0:j1]-cx,Y[i0:i1,j0:j1]-cy)/cr
    Z[i0:i1,j0:j1]+=cr*np.where(q<1,-.42*(1-q*q),.11*np.exp(-((q-1.12)/.3)**2));mud[i0:i1,j0:j1]=np.maximum(mud[i0:i1,j0:j1],np.exp(-(q/1.7)**4))
def H(x,y): 
    v=ndi.map_coordinates(Z,[(np.atleast_1d(np.asarray(y,float))-Y0)/RES,(np.atleast_1d(np.asarray(x,float))-X0)/RES],order=1,mode='nearest');return float(v[0]) if np.isscalar(x) or np.ndim(x)==0 else v
gy,gx=np.gradient(Z,RES);slope=np.hypot(gx,gy)
# roads: main road north, over the river road, camp road
BX=lambda x,y:(x+13*math.sin(y/47)+6*math.sin((x+y)/31),y+9*math.sin(x/39))
ROADS=[[(-150,-80),(-152,60),(-150,225),(-150,430),(-148,560),(-190,640),(-160,760),(-60,802)],[(-320,372),(-150,372),(20,372),(62,372)],[(-240,430),(-60,430)],[(120,372),(170,410),(204,470),(250,590),(250,720),(200,800)],[(-60,802),(-70,900),(-10,952)],[(-210,300),(-90,300)],[(-205,300),(-205,500)],[(-95,300),(-95,500)],[(-210,490),(-90,490)]]
ROADS=[[(BX(*p) if abs(p[0]+150)<100 and 280<p[1]<520 else p) for p in P] for P in [sum([[tuple(np.array(a)+(np.array(b)-np.array(a))*t) for t in np.arange(0,1,max(.12,14/max(14,math.dist(a,b))))] for a,b in zip(P[:-1],P[1:])],[])+[P[-1]] for P in ROADS]]
road=np.zeros_like(Z)
for P in ROADS:
    P=np.array(P,float);t=np.linspace(0,1,40);Q=np.concatenate([p+(q-p)*t[:,None] for p,q in zip(P[:-1],P[1:])]);Q=ndi.gaussian_filter1d(Q,5,axis=0,mode='nearest') if len(P)>3 else Q
    from scipy.spatial import cKDTree
    d,_=cKDTree(np.concatenate([np.linspace(a,b,8,endpoint=False) for a,b in zip(Q[:-1],Q[1:])])).query(np.stack([X.ravel(),Y.ravel()],1),distance_upper_bound=9);d=d.reshape(X.shape);road=np.maximum(road,np.clip((4.2-d+F2(X.ravel(),Y.ravel()).reshape(X.shape)*4)/1.4,0,1))
# fields: a patchwork on the flat land
cs=[];wx=X+F1(X.ravel(),Y.ravel()).reshape(X.shape)*90+Y*.18;wy=Y+F1(Y.ravel()*.9+90,X.ravel()*.9+300).reshape(X.shape)*80
rw=np.floor(wy/46).astype(int);ox=(rw*37%61)/61*84;cw=np.floor((wx+ox)/84).astype(int);fx=((wx+ox)/84-cw)*84;fy=(wy/46-rw)*46;edge=np.minimum(np.minimum(fx,84-fx),np.minimum(fy,46-fy));cid=((rw*131+cw*17+7*rw*cw)%997+997)%997;cs=np.zeros((997,2))
kind=rg.integers(0,5,len(cs));ang=rg.uniform(0,3.14,len(cs));pal=np.array([(.42,.255,.06),(.085,.125,.026),(.105,.058,.032),(.17,.165,.04),(.05,.095,.02)])*1.0
tint=pal[kind]*rg.uniform(.8,1.2,(len(cs),1));C=tint[cid];u=X*np.cos(ang[cid])+Y*np.sin(ang[cid]);per=np.where(kind[cid]==2,2.6,3.4);rows=.5+.5*np.sin(u*2*np.pi/per);amp=np.array([.16,.05,.5,.10,.22])[kind[cid]];C=C*(1-amp*rows)[...,None]
sqx,sqy=BX(-150,428);road=np.maximum(road,np.clip((25-np.hypot(X-sqx,Y-sqy))/2,0,1));town=np.exp(-(((X+150)/82)**6+((Y-395)/118)**6))
farm=(1-ss(.10,.24,slope))*(1-ss(16,30,Z))*ss(17,27,np.abs(X-rx(Y)))*(1-ss(560,620,Y))*(1-town)*(1-np.clip(mud*1.6,0,1))*(1-road)*ss(1.2,2.4,edge)
Z+=farm*np.where(kind[cid]==2,.22,np.where(kind[cid]==0,.12,0))*rows
snow=ss(120,165,Z+F1(X.ravel(),Y.ravel()).reshape(X.shape)*50)*(1-ss(1.0,1.7,slope));rock=ss(.62,1.05,slope+F2(X.ravel(),Y.ravel()).reshape(X.shape)*.5)
def attr(me,n,a):
    q=me.attributes.new(n,'FLOAT_COLOR','POINT');b=np.ones((a[0].size,4),np.float32)
    for i,c in enumerate(a): b[:,i]=c.ravel()
    q.data.foreach_set('color',b.ravel())
G=coll('GROUND');v=np.stack([X,Y,Z],-1).reshape(-1,3).astype(np.float32);I,J=np.meshgrid(np.arange(ny-1),np.arange(nx-1),indexing='ij');i=(I*nx+J).ravel();f=np.stack([i,i+1,i+nx+1,i+nx],1).astype(np.int32)
me=bpy.data.meshes.new('ground');me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.update();me.validate()
attr(me,'fld',[C[...,0],C[...,1],C[...,2]]);attr(me,'mA',[farm,road,np.clip(mud,0,1)]);attr(me,'mB',[rock,snow,town]);obj('ground',me,G)
m=N('groundmat')
def at(n):
    a=m.n('ShaderNodeAttribute',attribute_name=n);s=m.n('ShaderNodeSeparateColor');m.l(a.outputs['Color'],s.inputs[0]);return a.outputs['Color'],s.outputs
fc,_=at('fld');_,a=at('mA');_,b=at('mB');w=m.coord(1);n1=m.noise(w,.045,7,.6);n2=m.noise(w,.6,5,.6)
def T(t,s,k=(1,1,1),sat=1): 
    h=m.n('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;m.l(m.tex(t+'/diff.jpg',m.coord(1/s)),h.inputs['Color']);return m.mix(1,h.outputs[0],k,'MULTIPLY')
gr=m.mix(m.ramp(n1,.38,.62),T('leafy_grass',5,(.62,.68,.40)),T('aerial_grass_rock',22,(.62,.60,.40)));gr=m.mix(m.ramp(n2,.5,.75,0,.5),gr,(.17,.135,.05))
c=m.mix(a[0],gr,m.mix(.35,fc,m.mix(1,fc,T('leafy_grass',4,(2.6,2.6,2.6),.25),'MULTIPLY')))
c=m.mix(a[2],c,m.mix(m.ramp(n1,.42,.6),T('brown_mud_rocks_01',7,(.42,.40,.38),.6),m.mix(m.ramp(n2,.4,.65),T('dry_ground_rocks',9,(.60,.53,.46),.7),T('burned_ground_01',8,(.8,.75,.7)))))
yard=m.mix(m.ramp(n2,.36,.6),gr,T('dry_ground_rocks',6,(.62,.52,.42)));c=m.mix(b[2],c,yard);c=m.mix(a[1],c,m.mix(b[2],m.mix(m.ramp(n2,.4,.6),T('gravel_road',6,(.72,.66,.56),.7),T('dry_ground_rocks',7,(.62,.54,.45),.7)),T('cobblestone_floor_04',3.2,(.62,.60,.57),.6)))
rk=m.mix(m.ramp(n1,.4,.62),T('rock_face_03',26,(.80,.78,.75),.55),T('rock_face',34,(.86,.82,.76),.6));strat=m.noise(m.coord((.012,.012,.17)),1,5,.6);rk=m.mix(m.ramp(strat,.42,.60,0,.55),rk,m.mix(1,rk,(.50,.42,.36),'MULTIPLY'));c=m.mix(b[0],c,rk)
c=m.mix(b[1],c,(.80,.84,.90));hh=m.mix(b[0],m.tex('dry_ground_rocks/disp.jpg',m.coord(1/9),'Non-Color'),m.tex('rock_face_03/disp.jpg',m.coord(1/26),'Non-Color'))
m.set(Base_Color=c,Roughness=m.mix(b[1],(.9,.9,.9),(.55,.55,.55)),Normal=m.bump(hh,1.1,.75));me.materials.append(m.m)
# water
W=N('water');co=W.coord(1);wv=W.math('ADD',W.noise(co,.35,4,.6),W.math('MULTIPLY',W.noise(co,1.7,3,.6),.4));W.set(Base_Color=(.016,.036,.036),Roughness=.08,Normal=W.bump(wv,.35,.55));q=MB();q.v=[];yy=np.linspace(Y0,Y1,160);q.add([p for y in yy for p in ((float(rx(y))-70,y,0),(float(rx(y))+70,y,0))],[(i*2,i*2+1,i*2+3,i*2+2) for i in range(159)]);q.mesh('water',[W.m],G)
# ---------- what stands on it
LIB={}
def lib(f,pick=None,merge=True):
    b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=UN+f+'.glb' if not f.startswith('/') else f);o=[x for x in bpy.data.objects if x not in b];ms=[x for x in o if x.type=='MESH' and (pick is None or pick(x.name))];bpy.context.view_layer.update();out=[]
    for x in ms: x.data=x.data.copy();x.data.transform(x.matrix_world)
    if merge and len(ms)>1:
        for x in ms: x.parent=None;x.matrix_world=Matrix.Identity(4)
        with bpy.context.temp_override(active_object=ms[0],object=ms[0],selected_objects=ms,selected_editable_objects=ms): bpy.ops.object.join()
        ms=ms[:1]
    out=[x.data for x in ms]
    for x in list(o):
        try: bpy.data.objects.remove(x)
        except ReferenceError: pass
    return out
def put(me,x,y,rz=0,s=1,z=None,col=None,rx_=0,ry_=0): o=bpy.data.objects.new(me.name,me);o.location=(x,y,(H(x,y) if z is None else z));o.rotation_euler=(rx_,ry_,rz);o.scale=(s,)*3;col.objects.link(o);return o
near=lambda x:'LOD1' not in x and '_lod' not in x
TREE=coll('TREES');oak=lib('oak_tree',lambda n:'LOD0' in n,False);birch=lib('birch_tree',lambda n:'LOD0' in n,False)
for t in oak+birch: 
    for z_ in t.materials: pass
fir=[]
o=scan('fir_tree_01')
for x in o: x.name=x.name;fir.append(x.data);bpy.data.objects.remove(x)
fir=sorted(fir,key=lambda d:len(d.polygons))[:2]
def off(x,y): return abs(x-float(rx(y)))
def g(a,x,y): return a[int(np.clip((y-Y0)/RES,0,ny-1)),int(np.clip((x-X0)/RES,0,nx-1))]
cnt=0
for k in range(26000):
    x=rnd.uniform(X0+8,X1-8);y=rnd.uniform(Y0+4,Y1-8);z=H(x,y);sl=g(slope,x,y);n=float(F1(x,y)[0])
    if off(x,y)<34 or sl>1.1 or g(road,x,y)>.02 or z>175 or z<3.2 or g(mud,x,y)>.12 or g(town,x,y)>.03 or math.hypot(x-208,y-505)<60 or (abs(y-BRY)<16 and off(x,y)<120) or math.hypot(x-float(rx(TOLY)),y-TOLY)<30 or (abs(x-92)<36 and 650<y<790): continue
    f_=g(farm,x,y);hedge=f_<.4 and z<30 and y<600
    if f_>.35: continue
    if hedge:
        if R()<(.8 if g(edge,x,y)<2.6 and off(x,y)>40 else .16): put(rnd.choice(oak+birch),x,y,R()*6.3,.26+R()*.42,col=TREE);cnt+=1
    elif n>-.09 and R()<(.95 if z>30 else .5)*min(1,(n+.12)*9): put(rnd.choice(fir),x,y,R()*6.3,.65+R()*.7,z=z-.3,col=TREE);cnt+=1
print('trees',cnt)
TOWN=coll('TOWN');hs={k:lib(f'town_house_{k}_lod1')[0] for k in 'abcdef'};placed=[];SQ=BX(-150,430)
def ho(x,y,rz,k=None):
    if R()<.06+.25*(abs(x+150)>75)*(abs(y-395)>70): return
    e_=BX(x+.5,y),BX(x-.5,y);x,y=BX(x,y);rz+=math.atan2(e_[0][1]-e_[1][1],e_[0][0]-e_[1][0])*.6+R()*.12-.06
    if any(math.hypot(x-a,y-b)<9.6 for a,b in placed) or math.hypot(x-SQ[0],y-SQ[1])<25 or math.hypot(x+141,y-403)<13: return
    placed.append((x,y));put(hs[k or rnd.choice('aacdeef')],x,y,rz+(R()-.5)*.08,.97+R()*.08,z=H(x,y)-.25,col=TOWN)
for sx in (-205,-150,-95):
    for y in np.arange(292,506,10.4):
        for s in (-1,1): ho(sx+s*10.2,y+(R()-.5)*1.5,s*math.pi/2)   # fronts look at the street
for sy in (300,372,430,490):
    for x in np.arange(-232,-66,10.6):
        for s in (-1,1):
            if min(abs(x-a) for a in(-205,-150,-95))>11: ho(x,sy+s*10.2,0 if s>0 else math.pi)
put(lib('town_clock_tower_lod1')[0],SQ[0],SQ[1]+4,0,1,col=TOWN);print('houses',len(placed))
for k in range(420):
    x=rnd.uniform(-238,-62);y=rnd.uniform(285,505)
    if g(road,x,y)<.02 and g(town,x,y)>.4 and all(math.hypot(x-a,y-b)>8 for a,b in placed): placed.append((x,y));put(rnd.choice(oak+birch),x,y,R()*6.3,.18+R()*.3,col=TREE)
SW=lib('town_stone_wall_straight')[0];SB_=lib('town_stone_wall_breach')[0];FE=lib('town_fence_post_rail')[0]
# farms and field walls to find
for fx_,fy_ in((-300,250),(-20,520),(200,250),(215,60),(-330,60),(-10,0)):
    for i in range(3): a=R()*6.3;x=fx_+math.cos(i*2.1)*13;y=fy_+math.sin(i*2.1)*13; (off(x,y)>24) and put(hs[rnd.choice('acd')],x,y,a,1,z=H(x,y)-.3,col=TOWN)
    for i in range(12): a=i/12*6.28;x=fx_+math.cos(a)*30;y=fy_+math.sin(a)*30;off(x,y)>22 and put(FE,x,y,a+1.57,1,col=TOWN)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'war.py')).read())
bpy.context.scene.view_settings.view_transform='AgX';bpy.ops.wm.save_as_mainfile(filepath=B+'r/valley.blend',compress=False);print('SAVED',len(bpy.data.objects))
