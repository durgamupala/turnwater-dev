# Review shots of a curl_fibers.py .blend: 85 mm face close-up, 3/4 close-up, back, and 8 sides head-and-shoulders.
#   python (bpy) curl_shots.py -- IN.blend|IN.glb OUT_DIR [--spp 48] [--res 640] [--only face,q34,back,sides]
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
SPP = int(opt('--spp', '48')); RES = int(opt('--res', '640')); ONLY = opt('--only', 'face,q34,back,sides').split(',')
IN, OD = A[:2]; os.makedirs(OD, exist_ok=True)
if IN.endswith('.glb'):   # posed game figure (curl_cards hair): import
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
  for o in [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) < 200]: bpy.data.objects.remove(o, do_unlink=True)
else: bpy.ops.wm.open_mainfile(filepath=IN)
sc = bpy.context.scene
body = max((o for o in sc.objects if o.type == 'MESH' and o.name.lower().startswith('body')), key=lambda o: len(o.data.vertices))
bv = np.array([body.matrix_world @ v.co for v in body.data.vertices]); top = bv[:, 2].max(); hv = bv[bv[:, 2] > top - 0.24]
C = hv.mean(0); C[2] = top - 0.11; fwd = hv[np.argmin(hv[:, 1])] - C; fwd[2] = 0; fwd /= np.linalg.norm(fwd)
side = np.cross(fwd, (0, 0, 1))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.render.resolution_x = RES; sc.render.resolution_y = int(RES * 1.25)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.55, 0.58, 0.62, 1); bg.inputs[1].default_value = 0.7
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3.2; sun.data.angle = 0.2
sun.rotation_euler = Vector(tuple(-(fwd * 0.6 - side * 0.5 + np.array((0, 0, 0.9))))).to_track_quat('-Z', 'Y').to_euler()   # soft key from front-left above
rim = bpy.data.objects.new('r', bpy.data.lights.new('r', 'SUN')); sc.collection.objects.link(rim); rim.data.energy = 1.6; rim.data.angle = 0.3
rim.rotation_euler = Vector(tuple(-(-fwd * 0.8 + side * 0.4 + np.array((0, 0, 0.5))))).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
sc.view_settings.view_transform = 'AgX'
def shot(name, dirv, dist, lens, tz=0.0, res=None):
  if res: sc.render.resolution_x = res; sc.render.resolution_y = int(res * 1.25)
  t = Vector(tuple(C + np.array((0, 0, tz)))); d = Vector(tuple(dirv)).normalized()
  cam.location = t + d * dist; cam.data.lens = lens; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = os.path.join(OD, name + '.png'); bpy.ops.render.render(write_still=True); print('SHOT', sc.render.filepath, flush=True)
if 'face' in ONLY: shot('face', fwd + np.array((0, 0, 0.05)), 0.75, 85, -0.02)
if 'q34' in ONLY: shot('q34', fwd * 0.6 - side * 0.8 + np.array((0, 0, 0.08)), 0.8, 85, -0.02)
if 'back' in ONLY: shot('back', -fwd + np.array((0, 0, 0.1)), 0.9, 85, -0.05)
if 'sides' in ONLY:
  for k in range(8):
    a = 2 * math.pi * k / 8; d = math.cos(a) * fwd + math.sin(a) * side + np.array((0, 0, 0.05))
    shot('side%d' % k, d, 1.5, 70, -0.08, res=int(RES * 0.6))
