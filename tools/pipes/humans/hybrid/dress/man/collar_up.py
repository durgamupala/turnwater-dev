# raise the tunic's back collar toward the hairline (scan nape band showed between hair and collar)
import bpy, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
UP = float(os.environ.get('CU_UP_CM', '2.5')) / 100; Z0 = float(os.environ.get('CU_Z0', '1.52')); ZR = float(os.environ.get('CU_ZR', '0.08')); PULL = float(os.environ.get('CU_PULL', '0.15'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); nb = arm.data.bones['neck_01']
nc = arm.matrix_world @ nb.head_local
co = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name == 'hide_coat_ama_long')
M = co.matrix_world; Mi = M.inverted(); n = 0
for v in co.data.vertices:
  p = M @ v.co
  if p.z < Z0: continue
  t = min(1, (p.z - Z0) / ZR); t = t * t * (3 - 2 * t)
  back = (p.y - nc.y - float(os.environ.get("CU_B0", "0.0"))) / 0.05; back = max(0, min(1, back)); back = back * back * (3 - 2 * back)
  if back <= 0: continue
  w = t * back
  p.z += UP * w; p.x = nc.x + (p.x - nc.x) * (1 - PULL * w); p.y = nc.y + (p.y - nc.y) * (1 - PULL * w)
  v.co = Mi @ p; n += 1
fl = 0
for o in bpy.data.objects:
  if o.type == 'MESH' and o.name.startswith('hide_coat'):
    for pg in o.data.polygons:
      if not pg.use_smooth: pg.use_smooth = True; fl += 1
print('SMOOTHED', fl)
print('COLLAR_UP', n, 'neck', [round(x, 3) for x in nc])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
