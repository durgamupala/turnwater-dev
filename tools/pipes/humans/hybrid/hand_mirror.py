# Replace one scan hand with the mirrored other one (Ama's scan right hand is a fist with holes; the left is clean).
#   blender -b -P hand_mirror.py -- IN.glb OUT.glb   env HM_FROM l, HM_W .5 (hand-family weight that selects the hand)
# The mirrored hand is placed by bone frames (from-hand rest frame mirrored -> to-hand rest frame), weights renamed
# _l <-> _r, winding flipped. Its cut edge sits ~5 cm above the wrist crease: run wrist_wrap.py after this to cover it.
import bpy, bmesh, sys, os, numpy as np
from mathutils import Matrix
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); so = next(o for o in sc.objects if o.type == 'MESH' and o.name.endswith('_scan'))
F = E('HM_FROM', 'l'); T = 'r' if F == 'l' else 'l'; W = float(E('HM_W', '.5'))
FAM = ('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
def fam(o, s): return {g.index for g in o.vertex_groups if g.name.startswith(FAM) and g.name.endswith('_' + s)}
hair = {i for i, m in enumerate(so.data.materials) if m and 'hair' in m.name}
S = Matrix.Diagonal((-1, 1, 1, 1))
Bf = arm.matrix_world @ arm.data.bones['hand_' + F].matrix_local; Bt = arm.matrix_world @ arm.data.bones['hand_' + T].matrix_local
X = Bt @ (S @ Bf @ S).inverted() @ S  # world: from-hand point -> to-hand point
def hand_faces(bm, o, s, W=W):
  gi = fam(o, s); dl = bm.verts.layers.deform.active
  return [f for f in bm.faces if f.material_index not in hair and np.mean([sum(x for k, x in v[dl].items() if k in gi) for v in f.verts]) > W]
# copy
cp = so.copy(); cp.data = so.data.copy(); sc.collection.objects.link(cp)
bm = bmesh.new(); bm.from_mesh(cp.data); keep = set(hand_faces(bm, cp, F))
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context='FACES')
Mw = cp.matrix_world; Mi = Mw.inverted()
for v in bm.verts: v.co = Mi @ (X @ (Mw @ v.co))
bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
bm.to_mesh(cp.data); bm.free(); n_new = len(cp.data.polygons)
for g in cp.vertex_groups:  # swap side suffix (two-step to avoid clashes)
  if g.name.endswith('_' + F): g.name = g.name[:-2] + '_@'
for g in cp.vertex_groups:
  if g.name.endswith('_' + T): g.name = g.name[:-2] + '_' + F
for g in cp.vertex_groups:
  if g.name.endswith('_@'): g.name = g.name[:-2] + '_' + T
# drop the old hand on the target side
bm = bmesh.new(); bm.from_mesh(so.data); dead = hand_faces(bm, so, T, float(E('HM_DROP_W', '.05')))  # also the torn wrist bits around the old hand
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(so.data); bm.free()
bpy.ops.object.select_all(action='DESELECT'); cp.select_set(True); so.select_set(True); bpy.context.view_layer.objects.active = so
bpy.ops.object.join()
print('HAND_MIRROR', F, '->', T, 'new', n_new, 'dropped', len(dead))
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_yup=True)
print('HM_DONE', A[1])
