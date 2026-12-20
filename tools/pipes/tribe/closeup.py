# Defect close-ups of one rigged person (owner rule 20 Dec: hands, wrists, neck, seams, legs from 8 sides, full res).
#   blender -b -P closeup.py -- PERSON.glb OUT.jpg [CLIP] [FRAC] [RES]
# Rows: right hand+wrist, left hand+wrist, neck+jaw, torso (garment seams), legs (knees to feet). Columns: 8 sides,
# 45 deg apart starting from the front (front = foot->ball direction). MOTION env = skinned motion glb for the clip.
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = A[0], A[1]; CLIP = A[2] if len(A) > 2 else ''; FRAC = float(A[3]) if len(A) > 3 else 0.3
RES = int(A[4]) if len(A) > 4 else 320
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
MOT = os.environ.get('MOTION')
if MOT:
  b1 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
  for o in [o for o in bpy.data.objects if o not in b1]: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
act = ([a for a in bpy.data.actions if a.name.startswith(CLIP)] or [None])[-1] if CLIP else None
if act:
  arm.animation_data.action = act
  try:
    if act.slots: arm.animation_data.action_slot = act.slots[0]
  except Exception: pass
  f0, f1 = act.frame_range; sc.frame_set(int(f0 + (f1 - f0) * FRAC))
bpy.context.view_layer.update()
J = lambda n: arm.matrix_world @ arm.pose.bones[n].head
fw = Vector((0, 0, 0))
for sd in ('_l', '_r'): fw += J('ball' + sd) - J('foot' + sd)
fw.z = 0; fw.normalize(); Y0 = math.degrees(math.atan2(fw.x, -fw.y))
H = J('Head').z
regions = [('hand_r', J('middle_01_r'), 0.7), ('hand_l', J('middle_01_l'), 0.7),
           ('neck', J('neck_01'), 0.8), ('torso', (J('spine_02') + J('spine_03')) / 2, 1.0),
           ('legs', (J('calf_l') + J('calf_r')) / 2, 1.25)]
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, min(J('ball_l').z, J('ball_r').z) - 0.05))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.6, 0.62, 0.66, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(45), 0, math.radians(30))); bpy.context.object.data.energy = 3.0
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', '24')); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x = sc.render.resolution_y = RES
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
tmp = OUT + '.parts'; os.makedirs(tmp, exist_ok=True); rows = []
for name, c, dist in regions:
  row = []
  for k in range(8):
    y = math.radians(Y0 + 45 * k); d = Vector((math.sin(y), -math.cos(y), 0.12)).normalized()
    cam.location = c + d * dist * (H / 1.5); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = os.path.join(tmp, '%s_%d.png' % (name, k)); sc.render.filepath = p; bpy.ops.render.render(write_still=True); row.append(p)
  rows.append(row)
from PIL import Image, ImageDraw
sheet = Image.new('RGB', (RES * 8, RES * len(rows)), (40, 40, 40)); dr = ImageDraw.Draw(sheet)
for r, row in enumerate(rows):
  for k, p in enumerate(row): sheet.paste(Image.open(p).convert('RGB'), (k * RES, r * RES))
  dr.text((6, r * RES + 4), regions[r][0], fill=(255, 255, 0))
sheet.save(OUT, quality=90); print('CLOSEUP', OUT, sheet.size)
