# Hand close-ups from 4 sides on a rigged body in its rest pose (16 Dec, hand_real.py review): back of hand, palm,
# thumb side, nails (low over the fingertips). 85 mm lens, sun + sky, Cycles CPU.
#   blender -b -P hand_shots.py -- IN.glb OUTPREFIX [--side l] [--spp 64] [--res 640]
import bpy, sys, math, os
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
SD = opt('--side', 'l'); SPP = int(opt('--spp', '64')); RES = int(opt('--res', '640')); IN, OP = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); Mw = arm.matrix_world; B = arm.data.bones
Jv = lambda n: Mw @ B[n].head_local
for o in list(sc.objects):
  if o.type == 'MESH' and not any(m and m.name.lower().startswith(('skin', 'eye', 'teeth', 'tongue', 'nail')) for m in o.data.materials): o.hide_render = True
W0 = Jv('hand_' + SD); M1 = Jv('middle_01_' + SD); T4 = Jv('middle_04_leaf_' + SD)
hx = (T4 - W0).normalized(); ctr = W0 + (T4 - W0) * 0.45
I1, P1 = Jv('index_01_' + SD), Jv('pinky_01_' + SD); yv = (P1 - I1); yv = (yv - hx * yv.dot(hx)).normalized()
up = hx.cross(yv).normalized()
if up.z < 0: up = -up                      # rest: back of the hand faces up
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; cam.data.clip_start = 0.01
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = sc.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.58, 0.62, 1); bg.inputs[1].default_value = 0.9
li = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); li.data.energy = 3.2; li.data.angle = math.radians(3); sc.collection.objects.link(li)
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = RES, int(RES * 0.75)
side_out = -yv if SD == 'l' else -yv
nail_tgt = Jv('middle_03_' + SD) * 0.5 + T4 * 0.5
shots = [('back', ctr, up * 1.0 + hx * -0.25, 0.42, up * 1 + yv * 0.4),
         ('palm', ctr, -up * 1.0 + hx * -0.25, 0.42, -up + yv * 0.3),
         ('thumbside', ctr, -yv * 1.0 + up * 0.35, 0.42, -yv + up),
         ('nails', nail_tgt, up * 0.75 + hx * 0.75, 0.20, up + hx * 0.2),
         ('nails_side', nail_tgt, up * 0.55 - yv * 0.8 + hx * 0.3, 0.22, up - yv * 0.5)]
for name, c, dv, dist, ldir in shots:
  cam.location = c + dv.normalized() * dist; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
  li.rotation_euler = (-ldir.normalized()).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = OP + name + '.png'; bpy.ops.render.render(write_still=True)
print('HAND_SHOTS', OP)
