import bpy,sys,math
from mathutils import Vector
A=sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=A[0]); sc=bpy.context.scene; O=bpy.data.objects
for k in ('fallen','inside_gate'): 
    if k in O: O[k].hide_render=True
for m in bpy.data.materials:  # one-sided, as in the game
    if not m.use_nodes: continue
    t=m.node_tree; out=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL']
    if not out or not out[0].inputs[0].links: continue
    s=out[0].inputs[0].links[0].from_socket; g=t.nodes.new('ShaderNodeNewGeometry'); x=t.nodes.new('ShaderNodeMixShader'); tr=t.nodes.new('ShaderNodeBsdfTransparent'); t.links.new(g.outputs['Backfacing'],x.inputs[0]); t.links.new(s,x.inputs[1]); t.links.new(tr.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],out[0].inputs[0])
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.75,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.9; sc.world=w; c=bpy.data.cameras.new('c'); o=O.new('c',c); sc.collection.objects.link(o); sc.camera=o; c.sensor_fit='VERTICAL'; c.clip_start=.05
l=bpy.data.lights.new('f','POINT'); l.energy=float(A[3]) if len(A)>3 else 60; l.shadow_soft_size=.5; lo=O.new('f',l); sc.collection.objects.link(lo)
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; sc.cycles.transparent_max_bounces=8; sc.render.resolution_x=400; sc.render.resolution_y=400; sc.render.resolution_percentage=100; sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='JPEG'; sc.render.use_persistent_data=True
W=lambda s,y,w: Vector((w,-s,y))
for i,q in enumerate(A[2].split(';')):
    q=[float(v) for v in q.split(',')]; o.location=W(*q[:3]); o.rotation_euler=(W(*q[3:6])-o.location).to_track_quat('-Z','Y').to_euler(); c.angle=math.radians(q[6]); lo.location=o.location; sc.render.filepath=A[1]+'_%02d.jpg'%i; bpy.ops.render.render(write_still=True)
