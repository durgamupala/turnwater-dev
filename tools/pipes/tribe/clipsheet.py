# Eye-check of the band's clips on one body: each clip at 2 moments, 3/4 front view (Cycles).
#   blender -b -P clipsheet.py -- PERSON.glb MOTION.glb OUT.jpg "re1,re2,..."
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, MOT, OUT, RES = A[0], A[1], A[2], A[3].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for o in list(bpy.data.objects):
  if o.type == 'MESH' and len(o.data.vertices) < 200: bpy.data.objects.remove(o, do_unlink=True)
b1 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
for o in [o for o in bpy.data.objects if o not in b1]: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
bpy.ops.mesh.primitive_plane_add(size=40); g = bpy.context.object
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.68, 1)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(35))); bpy.context.object.data.energy = 3.2
sc.render.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x = 240; sc.render.resolution_y = 300
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 40
tmp = OUT + '.parts'; os.makedirs(tmp, exist_ok=True); shots = []
for re_ in RES:
  acts = [a for a in bpy.data.actions if a.name.startswith(re_)]
  if not acts: print('NOCLIP', re_); continue
  act = acts[-1]; arm.animation_data.action = act
  try: arm.animation_data.action_slot = act.slots[0]
  except Exception: pass
  f0, f1 = act.frame_range
  for fr in (0.2, 0.7):
    sc.frame_set(int(f0 + (f1 - f0) * fr)); bpy.context.view_layer.update()
    pel = arm.matrix_world @ arm.pose.bones['pelvis'].head
    tgt = Vector((pel.x, pel.y, 0.8)); d = Vector((math.sin(math.radians(35)), -math.cos(math.radians(35)), 0.25)).normalized()
    cam.location = tgt + d * 4.2; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    p = os.path.join(tmp, '%s_%d.png' % (re_, int(fr * 10))); sc.render.filepath = p; bpy.ops.render.render(write_still=True); shots.append((re_, p))
from PIL import Image, ImageDraw
ims = [Image.open(p) for _, p in shots]; n = len(ims); cols = 8; rows = (n + cols - 1) // cols
S = Image.new('RGB', (cols * 240, rows * 300), (50, 50, 50)); dr = ImageDraw.Draw(S)
for i, (im, (nm, _)) in enumerate(zip(ims, shots)):
  x, y = (i % cols) * 240, (i // cols) * 300; S.paste(im, (x, y)); dr.text((x + 4, y + 4), nm[:30], fill=(255, 255, 0))
S.save(OUT, quality=85); print('CLIPSHEET', OUT, n)
