# Sparse short strand cards over scan hair (player David close-up: the scan surface has a hard outline, no loose fibres).
# Each card = one thin ribbon (SEG segments) rooted on a hair face, combed along the surface away from a crown whorl,
# tip lifted a little off the surface. Texture = procedural strand atlas (alpha), colour = scan texel under the root
# in COLOR_0 (so tone follows the scan). Skin weights = nearest scan vertex. Cast shadows OFF (card shadows = black flakes).
#   blender -b -P hair_fuzz.py -- IN.glb OUT.glb [MESH]
# env: N cards, LEN/LENV m, WID m, LIFT tip lift m, SEG, EDGEB weight toward the silhouette from behind/above (0..1),
#      TONE colour factor, ZMIN, WHORL "dy,dz" from head centre, SEED
import bpy,sys,os,math,numpy as np,bmesh
from mathutils import Vector
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]; MESH=a[2] if len(a)>2 else 'david_scan'
E=lambda k,d: float(os.environ.get(k,d)); rng=np.random.default_rng(int(E('SEED','5')))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o=bpy.data.objects[MESH]; me=o.data; M=np.array(o.matrix_world); arm=o.find_armature()
for old in [x for x in bpy.data.objects if x.name.startswith('hair_fuzz')]: bpy.data.objects.remove(old,do_unlink=True)
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
hmi={i for i,m in enumerate(me.materials) if m and m.name.endswith('_hair')}
F=[p for p in me.polygons if p.material_index in hmi and Xw[list(p.vertices)][:,2].mean()>E('ZMIN','1.585')]
pc=np.array([Xw[list(p.vertices)].mean(0) for p in F]); ar=np.array([p.area for p in F])
nr=np.array([(M[:3,:3]@np.array(p.normal)) for p in F]); nr/=np.linalg.norm(nr,axis=1)[:,None]
H=Xw[[v for p in F for v in p.vertices]]; hc=np.array([H[:,0].mean(),H[:,1].mean(),np.percentile(H[:,2],5)])
wy,wz=[float(x) for x in os.environ.get('WHORL','0.05,0.12').split(',')]; whorl=hc+np.array([0,wy,wz])
# texture colour under each face
mat=me.materials[next(iter(hmi))]; img=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE').image; W_,H_=img.size
P=np.array(img.pixels[:],np.float32).reshape(H_,W_,4)[...,:3]; uvd=me.uv_layers.active.data
uvc=np.array([np.mean([uvd[li].uv[:] for li in p.loop_indices],0) for p in F])
tc=P[np.clip((uvc[:,1]*H_).astype(int),0,H_-1),np.clip((uvc[:,0]*W_).astype(int),0,W_-1)]
NF0=len(F); hcol=np.median(tc,0)
if E('NAPEN','0')>0:   # h8: short neck hairs thinning out below the nape hairline (non-hair scan faces behind the head)
  zlo,zhi=[float(x) for x in os.environ.get('NAPEZB','1.545,1.595').split(',')]
  Fn=[p for p in me.polygons if p.material_index not in hmi and zlo<Xw[list(p.vertices)][:,2].mean()<zhi and (Xw[list(p.vertices)].mean(0)[1]-Xw[:,1].mean())>0.0]
  Fn=[p for p in Fn if abs(np.degrees(np.arctan2(*(Xw[list(p.vertices)].mean(0)[[0,1]]-Xw[[v for q in F for v in q.vertices]].mean(0)[[0,1]]))))<E('NAPEANG','70')]
  F=F+Fn; pc=np.r_[pc,np.array([Xw[list(p.vertices)].mean(0) for p in Fn]).reshape(-1,3)]; ar=np.r_[ar,np.array([p.area for p in Fn])]
  nn_=np.array([(M[:3,:3]@np.array(p.normal)) for p in Fn]).reshape(-1,3); nn_/=np.maximum(np.linalg.norm(nn_,axis=1),1e-6)[:,None]; nr=np.r_[nr,nn_]
  tc=np.r_[tc,np.tile(hcol*E('NAPEDK','0.7'),(len(Fn),1))]; print('NAPE faces',len(Fn))
isn=np.arange(len(F))>=NF0
# sampling: area-weighted, more where the surface faces sideways/up (silhouette from the game camera)
up=np.clip(nr[:,2],0,1); side=1-np.abs(nr[:,2]); wgt=ar*(1+E('EDGEB','1.5')*np.maximum(up,side))
wgt*= (tc.mean(1)>E('TMIN','0.12'))   # no fibres on dark holes/shadow texels
wgt=wgt*~isn
N=int(E('N','6000')); pick=rng.choice(len(F),N,p=wgt/wgt.sum()); kind=np.zeros(N,int)
NSI=int(E('NSINGLE','0'))   # h8: single strands lying across the whole cap (not only the rim)
if NSI>0: w1=ar*~isn*(tc.mean(1)>E('TMIN','0.12')); pick=np.r_[pick,rng.choice(len(F),NSI,p=w1/w1.sum())]; kind=np.r_[kind,np.full(NSI,1)]
NNP=int(E('NAPEN','0'))
if NNP>0 and isn.any():
  zlo,zhi=[float(x) for x in os.environ.get('NAPEZB','1.545,1.595').split(',')]
  w2=ar*isn*np.clip((pc[:,2]-zlo)/(zhi-zlo),0,1)**2; pick=np.r_[pick,rng.choice(len(F),NNP,p=w2/w2.sum())]; kind=np.r_[kind,np.full(NNP,2)]
N=len(pick)
bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap'); cl=bm.loops.layers.color.new('Color')
SEG=int(E('SEG','3')); L0=E('LEN','0.011'); LV=E('LENV','0.4'); WD=E('WID','0.0012'); LIFT=E('LIFT','0.003'); TONE=E('TONE','0.95')
NCOL=8   # atlas columns
WARM=np.array([float(x) for x in os.environ.get('WARM','1,1,1').split(',')])   # h7: warm grey/silver (blue cast read as a groom render)
NS=int(E('NSTRAY','0'))   # strays: longer, thinner, standing off the surface, rooted where the surface faces sideways/up (silhouette)
if NS>0:
  ws=ar*np.maximum(up,side)**3*(tc.mean(1)>E('TMIN','0.12'))*~isn; pick=np.r_[pick,rng.choice(len(F),NS,p=ws/ws.sum())]; kind=np.r_[kind,np.full(NS,3)]; N=len(pick)
# clumps: neighbouring cards share a direction offset and a length factor (uniform noise read as a cap)
NCL=int(E('NCLUMP','900')); ck=cKDTree(pc[rng.choice(len(F),NCL,p=ar/ar.sum())]); cl_of=ck.query(pc[pick])[1]
if E('NCLSMALL','0')>0:   # h8: big and small locks mixed (even Voronoi clumps read as cards)
  NS2=int(E('NCLSMALL','0')); ck2=cKDTree(pc[rng.choice(len(F),NS2,p=ar/ar.sum())]); q_=pc[pick]
  zf=np.sin(q_[:,0]*E('ZONEF','60')+0.7)*np.sin(q_[:,1]*E('ZONEF','60')*1.3+1.9)*np.sin(q_[:,2]*E('ZONEF','60')*0.8)
  sm=zf>E('ZONET','0.0'); cl_of=np.where(sm,NCL+ck2.query(q_)[1],cl_of); NCL=NCL+NS2
cang=rng.normal(0,E('CLANG','0.4'),NCL); clen=np.exp(rng.normal(0,E('CLLEN','0.35'),NCL))
ctone=np.exp(rng.normal(0,E('CLTONE','0.0'),NCL))   # h6: light vs dark locks (per-clump tone, log-normal)
sil=np.maximum(up,side)**2   # silhouette weight per face
roots=[]
for k,i in enumerate(pick):
  p=F[i]; vs=Xw[list(p.vertices)]; b=rng.dirichlet((1,1,1))[:len(vs)] if len(vs)==3 else np.full(len(vs),1/len(vs))
  r0=(vs*b[:,None]).sum(0); n=nr[i]
  dv=r0-whorl; front=r0[1]<hc[1]-E('FRONTY','0.04')
  if front: dv=np.array([0,1.0,0.6])
  if kind[k]==2: dv=np.array([0,0,-1.0])   # neck hairs point down   # front hair swept back/up off the forehead
  t=dv-n*dv.dot(n); t/=max(np.linalg.norm(t),1e-6)
  cid=cl_of[k]; ang=cang[cid]+rng.normal(0,E('CLJIT','0.12')); bvec=np.cross(n,t); t=t*math.cos(ang)+bvec*math.sin(ang); bvec=np.cross(n,t)
  stray=kind[k]!=0; single=kind[k]==1; nape=kind[k]==2
  L=(E('NAPELEN','0.005') if nape else E('SINGLELEN','0.02') if single else E('STRAYLEN','0.024') if stray else L0*clen[cid]*(1+E('SILK','0')*sil[i]))*(1+LV*rng.uniform(-1,1)); c=np.clip(tc[i]*TONE*ctone[cid]*rng.uniform(0.9,1.08)*WARM,0,1); c=c*min(1.0,E('CMAX','9')/max(float(c.mean()),1e-3))
  lift=0.0008 if nape else E('SINGLELIFT','0.003') if single else E('STRAYLIFT','0.010') if stray else LIFT*(1+E('SILLIFT','0')*sil[i])
  col=NCOL if stray else rng.integers(NCOL); lv=[]
  for s in range(SEG+1):
    f=s/SEG; pnt=r0+t*L*f+n*(0.0006+lift*f*(f if not stray else 1.0))-n*0.0004
    w=WD*(1-0.6*f)*(E('STRAYW','0.5') if stray else 1.0)
    g_=E('ROOTK','0.65')+(E('TIPK','1.2')-E('ROOTK','0.65'))*f
    lv.append((bm.verts.new(Vector(pnt-bvec*w)),bm.verts.new(Vector(pnt+bvec*w)),f,g_))
  for s in range(SEG):
    (a0,a1,f0,g0),(b0,b1,f1,g1)=lv[s],lv[s+1]
    fc=bm.faces.new((a0,a1,b1,b0))
    for l,(uu,vv,gg) in zip(fc.loops,((0,f0,g0),(1,f0,g0),(1,f1,g1),(0,f1,g1))):
      cc_=np.clip(c*gg,0,1); l[uvl].uv=((col+uu)/(NCOL+1),vv); l[cl]=(cc_[0],cc_[1],cc_[2],1)
  roots.append(r0)
if E('BASEK','1')<1:
  col_=me.color_attributes.get('Color'); hvs=set(v for p in F[:NF0] for v in p.vertices)
  if col_ is not None:
    dd=col_.data; vi_=np.array([l.vertex_index for l in me.loops]) if col_.domain=='CORNER' else np.arange(len(me.vertices))
    cc=np.array([x.color[:] for x in dd]).reshape(-1,4); hm=np.isin(vi_,list(hvs))
    nz=np.sin(Xw[vi_,0]*E('BASEF','90')+1.3)*np.sin(Xw[vi_,1]*E('BASEF','90')*1.1)*np.sin(Xw[vi_,2]*E('BASEF','90')*0.9+0.4)
    gk=E('BASEK','1')*(1+E('BASEV','0.25')*nz); cc[hm,:3]*=np.clip(gk[hm],0,1)[:,None]; cc[hm,:3]*=np.minimum(WARM,1)[None,:]; col_.data.foreach_set('color',cc.ravel())
    bm_=E('BASEMAX','0')   # blown-out crown texels (scanner glare) read as white blobs between fibres: cap their luminance
    if bm_>0 and col_.domain=='CORNER':
      lumf=tc.mean(1); nh=0
      for fi_,p_ in enumerate(F[:NF0]):
        if lumf[fi_]>bm_:
          g_=(bm_/lumf[fi_])**2.2; nh+=1
          for li in p_.loop_indices: cc[li,:3]*=g_
      col_.data.foreach_set('color',cc.ravel()); print('BASEMAX capped faces',nh)
    print('BASE darkened corners',int(hm.sum()))
if os.environ.get('BASESPEC'):   # scan hair surface under the fibres: a broad grazing highlight read as a white blob under backlight
  for mi_ in hmi:
    b_=me.materials[mi_].node_tree.nodes.get('Principled BSDF')
    if b_:
      for k_ in ('Specular IOR Level','Specular'):
        if k_ in b_.inputs: b_.inputs[k_].default_value=E('BASESPEC','0.05')
      b_.inputs['Roughness'].default_value=E('BASEROUGH','0.9')
me2=bpy.data.meshes.new('hair_fuzz'); bm.to_mesh(me2); bm.free()
ob=bpy.data.objects.new('hair_fuzz',me2); bpy.context.scene.collection.objects.link(ob)
# strand atlas: per column a few fine strands, root opaque, tip fading
AW,AH=(NCOL+1)*32,256; A=np.zeros((AH,AW,4),np.float32); A[...,:3]=1
yy=np.arange(AH)[:,None]/AH
# last column = one soft single strand filling the card width (strays: sub-pixel at game distance -> partial coverage = soft broken edge)
xs_=np.arange(32)[None,:]; A[:,NCOL*32:,3]=np.exp(-((xs_-15.5)/E('STRAYSIG','7'))**2)*(1-yy**1.5)*E('STRAYA','0.9')
for cI in range(NCOL):
  for s_ in range(int(E('APER','3'))):
    x0=cI*32+rng.uniform(4,28); dx=rng.uniform(-5,5); wid=rng.uniform(1.0,1.8)
    xs=x0+dx*yy[:,0]**1.5; xx=np.arange(AW)[None,:]
    al=np.clip(1-np.abs(xx-xs[:,None])/wid,0,1)*(1-yy**2)[:,0][:,None]
    A[...,3]=np.maximum(A[...,3],al)
im=bpy.data.images.new('hair_fuzz_atlas',AW,AH,alpha=True); im.pixels[:]=A.ravel(); im.filepath_raw='/tmp/hair_fuzz_atlas.png'; im.file_format='PNG'; im.save(); im.pack()
m=bpy.data.materials.new('hair_fuzz'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; vc=nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name='Color'
mu=nt.nodes.new('ShaderNodeMix'); mu.data_type='RGBA'; mu.blend_type='MULTIPLY'; mu.inputs['Factor'].default_value=1.0
nt.links.new(tx.outputs['Color'],mu.inputs['A']); nt.links.new(vc.outputs['Color'],mu.inputs['B']); nt.links.new(mu.outputs['Result'],bs.inputs['Base Color'])
nt.links.new(tx.outputs['Alpha'],bs.inputs['Alpha']); bs.inputs['Roughness'].default_value=E('ROUGH','0.6')
if E('ANISO','0')>0:   # strand-scale highlight lines along the comb direction: tangent = card UV v axis (root->tip)
  for k_ in ('Anisotropic','Anisotropy'):
    if k_ in bs.inputs: bs.inputs[k_].default_value=E('ANISO','0')
  tg=nt.nodes.new('ShaderNodeTangent'); tg.direction_type='UV_MAP'; tg.uv_map='UVMap'
  tin=next((k_ for k_ in ('Tangent',) if k_ in bs.inputs),None)
  if tin: nt.links.new(tg.outputs['Tangent'],bs.inputs[tin])
for k_ in ('Specular IOR Level','Specular'):
  if k_ in bs.inputs: bs.inputs[k_].default_value=E('SPEC','0.3')
try: m.surface_render_method='DITHERED'
except Exception: pass
try: m.blend_method='CLIP'; m.alpha_threshold=0.35
except Exception: pass
m.use_backface_culling=False; ob.data.materials.append(m); ob.visible_shadow=E('SHADOW','0')>0
# skin: copy groups of the nearest scan vertex (per card root)
kd=cKDTree(Xw); vg={g.index:g.name for g in o.vertex_groups}
gw={}
for v in me.vertices:
  gw[v.index]=[(vg[g.group],g.weight) for g in v.groups]
ve=np.array([v.co for v in me2.vertices]); _,nn=kd.query(ve)
for vi,j in enumerate(nn):
  for nm,w in gw[int(j)]:
    g=ob.vertex_groups.get(nm) or ob.vertex_groups.new(name=nm); g.add([vi],w,'REPLACE')
ob.parent=arm; md=ob.modifiers.new('arm','ARMATURE'); md.object=arm
print('FUZZ cards',N,'tris',len(me2.polygons)*2)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_yup=True)
