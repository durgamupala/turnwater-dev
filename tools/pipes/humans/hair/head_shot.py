# Head-and-shoulders photo of a person (any glbs: rigged body + hair, or a raw scan) for the hair/face photo bar.
#   blender -b -P head_shot.py -- OUT.png FILE.glb [FILE2.glb ...]   (aims at the highest point; 3/4 front, soft sky)
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; OUT, FS = A[0], A[1:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for f in FS: bpy.ops.import_scene.gltf(filepath=f)
for o in [o for o in sc.objects if o.type == 'MESH' and len(o.data.vertices) < 200]: bpy.data.objects.remove(o, do_unlink=True)
dg = bpy.context.evaluated_depsgraph_get(); pts = []
for o in sc.objects:
  if o.type != 'MESH': continue
  e = o.evaluated_get(dg); m = e.to_mesh(); n = len(m.vertices); p = np.empty(n * 3); m.vertices.foreach_get('co', p); e.to_mesh_clear()
  pts.append((np.array(o.matrix_world) @ np.c_[p.reshape(-1, 3), np.ones(n)].T).T[:, :3])
P = np.concatenate(pts); top = P[:, 2].max(); hd = P[P[:, 2] > top - 0.25]
tgt = Vector((float(hd[:, 0].mean()), float(hd[:, 1].mean()), top - 0.14))
sc.render.engine = 'CYCLES'; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc); sc.cycles.samples = 48; sc.render.resolution_x = 512; sc.render.resolution_y = 640
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.62, 0.66, 0.72, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(sun); sun.rotation_euler = (0.9, 0.15, -0.6); sun.data.energy = 3.0; sun.data.angle = 0.15
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 85; cam.data.clip_start = 0.01
d = Vector((0.45, -1.0, 0.08)).normalized(); cam.location = tgt + d * 1.55; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'AgX'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('HEAD_SHOT', OUT)
