# pt.py DIR kit|street OUT.exr spp : the same shapes and the same surfaces, lit as light behaves
import os,bpy,sys,json,numpy as np,math,mathutils,time
D,what,out,spp=sys.argv[1:5]; J=json.load(open(D+'/info.json')); sund=[float(x) for x in sys.argv[5].split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
T=np.fromfile(D+'/geo.bin','<f4').reshape(-1,3,3); org=np.array(J['pos'],float)

if what=='kit':   # the net over the west window lets light through; here it is taken away
    H=np.array(J['home']); q=T.mean(1)-H; net=(q[:,0]<-5.6)&(q[:,0]>-5.99)&(q[:,1]>1.02)&(q[:,1]<2.27)&(np.ptp(T[...,0],axis=1)<.03)&(np.abs(q[:,2]-(1.35))<.6); print('net',net.sum()); T=T[~net]
T=T-org; T=np.stack([T[...,0],-T[...,2],T[...,1]],-1)
a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1); T=T[a>1e-10]; n=len(T)
def img(f):
    i=bpy.data.images.load(f'{D}/{f}.png'); i.colorspace_settings.name='Non-Color'; w,h=i.size; b=np.empty(w*h*4,'f4'); i.pixels.foreach_get(b); return i,b.reshape(h,w,4)
# what light bounces off: nearest look from the middle of the place
cen=np.array([J['home'][0]-2.0,J['home'][1]+1.5,J['home'][2]+0.2])-org if what=='kit' else np.zeros(3); cen=np.array([cen[0],-cen[2],cen[1]])
P=T.mean(1)-cen; col=np.full((n,3),0.25,'f4'); best=np.full(n,-1.0)
for k in range(6):
    m=np.array(J['cube'][k]).reshape(4,4).T; X,Y,Z=[np.array([v[0],-v[2],v[1]]) for v in (m[:3,0],m[:3,1],-m[:3,2])]
    x,y,z=P@X,P@Y,P@Z; ok=(z>1e-3)&(np.abs(x)<=z)&(np.abs(y)<=z); _,B=img(f'c{k}_0'); h,w=B.shape[:2]
    u=np.clip((x[ok]/z[ok]*.5+.5)*w,0,w-1).astype(int); v=np.clip((y[ok]/z[ok]*.5+.5)*h,0,h-1).astype(int); col[ok]=B[v,u,:3]**2
me=bpy.data.meshes.new('g'); me.vertices.add(n*3); me.vertices.foreach_set('co',T.astype('f4').ravel()); me.loops.add(n*3); me.loops.foreach_set('vertex_index',np.arange(n*3)); me.polygons.add(n); me.polygons.foreach_set('loop_start',np.arange(n)*3); me.update(calc_edges=True)
at=me.attributes.new('bounce','FLOAT_COLOR','FACE'); at.data.foreach_set('color',np.c_[col,np.ones(n)].astype('f4').ravel())
ob=bpy.data.objects.new('g',me); S.collection.objects.link(ob)
M=bpy.data.materials.new('m'); M.use_nodes=True; N=M.node_tree; L=N.links; N.nodes.clear(); A=N.nodes.new
tc=A('ShaderNodeTexCoord'); 
def tex(f): t=A('ShaderNodeTexImage'); t.image=img(f)[0]; t.interpolation='Linear'; t.extension='EXTEND'; L.new(tc.outputs['Window'],t.inputs[0]); return t.outputs[0]
def vm(op,a,b): v=A('ShaderNodeVectorMath'); v.operation=op; L.new(a,v.inputs[0]); (L.new(b,v.inputs[1]) if hasattr(b,'links') else setattr(v.inputs[1],'default_value',b)); return v.outputs[0]
al=tex('p0'); al=vm('MULTIPLY',al,al); nn=vm('SUBTRACT',vm('MULTIPLY',tex('p1'),(2,2,2)),(1,1,1)); sp=A('ShaderNodeSeparateXYZ'); L.new(nn,sp.inputs[0]); neg=A('ShaderNodeMath'); neg.operation='MULTIPLY'; neg.inputs[1].default_value=-1; L.new(sp.outputs[2],neg.inputs[0]); cb=A('ShaderNodeCombineXYZ'); L.new(sp.outputs[0],cb.inputs[0]); L.new(neg.outputs[0],cb.inputs[1]); L.new(sp.outputs[1],cb.inputs[2])
nz=A('ShaderNodeVectorMath'); nz.operation='NORMALIZE'; L.new(cb.outputs[0],nz.inputs[0])
rm=A('ShaderNodeSeparateXYZ'); L.new(tex('p2'),rm.inputs[0]); em=tex('p3'); em=vm('MULTIPLY',em,em)
b=A('ShaderNodeBsdfPrincipled'); L.new(al,b.inputs['Base Color']); L.new(rm.outputs[0],b.inputs['Roughness']); L.new(rm.outputs[1],b.inputs['Metallic']); L.new(nz.outputs[0],b.inputs['Normal']); L.new(em,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=1
d=A('ShaderNodeBsdfDiffuse'); vc=A('ShaderNodeAttribute'); vc.attribute_name='bounce'; L.new(vc.outputs['Color'],d.inputs[0]); lp=A('ShaderNodeLightPath'); mx=A('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); L.new(d.outputs[0],mx.inputs[1]); L.new(b.outputs[0],mx.inputs[2]); o=A('ShaderNodeOutputMaterial'); L.new(mx.outputs[0],o.inputs[0]); me.materials.append(M)
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; g=W.node_tree; bg=g.nodes['Background']; sky=g.nodes.new('ShaderNodeTexSky'); sky.sky_type='NISHITA'; sky.sun_disc=False; v=mathutils.Vector((sund[0],-sund[2],sund[1])).normalized(); sky.sun_elevation=math.asin(v.z); sky.sun_rotation=math.atan2(v.x,v.y); sky.air_density=1.2; sky.dust_density=2.5; g.links.new(sky.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.0
l=bpy.data.lights.new('s','SUN'); l.energy=22; l.color=(1,.88,.72); l.angle=math.radians(0.6); so=bpy.data.objects.new('s',l); so.rotation_euler=v.to_track_quat('Z','Y').to_euler(); S.collection.objects.link(so)
# the earth outside
bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,(J['home'][1]-org[1]) - (0.75 if what=='kit' else 0.3))); pl=bpy.context.object; pm=bpy.data.materials.new('e'); pm.diffuse_color=(.2,.2,.15,1); pm.use_nodes=True; pm.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.2,.19,.15,1); pl.data.materials.append(pm); pl.visible_camera=False
c=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',c); S.collection.objects.link(co); S.camera=co; m=np.array(J['m']).reshape(4,4).T; R=np.array([[1,0,0],[0,0,-1],[0,1,0]]); mm=np.eye(4); mm[:3,:3]=R@m[:3,:3]; co.matrix_world=mathutils.Matrix(mm.tolist()); c.sensor_fit='VERTICAL'; c.angle=math.radians(J['fov']); c.clip_start=.03; c.clip_end=2000
r=S.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y=J['w'],J['h']; r.film_transparent=True; y=S.cycles; y.samples=int(spp); y.use_denoising=True; y.max_bounces=10; y.diffuse_bounces=8; y.sample_clamp_indirect=20; y.use_adaptive_sampling=True; y.adaptive_threshold=.03; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; r.image_settings.color_mode='RGBA'; r.filepath=out; r.resolution_percentage=int(sys.argv[6]) if len(sys.argv)>6 else 100
exec(open('/tmp/w9/extra.py').read())
t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',round(time.time()-t))
