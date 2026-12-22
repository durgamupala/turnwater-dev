# 6 m phone-distance check of one rigged person, 8 sides (blender -b -P far.py -- PERSON.glb OUT.jpg [CLIP] [FRAC])
#   blender -b -P eight.py -- PERSON.glb OUT.jpg [CLIP] [FRAC] [RES]
# Row 1: full body from 8 sides (every 45 deg). Row 2: face close-ups from 4 sides. Grey studio, sun + sky light,
# AgX. A rigged person with its animations in the same glb, or a motion glb given by MOTION env (clips by name).
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = A[0], A[1]; CLIP = A[2] if len(A) > 2 else ''; FRAC = float(A[3]) if len(A) > 3 else 0.3
RES = int(A[4]) if len(A) > 4 else 360
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SRC)
import re as _re
if os.environ.get('CU_HIDE'):
  for _o in [o for o in bpy.data.objects if _re.search(os.environ['CU_HIDE'], o.name)]: bpy.data.objects.remove(_o)
for _o in bpy.data.objects:
  if "hair" in _o.name.lower() and _o.type == "MESH": _o.visible_shadow = False   # hair cards cast no shadow (hair thread 21 Dec: card shadows read as black flakes)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for o in bpy.data.objects:
  if o.type == 'MESH' and len(o.data.vertices) < 200: bpy.data.objects.remove(o, do_unlink=True)
MOT = os.environ.get('MOTION')
if MOT:
  b1 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
  for o in [o for o in bpy.data.objects if o not in b1]: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
act = None
if CLIP:
  cands = [a for a in bpy.data.actions if a.name.startswith(CLIP)]
  # importer names actions CLIP or CLIP_<armature>; prefer the one bound to this armature's bones
  act = cands[-1] if cands else None
if act:
  if os.environ.get('NOFINGERS'):   # game drops clip finger tracks (CMU fingers splay); the rest pose carries a relaxed curl
    for fc in [fc for fc in act.fcurves if any(('"%s_' % f) in fc.data_path for f in ('index','middle','ring','pinky','thumb'))]: act.fcurves.remove(fc)
  if os.environ.get('ROTONLY'):   # game binds clips rotation-only (other-body translations crush the neck)
    for fc in [fc for fc in act.fcurves if fc.data_path.endswith('location') and '"pelvis"' not in fc.data_path and '"root"' not in fc.data_path]: act.fcurves.remove(fc)
  arm.animation_data.action = act
  try:
    if act.slots: arm.animation_data.action_slot = act.slots[0]
  except Exception: pass
  f0, f1 = act.frame_range; sc.frame_set(int(f0 + (f1 - f0) * FRAC))
  if os.environ.get('STOOP'):   # game per-person bone offsets on top of the clip, e.g. spine_02:x:5,Head:x:-10 (degrees, local axis)
    import mathutils
    keep = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
    arm.animation_data.action = None
    for pb in arm.pose.bones: pb.matrix_basis = keep[pb.name]
    for it in os.environ['STOOP'].split(','):
      b, ax, dg = it.split(':'); pb = arm.pose.bones[b]
      pb.matrix_basis = pb.matrix_basis @ mathutils.Matrix.Rotation(math.radians(float(dg)), 4, ax.upper())
    act = type('A', (), {'name': act.name + '+stoop'})()
else:
  for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in meshes:
  e = o.evaluated_get(dg); m = e.to_mesh()
  pts += [e.matrix_world @ m.vertices[i].co for i in range(0, len(m.vertices), 7)]; e.to_mesh_clear()
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
c = (lo + hi) / 2; H = hi.z - lo.z
head = arm.matrix_world @ arm.pose.bones['Head'].head if 'Head' in arm.pose.bones else Vector((c.x, c.y, hi.z - 0.12))
# ground
bpy.ops.mesh.primitive_plane_add(size=40, location=(c.x, c.y, lo.z)); g = bpy.context.object
gm = bpy.data.materials.new('g'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.32, 0.31, 0.3, 1)
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9; g.data.materials.append(gm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.6, 0.68, 1); bg.inputs[1].default_value = 0.6
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(35))); bpy.context.object.data.energy = 3.2
bpy.context.object.data.angle = math.radians(3)
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', '48')); sc.cycles.use_denoising = True
try:
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import cycles_gpu; cycles_gpu.use_gpu(sc)
except Exception as ex: print('cpu render', ex)
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 1.6); sc.render.film_transparent = False
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
tiles = []; tmp = OUT + '.parts'; os.makedirs(tmp, exist_ok=True)
def shoot(target, dist, yaw, lens, name, ry=1.6):
  sc.render.resolution_y = int(RES * ry)
  d = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0.08))
  cam.location = target + d.normalized() * dist; cam.data.lens = lens
  cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
  p = os.path.join(tmp, name + '.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); return p
# start from the FRONT whatever the clip does: forward = foot -> ball direction of both feet (camera dir (sin y, -cos y))
fw = Vector((0, 0, 0))
for sd in ('_l', '_r'):
  if 'ball' + sd in arm.pose.bones and 'foot' + sd in arm.pose.bones:
    fw += (arm.matrix_world @ arm.pose.bones['ball' + sd].head) - (arm.matrix_world @ arm.pose.bones['foot' + sd].head)
Y0 = float(os.environ['YAW0']) if 'YAW0' in os.environ else (math.degrees(math.atan2(fw.x, -fw.y)) if fw.length > 1e-4 else 0.0)
# FAR CHECK (coordinator 21 Dec: people ship at 6 m+): phone portrait frame (585x1266 = 390x844 @1.5), 35 mm, camera 1.6 m high
DIST = float(os.environ.get('FAR_DIST', '6.0'))
sc.render.resolution_x = 585; sc.render.resolution_y = 1266
tiles = []
for y in [int(v) for v in os.environ.get('VIEWS','0 45 90 135 180 225 270 315').split()]:
  d = Vector((math.sin(math.radians(Y0 + y)), -math.cos(math.radians(Y0 + y)), 0))
  CH = float(os.environ.get('CAM_H', '1.6')); TH = float(os.environ.get('TGT_H', '0.85'))
  side = Vector((-d.y, d.x, 0)) * float(os.environ.get('CAM_SIDE', '0'))
  cam.location = Vector((c.x, c.y, lo.z + CH)) + d * DIST + side; cam.data.lens = float(os.environ.get('LENS', '35'))
  cam.rotation_euler = (Vector((c.x, c.y, lo.z + TH)) + side * 0.5 - cam.location).to_track_quat('-Z', 'Y').to_euler()
  if os.environ.get('OTS_PITCH'):   # game FightChapter.place(): look straight along the yaw (toward the player), pitched down
    pt = float(os.environ['OTS_PITCH']); fwd = Vector((-d.x * math.cos(pt), -d.y * math.cos(pt), -math.sin(pt)))
    cam.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
  p = os.path.join(tmp, 'far%03d.png' % y); sc.render.filepath = p; bpy.ops.render.render(write_still=True); tiles.append(p)
from PIL import Image
ims = [Image.open(p).convert('RGB') for p in tiles]
# crop to the figure (+ margin), native pixels: what the phone shows
bx = (585 // 2 - 110, 1266 // 2 - 260, 585 // 2 + 110, 1266 // 2 + 230)
ims = [i.crop(bx) for i in ims] if os.environ.get('NOCROP') != '1' else ims
sheet = Image.new('RGB', (sum(i.width for i in ims), ims[0].height)); x = 0
for i in ims: sheet.paste(i, (x, 0)); x += i.width
sheet.save(OUT, quality=88); print('FAR', OUT, sheet.size, 'clip', act.name if act else 'rest')
