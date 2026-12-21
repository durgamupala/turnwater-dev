# elder nape v3: one even short-crop hair material for the low back of the head, the nape cap and elder_back
# (scan's pale/ragged low hair and the cap's lobed outline both vanish into one hair surface)
import bpy,sys,os,numpy as np
from scipy import ndimage
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]; E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o=bpy.data.objects['elder_scan']; me=o.data; M=np.array(o.matrix_world)
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]; top=Xw[:,2].max()
c=Xw[Xw[:,2]>top-0.15,:2].mean(0)
def th_(P): return np.arctan2(P[...,0]-c[0],P[...,1]-c[1])   # 0 = back (+y)
img=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image; W,H=img.size
PX=np.array(img.pixels[:],np.float32).reshape(H,W,4)
ZB=top-E('CUTB','0.115'); FALL=E('FALL','0.035'); SPAN=np.radians(E('SPAN','115'))
def zcut(t): return ZB-FALL*(np.abs(t)/SPAN)**2
FV=[p.vertices[:] for p in me.polygons]; fc=np.array([Xw[list(v)].mean(0) for v in FV]); ft=th_(fc)
low=(np.abs(ft)<SPAN)&(fc[:,2]<zcut(ft))
# hair colour just above the cut (sampled from the scan texture), for the tint
band=(np.abs(ft)<SPAN*0.8)&(fc[:,2]>zcut(ft)+0.005)&(fc[:,2]<zcut(ft)+0.035)
uvd=me.uv_layers.active.data; smp=[]
for fi in np.where(band)[0]:
  for li in me.polygons[fi].loop_indices:
    u=uvd[li].uv; smp.append(PX[min(H-1,int(u.y*H)),min(W-1,int(u.x*W)),:3])
tint=np.median(np.array(smp),0)*E('TONE','0.92')
if os.environ.get('NAPESKIN'):
  # short-crop nape = skin with grey stubble: face skin sample (darkened) mixed with the hair tone
  fs=[]; 
  for p in me.polygons:
    w=fc[p.index]
    if w[2]>top-0.25 and w[2]<top-0.15 and (-(w[1]-c[1]))/max(np.hypot(w[0]-c[0],w[1]-c[1]),1e-6)>0.85:
      for li in p.loop_indices:
        u=uvd[li].uv; fs.append(PX[min(H-1,int(u.y*H)),min(W-1,int(u.x*W)),:3])
  sk=np.median(np.array(fs),0); hm=tint/E('TONE','0.92'); g=sk.mean()
  sk=sk*0.75+0.25*g   # desaturate (no pink 'wound')
  tint=(E('SKW','0.6')*sk*E('SKD','0.72')+(1-E('SKW','0.6'))*hm*0.8); print('NAPESKIN skin',sk.round(3),'tint',tint.round(3))
if os.environ.get('RED'): tint=np.array([0.9,0.05,0.05]); print('faces low',int(low.sum()),'tint srgb',tint.round(3))
# streak texture 512^2 (vertical short-crop streaks + fine grain), tileable
rng=np.random.default_rng(4); N=512
n1=ndimage.gaussian_filter(rng.normal(size=(N,N)),(5,0.8),mode='wrap'); n1/=n1.std()
n2=ndimage.gaussian_filter(rng.normal(size=(N,N)),(1.5,0.6),mode='wrap'); n2/=n2.std()
n3=ndimage.gaussian_filter(rng.normal(size=(N,N)),(25,25),mode='wrap'); n3/=n3.std()
lum=1+E('STREAK','0.14')*n1+0.06*n2+0.04*n3
T=np.clip(tint[None,None,:]*lum[...,None],0,1)
ti=bpy.data.images.new('nape_hair_tex',N,N,alpha=True); ti.pixels.foreach_set(np.c_[T.reshape(-1,3),np.ones(N*N)].ravel().astype(np.float32)); ti.pack()
mat=bpy.data.materials.new('nape_hair'); mat.use_nodes=True; bs=mat.node_tree.nodes['Principled BSDF']; tx=mat.node_tree.nodes.new('ShaderNodeTexImage'); tx.image=ti
mat.node_tree.links.new(tx.outputs[0],bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=0.75
try: bs.inputs['Specular IOR Level'].default_value=0.2
except Exception: pass
TS=E('TILE','0.05')
def cyl_uv(ob):
  m_=ob.data; Mo=np.array(ob.matrix_world); Y=np.array([v.co for v in m_.vertices]); Yw=(np.c_[Y,np.ones(len(Y))]@Mo.T)[:,:3]
  t=th_(Yw); r=np.hypot(Yw[:,0]-c[0],Yw[:,1]-c[1]); return Yw,t
def assign(ob,mask=None):
  m_=ob.data; Yw,t=cyl_uv(ob)
  if mat.name not in [mm.name for mm in m_.materials if mm]: m_.materials.append(mat)
  idx=[mm.name if mm else '' for mm in m_.materials].index(mat.name)
  ul=m_.uv_layers.active or m_.uv_layers.new(name='UVMap')
  for p in m_.polygons:
    if mask is not None and not mask[p.index]: continue
    p.material_index=idx
    for li in p.loop_indices:
      vi=m_.loops[li].vertex_index; ul.data[li].uv=(t[vi]*0.085/TS, Yw[vi,2]/TS)
  return idx
assign(o,low)
# reset any COLOR_0 darkening from A2 (the material now carries the tone)
GR=E('GRAD','0.035'); K=E('GRADK','0.75')
for ca in me.color_attributes:
  if ca.name=='Color':
    col=np.ones((len(ca.data),4),np.float32)
    def f_(w):
      t=float(th_(w[None])[0]); 
      if abs(t)>SPAN: return 1.0
      d=(w[2]-zcut(t))/GR; d=min(max(d,0),1); d=d*d*(3-2*d); return K+(1-K)*d
    CT=np.array([E('CROWNR','0.9'),E('CROWNG','0.97'),1.0])
    def g_(w):
      v_=np.ones(3)*f_(w); k=np.clip((w[2]-(top-0.06))/0.03,0,1); return v_*(1-k+k*CT)
    if ca.domain=='CORNER':
      for li,l in enumerate(me.loops): col[li,:3]=g_(Xw[l.vertex_index])
    else:
      for vi in range(len(me.vertices)): col[vi,:3]=g_(Xw[vi])
    ca.data.foreach_set('color',col.ravel())
# cap must sit OUTSIDE the backing body's neck (dress_body showed through as a dark lobed blob)
from mathutils.bvhtree import BVHTree
from mathutils import Vector
cap=bpy.data.objects.get('elder_nape_cap'); db=bpy.data.objects.get('dress_body')
if cap and db and os.environ.get('PUSH'):
  dg=bpy.context.evaluated_depsgraph_get(); bv=BVHTree.FromObject(db,dg); bs_=BVHTree.FromObject(o,dg)
  Mc=np.array(cap.matrix_world); Mci=np.linalg.inv(Mc); moved=0
  for v in cap.data.vertices:
    w=Mc[:3,:3]@np.array(v.co)+Mc[:3,3]; d=np.array([w[0]-c[0],w[1]-c[1],0.0]); r=np.linalg.norm(d); d/=max(r,1e-9)
    st=np.array([c[0],c[1],w[2]])+d*0.25; best=r
    for b_ in (bv,):
      h=b_.ray_cast(Vector(st),Vector(-d),0.25)
      if h[0] is not None: best=max(best,0.25-h[3]+E('MARGIN','0.003'))
    if best>r+1e-4:
      w2=np.array([c[0],c[1],w[2]])+d*best; v.co=Mci[:3,:3]@w2+Mci[:3,3]; moved+=1
  print('cap verts pushed out',moved)
for nm in ('elder_nape_cap','elder_back'):
  ob=bpy.data.objects.get(nm)
  if ob:
    ob.data.materials.clear(); assign(ob); print('hair material on',nm)
    for ca in ob.data.color_attributes:
      if ca.name=='Color': v=np.ones(len(ca.data)*4,np.float32); ca.data.foreach_set('color',v)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
