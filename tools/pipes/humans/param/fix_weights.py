# Keep thigh skin weights off the belly (wear thread 11 Dec: in Crouch_Idle_Loop Ama's thigh-front skin rose through
# the belly to waist level, 16 mm deep, poking belts). Heat weights let the thigh reach ~0.69 H; real hip flexion
# folds at the groin crease. Above the thigh head the thigh weight fades out (front: +0..+3 cm (Ama's left hip still reached the belt at +1..+6), back: +3..+9 cm, so
# buttocks still follow the leg); what is removed goes to the pelvis.
#   blender -b -P fix_weights.py -- IN_bl.glb OUT_bl.glb
import bpy, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
b = max([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o != b]: bpy.data.objects.remove(o, do_unlink=True)
pel = b.vertex_groups.get('pelvis'); py = (arm.matrix_world @ arm.data.bones['pelvis'].head_local).y
def ss(x, a, c): t = np.clip((x - a) / (c - a), 0, 1); return t * t * (3 - 2 * t)
moved = 0; worst = 0
for n in ('thigh_l', 'thigh_r'):
  g = b.vertex_groups.get(n); hz = (arm.matrix_world @ arm.data.bones[n].head_local).z
  for v in b.data.vertices:
    w = next((x.weight for x in v.groups if x.group == g.index), 0)
    if w <= 0: continue
    dz = v.co.z - hz; front = v.co.y < py   # body faces -Y
    keep = 1 - (ss(dz, 0.0, 0.03) if front else ss(dz, 0.03, 0.09))
    if keep < 1:
      g.add([v.index], w * keep, 'REPLACE'); pel.add([v.index], w * (1 - keep), 'ADD'); moved += 1
  zs = [v.co.z for v in b.data.vertices if any(x.group == g.index and x.weight > 0.05 for x in v.groups)]
  worst = max(worst, max(zs) - hz)
for o in bpy.data.objects: o.select_set(o in (arm, b))
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', use_selection=True, export_animations=False)
print('FIX_WEIGHTS', A[1], 'verts', moved, 'thigh reach above hip %.3f m' % worst)
