# relaxed finger curl baked into the REST pose (clip finger tracks are dropped in game: CMU mocap fingers are flat/splayed)
import bpy,sys,math,os
a=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=a[:2]; AX=a[2] if len(a)>2 else 'X'; DEG=[float(x) for x in (a[3] if len(a)>3 else '20,28,18').split(',')]; TH=float(a[4]) if len(a)>4 else 10
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
for pb in arm.pose.bones:
  n=pb.name
  for f in ('index','middle','ring','pinky'):
    for k,d in zip(('_01_','_02_','_03_'),DEG):
      if n.startswith(f+k): pb.rotation_mode='XYZ'; pb.rotation_euler['XYZ'.index(AX[-1])]=math.radians(d)*(-1 if AX.startswith('-') else 1)
  ADD=float(os.environ.get('ADD','0'))
  for f,w in (('index_01_',1.0),('ring_01_',-0.7),('pinky_01_',-1.5)):
    if n.startswith(f) and ADD:
      sg=float(os.environ.get('SGL','1')) if n.endswith('_l') else -1
      pb.rotation_mode='XYZ'; pb.rotation_euler[2]+=math.radians(ADD*w*sg)
  if n.startswith('thumb_02_') or n.startswith('thumb_03_'): pb.rotation_mode='XYZ'; pb.rotation_euler['XYZ'.index(AX[-1])]=math.radians(TH)*(-1 if AX.startswith('-') else 1)
bpy.context.view_layer.update()
meshes=[o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers)]
for o in meshes:
  bpy.context.view_layer.objects.active=o
  m=[m for m in o.modifiers if m.type=='ARMATURE'][0]; nm=m.name
  # keep shape keys out: none expected
  bpy.ops.object.modifier_copy(modifier=nm); bpy.ops.object.modifier_apply(modifier=nm)
bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
import os
TONE=os.environ.get('HAND_TONE')
if TONE:
  t=[float(x) for x in TONE.split(',')]
  for o in bpy.data.objects:
    if o.name.startswith('dress_body'):
      for m in o.data.materials:
        b=m.node_tree.nodes.get('Principled BSDF'); i=b.inputs['Base Color']
        if i.is_linked:
          src=i.links[0].from_socket; mix=m.node_tree.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs['Factor'].default_value=1.0
          m.node_tree.links.new(src,mix.inputs[6]); mix.inputs[7].default_value=(t[0],t[1],t[2],1); m.node_tree.links.new(mix.outputs[2],i)
        else: i.default_value=(i.default_value[0]*t[0],i.default_value[1]*t[1],i.default_value[2]*t[2],1)
print('CURL',AX,DEG,len(meshes))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
