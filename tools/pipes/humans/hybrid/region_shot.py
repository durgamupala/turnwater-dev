# Close-up judge shots of one body region from N sides, game sky (env_late_afternoon, rot 120, AgX MHC, expo .9).
#   blender -b -P region_shot.py -- IN.glb OUTPREFIX   env REGION neck|chin|hands_l|hands_r|wrist_l|wrist_r|torso|hips|legs|feet|shoulders|full
#   ARMS_DOWN deg (65 = T-pose arms hang at the sides), HIDE 'fur_,coils' name parts, VIEWS '0 1 2 3 4 5 6 7', RX RY SPP, DIST m
import bpy, sys, os, math, json
from mathutils import Vector, Euler
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
for ex in [x for x in E('EXTRA', '').split(',') if x]:  # extra glbs (hair coils) at rest pose
  bpy.ops.import_scene.gltf(filepath=ex)
for o in [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('Icosphere')]: bpy.data.objects.remove(o, do_unlink=True)  # importer bone shapes (orange specks)
if E('ACTION_GLB'):  # pose from a clip (e.g. game tribe_motion.glb, meshopt-decoded): ACTION name part, FRAME
  before = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=E('ACTION_GLB'))
  for o in [o for o in sc.objects if o.type == 'ARMATURE' and o != arm]: bpy.data.objects.remove(o)
  act = next(a for a in bpy.data.actions if a not in before and E('ACTION', 'Walk') in a.name)
  arm.animation_data_create(); arm.animation_data.action = act
  if hasattr(arm.animation_data, 'action_suitable_slots') and arm.animation_data.action_suitable_slots:
    arm.animation_data.action_slot = arm.animation_data.action_suitable_slots[0]
  sc.frame_set(int(float(E('FRAME', '0')))); bpy.context.view_layer.update(); print('ACTION', act.name, E('FRAME', '0'))
if E('FRAME') and not E('ACTION_GLB'):  # glb carries its own clip (tools: addclip.mjs)
  sc.frame_set(int(float(E('FRAME')))); bpy.context.view_layer.update(); print('FRAME', E('FRAME'), arm.animation_data and arm.animation_data.action)
if E('BONE_OFS'):  # game-side bend added after the clip, 'spine_02:5,neck_01:10,Head:-10' (deg about local x); freezes the pose
  keep = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
  if arm.animation_data: arm.animation_data.action = None
  for pb in arm.pose.bones: pb.matrix_basis = keep[pb.name]
  from mathutils import Matrix
  for kv in E('BONE_OFS').split(','):
    b, d = kv.split(':'); pb = arm.pose.bones.get(b)
    if pb: pb.matrix_basis = pb.matrix_basis @ Matrix.Rotation(math.radians(float(d)), 4, 'X')
  bpy.context.view_layer.update(); print('BONE_OFS', E('BONE_OFS'))
if E('HAIR_SOFT', '1') == '1':  # glTF alpha MASK imports as a hard round/compare on alpha; the game uses alphaToCoverage
  for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree
    for l in list(nt.links):
      if l.to_socket.name == 'Alpha' and l.from_node.type == 'MATH' and l.from_node.inputs[0].is_linked:
        src = l.from_node.inputs[0].links[0].from_socket; nt.links.new(src, l.to_socket)
ad = float(E('ARMS_DOWN', '0'))
if ad:
  for s, sg in (('l', -1), ('r', 1)):
    pb = arm.pose.bones.get('upperarm_' + s)
    if pb:
      pb.rotation_mode = 'XYZ'
      # rotate about the bone's own axis that swings it down: try local Z first, keep the one that lowers the hand
      best = None
      for ax in range(3):
        for sign in (1, -1):
          r = [0, 0, 0]; r[ax] = math.radians(ad) * sign; pb.rotation_euler = r; bpy.context.view_layer.update()
          z = (arm.matrix_world @ arm.pose.bones['hand_' + s].head).z
          if best is None or z < best[0]: best = (z, list(r))
      pb.rotation_euler = best[1]; bpy.context.view_layer.update()
if E('IDPASS') == 'mat':  # flat colour per material slot of the scan (hair shell vs skin vs band)
  import colorsys
  for o in [o for o in sc.objects if o.type == 'MESH' and o.name.endswith('_scan')]:
    for k in range(len(o.data.materials)):
      rgb = colorsys.hsv_to_rgb((k * 0.618) % 1, 0.9, 1); print('IDMAT', k, o.data.materials[k] and o.data.materials[k].name, [int(255 * x) for x in rgb])
      m = bpy.data.materials.new('idm%d' % k); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
      em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*rgb, 1); out = nt.nodes.new('ShaderNodeOutputMaterial')
      nt.links.new(em.outputs[0], out.inputs[0]); o.data.materials[k] = m
elif E('IDPASS'):
  import colorsys; ms = [o for o in sc.objects if o.type == 'MESH']
  for k, o in enumerate(ms):
    rgb = colorsys.hsv_to_rgb((k * 0.618) % 1, 0.9, 1); print('IDCOL', o.name, [int(255 * x) for x in rgb])
    m = bpy.data.materials.new('id_' + o.name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*rgb, 1); out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs[0]); o.data.materials.clear(); o.data.materials.append(m)
if E('FLAT'):  # debug: plain grey diffuse on the named meshes (geometry vs texture: facets show, texels don't)
  m = bpy.data.materials.new('flat'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.35, .3, .27, 1)
  for o in [o for o in sc.objects if o.type == 'MESH' and any(h in o.name for h in E('FLAT').split(','))]:
    for i in range(len(o.data.materials)): o.data.materials[i] = m
if E('BACKFACE'):  # debug: front faces grey, back faces red (inverted shells / holes seen from inside)
  m = bpy.data.materials.new('bf'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
  g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
  mx.inputs[6].default_value = (.5, .5, .5, 1); mx.inputs[7].default_value = (1, 0, 0, 1)
  em = nt.nodes.new('ShaderNodeEmission'); out = nt.nodes.new('ShaderNodeOutputMaterial')
  nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(mx.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
  for o in [o for o in sc.objects if o.type == 'MESH']:
    o.data.materials.clear(); o.data.materials.append(m)
for o in sc.objects:
  if E('HIDE') and any(h in o.name for h in E('HIDE').split(',')): o.hide_render = True
P = lambda b: arm.matrix_world @ arm.pose.bones[b].head
R = E('REGION', 'neck')
T = {'neck': lambda: (P('neck_01') * 0.8 + P('Head') * 0.2 + Vector((0, -0.02, -0.01)), 0.42), 'chin': lambda: (P('Head') + Vector((0, -0.05, 0.0)), 0.3),
     'shoulders': lambda: ((P('upperarm_l') + P('upperarm_r')) / 2, 0.75), 'torso': lambda: (P('spine_02'), 0.85),
     'hips': lambda: (P('pelvis'), 0.85), 'fingers_l': lambda: ((P('middle_01_l') + P('middle_03_l')) / 2, 0.26), 'fingers_r': lambda: ((P('middle_01_r') + P('middle_03_r')) / 2, 0.26), 'hands_l': lambda: (P('hand_l'), 0.35), 'hands_r': lambda: (P('hand_r'), 0.35),
     'wrist_l': lambda: (P('hand_l') * 0.7 + P('lowerarm_l') * 0.3, 0.3), 'wrist_r': lambda: (P('hand_r') * 0.7 + P('lowerarm_r') * 0.3, 0.3),
     'legs': lambda: ((P('calf_l') + P('calf_r')) / 2 + Vector((0, 0, 0.1)), 1.3), 'feet': lambda: ((P('foot_l') + P('foot_r')) / 2, 0.6),
     'full': lambda: (P('spine_01'), 2.6)}[R]
c, d = T(); d = float(E('DIST', d)); c = c + Vector((0, 0, float(E('CZ', '0'))))  # CZ: lift/drop the target (m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; t = nt.nodes.new('ShaderNodeTexEnvironment')
t.image = bpy.data.images.load('/home/user/tw/public/sky/env_late_afternoon.hdr'); nt.links.new(t.outputs['Color'], nt.nodes['Background'].inputs[0])
mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); mp.inputs['Rotation'].default_value[2] = math.radians(120)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; cam.data.clip_start = 0.01
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(E('SPP', '64')); sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 64
sc.render.resolution_x = int(E('RX', '900')); sc.render.resolution_y = int(E('RY', '900'))
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.9
el = math.radians(float(E('ELEV', '5')))
for i in [int(x) for x in E('VIEWS', '0 1 2 3 4 5 6 7').split()]:
  y = math.radians(45 * i); cam.location = c + Vector((math.sin(y) * math.cos(el) * d, -math.cos(y) * math.cos(el) * d, math.sin(el) * d))
  cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = '%s_%d.png' % (A[1], i); bpy.context.view_layer.update()
  json.dump({'loc': list(cam.location), 'mat': [list(r) for r in cam.matrix_world], 'lens': cam.data.lens, 'sensor': cam.data.sensor_width, 'rx': sc.render.resolution_x, 'ry': sc.render.resolution_y}, open(sc.render.filepath + '.cam.json', 'w'))
  if E('NORENDER') != '1': bpy.ops.render.render(write_still=True)
print('REGION_SHOT', R, A[1])
