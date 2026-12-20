# Era I Ama for the game: the hair thread's shell figure (hair shell/locks/band, lashes) + the people thread's dressed rig
# (hide garments + D body underneath). Scan faces of the shell figure that the dressed rig dropped (old tee/jeans/sneakers)
# are removed (a face survives when a dressed scan face centre lies within MATCH_MM); hair materials always stay. Garments
# and the D body are re-bound to the shell figure's armature. The old backing body is kept only above the collar.
#   blender -b -P compose_dressed.py -- FIG_SHELL.glb DRESSED.glb LM3D.json OUT.glb
import bpy, sys, os, json
import numpy as np
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; FIG, DR, LM, OUT = A[:4]; E = lambda k, d: os.environ.get(k, d)
L3 = np.array([p if p is not None else [np.nan] * 3 for p in json.load(open(LM))]); chin = L3[152]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); fig = set(bpy.data.objects)
so = next(o for o in fig if o.type == 'MESH' and o.name.endswith('_scan'))
bpy.ops.import_scene.gltf(filepath=DR); new = [o for o in bpy.data.objects if o not in fig]
ds = next(o for o in new if o.type == 'MESH' and o.name.startswith('ama_scan'))
Md = np.array(ds.matrix_world); kd = KDTree(len(ds.data.polygons))
for p in ds.data.polygons: kd.insert(Md[:3, :3] @ np.array(p.center) + Md[:3, 3], p.index)
kd.balance()
import bmesh
hair = [i for i, m in enumerate(so.data.materials) if m and m.name.split('.')[0] in ('hair_shell', 'hair_lock', 'era_band')]
Ms = np.array(so.matrix_world); bm = bmesh.new(); bm.from_mesh(so.data); dead = []; R = float(E('MATCH_MM', '3')) / 1000
for f in bm.faces:
  if f.material_index in hair: continue
  c = Ms[:3, :3] @ np.array(f.calc_center_median()) + Ms[:3, 3]
  if kd.find(c)[2] > R: dead.append(f)
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(so.data); bm.free()
new = [o for o in new if o is not ds]; bpy.data.objects.remove(ds, do_unlink=True)
n = 0
for o in new:
  if o.type == 'MESH' and len(o.data.vertices) >= 100:
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    for m in o.modifiers:
      if m.type == 'ARMATURE': m.object = arm
    n += 1
  else: bpy.data.objects.remove(o, do_unlink=True)
bo = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_back')), None)
if bo is not None:
  bm = bmesh.new(); bm.from_mesh(bo.data); Mb = np.array(bo.matrix_world); cz = chin[2] - float(E('BACK_KEEP_CM', '9')) / 100
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if (Mb[:3, :3] @ np.array(f.calc_center_median()) + Mb[:3, 3])[2] < cz], context='FACES'); bm.to_mesh(bo.data); bm.free()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
print('COMPOSE', json.dumps({'scan_removed': len(dead), 'scan_left': len(so.data.polygons), 'garments': n, 'back_left': len(bo.data.polygons) if bo else 0}))
