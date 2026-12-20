# Split the scan mesh into a head part (faces above chin - SPLIT_CM) and the rest, written as two glbs, so the phone
# simplifier can keep the face dense and thin the body/clothes harder (meshopt simplify, --lock-border on the cut).
#   blender -b -P split_head.py -- FIG.glb LM3D.json HEAD.glb REST.glb
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; FIG, LM, HO, RO = A[:4]
L3 = np.array([p if p is not None else [np.nan] * 3 for p in json.load(open(LM))]); cz = L3[152][2] - float(os.environ.get('SPLIT_CM', '3')) / 100
def load():
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG)
  return next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
import bmesh
for keep_head, out in ((True, HO), (False, RO)):
  so = load(); Mw = np.array(so.matrix_world)
  bm = bmesh.new(); bm.from_mesh(so.data)
  sk = [i for i, m in enumerate(so.data.materials) if m and m.name.startswith('skin_scan')]
  bd = [i for i, m in enumerate(so.data.materials) if m and m.name.startswith(('era_band', 'hair_lock'))]   # visible up close: keep dense
  ishead = lambda f: f.material_index in bd or f.material_index in sk and (Mw[:3, :3] @ np.array(f.calc_center_median()) + Mw[:3, 3])[2] > cz   # face skin only; hair shell/locks/band go coarse
  dead = [f for f in bm.faces if ishead(f) != keep_head]
  bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(so.data); bm.free()
  for o in list(bpy.data.objects):
    if o.type == 'MESH' and o is not so and (keep_head or len(o.data.vertices) < 100): bpy.data.objects.remove(o, do_unlink=True)
  if keep_head:
    so.name = 'ama_scan_head'
  bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
  print('SPLIT', out, len(so.data.polygons))
