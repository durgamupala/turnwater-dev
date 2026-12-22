"""Band teen: her long scan hair back as its own skinned object on the DRESSED figure.
Usage: blender -b -P teen_hair.py -- RIG_bl.glb DRESSED.glb OUT.glb
RIG = undressed scan rig (full hair), DRESSED = dressed figure (body x0.94, adult head kept, cloth mask cut the hair at the neck).
 - hair faces of the rig scan: warm texels (hair brown, sweater green/white), above the shoulder blades, face oval + front neck excluded, islands dropped
 - weld 0.3 mm, small holes filled with one dark hair texel, hair-only smooth (bumpy scan hair self-shadows into flecks)
 - moved into the dressed frame per vertex: Head-weighted part follows the head transform (UV-fitted), the rest the body scale (spine weights keep it on the coat back)
 - pushed out of the hide coat (+GAP), rough low-spec hair material, its own copy of the scan texture
 - the dressed teen_scan loses the faces that are now hair (no z-fight, no pale cut bob / white specks)
Outputs hold scan data: keep out of git."""
import bpy,bmesh,sys,os,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:]; RIG,DR,OUT=a[0],a[1],a[2]
E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=RIG); rig_objs=set(bpy.data.objects)
src=bpy.data.objects['teen_scan']; src.name='rig_scan'
rig_arm=[o for o in rig_objs if o.type=='ARMATURE'][0]; rig_arm.name='rig_arm'
for o in rig_objs:
  if o.name.startswith('teen_'): o.name='rig_'+o.name
bpy.ops.import_scene.gltf(filepath=DR); dr_objs=set(bpy.data.objects)-rig_objs
arm=[o for o in dr_objs if o.type=='ARMATURE'][0]; dsc=bpy.data.objects['teen_scan']
bon=lambda A,n: (np.array(A.matrix_world)@np.r_[A.data.bones[n].head_local,1])[:3]
me=src.data; M=np.array(src.matrix_world)
img=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image; W,H=img.size
P=np.array(img.pixels[:],np.float32).reshape(H,W,4)[...,:3]; P=ndimage.uniform_filter(P,(7,7,1))
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
uvd=me.uv_layers.active.data
hd=bon(rig_arm,'Head'); top=Xw[:,2].max()
def texel(u): return P[min(H-1,int(u[1]*H)),min(W-1,int(u[0]*W))]
hair=np.zeros(len(me.polygons),bool)
for p in me.polygons:
  c=Xw[list(p.vertices)].mean(0); u=np.mean([uvd[li].uv[:] for li in p.loop_indices],0); r,g,b=texel(u)
  d=c-hd; fr=-d[1]/max(np.hypot(d[0],d[1]),1e-6)
  lum=(r+g+b)/3; warm=r>=g*E('RG','0.98') and r>b*E('RB','1.02') and lum<E('LMAXH','0.62')   # sweater = green (g>r) or white stripes (bright, grey); blond ends stay in
  if not warm or c[2]<E('ZLOW','1.18') or abs(c[0]-hd[0])>E('XMAX','0.24'): continue
  if fr>0.5 and abs(c[0]-hd[0])<E('FACEW','0.062') and c[2]>hd[2]-0.10: continue   # face oval
  if fr>0.25 and c[2]<hd[2]-0.02: continue   # front neck / chest
  if c[2]<hd[2]-E('SIDEDZ','0.10') and abs(c[0]-hd[0])>E('SIDEX','0.085') and -d[1]<0.02: continue   # t4: side locks lying flat on the shoulders read as a ragged dark sheet
  if c[2]<hd[2]-E('NECKDZ','0.10') and (abs(c[0]-hd[0])>E('XBACK','0.135') or g>r*0.99): continue   # below the neck only the hanging hair (sweater shoulders read green-grey)
  if c[2]<hd[2]-E('HANGDZ','9')+E('HANGU','0.04')*min(1.0,(abs(c[0]-hd[0])/0.12)**2): continue   # t6: hanging hair lay flat on the tunic as a square dark mat -> shoulder length, U-shaped hem
  hair[p.index]=True
print('HAIR faces',hair.sum(),'of',len(hair),'hd z',round(float(hd[2]),3))
# hair object = copy of the rig scan with only hair faces
for o_old in [o for o in dr_objs if o.name.startswith('teen_hair')]: bpy.data.objects.remove(o_old,do_unlink=True)   # re-run on a figure that already holds a teen_hair
dr_objs={o for o in bpy.data.objects if o not in rig_objs}
ho=src.copy(); ho.data=src.data.copy(); ho.name='teen_hair'; ho.data.name='teen_hair'; bpy.context.scene.collection.objects.link(ho)
bm=bmesh.new(); bm.from_mesh(ho.data); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm,geom=[f for f in bm.faces if not hair[f.index]],context='FACES')
bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=E('WELD','0.0003'))
# islands
bm.faces.ensure_lookup_table(); seen=set(); small=[]
for f in bm.faces:
  if f in seen: continue
  comp=[f]; seen.add(f); st=[f]
  while st:
    g_=st.pop()
    for e in g_.edges:
      for h in e.link_faces:
        if h not in seen: seen.add(h); comp.append(h); st.append(h)
  if len(comp)<int(E('ISL','80')): small+=comp
bmesh.ops.delete(bm,geom=small,context='FACES'); print('islands dropped',len(small))
uvl=bm.loops.layers.uv.active
f0=set(bm.faces); bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=int(E('HOLESIDES','120')))
nf=[f for f in bm.faces if f not in f0]
Lp=P@np.array([.2126,.7152,.0722],np.float32); best=None
for f in list(f0)[::7]:
  u=f.loops[0][uvl].uv; x=min(W-1,int(u.x*W)); y=min(H-1,int(u.y*H)); w=Lp[max(0,y-6):y+6,max(0,x-6):x+6]
  sc=abs(float(w.mean())-E('FILLLUM','0.16'))+float(w.std())
  if best is None or sc<best[0]: best=(sc,u.copy())
for f in nf:
  for l in f.loops: l[uvl].uv=best[1]
bmesh.ops.triangulate(bm,faces=[f for f in nf if len(f.verts)>3]); print('HOLES filled',len(nf))
# scalp cap: the scan has see-through holes in the side/top hair (open to the face cut, holes_fill can't close them);
# at 6 m the sky showed through as white flakes -> an ellipsoid fitted to the head hair, CAPIN inside it, Head-only,
# one dark hair texel, cut away in front of the face and below the ears
if E('CAPIN','0.008')>0:
  Mw=np.array(src.matrix_world); Mwi=np.linalg.inv(Mw)
  HV=np.array([Mw[:3,:3]@np.array(v.co)+Mw[:3,3] for v in bm.verts]); HV=HV[HV[:,2]>hd[2]-0.01]
  cc=np.array([HV[:,0].mean(),(HV[:,1].min()+HV[:,1].max())/2,hd[2]-0.01]); ax_=np.array([np.percentile(np.abs(HV[:,0]-cc[0]),97),np.percentile(np.abs(HV[:,1]-cc[1]),97),HV[:,2].max()-cc[2]])-E('CAPIN','0.008')
  ret=bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=32,radius=1.0); cv=ret['verts']
  dl=bm.verts.layers.deform.verify(); hgi_=src.vertex_groups['Head'].index; kill=[]
  for v in cv:
    yw=hd[1]-E('CAPWALL','0.055'); u0=np.array(v.co); af=np.array(ax_)
    if u0[1]<0: af[1]=max(ax_[1],cc[1]-yw)   # front half reaches forward to the wall just behind the face skin (no empty gap behind the face)
    q=u0*af+cc; dq=q-hd; frq=-dq[1]/max(np.hypot(dq[0],dq[1]),1e-6)
    # in front: flatten onto a wall CAPWALL behind the head bone (behind the face skin) instead of cutting it -
    # a cut cap let views from behind/side through the scan's side holes land on the BACK of the face shell (pink/white fleck)
    if q[1]<yw: q[1]=yw
    v.co=Vector(Mwi[:3,:3]@q+Mwi[:3,3]); v[dl].clear(); v[dl][hgi_]=1.0
    if q[2]<hd[2]-E('CAPDZ','0.03'): kill.append(v)   # temples stay covered (sky showed through there)
  capfaces=set(f for v in cv for f in v.link_faces)
  bmesh.ops.delete(bm,geom=kill,context='VERTS')
  hl=[(Mw[:3,:3]@np.array(l.vert.co)+Mw[:3,3],l[uvl].uv.copy()) for f in bm.faces if f not in capfaces for l in f.loops]
  hkd=cKDTree(np.array([h[0] for h in hl]))
  for f in bm.faces:
    if f in capfaces and f.is_valid:
      for l in f.loops:
        q=Mw[:3,:3]@np.array(l.vert.co)+Mw[:3,3]; l[uvl].uv=hl[hkd.query(q)[1]][1] if E('CAPTEX','0')>0 else (best[1]+Vector(((q[2]-hd[2])*E('CAPUVH','0.03'),np.arctan2(q[1]-hd[1],q[0]-hd[0])/6.2832*E('CAPUVW','0.006'))))   # small window of hair texture around the best texel: streaks, not a flat dome
  print('CAP ellipsoid axes mm',(ax_*1000).round(1))
# inner plug (rig frame, Head-only, goes through the same head transform as the hair): sphere shrink-wrapped from inside to just under
# the scan face + hair. The scan face is a thin shell: through the hair's scan holes the camera saw its BACK (pink/white temple fleck)
if E('PLUG','1')>0:
  Mw=np.array(src.matrix_world); Mwi=np.linalg.inv(Mw); dgp=bpy.context.evaluated_depsgraph_get()
  pc_=hd+np.array([0,-E('PLUGY','0.03'),E('PLUGZ','0.05')]); tb=[BVHTree.FromBMesh(bm),BVHTree.FromObject(src,dgp)]
  dl=bm.verts.layers.deform.verify(); hgi_=src.vertex_groups['Head'].index; rmax=E('PLUGMAX','0.072')
  ret=bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=44,radius=1.0); pv=ret['verts']; pf=set(f for v in pv for f in v.link_faces)
  pcl=Vector(Mwi[:3,:3]@pc_+Mwi[:3,3])
  for v in pv:
    u=np.array(v.co); u/=np.linalg.norm(u); rr=rmax+0.05; ul=Vector(Mwi[:3,:3]@u).normalized()
    for t_ in tb:
      hit=t_.ray_cast(pcl,ul,rmax+0.05)
      if hit[0] is not None: rr=min(rr,float(np.linalg.norm(Mw[:3,:3]@np.array(hit[0]-pcl))))
    inset=E('PLUGINF','0.015') if u[1]<-0.3 else E('PLUGIN','0.004')
    w_=pc_+u*max(min(rr-inset,rmax),0.01); v.co=Vector(Mwi[:3,:3]@w_+Mwi[:3,3]); v[dl].clear(); v[dl][hgi_]=1.0
  for f in pf:
    for l in f.loops: l[uvl].uv=best[1]
  print('PLUG verts',len(pv))
bm.to_mesh(ho.data); bm.free(); hm=ho.data
# hair-only material
mat=hm.materials[0].copy(); mat.name='teen_hair'; bs=mat.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=E('ROUGH','0.75')
for k in ('Specular IOR Level','Specular'):
  if k in bs.inputs: bs.inputs[k].default_value=E('SPEC','0.25')
hm.materials.clear(); hm.materials.append(mat)
# tone (COLOR_0 multiply, linear): TONE<1 darkens the light-brown scan hair toward dark brown
col=hm.color_attributes.get('Color')
if col is not None:
  cc=np.array([d.color[:] for d in col.data]).reshape(-1,4); cc[:,:3]*=E('TONE','1.0')
  if E('LEVEL','0')>0:
    # t5: hair lighter grey-brown in places with near-black slabs, colour swinging as she turns -> even the texel lum per loop
    # toward the hair median (linear gain, smoothed over welded positions), the multiply can only darken so TONE is the headroom
    huv=np.array([d.uv[:] for d in hm.uv_layers.active.data]); hvi=np.array([l.vertex_index for l in hm.loops])
    ll=Lp[np.clip((huv[:,1]*H).astype(int),0,H-1),np.clip((huv[:,0]*W).astype(int),0,W-1)]
    lv_=np.zeros(len(hm.vertices)); n_=np.zeros(len(hm.vertices)); np.add.at(lv_,hvi,ll); np.add.at(n_,hvi,1); lv_/=np.maximum(n_,1)
    hed=np.array([e.vertices[:] for e in hm.edges])
    for _ in range(int(E('LEVSM','3'))):
      a_=lv_.copy(); m_=np.ones_like(lv_); np.add.at(a_,hed[:,0],lv_[hed[:,1]]); np.add.at(a_,hed[:,1],lv_[hed[:,0]]); np.add.at(m_,hed[:,0],1); np.add.at(m_,hed[:,1],1); lv_=a_/m_
    med=np.median(lv_); g_=np.clip((med/np.maximum(lv_,1e-3))**2.2,E('LEVMIN','0.45'),1.0/max(E('TONE','1.0'),1e-3))
    cc[:,:3]*=g_[hvi][:,None]*E('LEVEL','1'); cc[:,:3]=np.minimum(cc[:,:3],1.0); print('LEVEL median lum',round(float(med),3),'gain p10/50/90',np.percentile(g_,[10,50,90]).round(2))
  col.data.foreach_set('color',cc.ravel())
for p in hm.polygons: p.use_smooth=True
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=ho; ho.select_set(True)
try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as ex: print('CLR',ex)
for m_ in list(ho.modifiers): ho.modifiers.remove(m_)
if E('NSM','10')>0:
  mod=ho.modifiers.new('ns','SMOOTH'); mod.factor=0.5; mod.iterations=int(E('NSM','10')); bpy.ops.object.modifier_apply(modifier='ns')
# move into the dressed frame: Head-weighted part by the UV-fitted head similarity, rest by the body scale
ua=np.array([d.uv[:] for d in me.uv_layers.active.data]); vA=np.array([l.vertex_index for l in me.loops])
dme=dsc.data; Md=np.array(dsc.matrix_world); Xd=np.array([v.co for v in dme.vertices]); Xdw=(np.c_[Xd,np.ones(len(Xd))]@Md.T)[:,:3]
ub=np.array([d.uv[:] for d in dme.uv_layers.active.data]); vB=np.array([l.vertex_index for l in dme.loops])
kd=cKDTree(ua); dd,ii=kd.query(ub); ok=dd<1e-5; Pa=Xw[vA[ii[ok]]]; Qb=Xdw[vB[ok]]
s_=Pa[:,2]>hd[2]-0.04; p_=Pa[s_]; q_=Qb[s_]; pc=p_.mean(0); qc=q_.mean(0); sH=np.sqrt(((q_-qc)**2).sum()/((p_-pc)**2).sum())
U,S,Vt=np.linalg.svd((q_-qc).T@(p_-pc)); RH=U@Vt; tH=qc-sH*pc@RH.T
sB=bon(arm,'spine_03')[2]/bon(rig_arm,'spine_03')[2]; print('head s',round(sH,4),'t',tH.round(4),'body s',round(sB,4))
Mh=np.array(ho.matrix_world); Mhi=np.linalg.inv(Mh)
gi={g.name:g.index for g in ho.vertex_groups}; hgi=gi.get('Head')
Y=np.array([v.co for v in hm.vertices]); Yw=(np.c_[Y,np.ones(len(Y))]@Mh.T)[:,:3]
wH=np.array([sum(g.weight for g in v.groups if g.group==hgi) for v in hm.vertices])
YH=sH*Yw@RH.T+tH; YB=Yw*sB; Yn=wH[:,None]*YH+(1-wH[:,None])*YB
# push out of the coat (and the dressed body): horizontal ray from the body axis through each low hair vertex,
# the vertex must sit GAP outside the outermost cloth hit (coat normals are not reliable; nearest-point tests missed hair inside the collar)
gap=E('GAP','0.006'); dg=bpy.context.evaluated_depsgraph_get(); pushed=0
ax=bon(arm,'spine_03'); zc=bon(arm,'Head')[2]-E('PUSHTOP','0.02')
bvhs=[]
for nm in [n for n in os.environ.get('COLLIDE','hide_coat_ama_long,dress_body,hide_coat_ama_long_cuffband').split(',') if n in bpy.data.objects]:
  co=bpy.data.objects[nm]; bvhs.append((np.array(co.matrix_world),np.linalg.inv(np.array(co.matrix_world)),BVHTree.FromObject(co,dg)))
for k in range(len(Yn)):
  if Yn[k,2]>zc: continue
  o_=np.array([ax[0],ax[1],Yn[k,2]]); dv=Yn[k]-o_; dv[2]=0; r=np.linalg.norm(dv)
  if r<1e-4: continue
  dv/=r; far=0.0
  for Mc,Mci,bvh in bvhs:
    ol=Mci[:3,:3]@(o_+dv*(r+E('MAXPUSH','0.03')))+Mci[:3,3]; dl=Mci[:3,:3]@(-dv); dl/=np.linalg.norm(dl)
    hit=bvh.ray_cast(Vector(ol),Vector(dl),r+E('MAXPUSH','0.03'))
    if hit[0] is not None:
      hw=Mc[:3,:3]@np.array(hit[0])+Mc[:3,3]; far=max(far,float((hw-o_)@dv))
  if far>0 and r<far+gap and far+gap-r<E('MAXPUSH','0.03'):   # T-pose sleeves: the outermost hit sideways is the arm, not the coat under the hair (bar past the shoulders)
    Yn[k]=o_+dv*(far+gap)+np.array([0,0,Yn[k,2]-o_[2]])*0; Yn[k,2]=o_[2]; pushed+=1
print('pushed',pushed)
Yl=(np.c_[Yn,np.ones(len(Yn))]@Mhi.T)[:,:3]; hm.vertices.foreach_set('co',Yl.ravel()); hm.update()
# parent to the dressed armature (vertex groups match by bone name)
ho.parent=arm; ho.matrix_parent_inverse=np.linalg.inv(np.array(arm.matrix_world)).tolist() if False else ho.matrix_parent_inverse
mw=ho.matrix_world.copy(); ho.parent=arm; ho.matrix_world=mw
md=ho.modifiers.new('Armature','ARMATURE'); md.object=arm
# dressed scan: drop faces that are hair now
kdA=cKDTree(ua); hairloopA=np.zeros(len(ua),bool)
for p in me.polygons:
  if hair[p.index]: hairloopA[list(p.loop_indices)]=True
db=bmesh.new(); db.from_mesh(dme); uvb=db.loops.layers.uv.active; kill=[]
for f in db.faces:
  u=np.mean([l[uvb].uv[:] for l in f.loops],0); d_,i_=kdA.query([l[uvb].uv[:] for l in f.loops])
  if (d_<1e-5).all() and hairloopA[i_].all(): kill.append(f)
# pale scan-hole rims (white/grey texels) left on the head after the hair moved out = the white flakes over the ears
hdd=bon(arm,'Head'); nwhite=0
for f in db.faces:
  if f in kill: continue
  c=Md[:3,:3]@np.array(f.calc_center_median())+Md[:3,3]; d_=c-hdd; frd=-d_[1]/max(np.hypot(d_[0],d_[1]),1e-6)
  if c[2]<hdd[2]-E('WHDZ','0.04') or (frd>E('WHFR','0.45') and abs(d_[0])<E('WHX','0.055')): continue   # temples count, the face oval doesn't
  r,g,b=texel(np.mean([l[uvb].uv[:] for l in f.loops],0)); mx=max(r,g,b); sat=(mx-min(r,g,b))/max(mx,1e-4)
  if (r+g+b)/3>E('WHL','0.42') and sat<E('WHS','0.25'): kill.append(f); nwhite+=1
nea=0
if E('EARCUT','1')>0:
  for f in db.faces:
    if f in kill: continue
    c=Md[:3,:3]@np.array(f.calc_center_median())+Md[:3,3]; d_=c-hdd; frd=-d_[1]/max(np.hypot(d_[0],d_[1]),1e-6)
    if abs(d_[0])>E('EARX','0.058') and frd<E('EARFR','0.55') and hdd[2]-E('EARLO','0.06')<c[2]<hdd[2]+E('EARHI','0.06'): kill.append(f); nea+=1
print('pale head faces removed',nwhite,'ear faces',nea)
bmesh.ops.delete(db,geom=kill,context='FACES'); db.to_mesh(dme); db.free(); print('dressed scan hair faces removed',len(kill))
for o in rig_objs: bpy.data.objects.remove(o,do_unlink=True)
print('TEEN_HAIR verts',len(hm.vertices),'faces',len(hm.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
