# Keep thigh skin weights off the belly (wear thread 11 Dec: in Crouch_Idle_Loop Ama's thigh-front skin rose through
# the belly to waist level, 16 mm deep, poking belts). Heat weights let the thigh reach ~0.69 H; real hip flexion
# folds at the groin crease. Above the thigh head the thigh weight fades out (front: +0..+3 cm (Ama's left hip still reached the belt at +1..+6), back: +3..+9 cm, so
# buttocks still follow the leg); what is removed goes to the pelvis.
# Hands (11 Dec): heat weights on MakeHuman hands smear fingers into each other (pinky_03 took 487 verts, index_01 reached
# the fingertips; on the old A-pose bind the whole hand sat on thumb_03). With MHW (mh_body.py's _mhw.npz, MakeHuman's
# own artist weights for the game_engine rig, same joint names) every hand/finger vertex takes MakeHuman's weights over
# lowerarm + hand + fingers, matched by nearest vertex (same topology, so distances are ~0).
#   blender -b -P fix_weights.py -- IN_bl.glb OUT_bl.glb [MHW.npz]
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
hand_n = 0; hand_far = 0
if len(A) > 2 and A[2].endswith('.npz'):
  from mathutils import kdtree
  Z = np.load(A[2]); BN = [str(x) for x in Z['bones']]; Wm = Z['w'].astype(np.float32); Q = Z['pos'].astype(np.float64)
  Q = np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1)   # OBJ Y-up, faces +Z -> Z-up, faces -Y
  Pm = np.array([b.matrix_world @ v.co for v in b.data.vertices])
  c0, c1 = (Q.min(0) + Q.max(0)) / 2, (Pm.min(0) + Pm.max(0)) / 2; Q = (Q - c0) * (np.ptp(Pm, 0) / np.ptp(Q, 0)) + c1   # rig.py re-centres/scales
  kd = kdtree.KDTree(len(Q))
  for i, q in enumerate(Q): kd.insert(q, i)
  kd.balance()
  FING = ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')
  for sd in ('l', 'r'):
    hs = [j for j, n in enumerate(BN) if n.endswith('_' + sd) and n.startswith(FING)]
    keepb = hs + [BN.index('lowerarm_' + sd)]
    for v, p in zip(b.data.vertices, Pm):
      _, i, d = kd.find(p)
      if Wm[i, hs].sum() <= 0.01: continue
      if d > 0.01: hand_far += 1; continue
      w = Wm[i, keepb]; w = w / w.sum()
      for g in list(v.groups): b.vertex_groups[g.group].remove([v.index])
      for j, wj in zip(keepb, w):
        if wj > 1e-4: (b.vertex_groups.get(BN[j]) or b.vertex_groups.new(name=BN[j])).add([v.index], float(wj), 'REPLACE')
      hand_n += 1
for o in bpy.data.objects: o.select_set(o in (arm, b))
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', use_selection=True, export_animations=False, export_extras=True)
print('FIX_WEIGHTS', A[1], 'verts', moved, 'thigh reach above hip %.3f m' % worst, 'hand verts from MakeHuman', hand_n, 'unmatched', hand_far)
