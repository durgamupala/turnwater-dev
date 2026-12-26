HO=np.array(J['home'])-org
def B(x,y,z): q=HO+np.array([x,y,z]); return mathutils.Vector((q[0],-q[2],q[1]))
def chair(n,x,z,turn,dirt):
    was=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'/tmp/w9/ph/{n}/m.gltf'); new=[o for o in bpy.data.objects if o not in was]; bpy.context.view_layer.update()
    P=np.array([o.matrix_world@v.co for o in new if o.type=='MESH' for v in o.data.vertices]); lo,hi=P.min(0),P.max(0); print(n,(hi-lo).round(2),len(P)); k=.88/(hi-lo)[2]
    e=bpy.data.objects.new('e',None); S.collection.objects.link(e); m=mathutils.Matrix.Translation(B(x,0,z))@mathutils.Matrix.Rotation(turn,4,'Z')@mathutils.Matrix.Scale(k,4)@mathutils.Matrix.Translation(-mathutils.Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2])))
    for o in new:
        if o.parent is None: o.matrix_world=m@o.matrix_world
CH=sys.argv[7] if len(sys.argv)>7 else 'WoodenChair_01'
for x,z,t in ((-1.72,.34,.07),(-2.66,.37,-.10),(-1.75,1.56,math.pi+.05),(-2.62,1.53,math.pi-.12)): chair(CH,x,z,t,0)
# a cloth that falls by itself over the table
rng=np.random.default_rng(5); W_,D_=2.24,1.54; nx,ny=224,154; gx,gy=np.meshgrid(np.linspace(-W_/2,W_/2,nx),np.linspace(-D_/2,D_/2,ny)); 
wob=sum(a*np.sin(gx*fx+gy*fy+p) for a,fx,fy,p in zip(rng.uniform(.002,.006,14),rng.uniform(-22,22,14),rng.uniform(-22,22,14),rng.uniform(0,6,14)))
c0=B(-2.2,.775,.95); V=np.stack([gx*.985+c0.x+.02,gy*.985+c0.y-.015,c0.z+wob+.012],-1).reshape(-1,3); ii=np.arange(nx*ny).reshape(ny,nx); Fq=np.stack([ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]],-1).reshape(-1,4)
cm=bpy.data.meshes.new('cl'); cm.from_pydata(V.tolist(),[],Fq.tolist()); uv=cm.uv_layers.new(); lv=np.empty(len(cm.loops),int); cm.loops.foreach_get('vertex_index',lv); uv.data.foreach_set('uv',np.c_[gx.ravel()[lv]/.62,gy.ravel()[lv]/.62].astype('f4').ravel())
cl=bpy.data.objects.new('cl',cm); S.collection.objects.link(cl); cl.data.polygons.foreach_set('use_smooth',np.ones(len(Fq),bool))
bpy.ops.mesh.primitive_cube_add(size=1); tb=bpy.context.object; tb.scale=(1.6,.9,.04); tb.location=B(-2.2,.75-.02-.001,.95); bpy.context.view_layer.update(); bv=tb.modifiers.new('b','BEVEL'); bv.width=.006; bv.segments=2; tb.modifiers.new('c','COLLISION'); tb.collision.thickness_outer=.002; tb.collision.cloth_friction=25; tb.hide_render=True
mo=cl.modifiers.new('cloth','CLOTH'); st=mo.settings; st.quality=8; st.mass=.22; st.tension_stiffness=st.compression_stiffness=25; st.shear_stiffness=8; st.bending_stiffness=.05; st.air_damping=1.5; mo.collision_settings.collision_quality=4; mo.collision_settings.distance_min=.002; mo.collision_settings.use_self_collision=False; mo.point_cache.frame_end=70
t0=time.time(); C_='/tmp/w9/cloth.npy'
if not os.path.exists(C_):
  for f in range(1,71): S.frame_set(f)
print('cloth',round(time.time()-t0)); dg=bpy.context.evaluated_depsgraph_get(); ev=cl.evaluated_get(dg); q=np.empty(nx*ny*3,'f4'); ev.data.vertices.foreach_get('co',q); q=q.reshape(-1,3); cl.modifiers.clear()
if os.path.exists(C_): q=np.load(C_)
else: np.save(C_,q)
top_=B(0,.75,0).z; cr=np.zeros(nx*ny)   # it lay folded in the drawer
for a,v0 in ((gx,-.55),(gx,0),(gx,.56),(gy,.02)): d_=(a-v0).ravel(); cr+=.0022*np.exp(-(d_/.006)**2)-.0008*np.exp(-(d_/.03)**2)

def ridge(sc,seed,n=9):
    r=np.random.default_rng(seed); v=0
    for _ in range(n): a=r.uniform(0,math.pi); v=v+np.sin((gx*math.cos(a)+gy*math.sin(a))*sc*r.uniform(.6,1.5)+r.uniform(0,6)+1.6*np.sin((gx*math.sin(a)-gy*math.cos(a))*sc*.5+r.uniform(0,6)))
    v=v/n; return np.exp(-(v/.07)**2)
rd=.0026*ridge(14,1)+.0016*ridge(26,2)+.0009*ridge(50,3); rd=rd-rd.mean(); G_=q.reshape(ny,nx,3); du=np.gradient(G_,axis=1); dv=np.gradient(G_,axis=0); nn_=np.cross(du,dv); nn_/=np.linalg.norm(nn_,axis=-1,keepdims=True)+1e-9; nn_*=np.sign(nn_[...,2:3]+1e-6) if nn_[ny//2,nx//2,2]<0 else 1
q=(G_+nn_*rd[...,None]*np.where(G_[...,2:3]<top_-.02,2.2,1.0)).reshape(-1,3); q[:,2]+=.0012+cr; cm.vertices.foreach_set('co',q.ravel()); cm.update(); top=B(0,.75,0).z; print('hem',round(float(q[:,2].min()-top),3),'top',round(float(np.median(q[:,2])-top),4))
sd=cl.modifiers.new('s','SUBSURF'); sd.levels=sd.render_levels=1; so_=cl.modifiers.new('t','SOLIDIFY'); so_.thickness=.0012
def im2(f,cs): i=bpy.data.images.load(f); i.colorspace_settings.name=cs; return i
mc=bpy.data.materials.new('cl'); mc.use_nodes=True; N2=mc.node_tree; b2=N2.nodes['Principled BSDF']; g='/tmp/w9/ph/gingham_check_'
def T2(f,cs): t_=N2.nodes.new('ShaderNodeTexImage'); t_.image=im2(g+f+'.jpg',cs); return t_.outputs[0]
hs=N2.nodes.new('ShaderNodeHueSaturation'); N2.links.new(T2('d','sRGB'),hs.inputs['Color']); hs.inputs['Hue'].default_value=float(os.environ.get('HUE','.5')); hs.inputs['Saturation'].default_value=.75; N2.links.new(hs.outputs[0],b2.inputs['Base Color']); nm=N2.nodes.new('ShaderNodeNormalMap'); N2.links.new(T2('n','Non-Color'),nm.inputs['Color']); N2.links.new(nm.outputs[0],b2.inputs['Normal']); b2.inputs['Roughness'].default_value=.92; b2.inputs['Sheen Weight'].default_value=.15; cm.materials.append(mc)
