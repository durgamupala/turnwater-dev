"""Jade (adult woman, scan-first) scan-hair pass: her own scan hair, no cards.
Usage: T=0.14 NSM=10 ROUGH=0.75 blender -b -P jade_scanhair.py -- IN_rig.glb OUT.glb [MESH=jade_scan]
j15 verdict: crown read as a lighter smooth skullcap with a hard horizontal edge (scan texture is ~1.7x brighter
above z~1.555) + a white highlight. Fix without touching the texture (UV atlas bleeds):
 - hair verts = dark texels (lum<LTH) above ZMIN, eyes/brows box excluded
 - COLOR_0 gain T/lum per vertex (clipped), averaged over welded positions + neighbours -> crown matches the hair below, feathered
 - hair faces get their own material copy: rough, low specular (no white bald-looking highlight)
 - hair-only Smooth modifier: bumpy scan hair self-shadows into dark flecks/ridges
Outputs hold scan data: keep out of git."""
import bpy,sys,os,numpy as np
from scipy import ndimage
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]; MESH=a[2] if len(a)>2 else 'jade_scan'
E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o=bpy.data.objects[MESH]; me=o.data; M=np.array(o.matrix_world)
import bmesh
bm=bmesh.new(); bm.from_mesh(me); n0=len(bm.verts); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=E('WELD','0.0003')); # small holes in the hair (black pits once smoothed): fill, UVs from a neighbouring real loop of each vertex
bnd=[e for e in bm.edges if e.is_boundary and (o.matrix_world@e.verts[0].co).z>E('ZMIN','1.34')]
f0=set(bm.faces); bmesh.ops.holes_fill(bm,edges=bnd,sides=int(E('HOLESIDES','24'))); uvl=bm.loops.layers.uv.active
nf=[f for f in bm.faces if f not in f0]
# fills take ONE dark hair texel (neighbour loops sit on pale scan-hole rims -> white specks)
_img=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image; _W,_H=_img.size
_P=np.array(_img.pixels[:],np.float32).reshape(_H,_W,4)[...,:3]@np.array([.2126,.7152,.0722],np.float32)
best=None
for f in bm.faces:
  c_=o.matrix_world@f.calc_center_median()
  if 1.42<c_.z<1.50 and c_.y>0.0:
    u_=f.loops[0][uvl].uv; x_=min(_W-1,int(u_.x*_W)); y_=min(_H-1,int(u_.y*_H)); w_=_P[max(0,y_-6):y_+6,max(0,x_-6):x_+6]
    sc_=abs(float(w_.mean())-E('FILLLUM','0.10'))+float(w_.std())
    if best is None or sc_<best[0]: best=(sc_,u_.copy())
for f in nf:
  for l in f.loops: l[uvl].uv=best[1]
bmesh.ops.triangulate(bm,faces=[f for f in nf if len(f.verts)>3]); print('HOLES filled',len(nf))
bm.to_mesh(me); bm.free(); me.update()
print('WELD',n0,'->',len(me.vertices))   # smoothing split glTF copies separately cracks the hair into holes
mat=me.materials[0]; img=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE').image; W,H=img.size
P=np.array(img.pixels[:],np.float32).reshape(H,W,4)[...,:3]
L=ndimage.uniform_filter(P@np.array([.2126,.7152,.0722],np.float32),int(E('BLUR','9')))
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
uv=np.array([d.uv[:] for d in me.uv_layers.active.data]); vi=np.array([l.vertex_index for l in me.loops])
xi=np.clip((uv[:,0]*W).astype(int),0,W-1); yi=np.clip((uv[:,1]*H).astype(int),0,H-1)
lv=np.zeros(len(X)); c=np.zeros(len(X)); np.add.at(lv,vi,L[yi,xi]); np.add.at(c,vi,1); lv/=np.maximum(c,1)
hc=Xw[Xw[:,2]>Xw[:,2].max()-0.17].mean(0)
d=Xw-hc; fr=-d[:,1]/np.maximum(np.hypot(d[:,0],d[:,1]),1e-6)
face=(fr>E('FACEF','0.55'))&(Xw[:,2]<Xw[:,2].max()-E('FACETOP','0.05'))
hair=(lv<E('LTH','0.32'))&(Xw[:,2]>E('ZMIN','1.34'))&~face
# welded position keys (glTF splits verts on UV seams)
key=np.unique(np.round(Xw/0.0004).astype(np.int64),axis=0,return_inverse=True)[1].ravel()
def weld(v):
  s=np.zeros(key.max()+1); n=np.zeros(key.max()+1); np.add.at(s,key,v); np.add.at(n,key,1); return (s/np.maximum(n,1))[key]
hw=weld(hair.astype(float))
T=E('T','0.14'); g=np.where(hw>0.5,np.clip((T/np.maximum(lv,1e-3))**2.2,E('GMIN','0.15'),1.0),1.0)   # texture lum is sRGB, the COLOR_0 multiply is linear; g=weld(g)
ed=np.array([e.vertices[:] for e in me.edges])
for _ in range(int(E('FEATHER','4'))):
  acc=g.copy(); n=np.ones_like(g); np.add.at(acc,ed[:,0],g[ed[:,1]]); np.add.at(acc,ed[:,1],g[ed[:,0]]); np.add.at(n,ed[:,0],1); np.add.at(n,ed[:,1],1); g=weld(acc/n)
ez=E('EDGEZ','0')   # extra darkening on a thin band where the scan's light crown texture meets the dark hair (sub-face rim)
if ez>0: g*=1-E('EDGEK','0.25')*np.exp(-((Xw[:,2]-ez)/E('EDGEW','0.008'))**2)*(hw>0.5)
g=np.where(face,1.0,g)
col=me.color_attributes.get('Color') or me.color_attributes.new('Color','BYTE_COLOR','CORNER')
old=np.array([d_.color[:] for d_ in col.data]).reshape(-1,4)
gl=g[vi] if col.domain=='CORNER' else g
wc=weld(np.clip((lv-0.14)/0.06,0,1)*(hw>0.5))   # the light crown texture is also warmer (red-brown): pull its hue toward the hair below
for _ in range(3):
  acc=wc.copy(); n=np.ones_like(wc); np.add.at(acc,ed[:,0],wc[ed[:,1]]); np.add.at(acc,ed[:,1],wc[ed[:,0]]); np.add.at(n,ed[:,0],1); np.add.at(n,ed[:,1],1); wc=weld(acc/n)
rgb=np.array([float(x) for x in os.environ.get('CROWNRGB','1,1,1').split(',')]); gc=1+(rgb[None,:]-1)*np.where(face,0,wc)[:,None]
new=old.copy(); new[:,:3]*=gl[:,None]*(gc[vi] if col.domain=='CORNER' else gc); col.data.foreach_set('color',new.ravel())
# hair material: rough, low specular
hm=mat.copy(); hm.name=mat.name+'_hair'; bs=hm.node_tree.nodes['Principled BSDF']
bs.inputs['Roughness'].default_value=E('ROUGH','0.75')
for k_ in ('Specular IOR Level','Specular'):
  if k_ in bs.inputs: bs.inputs[k_].default_value=E('SPEC','0.25')
fh=np.array([hw[list(p.vertices)].mean()>0.5 for p in me.polygons])
if E('HMAT','1')>0:
  me.materials.append(hm); hi=len(me.materials)-1
  fh=np.array([hw[list(p.vertices)].mean()>0.5 for p in me.polygons])
  mi=np.array([p.material_index for p in me.polygons]); mi[fh]=hi; me.polygons.foreach_set('material_index',mi)
bpy.context.view_layer.objects.active=o; o.select_set(True)
if E('NSM','10')>0:
  vg=o.vertex_groups.new(name='hs'); w=hw.copy()
  for _ in range(2):
    acc=w.copy(); n=np.ones_like(w); np.add.at(acc,ed[:,0],w[ed[:,1]]); np.add.at(acc,ed[:,1],w[ed[:,0]]); np.add.at(n,ed[:,0],1); np.add.at(n,ed[:,1],1); w=weld(acc/n)
  for i in np.nonzero(w>0.05)[0]: vg.add([int(i)],float(min(1,w[i]*1.5)),'REPLACE')
  mod=o.modifiers.new('ns','SMOOTH'); mod.vertex_group='hs'; mod.factor=0.5; mod.iterations=int(E('NSM','10'))
  bpy.ops.object.modifier_move_to_index(modifier='ns',index=0); bpy.ops.object.modifier_apply(modifier='ns'); o.vertex_groups.remove(o.vertex_groups['hs'])
try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as ex: print('CLR',ex)
for p in me.polygons: p.use_smooth=True
for z0 in np.arange(1.50,1.64,0.02):
  m_=(Xw[:,2]>=z0)&(Xw[:,2]<z0+0.02)&(d[:,1]>0.02); print('Z',round(z0,2),'lv',np.median(lv[m_]).round(3) if m_.any() else '-','g',np.median(g[m_]).round(2) if m_.any() else '-','hair',hw[m_].mean().round(2) if m_.any() else '-')
print('JADEHAIR hair verts',int((hw>0.5).sum()),'gain p10/50/90',np.percentile(g[hw>0.5],[10,50,90]).round(2),'hair faces',int(fh.sum()))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
