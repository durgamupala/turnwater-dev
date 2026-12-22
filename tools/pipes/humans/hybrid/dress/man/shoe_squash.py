# Moccasin sole squash: the soft sole spreads where it meets the ground (bottom SQ_CM flattened toward the floor and
# pushed out from the foot's centre line by SQ_MM), so the moccasin stops reading as a rigid shell
import bpy, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
H = float(os.environ.get('SQ_CM', '1.4')) / 100; MM = float(os.environ.get('SQ_MM', '2.5')) / 1000
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and 'shoe' in o.name]:
  M = o.matrix_world; Mi = M.inverted(); X = np.array([M @ v.co for v in o.data.vertices]); z0 = X[:, 2].min(); n = 0
  for sx in (1, -1):
    sel = np.nonzero(np.sign(X[:, 0]) == sx)[0]
    if not len(sel): continue
    c = np.median(X[sel][:, [0]], 0)[0]
    for i in sel:
      t = (X[i, 2] - z0) / H
      if t >= 1: continue
      w = (1 - t) ** 2; p = X[i].copy(); p[2] = z0 + (p[2] - z0) * (1 - 0.5 * w)
      p[0] += np.sign(p[0] - c) * MM * w; o.data.vertices[i].co = Mi @ __import__('mathutils').Vector(p); n += 1
  print('SQUASH', o.name, n)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
