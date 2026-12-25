# The film-look soldier, step 2: stand him in a T with closed fists, turn shirt and jeans into a belted tunic with a skirt, trousers and wrapped legs, add collar, belt, pouches, strap, bag, hats and rifle.
# sdress.py in.blend out.blend. Figure faces -y, metres.
import bpy,bmesh,sys,math,numpy as np
from mathutils import Vector,Matrix,Quaternion,noise
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);O=bpy.data.objects;sc=bpy.context.scene;rig=O['Human.rig'];vl=bpy.context.view_layer
MESH=[o for o in O if o.type=='MESH']
# ---- pose
rb=rig.data.bones;H={b.name:b.head_local.copy() for b in rb};PM={}
def turn(name,R,at,kids): # rotate a bone and everything below it about a point, in armature space
    M=Matrix.Translation(at)@R.to_4x4()@Matrix.Translation(-at)
    for k in kids: PM[k]=M@PM[k]
for b in rb: PM[b.name]=b.matrix_local.copy()
below=lambda n:[n]+[c.name for c in rb[n].children_recursive]
for s,m in ('_l',1),('_r',-1):
    for a,b in ('upperarm','lowerarm'),('lowerarm','hand'),('hand','middle_01'):
        p,q=PM[a+s].translation.copy(),PM[b+s].translation.copy();turn(a+s,(q-p).rotation_difference(Vector((m,0,0))).to_matrix(),p,below(a+s))
    for f in 'index','middle','ring','pinky':
        for j,amt in ('01',1.15),('02',1.35),('03',.8): k=f'{f}_{j}{s}';turn(k,Matrix.Rotation(m*amt,3,'Y'),PM[k].translation.copy(),below(k))
    for j,amt in ('01',.35),('02',.55),('03',.5): k=f'thumb_{j}{s}';turn(k,Matrix.Rotation(m*amt*.75,3,'Z')@Matrix.Rotation(-m*amt*.25,3,'Y'),PM[k].translation.copy(),below(k))
def depth(b): return 0 if b.parent is None else 1+depth(b.parent)
for b in sorted(rb,key=depth):
    pb=rig.pose.bones[b.name];pb.rotation_mode='QUATERNION';pb.matrix=PM[b.name];vl.update()
REST={k:tuple(M.translation) for k,M in PM.items()}
dg=bpy.context.evaluated_depsgraph_get()
for o in MESH: # bake the pose into the shape
    for m in o.modifiers: m.show_viewport=True
    e=o.evaluated_get(dg);me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);mw=o.matrix_world.copy();o.modifiers.clear();o.shape_key_clear() if o.data.shape_keys else None;o.data=me;o.parent=None;o.matrix_world=Matrix();me.transform(mw)
body,suit,shoes,hair,eyes,brow=[O['Human'+x] for x in ('','.male_casualsuit02','.shoes03','.short02','.high-poly','.eyebrow009')]
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
# ---- materials: painted cloth
def mat(name,rgb,rough=.85,var=.12,scale=60,extra=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.25
    tc=n.nodes.new('ShaderNodeTexCoord');out=None
    def mul(c,sc_,k,det=3,stretch=(1,1,1)):
        t=n.nodes.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=sc_;t.inputs['Detail'].default_value=det;mp=n.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;n.links.new(tc.outputs['Object'],mp.inputs[0]);n.links.new(mp.outputs[0],t.inputs['Vector']);r=n.nodes.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.3;r.inputs['From Max'].default_value=.7;r.inputs['To Min'].default_value=1-k;r.inputs['To Max'].default_value=1+k;n.links.new(t.outputs[0],r.inputs[0]);v=n.nodes.new('ShaderNodeVectorMath');v.operation='SCALE';n.links.new(c,v.inputs[0]);n.links.new(r.outputs[0],v.inputs['Scale']);return v.outputs[0]
    c=n.nodes.new('ShaderNodeRGB');c.outputs[0].default_value=(*rgb,1);o_=mul(c.outputs[0],5,var);o_=mul(o_,scale,var);o_=mul(o_,420,var*1.1,1)
    if name in('coat','trousers'): o_=mul(o_,8,.2,1,(1.7,1.7,.22));o_=mul(o_,20,.09,1,(1.6,1.6,.3)) # soft folds: down the skirt, across the sleeve
    if extra=='wrap': # leg cloths: a slanting seam every 5 cm
        w=n.nodes.new('ShaderNodeTexWave');w.wave_type='BANDS';w.bands_direction='Z';w.wave_profile='SAW';w.inputs['Scale'].default_value=3.2;w.inputs['Distortion'].default_value=.6;mp=n.nodes.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(.25,.2,0);n.links.new(tc.outputs['Object'],mp.inputs[0]);n.links.new(mp.outputs[0],w.inputs['Vector']);r=n.nodes.new('ShaderNodeMapRange');r.inputs['From Max'].default_value=.25;r.inputs['To Min'].default_value=.5;n.links.new(w.outputs[1],r.inputs[0]);v=n.nodes.new('ShaderNodeVectorMath');v.operation='SCALE';n.links.new(o_,v.inputs[0]);n.links.new(r.outputs[0],v.inputs['Scale']);o_=v.outputs[0]
    n.links.new(o_,b.inputs['Base Color']);return m
COAT=mat('coat',(.17,.17,.17));TROU=mat('trousers',(.105,.085,.062));WRAP=mat('wrap',(.21,.165,.105),extra='wrap');LEATH=mat('leather',(.075,.042,.022),.5,.2,18);BAG=mat('canvas',(.27,.21,.13));BRASS=mat('brass',(.55,.36,.12),.35,.05);WOOD=mat('wood',(.115,.058,.027),.5,.25,30);IRON=mat('iron',(.045,.045,.05),.4,.1);FELT=mat('felt',(.105,.105,.105));BEARD=mat('beard',(.075,.043,.024),.9,.3,40);BOOT=mat('boot',(.05,.03,.02),.5,.2,20)
def weights(o): # per vertex: {bone:w}, fingers count for the hand
    g={x.index:x.name for x in o.vertex_groups};R=[]
    for v in o.data.vertices:
        d={}
        for e in v.groups:
            n=g[e.group]
            if n not in REST: continue
            s=n[-2:]
            if n.split('_')[0] in('index','middle','ring','pinky','thumb'): n='hand'+s
            d[n]=d.get(n,0)+e.weight
        t=sum(d.values()) or 1;R.append({k:w/t for k,w in d.items()})
    return R
def setw(o,W):
    o.vertex_groups.clear();G={}
    for i,d in enumerate(W):
        for k,w in d.items():
            if w<.004: continue
            if k not in G: G[k]=o.vertex_groups.new(name=k)
            G[k].add([i],w,'REPLACE')
for o in MESH: setw(o,weights(o))
def new(name,V,F,m,W,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(v) for v in V],[],F);me.materials.append(m);o=O.new(name,me);sc.collection.objects.link(o);setw(o,W);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    b=bmesh.new();b.from_mesh(me);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free();return o
# ---- the tunic and the trousers
uv=suit.data.uv_layers[0].data;b=bmesh.new();b.from_mesh(suit.data);b.faces.ensure_lookup_table();ul=b.loops.layers.uv.active
def isles():
    seen=set();R=[]
    for f in b.faces:
        if f in seen: continue
        st=[f];c={f}
        while st:
            for e in st.pop().edges:
                for h in e.link_faces:
                    if h not in c: c.add(h);st.append(h)
        seen|=c;R.append(c)
    return R
leg=[f for c in isles() if min(v.co.z for f in c for v in f.verts)<.5 for f in c]
for f in b.faces: f.material_index=0
for f in leg: f.material_index=1
dl=b.verts.layers.deform.verify();gi={g.name:g.index for g in suit.vertex_groups}
for n in('pelvis','thigh_l','thigh_r'):
    if n not in gi: gi[n]=suit.vertex_groups.new(name=n).index
legv={v for f in leg for v in f.verts};shirt=[f for f in b.faces if f.material_index==0];sv={v for f in shirt for v in f.verts};zm=min(v.co.z for v in sv if abs(v.co.x)<.25)
hem=[e for e in b.edges if all(v in sv and v.co.z<zm+.03 and abs(v.co.x)<.3 for v in e.verts) and sum(f.material_index==0 for f in e.link_faces)==1];hv={v for e in hem for v in e.verts};print('hem',len(hv),zm,'legs',len(leg),'shirt',len(shirt))
edges=hem;base={v:v.co.copy() for v in hv};prev={v:v for v in hv}
for k in range(1,5):
    r=bmesh.ops.extrude_edge_only(b,edges=edges);nv=[x for x in r['geom'] if isinstance(x,bmesh.types.BMVert)];edges=[x for x in r['geom'] if isinstance(x,bmesh.types.BMEdge) and all(v in nv for v in x.verts)]
    for f in [x for x in r['geom'] if isinstance(x,bmesh.types.BMFace)]: f.material_index=0
    cur={}
    for v in nv:
        h=min(prev,key=lambda q:(prev[q].co-v.co).length_squared);cur[h]=v
    for h,v in cur.items():
        c=base[h];t=k/4;d=Vector((c.x,c.y+.03,0)).normalized();v.co=c+Vector((0,0,-.19*t))+d*(.012+.045*t);s='thigh_l' if c.x>0 else 'thigh_r';mid=min(1,abs(c.x)/.06);v[dl].clear();w_=(.45+.53*t)*mid;v[dl][gi['pelvis']]=1-w_;v[dl][gi[s]]=w_
    prev=cur
BZ=zm+.115 # the belt sits here
for v in b.verts: # drawn in by the belt, loose above it
    if v in legv and v not in sv: continue
    c=v.co
    if abs(c.x)<.27 and c.z<BZ+.45:
        d=Vector((c.x,c.y+.03,0));k=math.exp(-((c.z-BZ)/.035)**2);u=math.exp(-((c.z-BZ-.10)/.07)**2);l=math.exp(-((c.z-BZ+.09)/.07)**2);c+=d.normalized()*(-.012*k+.014*u+.012*l)
for v in legv: # wrapped legs: close round the calf, a little loose at the knee
    c=v.co;s=1 if c.x>0 else -1;n='_l' if s>0 else '_r';kz=H['calf'+n].z;fz=H['foot'+n].z
    if c.z>zm-.2 and v not in sv: # the thigh keeps clear of the skirt
        d=Vector((c.x-s*.095,c.y,0));c-=d*.17*min(1,(c.z-zm+.2)/.06)
    if c.z<kz-.02:
        t=min(1,(kz-.02-c.z)/.07);p=H['calf'+n].lerp(H['foot'+n],min(1,max(0,(kz-c.z)/(kz-fz))));d=Vector((c.x-p.x,c.y-p.y,0));L=d.length;u=(kz-c.z)/(kz-fz);want=.064-.016*max(0,u-.35)/.65+(.026 if d.y>0 else 0)*max(0,min(1,d.y/L))*max(.35,1-abs(u-.3)/.6);c+=d.normalized()*((want-L)*t if L>want else 0)
bmesh.ops.subdivide_edges(b,edges=[e for e in b.edges if e.calc_length()>.035],cuts=1,use_grid_fill=True);bmesh.ops.triangulate(b,faces=[f for f in b.faces if len(f.verts)>4]);b.normal_update()
for v in b.verts: # a few large soft folds
    c=v.co;a=0;ax=abs(c.x)
    if ax>.2 and c.z>1.2: # sleeves: rings that gather at the elbow and the armpit
        e=abs(H['lowerarm_l'].x if 0 else REST['lowerarm_l'][0]);q=.35+.9*math.exp(-((ax-e)/.09)**2)+.5*math.exp(-((ax-.24)/.05)**2);a=.0075*q*noise.noise(Vector((c.x*26,c.y*7,c.z*7)))
    elif c.z>BZ-.25 and v.link_faces and v.link_faces[0].material_index==0: q=math.exp(-((c.z-BZ)/.13)**2);a=(.011*q+.004)*noise.noise(Vector((math.atan2(c.x,-c.y)*5.5,c.z*5,3)))
    elif v.link_faces and v.link_faces[0].material_index==1 and c.z>H['calf_l'].z: a=.009*noise.noise(Vector((c.x*9,c.y*9,c.z*15)))
    c+=v.normal*a
b.to_mesh(suit.data);b.free();me=suit.data;IX=[p.material_index for p in me.polygons];me.materials.clear()
for m in(COAT,TROU,WRAP): me.materials.append(m)
me.polygons.foreach_set('material_index',IX)
kz=H['calf_l'].z
for p in me.polygons:
    p.use_smooth=True
    if p.material_index==1 and p.center.z<kz-.035: p.material_index=2
bv=lambda o:BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get());vl.update();TB=bv(suit)
def at(ang,z,off,c=Vector((0,-.02,0))): # on the tunic, seen from outside: ang 0 = front, + = his left (x+)
    d=Vector((math.sin(ang),-math.cos(ang),0));p=Vector((c.x,c.y,z));h=TB.ray_cast(p+d*.6,-d);r=h[0] if h[0] else p+d*.15;return r+d*off,d
def wz(z): return {'spine_01':1} if z<BZ+.12 else {'spine_02':1} if z<BZ+.25 else {'spine_03':1}
def loop(name,pts,half,thick,m,W,closed=True): # a flat band along points (p, outward, across)
    V=[];F=[];WW=[];n=len(pts)
    for i,(p,d,u) in enumerate(pts):
        for a,t in((-half,-.002),(-half*.92,thick),(half*.92,thick),(half,-.002)): V.append(p+u*a+d*t);WW.append(W[i])
    for i in range(n if closed else n-1):
        j=(i+1)%n
        for q in range(3): F.append((i*4+q,j*4+q,j*4+q+1,i*4+q+1))
    return new(name,V,F,m,WW)
def smooth(P,k=2):
    for _ in range(k): P=[(P[i-1]+P[i]*2+P[(i+1)%len(P)])/4 for i in range(len(P))]
    return P
A=[i/40*2*math.pi for i in range(40)];P=smooth([max((at(a,BZ+z,0)[0] for z in(-.018,0,.018)),key=lambda q:(q-Vector((0,-.02,BZ))).length) for a in A]);P=[Vector((p.x,p.y,BZ)) for p in P]
kit=[loop('belt',[(p,Vector((math.sin(a),-math.cos(a),0)),Vector((0,0,1))) for p,a in zip(P,A)],.024,.007,LEATH,[{'spine_01':.5,'pelvis':.5}]*40)]
def block(name,c,sx,sy,sz,yaw,m,W,bev=.008,tilt=0): # a soft-edged box: width, depth, height
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name=name;o.data.transform(Matrix.Diagonal((sx,sy,sz,1)));q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=2;bpy.ops.object.modifier_apply(modifier='b');o.data.transform(Matrix.Translation(c)@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(tilt,4,'Y'));o.data.materials.append(m);setw(o,[W]*len(o.data.vertices));o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));return o
BW={'spine_01':.5,'pelvis':.5}
for a in(-.95,-.55,.55,.95): p,d=at(a,BZ-.012,.026);kit.append(block('pouch',p,.075,.04,.078,a,LEATH,BW));kit.append(block('flap',p+d*.012+Vector((0,0,.022)),.079,.03,.036,a,LEATH,BW,.006))
p,d=at(0,BZ,.012);kit.append(block('buckle',p,.055,.01,.045,0,BRASS,BW,.004))
p,d=at(1.75,BZ-.13,.05);kit.append(block('bag',p,.24,.075,.21,1.75,BAG,{'pelvis':1},.022));kit.append(block('bagflap',p+d*.012+Vector((0,0,.05)),.245,.07,.13,1.75,BAG,{'pelvis':1},.02))
# the strap from his right shoulder to the bag on his left hip, and up his back
S=[];n=44
for i in range(n):
    t=i/n*2*math.pi;x=.135*math.cos(t+math.pi)*1.0;front=math.sin(t)>0;z=1.30+(-.185*0+ -1)*0
    S.append(t)
nk=Vector((-.10,0,0));pts=[];W=[];C=Vector((.02,-.02,BZ+.24));ax=Vector((-.30,0,.60)).normalized();side=Vector((0,-1,0));up2=ax
for t in S:
    d=(side*math.sin(t)+up2*math.cos(t)).normalized();h=TB.ray_cast(C+d*.8,-d);q=h[0] if h[0] else C+d*.2;pts.append((q,h[1] if h[0] else d));
Q=smooth([p for p,_ in pts],1);across=ax.cross(side)
kit.append(loop('strap',[(q,((q-C)-across*(q-C).dot(across)).normalized(),across) for q in Q],.02,.007,LEATH,[wz(q.z) if q.z<1.42 else {'spine_03':.6,'clavicle_r':.4} for q in Q]))
for i in range(5): z=BZ+.075+i*.072;p,d=at(.0,z,.003);bpy.ops.mesh.primitive_uv_sphere_add(segments=8,ring_count=5,radius=.0095);o=bpy.context.object;o.name='button';o.data.transform(Matrix.Translation(p)@Matrix.Diagonal((1,.55,1,1)));o.data.materials.append(BRASS);setw(o,[wz(z)]*len(o.data.vertices));o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));kit.append(o)
# stand collar
BB=bv(body);nz=max(v.co.z for v in suit.data.vertices if abs(v.co.x)<.08);print('neck',nz)
V=[];F=[];WW=[];n=28
for i in range(n+1):
    a=.10+i/n*(2*math.pi-.2);d=Vector((math.sin(a),-math.cos(a),0));fr=max(0,math.cos(a))
    for j,(dz,r) in enumerate(((-.03,.016),(-.012,.013),(.022,.011),(.03,.007),(.024,.003))):
        z=nz-.022*fr+dz-.012;h=BB.ray_cast(Vector((0,-.035,z))+d*.3,-d);q=h[0] if h[0] and (h[0]-Vector((0,-.035,z))).length<.12 else Vector((0,-.035,z))+d*.075;V.append(q+d*r);WW.append({'neck_01':.6,'spine_03':.4})
for i in range(n):
    for j in range(4): F.append((i*5+j,(i+1)*5+j,(i+1)*5+j+1,i*5+j+1))
kit.append(new('collar',V,F,COAT,WW))
# ---- hats
vs=[v.co for v in body.data.vertices if v.co.z>1.6];top=max(v.z for v in vs);yc=(max(v.y for v in vs if v.z>top-.1)+min(v.y for v in vs if v.z>top-.1))/2;print('head top',top,'middle',yc)
HX,HY,HZ=.083,.104,top-.062
def lathe(name,prof,m,f,n=36,W={'head':1}): # prof: (radius beyond the head, height above the rim); f bends it
    V=[];F=[]
    for r,z in prof:
        for i in range(n): a=i/n*2*math.pi;V.append(f(Vector((math.sin(a)*(HX+r),yc-math.cos(a)*(HY+r),HZ+z)),a,r,z))
    for j in range(len(prof)-1):
        for i in range(n): F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    F.append(tuple(range((len(prof)-1)*n,len(prof)*n)));o=new(name,V,F,m,[W]*len(V));return o
def slouch(p,a,r,z):
    if z<.012 and r>.016: k=(r-.016)/.062;p.z+=.055*k*k*max(0,math.sin(a))**1.5-.012*k*abs(math.cos(a))+.004*math.sin(a*3+1)*k # one side turned up
    if z>.08: p.z-=.013*math.exp(-(p.x/.03)**2)*min(1,(z-.08)/.02) # the crease in the crown
    if z>.04: p+=Vector((0,-.012 if math.cos(a)>.4 else 0,0))*-min(1,(z-.04)/.05)*1.0
    p.z+=-.10*(p.y-yc)*0;return p+Vector((0,0,.0025*noise.noise(p*30)))
sl=[lathe('slouch',[(.004,-.004),(.014,.0),(.045,-.001),(.076,-.003),(.078,.002),(.046,.005),(.018,.007),(.012,.012),(.010,.05),(.004,.088),(-.008,.104),(-.03,.110),(-.06,.108)],FELT,slouch),lathe('band',[(.013,.011),(.0155,.014),(.0145,.036),(.011,.039)],LEATH,lambda p,a,r,z:p)]
def capf(p,a,r,z):
    if z>.045: p.z+=.022*max(0,math.cos(a))-.012*max(0,-math.cos(a));p.z+=.004*noise.noise(p*22)
    return p
cp=[lathe('cap',[(.004,-.012),(.010,-.012),(.0105,.028),(.016,.034),(.034,.058),(.036,.066),(.02,.078),(-.02,.082),(-.06,.082)],FELT,capf),lathe('capband',[(.011,-.010),(.0135,-.007),(.0135,.022),(.011,.025)],LEATH,lambda p,a,r,z:p)]
V=[];F=[];n=14
for i in range(n+1): # the peak
    a=-1.05+i/n*2.1
    for r,z in((.009,-.006),(.045*math.cos(a*1.3)+.012,-.026),(.043*math.cos(a*1.3)+.012,-.030),(.007,-.012)): V.append(Vector((math.sin(a)*(HX+r),yc-math.cos(a)*(HY+r),HZ+z)))
for i in range(n):
    for j in range(3): F.append((i*4+j,(i+1)*4+j,(i+1)*4+j+1,i*4+j+1))
cp.append(new('peak',V,F,LEATH,[{'head':1}]*len(V)))
face=[] # a moustache and a beard, each worn by some of the men: grown from the skin of his own face
def grow(name,inside,thick):
    P=[v.co for v in body.data.vertices];F=[[*p.vertices] for p in body.data.polygons if inside(p.center) and p.normal.y<.5];use=sorted({i for f in F for i in f});at={i:k for k,i in enumerate(use)};E={}
    for f in F:
        for a,c in zip(f,f[1:]+f[:1]): k=(min(a,c),max(a,c));E[k]=E.get(k,0)+1
    rim={i for k,n in E.items() if n==1 for i in k};V=[P[i]+body.data.vertices[i].normal*((.0008 if i in rim else thick)+(0 if i in rim else .004*noise.noise(P[i]*90))) for i in use];o=new(name,V,[[at[i] for i in f] for f in F],BEARD,[{'head':1}]*len(V));print(name,len(F));return o
tash=grow('tash',lambda c:abs(c.x)<.034 and 1.6145-.25*max(0,abs(c.x)-.015)<c.z<1.631-.3*max(0,abs(c.x)-.012) and c.y<-.12,.0065)
beard=grow('beard',lambda c:1.553<c.z<1.602+1.5*max(0,abs(c.x)-.034) and c.z<1.665 and -.2<c.y<-.045,.011)
b=bmesh.new();b.from_mesh(hair.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z>HZ+.004 or v.co.y<yc-.045],context='VERTS');b.to_mesh(hair.data);b.free()
for v in hair.data.vertices: # what is left lies close under the hat
    d=Vector((v.co.x/HX,(v.co.y-yc)/HY,0));L=d.length
    if v.co.z>HZ-.02 and L>1.03: v.co.x*=1.03/L;v.co.y=yc+(v.co.y-yc)*1.03/L
b=bmesh.new();b.from_mesh(body.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z>HZ+.03],context='VERTS');b.to_mesh(body.data);b.free()
b=bmesh.new();b.from_mesh(body.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<1.3],context='VERTS');b.to_mesh(body.data);b.free() # nothing of him under his clothes
b=bmesh.new();b.from_mesh(shoes.data);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z>.125],context='VERTS');b.to_mesh(shoes.data);b.free();shoes.data.materials.clear();shoes.data.materials.append(BOOT);shoes.data.polygons.foreach_set('material_index',[0]*len(shoes.data.polygons))
# ---- the rifle, along its own bone: z ahead (muzzle at .86), y up
def tube(name,secs,m,n=8): # secs: z, y, half width, half height
    V=[];F=[]
    for z,y,w,h in secs:
        for i in range(n): a=(i+.5)/n*2*math.pi;q=.72;V.append(Vector((math.copysign(abs(math.cos(a))**q,math.cos(a))*w,y+math.copysign(abs(math.sin(a))**q,math.sin(a))*h,z)))
    for j in range(len(secs)-1):
        for i in range(n): F.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    F+= [tuple(range(n)),tuple(range((len(secs)-1)*n,len(secs)*n))];return new(name,V,F,m,[{'rifle':1}]*len(V))
gun=[tube('stock',[(-.40,-.062,.019,.055),(-.395,-.062,.021,.058),(-.25,-.045,.02,.043),(-.14,-.022,.017,.026),(-.07,-.012,.018,.024),(.0,-.004,.022,.028),(.16,-.004,.021,.026),(.42,.0,.017,.02),(.62,.004,.014,.015),(.635,.004,.011,.012)],WOOD),tube('barrel',[(.0,.022,.0125,.0125),(.3,.02,.0105,.0105),(.86,.018,.008,.008)],IRON),tube('bolt',[(-.10,.022,.012,.013),(.06,.024,.014,.015)],IRON),tube('butt',[(-.406,-.062,.021,.058),(-.398,-.062,.0215,.0585)],IRON),tube('mag',[(-.0,-.045,.012,.022),(.09,-.045,.012,.026)],IRON)]
for z in .30,.56: gun.append(tube('ring',[(z,.006,.0185,.024),(z+.018,.006,.018,.0235)],IRON))
gun.append(tube('sight',[(.845,.03,.002,.007),(.852,.03,.002,.007)],IRON));o=tube('handle',[(-.03,0,.006,.006),(.03,0,.006,.006)],IRON);o.data.transform(Matrix.Translation((.036,.008,-.06))@Matrix.Rotation(math.radians(80),4,'Y'));gun.append(o)
for m in shoes.data.materials: pass
print('REST',{k:tuple(round(x,3) for x in v) for k,v in REST.items() if k in('hand_l','upperarm_l','thigh_l','head')})
def join(l,name):
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in l];vl.objects.active=l[0]
    if len(l)>1: bpy.ops.object.join()
    l[0].name=name;return l[0]
join(kit,'kit');join(sl,'slouch');join(cp,'cap');join(gun,'rifle')
sc['REST']=str(REST);bpy.data.objects.remove(rig);bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
