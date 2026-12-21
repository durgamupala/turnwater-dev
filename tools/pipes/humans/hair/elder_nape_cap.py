# nape cap: smooth hair-grey surface 2 mm under the scan at the back of the head, down into the collar.
# Notches in the scan's ragged lower edge then show hair tone, not the dark inside of the head.
import bpy,sys,numpy as np,os
from scipy import ndimage
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=bpy.data.objects['elder_scan']; me=o.data; M=np.array(o.matrix_world); Mi=np.linalg.inv(M)
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
top=Xw[:,2].max(); ZA=float(os.environ.get('ZA','1.38')); ZB=top-0.10
band=(Xw[:,2]>ZA)&(Xw[:,2]<ZB); c=Xw[band&(Xw[:,2]>ZB-0.08),:2].mean(0); print('axis',c,'top',top)
th=np.arctan2(Xw[:,0]-c[0],Xw[:,1]-c[1])   # 0 = +y = back (rest faces -y)
rad=np.hypot(Xw[:,0]-c[0],Xw[:,1]-c[1])
NT,NZ=48,24; T=np.linspace(-np.radians(110),np.radians(110),NT); Zs=np.linspace(ZA,ZB,NZ)
R=np.full((NZ,NT),np.nan)
for i,z in enumerate(Zs):
  for j,t in enumerate(T):
    s=band&(np.abs(Xw[:,2]-z)<0.012)&(np.abs(np.angle(np.exp(1j*(th-t))))<np.radians(8))
    if s.sum()>3: R[i,j]=np.percentile(rad[s],30)
# fill gaps (below the scan's edge: extend the lowest known radius down), smooth
for j in range(NT):
  col=R[:,j]; ok=~np.isnan(col)
  if ok.any(): col[~ok]=np.interp(np.nonzero(~ok)[0],np.nonzero(ok)[0],col[ok]); R[:,j]=col
R=np.where(np.isnan(R),np.nanmedian(R),R); R=ndimage.gaussian_filter(R,1.5,mode='nearest')-float(os.environ.get('CAPIN','0.0005'))
CUT=float(os.environ.get('CUT','0.19'))
import bmesh
bm=bmesh.new(); bm.from_mesh(me); kill=[]
for f in bm.faces:
  p=np.array(f.calc_center_median()); w=M[:3,:3]@p+M[:3,3]; t=np.arctan2(w[0]-c[0],w[1]-c[1])
  if abs(t)<np.radians(100):
    zc=top-CUT-0.035*(abs(t)/np.radians(100))**2
    if w[2]<zc and w[2]>ZA-0.05: kill.append(f)
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(me); bm.free(); me.update(); print('CUT faces',len(kill))
V=[];F=[]
for i,z in enumerate(Zs):
  for j,t in enumerate(T): V.append((c[0]+R[i,j]*np.sin(t),c[1]+R[i,j]*np.cos(t),z))
for i in range(NZ-1):
  for j in range(NT-1): a_=i*NT+j; F.append((a_,a_+1,a_+NT+1,a_+NT))
V=np.array(V); Vl=(np.c_[V,np.ones(len(V))]@Mi.T)[:,:3]
m2=bpy.data.meshes.new('elder_nape_cap'); m2.from_pydata([tuple(v) for v in Vl],[],F); m2.update()
for p in m2.polygons: p.use_smooth=True
cap=bpy.data.objects.new('elder_nape_cap',m2); bpy.context.scene.collection.objects.link(cap)
cap.parent=o.parent; cap.matrix_world=o.matrix_world.copy()
# weights from the nearest scan vertex
from scipy.spatial import cKDTree
X2=np.array([v.co for v in me.vertices]); Xw2=(np.c_[X2,np.ones(len(X2))]@M.T)[:,:3]; kd=cKDTree(Xw2); _,nn=kd.query(V)
for g in o.vertex_groups: cap.vertex_groups.new(name=g.name)
for vi,ni in enumerate(nn):
  for ge in me.vertices[ni].groups: cap.vertex_groups[o.vertex_groups[ge.group].name].add([vi],ge.weight,'REPLACE')
am=next((md for md in o.modifiers if md.type=='ARMATURE'),None)
if am: md=cap.modifiers.new('Armature','ARMATURE'); md.object=am.object
mat=bpy.data.materials.new('nape_cap'); mat.use_nodes=True; b=mat.node_tree.nodes['Principled BSDF']
img=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image; IW,IH=img.size; PX=np.array(img.pixels[:],np.float32).reshape(IH,IW,4)
uvd=me.uv_layers.active.data; smp=[]
for li,l in enumerate(me.loops):
  w=Xw2[l.vertex_index]
  if w[2]>top-0.25 and w[2]<top-0.15 and (-(w[1]-c[1]))/max(np.hypot(w[0]-c[0],w[1]-c[1]),1e-6)>0.85:
    u=uvd[li].uv; smp.append(PX[min(IH-1,int(u.y*IH)),min(IW-1,int(u.x*IW)),:3])
sk=np.median(np.array(smp),0); skl=np.where(sk<=0.04045,sk/12.92,((sk+0.055)/1.055)**2.4)*float(os.environ.get('SKM','0.8')); print('SKIN srgb',sk,'lin',skl)
b.inputs['Base Color'].default_value=(*[float(x) for x in skl],1); b.inputs['Roughness'].default_value=0.6; b.inputs['Roughness'].default_value=0.9
m2.materials.append(mat); print('CAP',len(V),'verts')
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)
