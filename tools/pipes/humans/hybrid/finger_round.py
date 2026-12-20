# Scan fingertips are low-poly and taper to points (claws). Round each distal segment into a capsule: verts are picked
# by POSITION (nearest distal bone segment), so coincident unwelded verts move together (picking by weight tore seams).
# Axis = _02 head -> _03 head. Verts are pushed out to a rounded-tip radius profile (never pulled in).
#   blender -b -P finger_round.py -- IN.glb OUT.glb   env FR_CAP .9, FR_R_CM 1.3 (pick radius), FR_FROM .35
import bpy, bmesh, sys, os, numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); M = arm.matrix_world
hair = {i for i, m in enumerate(so.data.materials) if m and not m.name.startswith('skin')}
me = so.data; co = np.array([v.co[:] for v in me.vertices]); skin = np.zeros(len(co), bool)
for p in me.polygons:
  if p.material_index not in hair: skin[list(p.vertices)] = True
segs = []
for s in ('l', 'r'):
  for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
    b3 = arm.data.bones.get(f'{f}_03_{s}'); b2 = arm.data.bones.get(f'{f}_02_{s}')
    if b3 and b2: segs.append((f'{f}_{s}', np.array((M @ b3.head_local)[:]), np.array((M @ b3.head_local - M @ b2.head_local).normalized()[:])))
RP = float(E('FR_R_CM', '1.3')) / 100; CAP = float(E('FR_CAP', '.9')); FROM = float(E('FR_FROM', '.35'))
# owner = nearest segment (axial >= -5 mm, radial distance)
D = np.full(len(co), 9.0); own = np.full(len(co), -1)
for k, (n, h, ax) in enumerate(segs):
  d = co - h; a = d @ ax; r = np.linalg.norm(d - np.outer(a, ax), axis=1); r[a < -.005] = 9
  m = r < D; D[m] = r[m]; own[m] = k
new = co.copy(); moved = 0
for k, (n, h, ax) in enumerate(segs):
  idx = np.where((own == k) & (D < RP) & skin)[0]
  if len(idx) < 8: continue
  d = co[idx] - h; a = d @ ax; rv = d - np.outer(a, ax); r = np.linalg.norm(rv, axis=1)
  amax = a.max(); amin = max(a.min(), 0); L = amax - amin
  base = r[(a > amin) & (a < amin + .4 * L)]; R0 = np.median(base) if len(base) > 3 else np.median(r)
  Rc = min(R0 * CAP, L * .6); c = amax - Rc
  want = np.where(a <= c, Rc, np.sqrt(np.maximum(0, Rc * Rc - (a - c) ** 2)))
  m = (a > amin + FROM * L) & (r < want) & (r > 1e-5)
  new[idx[m]] += rv[m] / r[m, None] * (want[m] - r[m])[:, None]; moved += m.sum()
  print('FR', n, 'verts', len(idx), 'R0 %.4f L %.4f moved %d' % (R0, L, m.sum()))
for v, p in zip(me.vertices, new): v.co = Vector(p)
me.update(); print('FINGER_ROUND moved', moved)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_yup=True, export_apply=False)
