# Hanging hair locks of the scan (hair thread's hair_lock / hair_shell faces below the jaw) were skinned like the shoulder
# they lie on, so arm motion swings them into the face (a "beard" on the chin, a dark flap under the jaw). Re-skin them
# like the hair cards: Head above the chin, fading to spine_03 by LOCK_FADE_CM below it.
#   blender -b -P lock_weights.py -- FIG.glb LM3D.json OUT.glb      env LOCK_MATS "hair_lock,hair_shell", LOCK_FADE_CM 14
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; FIG, LM, OUT = A[:3]; E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
L3 = np.array([p if p is not None else [np.nan] * 3 for p in json.load(open(LM))]); chin = L3[152]
mats = [i for i, m in enumerate(so.data.materials) if m and m.name.split('.')[0] in E('LOCK_MATS', 'hair_lock,hair_shell').split(',')]
Mw = np.array(so.matrix_world); vs = set()
for p in so.data.polygons:
  if p.material_index in mats: vs.update(p.vertices)
for nm in ('Head', 'spine_03'):
  if nm not in so.vertex_groups: so.vertex_groups.new(name=nm)
gH, gS = so.vertex_groups['Head'], so.vertex_groups['spine_03']; F = float(E('LOCK_FADE_CM', '14')) / 100; n = 0
for vi in vs:
  v = so.data.vertices[vi]; z = (Mw[:3, :3] @ np.array(v.co) + Mw[:3, 3])[2]
  if z > chin[2] + float(E('LOCK_ZMAX_CM', '3')) / 100: continue  # LOCK_ZMAX_CM 100: every hair vertex (shell faces by the ears were skinned to the shoulder)
  t = float(np.clip((z - (chin[2] - F)) / F, 0, 1)); t = t * t * (3 - 2 * t)
  for g in list(v.groups): so.vertex_groups[g.group].remove([vi])
  if t > 0: gH.add([vi], t, 'REPLACE')
  if t < 1: gS.add([vi], 1 - t, 'REPLACE')
  n += 1
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
print('LOCK_WEIGHTS', n, 'verts', [so.data.materials[i].name for i in mats])
