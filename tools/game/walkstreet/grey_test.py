import bpy,sys,math; from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/home/user/walk/town.blend'); sc=bpy.context.scene; O=bpy.data.objects
grey='grey' in sys.argv; O['fallen'].hide_render=True
for n in bpy.data.materials['lit'].node_tree.nodes:
    if 'Emission Strength' in n.inputs: n.inputs['Emission Strength'].default_value=0
    if n.type=='EMISSION': n.inputs[1].default_value=0
c=bpy.data.cameras.new('c'); o=O.new('c',c); sc.collection.objects.link(o); sc.camera=o; o.location=(0,4,1.65); o.rotation_euler=(Vector((0,-20,1.6))-o.location).to_track_quat('-Z','Y').to_euler(); c.sensor_fit='VERTICAL'; c.angle=math.radians(60)
s=O['sun']; print('sun',s.data.energy,tuple(s.data.color),s.data.angle,[ (i.name,i.default_value if not hasattr(i.default_value,'__len__') else tuple(i.default_value)) for i in sc.world.node_tree.nodes['Background'].inputs],s.hide_render)
s.data.energy=5; s.data.color=(1,.80,.56); s.hide_render=False; b=sc.world.node_tree.nodes['Background']
if not b.inputs[0].is_linked: b.inputs[0].default_value=(.55,.68,.95,1)
b.inputs[1].default_value=.9
if grey: m=bpy.data.materials.new('g'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.42,.40,.37,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8; sc.view_layers[0].material_override=m
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=48; sc.cycles.use_denoising=True; sc.cycles.adaptive_threshold=.04; sc.render.resolution_x=590; sc.render.resolution_y=1092; sc.render.resolution_percentage=100; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.3
sc.render.image_settings.file_format='PNG'; sc.render.filepath='/tmp/film/pt_%s.png'%('grey' if grey else 'photo'); bpy.ops.render.render(write_still=True)
