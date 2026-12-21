# Ama r24: modelled cloth headwrap over the scan band + shell clean-up (post-process on the rNN fig shell glb)
import bpy,bmesh,sys,os,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]
E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o=bpy.data.objects['ama_scan']; me=o.data; M=np.array(o.matrix_world); Mi=np.linalg.inv(M)
mi={m.name:i for i,m in enumerate(me.materials)}
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
fm=np.array([p.material_index for p in me.polygons]); FV=[p.vertices[:] for p in me.polygons]
fc=np.array([Xw[list(v)].mean(0) for v in FV])
top=Xw[:,2].max()
# head sphere: least squares on scalp verts (band + shell) above z top-0.10
sv=np.unique(np.concatenate([FV[i] for i in np.where(np.isin(fm,[mi['era_band'],mi['hair_shell']]))[0]]))
S=Xw[sv]; S=S[S[:,2]>top-0.10]
A_=np.c_[2*S,np.ones(len(S))]; b_=(S**2).sum(1); sol=np.linalg.lstsq(A_,b_,rcond=None)[0]; C=sol[:3]; RS=np.sqrt(sol[3]+C@C)
print('sphere',C.round(4),round(RS,4))
def sph(P):
  d=P-C; r=np.linalg.norm(d,axis=-1); th=np.arctan2(d[...,0],-d[...,1]); el=np.arcsin(np.clip(d[...,2]/np.maximum(r,1e-9),-1,1)); return th,el,r
# band region in (th,el)
bf=np.where(fm==mi['era_band'])[0]; bth,bel,_=sph(fc[bf])
# face direction: skin faces at mid-face height
NT=120; TH=np.linspace(-np.pi,np.pi,NT,endpoint=False); low=np.full(NT,np.nan); cnt=np.zeros(NT)
for k,t in enumerate(TH):
  s=np.abs(np.angle(np.exp(1j*(bth-t))))<np.pi/NT*1.5
  cnt[k]=s.sum()
  if s.sum()>8: low[k]=np.percentile(bel[s],4)
span=cnt>8; print('band bins',span.sum(),'of',NT)
# span: largest circular run of band bins, widened
idx=np.where(span)[0]
on=np.zeros(NT,bool); on[idx]=True; on=ndimage.binary_closing(np.r_[on,on,on],iterations=4)[NT:2*NT]
lowf=low.copy(); ok=~np.isnan(lowf)
lowf=np.interp(np.arange(NT),np.r_[np.where(ok)[0]-NT,np.where(ok)[0],np.where(ok)[0]+NT],np.r_[lowf[ok],lowf[ok],lowf[ok]])
# cover every dark shell/band face above ZMIN in the front half (sawtooth teeth were shell, not band)
sf=np.where(np.isin(fm,[mi['era_band'],mi['hair_shell']]))[0]; sfc=fc[sf]; sfc=sfc[sfc[:,2]>E('ZMIN','1.535')]
sth,sel_,_=sph(sfc)
skf=fc[fm==mi['skin_scan']]; skf=skf[(skf[:,2]>C[2]+0.03)&(skf[:,2]<C[2]+0.07)]; fth,_,_=sph(skf); FD=np.angle(np.exp(1j*fth).mean()); print('face dir deg',np.degrees(FD))
for k,t in enumerate(TH):
  if abs(np.angle(np.exp(1j*(t-FD))))<np.radians(E('FSPAN','80')):
    s=np.abs(np.angle(np.exp(1j*(sth-t))))<np.pi/NT*1.5
    if s.sum()>2: lowf[k]=min(lowf[k],np.percentile(sel_[s],1))
lowf=ndimage.grey_erosion(lowf,size=5,mode='wrap')
lowf=ndimage.gaussian_filter1d(lowf,E('LSIG','4'),mode='wrap')-E('DROP','0.012')/RS   # front edge down 1.2 cm
WID=int(E('WIDEN','6')); on=ndimage.binary_dilation(np.r_[on,on,on],iterations=WID)[NT:2*NT]
# radius field over (th,el) from all scan verts (outer surface), smoothed
vth,vel,vr=sph(Xw); up=Xw[:,2]>C[2]-0.06
NE=40; ELs=np.linspace(lowf[on].min()-0.05,np.pi/2,NE)
Rg=np.full((NE,NT),np.nan)
for i,e in enumerate(ELs):
  se=up&(np.abs(vel-e)<0.06)
  for k,t in enumerate(TH):
    s=se&(np.abs(np.angle(np.exp(1j*(vth-t))))<0.07)
    if s.sum()>2: Rg[i,k]=np.percentile(vr[s],float(os.environ.get('RPCT','55')))
Rg=np.where(np.isnan(Rg),np.nanmedian(Rg),Rg); Rg=ndimage.gaussian_filter(Rg,(1.2,1.5),mode=('nearest','wrap'))
# wrap surface: columns over the span, rows from lower edge (hem) to the crown
ks=np.where(on)[0]
# order the span circularly starting after a gap
gap=np.where(~on)[0]; start=(gap[-1]+1)%NT if len(gap) else 0; order=[(start+j)%NT for j in range(NT) if on[(start+j)%NT]]
NR=int(E('NR','26')); TH_=TH[order]; L_=lowf[order]
V=[];UV=[];F=[]
from scipy.interpolate import RegularGridInterpolator
RI=RegularGridInterpolator((ELs,np.r_[TH,TH[0]+2*np.pi]),np.c_[Rg,Rg[:,:1]],bounds_error=False,fill_value=None)
TH2=np.where(TH_<TH[0],TH_+2*np.pi,TH_)
thick=E('THICK','0.004'); fold=E('FOLD','0.003')
arc=np.zeros(len(order))
from mathutils.bvhtree import BVHTree
from mathutils import Vector
dg=bpy.context.evaluated_depsgraph_get(); bvh=BVHTree.FromObject(o,dg)   # object space = world (identity checked)
RAW=np.zeros((len(order),NR)); DIRS=np.zeros((len(order),NR,3)); SS=np.zeros((len(order),NR))
for j in range(len(order)):
  for i in range(NR):
    s=i/(NR-1); e=L_[j]+(np.pi/2-0.02-L_[j])*(s**0.9); t=TH_[j]
    d=np.array([np.cos(e)*np.sin(t),-np.cos(e)*np.cos(t),np.sin(e)]); DIRS[j,i]=d; SS[j,i]=s
    st=C+d*0.30; hit=bvh.ray_cast(Vector(st),Vector(-d),0.30)
    RAW[j,i]=(0.30-hit[3]) if hit[0] is not None else np.nan
RAW=np.where(np.isnan(RAW),np.nanmedian(RAW),RAW)
RS_=np.maximum(ndimage.gaussian_filter(RAW,E('RSIG','1.5'),mode='nearest'),ndimage.grey_dilation(RAW,size=(3,3)))
RS_=ndimage.gaussian_filter(RS_,0.8,mode='nearest')
for j in range(len(order)):
  for i in range(NR):
    s=SS[j,i]; t=TH_[j]; e=0
    r=RS_[j,i]+thick; d=DIRS[j,i]
    # soft folds: diagonal ripples, fading at the crown and toward the hem roll
    r+=fold*np.sin(9*t+14*np.arcsin(d[2]))*np.sin(np.pi*min(1,s*1.4))*(1-s)**0.5
    V.append(C+r*d)
    UV.append((t*RS*4, s*0.5))
for j in range(len(order)-1):
  for i in range(NR-1):
    a0=j*NR+i; F.append((a0,a0+NR,a0+NR+1,a0+1))
# hem roll: tube along the lower edge
NTU=10; rr=E('HEM','0.0055'); hb=len(V)
for j in range(len(order)):
  p0=V[j*NR]; p1=V[j*NR+1]; up_=p1-p0; up_/=np.linalg.norm(up_); out=p0-C; out/=np.linalg.norm(out)
  cen=p0+out*rr*float(os.environ.get('HEMOUT','0.1'))
  for q in range(NTU):
    ang=2*np.pi*q/NTU; V.append(cen+rr*(np.cos(ang)*out+np.sin(ang)*up_)); UV.append((TH_[j]*RS*4, 0.55+q/NTU*0.1))
for j in range(len(order)-1):
  for q in range(NTU):
    a0=hb+j*NTU+q; a1=hb+j*NTU+(q+1)%NTU; F.append((a0,a1,a1+NTU,a0+NTU))
V=np.array(V); Vl=(np.c_[V,np.ones(len(V))]@Mi.T)[:,:3]
wm=bpy.data.meshes.new('ama_wrap'); wm.from_pydata([tuple(v) for v in Vl],[],F); wm.update()
for p in wm.polygons: p.use_smooth=True
ul=wm.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',np.array([UV[wm.loops[li].vertex_index] for li in range(len(wm.loops))]).ravel())
wo=bpy.data.objects.new('ama_wrap',wm); bpy.context.scene.collection.objects.link(wo); wo.parent=o.parent; wo.matrix_world=o.matrix_world.copy()
vg=wo.vertex_groups.new(name='Head'); vg.add(list(range(len(V))),1.0,'REPLACE')
am=next((m_ for m_ in o.modifiers if m_.type=='ARMATURE'),None)
if am: md=wo.modifiers.new('Armature','ARMATURE'); md.object=am.object
mat=bpy.data.materials.new('wrap_cloth'); mat.use_nodes=True; nt=mat.node_tree; bs=nt.nodes['Principled BSDF']
tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(os.environ.get('WTEX','/tmp/ah/buck_wear_smoked_buckskin_plain.png'))
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; tn=E('WTONE','0.75'); mx.inputs[7].default_value=(tn,tn*0.95,tn*0.9,1)
nt.links.new(tx.outputs[0],mx.inputs[6]); nt.links.new(mx.outputs[2],bs.inputs['Base Color'])
if os.path.exists('/tmp/ah/buck_brown_leather_n.png'):
  tn_=nt.nodes.new('ShaderNodeTexImage'); tn_.image=bpy.data.images.load('/tmp/ah/buck_brown_leather_n.png'); tn_.image.colorspace_settings.name='Non-Color'
  nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=0.6; nt.links.new(tn_.outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
bs.inputs['Roughness'].default_value=0.85
wm.materials.append(mat)
print('WRAP verts',len(V),'faces',len(F),'span bins',len(order))
# scan clean-up: band -> hair_shell (hidden under the wrap); shell/lock faces below floor / in the jaw-flap box / small islands deleted
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
for f in bm.faces:
  if f.material_index==mi['era_band']: f.material_index=mi['hair_shell']
ZF=E('ZFLOOR','1.43'); kill=set()
for f in bm.faces:
  if f.material_index in (mi['hair_shell'],mi['hair_lock']):
    c=M[:3,:3]@np.array(f.calc_center_median())+M[:3,3]
    if c[2]<ZF: kill.add(f)
    if os.environ.get('JAWBOX') and -0.115<c[0]<-0.085 and -0.115<c[1]<-0.085 and c[2]<1.435: kill.add(f)
bmesh.ops.delete(bm,geom=list(kill),context='FACES')
# islands of shell/lock < 60 faces (welded by position)
hs=[f for f in bm.faces if f.material_index in (mi['hair_shell'],mi['hair_lock'])]
key={v:tuple(np.round(np.array(v.co)/0.0004).astype(int)) for f in hs for v in f.verts}
from collections import defaultdict
byk=defaultdict(list)
for f in hs:
  for v in f.verts: byk[key[v]].append(f)
seen=set(); small=[]
for f in hs:
  if f in seen: continue
  comp=[f]; seen.add(f); st=[f]
  while st:
    g=st.pop()
    for v in g.verts:
      for h in byk[key[v]]:
        if h not in seen: seen.add(h); comp.append(h); st.append(h)
  if len(comp)<int(E('ISL','60')): small+=comp
bmesh.ops.delete(bm,geom=small,context='FACES')
bm.to_mesh(me); bm.free(); me.update(); print('SHELL cut floor/jaw',len(kill),'islands',len(small))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
