# elder nape strip v2: pale specks out (exact strip faces, no UV dilation), smooth 3D darkening via the material's
# COLOR_0 multiply (no UV bleed), skirt closes the hair/collar crevice, elder_back matched to the darkened strip
import bpy,bmesh,sys,numpy as np,os
from PIL import Image, ImageDraw
from scipy import ndimage
a=sys.argv[sys.argv.index('--')+1:]; DARK=float(os.environ.get('DARK','0.45'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=bpy.data.objects['elder_scan']; me=o.data; M=o.matrix_world; Mi=M.inverted()
img=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image; W,H=img.size
P=np.array(img.pixels[:],np.float32).reshape(H,W,4)[::-1].copy()
bm=bmesh.new(); bm.from_mesh(me); uv=bm.loops.layers.uv.active
top=max((M@v.co).z for v in bm.verts); Z0=top-0.30; Z1=top-0.12
def fr_(w): return (-w.y)/max((w.x**2+w.y**2)**.5,1e-6)
ws=Image.new('L',(W,H),0); dr=ImageDraw.Draw(ws)
for f in bm.faces:
  c=M@f.calc_center_median()
  if fr_(c)<0.15 and Z0<c.z<Z1+0.04: dr.polygon([(l[uv].uv.x*W,(1-l[uv].uv.y)*H) for l in f.loops],fill=255)
sel=np.array(ws)>0
lum=P[...,:3]@np.array([.2126,.7152,.0722],np.float32)
ql=ndimage.zoom(ndimage.median_filter(lum[::4,::4],size=7),4,order=1)[:H,:W]
ql=ndimage.zoom(ndimage.median_filter(lum[::4,::4],size=15),4,order=1)[:H,:W]
_mx=P[...,:3].max(-1); _sat=(_mx-P[...,:3].min(-1))/np.maximum(_mx,1e-4)
pale=ndimage.binary_dilation(sel&((lum>1.05*ql)|(_sat>0.15)),iterations=2)&sel
qc=np.stack([ndimage.zoom(ndimage.median_filter(P[::4,::4,c],size=15),4,order=1)[:H,:W] for c in range(3)],-1)
P[pale,:3]=qc[pale]; print('PALE texels',int(pale.sum()),'of strip',int(sel.sum()))
if os.environ.get('TEXFIX'): img.pixels.foreach_set(P[::-1].ravel()); img.pack()
med=np.median(P[sel,:3],axis=0)
# skirt
bnd=[e for e in bm.edges if e.is_boundary and all(((M@v.co).z<Z1 and fr_(M@v.co)<-0.2) for v in e.verts)]
r=bmesh.ops.extrude_edge_only(bm,edges=bnd); nv=set(g for g in r['geom'] if isinstance(g,bmesh.types.BMVert))
for v in nv:
  w=M@v.co; d=np.array([-w.x,-w.y]); d/=max(np.linalg.norm(d),1e-6); w.z-=0.010; w.x+=0.005*d[0]; w.y+=0.005*d[1]; v.co=Mi@w
for f in [g for g in r['geom'] if isinstance(g,bmesh.types.BMFace)]:
  old=[l for l in f.loops if l.vert not in nv]; u0=old[0][uv].uv.copy()
  for l in f.loops: l[uv].uv=u0
print('SKIRT edges',len(bnd))
bm.to_mesh(me); bm.free(); me.update()
# COLOR_0 darkening: smooth in 3D (height + facing), full strength on skirt
ca=me.color_attributes.get('Color') or me.color_attributes.new('Color','FLOAT_COLOR','CORNER')
col=np.ones((len(me.loops),4),np.float32)
Vw=[M@v.co for v in me.vertices]
for li,l in enumerate(me.loops):
  w=Vw[l.vertex_index]; d=np.clip((Z1-w.z)/0.07,0,1)*np.clip((0.15-fr_(w))/0.3,0,1); d=d*d*(3-2*d)
  col[li,:3]=1-DARK*d
if ca.domain=='POINT':
  cp=np.ones((len(me.vertices),4),np.float32)
  for li,l in enumerate(me.loops): cp[l.vertex_index]=col[li]
  ca.data.foreach_set('color',cp.ravel())
else: ca.data.foreach_set('color',col.ravel())
X=np.array([v.co for v in me.vertices]); E=np.array([e.vertices[:] for e in me.edges])
# weld-aware: UV-split copies share positions -> group by rounded position so smoothing doesn't crack seams
key=np.round(X/0.0003).astype(np.int64); _,grp=np.unique(key,axis=0,return_inverse=True); grp=grp.ravel(); G=grp.max()+1
Ws=np.array([np.clip((Z1+0.02-w.z)/0.05,0,1)*np.clip((0.2-fr_(w))/0.3,0,1) for w in Vw])
gW=np.zeros(G); np.maximum.at(gW,grp,Ws); gE=grp[E]; gE=gE[gE[:,0]!=gE[:,1]]
gX=np.zeros((G,3)); cnt=np.zeros(G); np.add.at(gX,grp,X); np.add.at(cnt,grp,1); gX/=cnt[:,None]
for _ in range(int(os.environ.get('NIT','20'))):
  acc=np.zeros_like(gX); n=np.zeros(G); np.add.at(acc,gE[:,0],gX[gE[:,1]]); np.add.at(acc,gE[:,1],gX[gE[:,0]]); np.add.at(n,gE[:,0],1); np.add.at(n,gE[:,1],1)
  m_=n>0; avg=gX.copy(); avg[m_]=acc[m_]/n[m_,None]; gX+=0.6*gW[:,None]*(avg-gX)
X2=np.where(Ws[:,None]>0 ,gX[grp],X); X2=np.where((gW[grp]>0)[:,None],gX[grp],X)
me.vertices.foreach_set('co',X2.ravel()); me.update()
bpy.context.view_layer.objects.active=o; o.select_set(True)
try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as ex: print('CLR',ex)
for p in me.polygons: p.use_smooth=True
print('COLOR',ca.name,ca.domain,'min',col[:,0].min())
ob=bpy.data.objects['elder_back']
for m in ob.data.materials:
  b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*[float(x) for x in (med**2.2)*(1-DARK)*0.85],1)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)
