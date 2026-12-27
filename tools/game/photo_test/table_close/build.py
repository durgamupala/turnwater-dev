# build.py OUTDIR spp : the table laid again with scanned things and a fallen cloth, its light worked out, written for the page
import bpy,sys,json,os,math,mathutils,numpy as np,time,bmesh
OUT,spp=sys.argv[1],int(sys.argv[2]); os.makedirs(OUT,exist_ok=True); W='/tmp/w11/'; X10='/tmp/w10/'; rng=np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; V3=mathutils.Vector; MX=mathutils.Matrix
B=lambda p:np.stack([p[...,0],-p[...,2],p[...,1]],-1)
def take(f,names=None):
    was=set(S.objects); bpy.ops.import_scene.gltf(filepath=f); new=[o for o in S.objects if o not in was]; bpy.context.view_layer.update(); r={}
    for o in new:
        if o.type=='MESH': w=o.matrix_world.copy(); o.parent=None; o.matrix_world=w; o.data=o.data.copy(); o.data.transform(w); o.matrix_world=MX(); r[o.name]=o
    for o in new:
        if o.type!='MESH' or (names and not any(o.name.startswith(n) for n in names)): bpy.data.objects.remove(o)
    return {k:v for k,v in r.items() if not names or any(k.startswith(n) for n in names)}
def co(o): a=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3)
def put(o,a): o.data.vertices.foreach_set('co',a.astype('f4').ravel()); o.data.update()
def dup(o): q=o.copy(); q.data=o.data.copy(); S.collection.objects.link(q); return q
def centre(o,size=None,ax=0):   # standing on zero, centred, as large as asked
    a=co(o); lo,hi=a.min(0),a.max(0); a=a-np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]); 
    if size: a*=size/(hi-lo)[ax]
    put(o,a); return o
# ---- the cloth: fell by itself, was folded in a drawer
wi=json.load(open('/tmp/w9/k/info.json')); HO=np.array(wi['home'])-np.array(wi['pos']); q=np.load('/tmp/w9/cloth.npy'); nx,ny=224,154; G=np.stack([q[:,0]-HO[0],q[:,1]+HO[2],q[:,2]-HO[1]],-1).reshape(ny,nx,3); W_,D_=2.24,1.54
gx,gy=np.meshgrid(np.linspace(-W_/2,W_/2,nx),np.linspace(-D_/2,D_/2,ny))
def ridge(sc,seed,n=9):
    r=np.random.default_rng(seed); v=0
    for _ in range(n): a=r.uniform(0,math.pi); v=v+np.sin((gx*math.cos(a)+gy*math.sin(a))*sc*r.uniform(.6,1.5)+r.uniform(0,6)+1.6*np.sin((gx*math.sin(a)-gy*math.cos(a))*sc*.5+r.uniform(0,6)))
    return np.exp(-(v/n/.09)**2)
rd=.0034*ridge(9,1)+.0020*ridge(19,2)+.0008*ridge(40,5); rd-=rd.mean(); nn=np.cross(np.gradient(G,axis=1),np.gradient(G,axis=0)); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-9; nn*=np.sign(nn[ny//2,nx//2,2]); low=G[...,2:3]<.735
G=G+nn*rd[...,None]*np.where(low,1.5,.8)
for a,v0 in ((gx,-.56),(gx,0),(gx,.56),(gy,.0),(gy,.385)): d=a-v0; G[...,2]+=(.0034*np.exp(-(d/.006)**2)-.0011*np.exp(-(d/.03)**2))*(~low[...,0])
print('cloth top',round(float(np.median(G[~low[...,0]][:,2])),4),'hem',round(float(G[...,2].min()),3),'x',G[...,0].min(),G[...,0].max(),'y',G[...,1].min(),G[...,1].max())
top=~low[...,0]
def seat(x,z,r,lift=0):   # what stands presses the cloth flat under it
    d=np.hypot(G[...,0]-x,G[...,1]+z); k=(d<r)&top; h=float(np.percentile(G[...,2][k],80)); s=np.clip((d-r)/.025,0,1); G[...,2]=np.where(top&(d<r+.025),np.where(d<r,np.minimum(G[...,2],h-.0004),G[...,2]*s+np.minimum(G[...,2],h-.0004)*(1-s)),G[...,2]); return h+lift
T=[]   # things
def lay(o,x,z,r,turn=0,h=None):
    h=seat(x,z,r) if h is None else h; o.data.transform(MX.Translation((x,-z,h))@MX.Rotation(turn,4,'Z')); T.append(o); return h
tea=take(W+'ph/tea_set_01/tea_set_01.gltf')
for n,o in tea.items(): a=co(o); print(n,(a.max(0)-a.min(0)).round(3))
tn=lambda s:next(o for n,o in tea.items() if s in n)
pl=centre(tn('plate_large_circular'),.262); sm=centre(tn('saucer_circular'),.150); cu=centre(tn('cup_small_01')); ld=tea.pop('tea_set_01_teapot_01_lid'); pot=tea['tea_set_01_teapot_01']; bpy.ops.object.select_all(action='DESELECT'); ld.select_set(True); pot.select_set(True); bpy.context.view_layer.objects.active=pot; bpy.ops.object.join(); centre(pot)
for x,z,k,t in ((-1.75,.70,1,.3),(-2.65,.70,1,1.9),(-1.70,1.21,.88,4),(-2.74,1.19,.88,2.6)):
    o=dup(pl); put(o,co(o)*k); lay(o,x,z,.09*k,t)
for x,z,t in ((-1.965,1.03,.6),(-2.545,.985,2.5)):
    s=dup(sm); h=lay(s,x,z,.05,t); c=dup(cu); a=co(c); put(c,a*(.082/(a[:,0].max()-a[:,0].min()))); lay(c,x,z,0,t+1,h+.0065)
a=co(pot); put(pot,a*(.225/np.ptp(a[:,0]))); lay(pot,-2.19,1.075,.05,-.5)
for o in tea.values():
    if o not in T: bpy.data.objects.remove(o)
cr=centre(take(W+'ph/ceramic_vase_02/ceramic_vase_02.gltf').popitem()[1],.135); a=co(cr); vh=a[:,2].max(); vr=np.hypot(a[:,0],a[:,1])[a[:,2]>vh*.97].min(); hv=lay(cr,-2.03,1.285,.04,1); print('crock',vh,vr)
bd=centre(take(W+'ph/wooden_cutting_board/wooden_cutting_board.gltf').popitem()[1]); a=co(bd); put(bd,a*np.array([.95,.95,.55])); hb=lay(bd,-2.2,.755,.13,-.13); bt=hb+float(np.percentile(co(bd)[:,2]-hb,70)); print('board top',bt-hb)
# ---- loaf, cut
lf=centre(take(W+'breads.glb',['long_near']).popitem()[1]); a=co(lf); e=a.max(0)-a.min(0); print('loaf',e)
if e[1]>e[0]: a=a[:,[1,0,2]]*np.array([1,-1,1]); put(lf,a)
a=co(lf); a*=.27/np.ptp(a[:,0]); put(lf,a)
def cut(o,x0,x1):
    bm=bmesh.new(); bm.from_mesh(o.data); uv=bm.loops.layers.uv.active; bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    for x,n in ((x0,-1),(x1,1)):
        if x is None: continue
        r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(x,0,0),plane_no=(n,0,0),clear_outer=True); ed=[g for g in r['geom_cut'] if isinstance(g,bmesh.types.BMEdge)]
        vs=list({v for g in ed for v in g.verts}); cy=sum(v.co.y for v in vs)/len(vs); cz=sum(v.co.z for v in vs)/len(vs); vs.sort(key=lambda v:math.atan2(v.co.z-cz,v.co.y-cy)); vs=[bm.verts.new(v.co) for v in vs]; mv=bm.verts.new((x,cy,cz)); F=[bm.faces.new((vs[i],vs[(i+1)%len(vs)],mv) if n>0 else (vs[(i+1)%len(vs)],vs[i],mv)) for i in range(len(vs))]; print('cut',len(vs))
        for g in F:
            g.material_index=1; g.smooth=False
            for l in g.loops: c=l.vert.co; l[uv].uv=(.5+c.y/.17,.12+c.z/.17)
    m=bpy.data.meshes.new('l'); bm.to_mesh(m); bm.free(); p=bpy.data.objects.new('l',m); S.collection.objects.link(p); return p
def mat(n,f,g=1,tile=False):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f); u=t.nodes.new('ShaderNodeUVMap'); u.uv_map='a'; t.links.new(u.outputs[0],i.inputs[0]); t.links.new(i.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; return m
br=mat('bread',W+'breads_col.png'); cb=mat('crumb',W+'crumb.png')
edge=.045; L_=[cut(lf,None,edge),cut(lf,edge+.001,edge+.012),cut(lf,edge+.014,edge+.026)]
L_[0].data.transform(MX.Translation((-.045,0,0)))
for k,(o,x,y,t) in enumerate(((L_[1],.150,-.018,.35),(L_[2],.176,.020,.9))):   # slices lie flat, the second half over the first
    a=co(o); xm=a[:,0].min(); a=np.stack([a[:,2].mean()-a[:,2],a[:,1],a[:,0]-xm],-1); a=np.stack([a[:,1],a[:,0],a[:,2]],-1) if False else a; put(o,a); o.data.transform(MX.Translation((x,y,.0003 if k==0 else .0065))@MX.Rotation(t,4,'Z')@(MX.Rotation(-.12,4,'Y') if k else MX()))
for o in L_: o.data.materials.append(br); o.data.materials.append(cb); lay(o,-2.2,.755,0,-.13,bt)
bpy.data.objects.remove(lf)
# ---- bowl with pears
pr=[(0,0.004),(.040,.004),(.042,0),(.047,0),(.049,.006),(.085,.026),(.112,.052),(.121,.066),(.1225,.0695),(.1215,.0715),(.119,.071),(.110,.056),(.083,.032),(.045,.013),(0,.011)]
pc=[]; 
for i in range(len(pr)-1):
    for t in np.linspace(0,1,4,endpoint=False): pc.append((pr[i][0]+(pr[i+1][0]-pr[i][0])*t,pr[i][1]+(pr[i+1][1]-pr[i][1])*t))
pc.append(pr[-1]); pc=np.array(pc); 
for _ in range(2): pc[1:-1]=pc[1:-1]*.5+(pc[:-2]+pc[2:])*.25
ns=72; an=np.linspace(0,2*np.pi,ns+1); R_=np.array(pc)[:,None,:]; w=1+.006*np.sin(2*an+1)+.003*np.sin(5*an); VV=np.stack([R_[...,0]*np.cos(an)*w,R_[...,0]*np.sin(an)*w,np.broadcast_to(R_[...,1],(len(pc),ns+1))],-1).reshape(-1,3); I_=np.arange(len(pc)*(ns+1)).reshape(len(pc),ns+1); F=np.stack([I_[:-1,:-1],I_[:-1,1:],I_[1:,1:],I_[1:,:-1]],-1).reshape(-1,4)
m=bpy.data.meshes.new('bowl'); m.from_pydata(VV.tolist(),[],F.tolist()); u=m.uv_layers.new(name='a'); lv=np.empty(len(m.loops),int); m.loops.foreach_get('vertex_index',lv); s_=np.r_[0,np.cumsum(np.hypot(*np.diff(pc,axis=0).T))]; u.data.foreach_set('uv',np.c_[(np.tile(an,len(pc))/(2*np.pi))[lv],(np.repeat(s_/s_[-1],ns+1))[lv]].astype('f4').ravel())
from PIL import Image,ImageFilter
n0=lambda s,w=1024,h=512:np.asarray(Image.fromarray((rng.random((h//s,w//s))*255).astype('u1')).resize((w,h),3),'f4')/255
v=np.linspace(0,1,512)[::-1,None]; gl=.55*n0(64)+.3*n0(16)+.15*n0(4); c=np.array([.70,.66,.56])[None,None]*(.86+.22*gl[...,None]); sp=(n0(3)>.86)*.55; c=c*(1-.6*sp[...,None])+np.array([.28,.17,.09])*.6*sp[...,None]; s1=s_[(np.abs(np.array(pc)[:,1]-.0705)).argmin()]/s_[-1]; k=np.exp(-((v-s1+.006*(gl-.5))/.018)**2)[...,None]; c=c*(1-k)+np.array([.36,.20,.10])*k; Image.fromarray((np.clip(c,0,1)*255).astype('u1')).save(OUT+'/bowl.png')
bo=bpy.data.objects.new('bowl',m); S.collection.objects.link(bo); m.materials.append(mat('bowl',OUT+'/bowl.png')); hw=lay(bo,-2.42,1.205,.05); 
pe=list(take(W+'ph/food_pears_asian_01/food_pears_asian_01.gltf').values()); 
P0=[]; 
for o in pe: a=co(o); P0.append((o,(a.max(0)+a.min(0))/2))
# drop them in: real bodies
bpy.ops.rigidbody.world_add(); S.rigidbody_world.point_cache.frame_end=140
def body(o,k,shape,**kw):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.rigidbody.object_add(type=k); o.rigid_body.collision_shape=shape; o.rigid_body.use_margin=True; o.rigid_body.collision_margin=.0004; o.rigid_body.friction=.7; o.rigid_body.angular_damping=.6
bs=dup(bo); sc=8; bs.data.transform(MX.Translation((2.42*1,1.205,-hw))); bs.data.transform(MX.Scale(sc,4)); body(bs,'PASSIVE','MESH'); bs.rigid_body.collision_margin=.002
fr=[]
for i in range(5):
    o,c0=P0[i]; o.data.transform(MX.Scale(sc*1.32,4)@MX.Translation(-V3(c0))); o.location=((.05*math.cos(i*1.57+.4),.05*math.sin(i*1.57+.4),.11) if i<4 else (0.005,0,.22)); o.location*=sc; o.rotation_euler=rng.uniform(-.7,.7,3).tolist(); body(o,'ACTIVE','CONVEX_HULL'); fr.append(o)
for f in range(1,141): S.frame_set(f)
dg=bpy.context.evaluated_depsgraph_get(); ws=[o.evaluated_get(dg).matrix_world.copy() for o in fr]; bpy.ops.object.select_all(action='DESELECT'); 
for o,w in zip(fr,ws):
    bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.rigidbody.object_remove(); o.select_set(False); o.matrix_world=MX(); o.data.transform(MX.Scale(1/sc,4)@w); a=co(o); print('pear',a.mean(0).round(3)); o.data.transform(MX.Translation((-2.42,-1.205,hw))); T.append(o)
bpy.data.objects.remove(bs)
# ---- flowers
FL=[]; zs=hv+vh
def stem(o,k,tilt,az,turn,sink):
    q=dup(o); a=co(q); lo=a[:,2].min(); base=a[a[:,2]<lo+.02].mean(0); q.data.transform(MX.Translation((-2.03+.35*vr*math.cos(az),-1.285+.35*vr*math.sin(az),zs-sink))@MX.Rotation(tilt,4,V3((-math.sin(az),math.cos(az),0)))@MX.Rotation(turn,4,'Z')@MX.Scale(k,4)@MX.Translation((-base[0],-base[1],-lo))); 
    a=co(q); d=np.hypot(a[:,0]+2.03,a[:,1]+1.285); bad=((a[:,2]<zs+.004)&(d>vr*.92)); bm=bmesh.new(); bm.from_mesh(q.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.where(bad)[0]],context='VERTS'); bm.to_mesh(q.data); bm.free(); FL.append(q)
pw=take(W+'ph/periwinkle_plant/periwinkle_plant.gltf'); ur=take(W+'ph/flower_ursinia/flower_ursinia.gltf'); pn=lambda D,s:next(o for n,o in D.items() if s in n)
stem(pn(pw,'_04_'),.95,.10,.5,0,.05); stem(pn(pw,'_03_'),.95,.34,2.5,2,.06); stem(pn(pw,'_06_'),1.05,.42,4.2,1,.06); stem(pn(pw,'_05_'),1.1,.45,5.8,3,.05); stem(pn(pw,'_04_'),.8,.5,3.4,4,.05)
for k,(n,s,t,a,r) in enumerate((('_b_',1.1,.2,1.2,0),('_c_',1.1,.35,5.0,1),('_c_',1.0,.4,3.0,3),('_b_',.95,.4,0,2))): stem(pn(ur,n),s,t,a,r,.022)
for D in (pw,ur):
    for o in D.values(): bpy.data.objects.remove(o)
# ---- crumbs
bm=bmesh.new()
for _ in range(70):
    r=rng.uniform(.0006,.0022)*(1 if rng.random()<.8 else 1.6); a=rng.normal(0,1); x,y=(rng.normal(.13,.05),rng.normal(0,.05)); c=MX.Rotation(-.13,4,'Z')@V3((x,y,0)); on=abs(x)<.2 and abs(y)<.10; X_,Y_=-2.2+c.x,-.755+c.y; z=bt if on else float(G[...,2].ravel()[np.argmin((G[...,0]-X_)**2+(G[...,1]-Y_)**2)])
    if not on and abs(x)<.235 and abs(y)<.13: continue
    bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r,matrix=MX.Translation((X_,Y_,z+r*.6))@MX.Rotation(rng.uniform(0,3),4,'X')@MX.Diagonal((1,rng.uniform(.6,1.4),.7,1)))
m=bpy.data.meshes.new('cr'); bm.to_mesh(m); bm.free(); u=m.uv_layers.new(name='a'); u.data.foreach_set('uv',np.tile(np.array([.12,.15],'f4')+0,len(m.loops)) if False else (rng.random((len(m.polygons),1,2)).repeat(3,1)*.02+np.array([.04,.45])).astype('f4').ravel()); co_=bpy.data.objects.new('cr',m); S.collection.objects.link(co_); m.materials.append(cb); T.append(co_)
# ---- cloth mesh
ii=np.arange(nx*ny).reshape(ny,nx); F=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1).reshape(-1,4); m=bpy.data.meshes.new('cloth'); m.from_pydata(G.reshape(-1,3).tolist(),[],F.tolist()); lv=np.empty(len(m.loops),int); m.loops.foreach_get('vertex_index',lv); u=m.uv_layers.new(name='a'); u.data.foreach_set('uv',np.c_[gx.ravel()[lv]/.62,gy.ravel()[lv]/.62].astype('f4').ravel()); u=m.uv_layers.new(name='L'); u.data.foreach_set('uv',np.c_[(gx.ravel()[lv]/W_+.5)*.996+.002,(gy.ravel()[lv]/D_+.5)*.996+.002].astype('f4').ravel()); cl=bpy.data.objects.new('cloth',m); S.collection.objects.link(cl); m.materials.append(mat('gingham','/tmp/w9/ph/gingham_check_d.jpg'))
# ---- one name for the picture places, join by kind
def names(o):
    uv=[]
    for u in o.data.uv_layers: z=np.empty(len(o.data.loops)*2,'f4'); u.data.foreach_get('uv',z); uv.append(z)
    z=uv[0]
    while len(o.data.uv_layers): o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='a').data.foreach_set('uv',z); return
    while len(o.data.uv_layers)>1: o.data.uv_layers.remove(o.data.uv_layers[len(o.data.uv_layers)-1])
    if o.data.uv_layers: o.data.uv_layers[0].name='a'
    for a in [a for a in o.data.attributes if a.name.startswith('Color') or a.name=='custom_normal']:
        try: o.data.attributes.remove(a)
        except Exception: pass
for o in T+FL: names(o)
def join(L):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.join(); return bpy.context.object
th=join(T); fl=join(FL)
for o in (th,fl,cl): o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool))
bpy.ops.object.select_all(action='DESELECT'); th.select_set(True); bpy.context.view_layer.objects.active=th; th.data.uv_layers.new(name='L'); th.data.uv_layers.active=th.data.uv_layers['L']; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.2,island_margin=.0015,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
for o in (th,fl): print(o.name,len(o.data.polygons),[s.material.name for s in o.material_slots])
# ---- the room round it
J=json.load(open(X10+'meta.json')); P=np.fromfile(X10+'P.bin','<f4').reshape(-1,3); I=np.fromfile(X10+'I.bin','<u4'); GONE={554,555,552,702,705,706,707,708,445}; vo=io=0; O=[]
for m in J['meta']:
    t=P[vo:vo+m['nv']][I[io:io+m['ni']].reshape(-1,3)]; vo+=m['nv']; io+=m['ni']
    if m['i'] in GONE or m['name'] in ('shade','home'): continue
    if m['i'] in (703,704): c_=t.mean(1); t=t[~((c_[:,0]>-3.05)&(c_[:,0]<-1.35)&(c_[:,1]>.748)&(c_[:,1]<1.35)&(c_[:,2]>.45)&(c_[:,2]<1.45))]
    if m['i']==415: c_=t.mean(1); t=t[~((c_[:,0]>-5.9)&(c_[:,0]<5.8)&(abs(c_[:,2])<4.2)&(c_[:,1]<2.75)&(c_[:,1]>.02))&~((t[:,:,0].min(1)>-5.75)&(t[:,:,0].max(1)<-5.3)&(t[:,:,2].min(1)>-2.9)&(t[:,:,2].max(1)<-1.7))]
    O.append(t)
R=np.concatenate(O); src=open(X10+'bake.py').read(); K=wi; cube=[]
for k in range(6):
    i=bpy.data.images.load(f'/tmp/w9/k/c{k}_0.png'); i.colorspace_settings.name='Non-Color'; b=np.empty(256*256*4,'f4'); i.pixels.foreach_get(b); mm=np.array(K['cube'][k]).reshape(4,4).T; cube.append((b.reshape(256,256,4)[...,:3]**2,mm[:3,0],mm[:3,1],-mm[:3,2]))
exec(src[src.index('def colour'):src.index('def obj')]); exec(src[src.index('def obj'):src.index('rows=')]); room=obj('room',R,None,colour(R.mean(1)))
M=bpy.data.materials.new('m'); M.use_nodes=True; n=M.node_tree; n.nodes.clear(); d=n.nodes.new('ShaderNodeBsdfDiffuse'); at=n.nodes.new('ShaderNodeAttribute'); at.attribute_name='c'; n.links.new(at.outputs['Color'],d.inputs[0]); o_=n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(d.outputs[0],o_.inputs[0]); room.data.materials.append(M)
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,-.55)); gr=bpy.context.object; G_=bpy.data.materials.new('g'); G_.use_nodes=True; G_.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.2,.19,.15,1); gr.data.materials.append(G_)
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; g=w.node_tree; bg=g.nodes['Background']; mood='morning'; exec(src[src.index('def sun'):src.index('c=S.cycles')])
for px,py,pz,nx_,nz_,w2,h2 in ((-2.2,1.72,4.2,0,-1,.9,.55),(-3.75,1.55,-4.2,0,1,.75,.7),(-5.7,1.62,1.35,1,0,.7,.63),(.45,1.66,-4.2,0,1,.78,.71)):
    l=bpy.data.lights.new('po','AREA'); l.shape='RECTANGLE'; l.size=2*w2+.1; l.size_y=2*h2+.1; l.cycles.is_portal=True; po=bpy.data.objects.new('po',l); S.collection.objects.link(po); po.location=(px+nx_*.03,-(pz+nz_*.03),py); po.rotation_euler=V3((nx_,-nz_,0)).to_track_quat('-Z','Y').to_euler()
c=S.cycles; S.render.engine='CYCLES'; c.samples=spp; c.max_bounces=5; c.diffuse_bounces=4; c.sample_clamp_indirect=1.2; c.transparent_max_bounces=16; c.use_adaptive_sampling=False
# cut-out petals: black in the photograph is nothing
for s in fl.material_slots:
    t=s.material.node_tree; b=t.nodes['Principled BSDF']; im=next(n for n in t.nodes if n.type=='TEX_IMAGE' and 'diff' in n.image.name); sx=t.nodes.new('ShaderNodeSeparateColor'); t.links.new(im.outputs[0],sx.inputs[0]); mx=t.nodes.new('ShaderNodeMath'); mx.operation='MAXIMUM'; t.links.new(sx.outputs[0],mx.inputs[0]); t.links.new(sx.outputs[1],mx.inputs[1]); gt=t.nodes.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=.012; t.links.new(mx.outputs[0],gt.inputs[0]); t.links.new(gt.outputs[0],b.inputs['Alpha'])
if spp==1: bpy.ops.wm.save_as_mainfile(filepath=OUT+'/s.blend'); 
def bake(o,W,H,f):
    if os.path.exists(f'{OUT}/{f}.npy'): return
    im=bpy.data.images.new('L'+o.name,W,H,float_buffer=True); im.colorspace_settings.name='Non-Color'; o.data.uv_layers.active=o.data.uv_layers['L']; 
    for s in o.material_slots: t=s.material.node_tree; ti=t.nodes.new('ShaderNodeTexImage'); ti.image=im; t.nodes.active=ti; ti.select=True
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; b=S.render.bake; b.use_pass_direct=b.use_pass_indirect=True; b.use_pass_color=False; b.margin=6; b.margin_type='EXTEND'; b.target='IMAGE_TEXTURES'; bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'}); q=np.empty(W*H*4,'f4'); im.pixels.foreach_get(q); q=q.reshape(H,W,4); np.save(f'{OUT}/{f}_k.npy',q[...,3]>0); q=q[...,:3]; np.save(f'{OUT}/{f}.npy',q)
    im.pixels.foreach_set(np.zeros(W*H*4,'f4')) if 0 else None; print('BAKED',f,q.mean((0,1)),q.max())
t0=time.time(); c.samples=max(1,spp//3); bake(cl,2048,1408,'cloth'); c.samples=spp; bake(th,2048,2048,'things')

# the light among the flowers: a ball hung in their place, read by direction
fl.hide_render=True; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=.03,location=(-2.03,-1.285,zs+.14)); ba=bpy.context.object; ba.data.polygons.foreach_set('use_smooth',np.ones(len(ba.data.polygons),bool)); wm=bpy.data.materials.new('w'); wm.use_nodes=True; ba.data.materials.append(wm); at_=ba.data.color_attributes.new('Lv','FLOAT_COLOR','POINT'); ba.data.attributes.active_color=at_
bpy.ops.object.select_all(action='DESELECT'); ba.select_set(True); bpy.context.view_layer.objects.active=ba; S.render.bake.target='VERTEX_COLORS'; c.samples=128; bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'})
bl=np.empty(len(ba.data.vertices)*4,'f4'); ba.data.attributes['Lv'].data.foreach_get('color',bl); bl=bl.reshape(-1,4)[:,:3]; bn=co(ba); bn/=np.linalg.norm(bn,axis=1)[:,None]
def sh(n): x,y,z=n.T; return np.stack([np.ones_like(x),x,y,z,x*y,y*z,3*z*z-1,x*z,x*x-y*y],1)
bl=np.minimum(bl,np.percentile(bl,98,axis=0)); SH=np.linalg.lstsq(sh(bn),bl,rcond=None)[0]; print('ball light',bl.mean(0),bl.min(0),bl.max(0)); bpy.data.objects.remove(ba); print('time',round(time.time()-t0))
# ---- write
parts=[]; bin_=b''
for o in (cl,th,fl):
    me=o.data; me.calc_loop_triangles(); nl=len(me.loop_triangles); lp=np.empty(nl*3,int); me.loop_triangles.foreach_get('loops',lp); mi=np.empty(nl,int); me.loop_triangles.foreach_get('material_index',mi); lv=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); cn=np.empty(len(me.loops)*3,'f4'); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3); p=co(o); ua=np.empty(len(me.loops)*2,'f4'); me.uv_layers['a'].data.foreach_get('uv',ua); ua=ua.reshape(-1,2)
    if o is fl: e1=np.maximum(sh(cn)@SH,.004); e2=np.maximum(sh(-cn)@SH,.004); d_=np.linalg.norm((p[lv]-np.array([-2.03,-1.285,zs+.05]))*np.array([1,1,.8]),axis=1); L=((.72*e1+.38*e2)*np.clip(.28+.72*d_/.13,.28,1)[:,None]).astype('f4')
    else: L=np.empty(len(me.loops)*2,'f4'); me.uv_layers['L'].data.foreach_get('uv',L); L=np.c_[L.reshape(-1,2),np.zeros(len(lv))]
    U=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],-1)
    for k,s in enumerate(o.material_slots):
        j=lp.reshape(-1,3)[mi==k].ravel()
        if not len(j): continue
        A=np.c_[U(p[lv[j]]),U(cn[j]),ua[j],L[j]].astype('f4'); A,ix=np.unique(A,axis=0,return_inverse=True); parts.append({'kind':['cloth','things','flowers'][(cl,th,fl).index(o)],'mat':s.material.name,'nv':len(A),'ni':len(ix),'at':len(bin_)}); bin_+=A.astype('<f4').tobytes()+ix.ravel().astype('<u4').tobytes()
open(OUT+'/t.bin','wb').write(bin_); json.dump(parts,open(OUT+'/t.json','w')); print([(x['mat'],x['ni']//3) for x in parts],sum(x['ni'] for x in parts)//3)
