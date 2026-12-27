import bpy,sys,math,mathutils as M
sys.path.insert(0,'/tmp/w14'); import scene
S=scene.build(hi=True)
for o in S.objects:
    if o.type=='MESH': o.hide_render=o.name.endswith('_lo')
for m in bpy.data.objects['pier_hi'].data.materials:
    T=m.node_tree; b=[n for n in T.nodes if n.type=='BSDF_PRINCIPLED'][0]
    for l in list(b.inputs['Metallic'].links): T.links.remove(l)
    b.inputs['Metallic'].default_value=0
    for q in list(T.nodes):
        if q.type=='MIX': a=[l.from_socket for i in q.inputs for l in i.links if l.from_node.type=='TEX_IMAGE'][0]; T.links.new(a,b.inputs['Base Color'])
me=bpy.data.meshes.new('sea'); me.from_pydata([(-300,-20,.12),(300,-20,.12),(300,600,.12),(-300,600,.12)],[],[(0,1,2,3)]); o=bpy.data.objects.new('sea',me); S.collection.objects.link(o); m=bpy.data.materials.new('sea'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(.55,.72,.7,1); b.inputs['Roughness'].default_value=.05; b.inputs['Transmission Weight'].default_value=1; b.inputs['IOR'].default_value=1.33
n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.6; n.inputs['Detail'].default_value=6; tc=N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'],n.inputs['Vector']); bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.08; L.new(n.outputs[0],bu.inputs['Height']); L.new(bu.outputs[0],b.inputs['Normal']); me.materials.append(m)
g=.877; c=bpy.data.objects.new('cam',bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera=c; c.data.sensor_fit='VERTICAL'; c.data.angle=math.radians(62); c.location=(.62,-3,g+1.62); c.rotation_euler=(M.Vector((.4,8,g+1.05))-c.location).to_track_quat('-Z','Y').to_euler(); c.data.clip_end=2000
W=S.world; W.mist_settings.start=2; W.mist_settings.depth=62; W.mist_settings.falloff='QUADRATIC'; V=S.view_layers[0]; V.use_pass_mist=True
S.use_nodes=True; T=S.node_tree; T.nodes.clear(); R=T.nodes.new('CompositorNodeRLayers'); X=T.nodes.new('CompositorNodeMixRGB'); K=T.nodes.new('CompositorNodeComposite'); mu=T.nodes.new('CompositorNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=.8; T.links.new(R.outputs['Mist'],mu.inputs[0]); T.links.new(mu.outputs[0],X.inputs[0]); T.links.new(R.outputs['Image'],X.inputs[1]); X.inputs[2].default_value=(.52,.555,.59,1); T.links.new(X.outputs[0],K.inputs[0])
S.render.engine='CYCLES'; S.cycles.samples=40; S.cycles.use_denoising=True; S.cycles.max_bounces=6; S.render.resolution_x=786; S.render.resolution_y=1478; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.45; S.render.filepath='/tmp/w14/traced.png'; bpy.ops.render.render(write_still=True); print('DONE')
