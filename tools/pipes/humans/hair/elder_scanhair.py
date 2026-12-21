"""Elder scan-hair variant: keep the scan own hair (no cards/shell).
Usage: TH=0.5 NSM=12 blender -b -P elder_scanhair.py -- FIG.glb OUT.glb FILL_SIDES MIN_Z
Weld 0.5 mm, fill holes (UVs from nearest real faces), dark-texel cleanup in hair faces,
hair-only Smooth modifier (bumpy scan geometry self-shadows into dark flecks), nape skin -> hair tone.
Then elder_nape_tone.py tones the elder_back patch. Outputs hold scan data: keep out of git."""
# elder A: weld+fill (fills -> one hair-grey texel), dark-fleck cleanup of the scan texture inside hair faces only
import bpy,bmesh,sys,numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=bpy.data.objects['elder_scan']; me=o.data; M=o.matrix_world
mat=me.materials[0]; tx=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE'); img=tx.image; W,H=img.size
px=np.array(img.pixels[:],np.float32).reshape(H,W,4)
bm=bmesh.new(); bm.from_mesh(me); uv=bm.loops.layers.uv.active
top=max((M@v.co).z for v in bm.verts)
# hair faces: above ears/back or crown, not the face (front = -y)
hairmask=Image.new('L',(W,H),0); dr=ImageDraw.Draw(hairmask); crown=[]
napem=Image.new('L',(W,H),0); dn=ImageDraw.Draw(napem)
for f in bm.faces:
  c=M@f.calc_center_median(); front=(-c.y)/max((c.x**2+c.y**2)**.5,1e-6)
  if (c.z>top-0.07 and front<0.55) or (c.z>top-0.25 and front<-0.3) or (c.z>top-0.13 and front<0.2):
    pts=[(l[uv].uv.x*W,(1-l[uv].uv.y)*H) for l in f.loops]; dr.polygon(pts,fill=255)
    if c.z>top-0.03: crown.append(f)
    if front<-0.2 and c.z<top-0.10 and c.z>top-0.30: dn.polygon(pts,fill=255)
hm=np.array(hairmask)>0; hm=ndimage.binary_dilation(hm,iterations=2)
lum=px[...,:3]@np.array([.2126,.7152,.0722]); flip=lum[::-1]  # pixels rows are bottom-up
import os; TH=float(os.environ.get('TH','0.75'))
small=flip[::4,::4]; med=ndimage.zoom(ndimage.median_filter(small,size=11),4,order=1)[:H,:W]
dark=hm & (flip<TH*med)
dark=ndimage.binary_dilation(dark,iterations=2)&hm
P=px[::-1].copy(); _,(iy,ix)=ndimage.distance_transform_edt(dark,return_indices=True); P[dark,:3]=P[iy[dark],ix[dark],:3]
# soften: blend fixed texels toward local mean colour
ok=(hm&~dark).astype(np.float32); wsum=ndimage.uniform_filter(ok,21)+1e-6
for ch in range(3):
  m_=ndimage.uniform_filter(P[...,ch]*ok,21)/wsum; P[...,ch]=np.where(dark&(wsum>0.05),0.3*P[...,ch]+0.7*m_,P[...,ch])
nm=ndimage.binary_dilation(np.array(napem)>0,iterations=2)
Mx=P[...,:3].max(-1); Mn=P[...,:3].min(-1); sat=(Mx-Mn)/np.maximum(Mx,1e-4)
sk=nm&(sat>0.16); sk=ndimage.binary_dilation(sk,iterations=3)&nm
_,(iy,ix)=ndimage.distance_transform_edt(sk,return_indices=True); P[sk,:3]=0.25*P[sk,:3]+0.75*P[iy[sk],ix[sk],:3]
print('NAPESKIN',int(sk.sum()))
hl=flip[hm&~dark]; HMED=float(np.median(hl))
img.pixels.foreach_set(P[::-1].ravel()); img.pack(); print('FLECKS',int(dark.sum()),'of hair',int(hm.sum()))
# grey texel for fills: median UV of crown faces with median-ish luminance
cu=[l[uv].uv.copy() for f in crown for l in f.loops]
n0=len(bm.verts); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
r=bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=int(a[2])); keep=0
def lumuv(u):
  x=min(W-1,int(u.x*W)); y=min(H-1,int((1-u.y)*H)); return float(P[y,x,:3]@np.array([.2126,.7152,.0722]))
ref=min(cu,key=lambda u:abs(lumuv(u)-1.0*HMED)); print('REF lum',lumuv(ref),'hair med',HMED)
from mathutils import kdtree
fills=set(r['faces']); orig=[f for f in bm.faces if f not in fills]
kd=kdtree.KDTree(len(orig))
for i,f in enumerate(orig): kd.insert(f.calc_center_median(),i)
kd.balance()
for f in r['faces']:
  c=M@f.calc_center_median()
  if c.z<=float(a[3]): bm.faces.remove(f); continue
  keep+=1
  # nearest few real faces: use their UV centres (keeps local tone), cycle per loop
  nb=kd.find_n(f.calc_center_median(),3)
  uvs=[sum((l[uv].uv for l in orig[j].loops),__import__('mathutils').Vector((0,0)))/len(orig[j].loops) for _,j,_ in nb]
  for k,l in enumerate(f.loops): l[uv].uv=uvs[k%len(uvs)]
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts)>4]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
for f in bm.faces: f.smooth=True
bm.to_mesh(me); bm.free(); me.update()
bpy.context.view_layer.objects.active=o; o.select_set(True)
try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as ex: print('CLR',ex)
import os
if os.environ.get('NSM'):
  vg=o.vertex_groups.new(name='hs'); uvl=me.uv_layers.active.data
  hv=np.zeros(len(me.vertices)); cnt=np.zeros(len(me.vertices))
  for li,l in enumerate(me.loops):
    u=uvl[li].uv; x=min(W-1,int(u.x*W)); y=min(H-1,int((1-u.y)*H)); c3=P[y,x,:3]; mx_=c3.max(); mn_=c3.min()
    sat=(mx_-mn_)/max(mx_,1e-4); hv[l.vertex_index]+=float(sat<0.2 and mx_>0.25); cnt[l.vertex_index]+=1
  hv=hv/np.maximum(cnt,1)
  zs=np.array([(M@v.co).z for v in me.vertices]); fr=np.array([(-(M@v.co).y)/max(((M@v.co).x**2+(M@v.co).y**2)**.5,1e-6) for v in me.vertices])
  hv*= (zs>top-0.26)
  # 2 rings of neighbour averaging for soft edge
  ed=np.array([e.vertices[:] for e in me.edges])
  for _ in range(2):
    acc=hv.copy(); n=np.ones_like(hv); np.add.at(acc,ed[:,0],hv[ed[:,1]]); np.add.at(acc,ed[:,1],hv[ed[:,0]]); np.add.at(n,ed[:,0],1); np.add.at(n,ed[:,1],1); hv=acc/n
  for i,w in enumerate(hv):
    if w>0.05: vg.add([i],float(min(1,w*1.5)),'REPLACE')
  print('HAIRV',int((hv>0.5).sum()))
  mod=o.modifiers.new('ns','SMOOTH'); mod.vertex_group='hs'; mod.factor=0.5; mod.iterations=int(os.environ['NSM']); bpy.ops.object.modifier_apply(modifier='ns')
print('CUSTOMN', me.has_custom_normals)
print('SCANHAIR',n0,len(me.vertices),'filled',keep)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)
