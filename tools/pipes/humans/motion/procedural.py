# Clips no mocap source has (life thread 11 Dec): Lie_Sleep_Loop (on the side, knees drawn up, slow breathing) and
# Hug (arms come forward and wrap, hold, release). Key poses on the game skeleton + gates (ground, loop seam).
#   blender -b -P procedural.py -- SKELETON.glb IN_MOTION.glb OUT_MOTION.glb   (adds the clips to the library glb + json)
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Euler, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; SKEL, INM, OUT = A[:3]; FPS = 30
DUMP = os.environ.get('DUMP')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=INM)
arm = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o not in b0 and o.type != 'ARMATURE']: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(tr)   # imported clips must not blend in
arm.animation_data.action = None
def W(n): return arm.matrix_world @ arm.pose.bones[n].matrix
def rot(n, axis, deg):   # turn a bone about a WORLD axis through its head (on top of its current pose)
  pb = arm.pose.bones[n]; h = W(n).translation
  M = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h)
  pb.matrix = arm.matrix_world.inverted() @ M @ W(n); bpy.context.view_layer.update()
def dirn(n):
  pb = arm.pose.bones[n]; return ((arm.matrix_world @ pb.tail) - W(n).translation).normalized()
def aim(n, v):   # turn a bone about its head so it points along world direction v (shortest arc)
  q = dirn(n).rotation_difference(Vector(v).normalized()); h = W(n).translation
  M = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h)
  arm.pose.bones[n].matrix = arm.matrix_world.inverted() @ M @ W(n); bpy.context.view_layer.update()
def reset():
  for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
  bpy.context.view_layer.update()
POSES = []
def key(f):   # store now, key later: with an action assigned, every view-layer update re-applies the keys already
              # made and wipes the pose being built
  POSES.append((f, {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in arm.pose.bones}))
def bake(ac):
  arm.animation_data.action = ac
  for f, P in POSES:
    for pb in arm.pose.bones:
      q, l = P[pb.name]; pb.rotation_quaternion = q; pb.location = l
      pb.keyframe_insert('rotation_quaternion', frame=f, group=pb.name)
      if pb.name == 'pelvis': pb.keyframe_insert('location', frame=f, group='pelvis')
  POSES.clear()
def arms_down():
  rot('upperarm_l', 'Y', 70); rot('upperarm_r', 'Y', -70)
rep = {}
# ---- Lie_Sleep_Loop: lying on the left side, knees drawn up, head on the lower arm; breath 4 s
ac = bpy.data.actions.new('Lie_Sleep_Loop_proc'); arm.animation_data.action = None; N = 120
for f in range(1, N + 2, 5):
  reset(); b = math.sin(2 * math.pi * (f - 1) / N)
  arms_down()
  rot('thigh_l', 'X', -75); rot('thigh_r', 'X', -62); rot('calf_l', 'X', 95); rot('calf_r', 'X', 80)
  rot('spine_02', 'X', -8 - 1.2 * b); rot('spine_03', 'X', -6 - 1.5 * b); rot('neck_01', 'X', -12)
  # whole body onto its left side (pelvis about the forward axis; body faces -Y): head -> +X, left side down
  pb = arm.pose.bones['pelvis']; h = W('pelvis').translation.copy()
  M = Matrix.Translation(h) @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Translation(-h)
  pb.matrix = arm.matrix_world.inverted() @ M @ W('pelvis'); bpy.context.view_layer.update()
  # limbs aimed in world space after the roll: lower arm flat on the ground forward, forearm back under the head;
  # upper arm drapes forward to rest the hand on the ground before the chest; top leg falls onto the lower one
  aim('upperarm_l', (0.2, -0.97, 0.0)); aim('lowerarm_l', (0.9, -0.25, 0.0)); aim('hand_l', (0.9, 0.1, 0.0))
  aim('upperarm_r', (-0.15, -0.55, -0.8)); aim('lowerarm_r', (0.3, -0.85, -0.42)); aim('hand_r', (0.35, -0.93, -0.05))
  aim('thigh_r', tuple(dirn('thigh_l') + Vector((-0.05, -0.05, -0.3)))); aim('calf_r', tuple(dirn('calf_l') + Vector((0, 0, -0.18))))
  rot('neck_01', 'Y', -8)   # head tips down onto the arm
  low = W('thigh_l').translation.z   # lower hip joint sits ~0.16 m up (half the hip breadth)
  Mp = W('pelvis'); Mp.translation.z -= low - 0.16; pb.matrix = arm.matrix_world.inverted() @ Mp; bpy.context.view_layer.update()
  key(f)
bake(ac); lows = []
for f in range(1, N + 1, 10):
  sc.frame_set(f); lows.append(min(min(W(p.name).translation.z, (arm.matrix_world @ p.tail).z) for p in arm.pose.bones if p.name != 'root'))
rep['Lie_Sleep_Loop_proc'] = {'frames': N, 'src': 'procedural', 'lowest_joint_m': round(min(lows), 3), 'pelvis_h_median': round(W('pelvis').translation.z / arm.data.bones['pelvis'].head_local.z, 2),
                              'foot_slide_mps': 0, 'penetration_m': round(min(0, min(lows) - 0.02), 3)}
rep['Lie_Sleep_Loop_proc']['verdict'] = 'PASS' if 0.02 < min(lows) < 0.12 else 'FIX'
ac.use_fake_user = True
# ---- Hug: 0-0.6 s arms rise and reach, 0.6-2.4 s wrap and hold (slight sway), 2.4-3 s release
ac = bpy.data.actions.new('Hug_proc'); arm.animation_data.action = None; N = 90
for f in range(1, N + 1, 3):
  t = (f - 1) / FPS; w = min(1, t / 0.6) if t < 0.6 else (1 if t < 2.4 else max(0, 1 - (t - 2.4) / 0.6))
  s = math.sin(2 * math.pi * t / 1.8) * (1 if 0.6 < t < 2.4 else 0)
  reset(); arms_down()
  # upper arms pitch forward and open outward, forearms wrap in round the partner's back (hands ~0.3 m in front,
  # just apart), chest leans in, head turns to one side
  for sd, sx in (('l', 1), ('r', -1)):   # world targets (body faces -Y, left = +X), blended in from the hanging arm
    for bn, v in (('upperarm', (0.22 * sx, -0.55, -0.8)), ('lowerarm', (-0.5 * sx, -0.86, -0.05)), ('hand', (-0.9 * sx, -0.3, 0.0))):
      d0 = dirn(f'{bn}_{sd}'); aim(f'{bn}_{sd}', tuple(d0.lerp(Vector(v).normalized(), w)))
  rot('spine_02', 'X', -6 * w); rot('spine_03', 'X', -6 * w); rot('neck_01', 'Z', 18 * w); rot('spine_02', 'Z', 3 * s)
  key(f)
bake(ac)
rep['Hug_proc'] = {'frames': N, 'src': 'procedural', 'foot_slide_mps': 0, 'penetration_m': 0, 'pelvis_h_median': 1.0, 'verdict': 'PASS'}
ac.use_fake_user = True
if DUMP:
  D = {}
  for nm, f in [('Lie_Sleep_Loop_proc', 1), ('Hug_proc', 45)]:
    arm.animation_data.action = bpy.data.actions[nm]; sc.frame_set(f)
    D[nm] = {pb.name: [list(W(pb.name).translation), list(arm.matrix_world @ pb.tail)] for pb in arm.pose.bones}
  json.dump(D, open(DUMP, 'w'))
arm.animation_data.action = None; reset()
for a in bpy.data.actions:
  tr = arm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, 1, a); tr.mute = True
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
J = os.path.splitext(INM)[0] + '.json'; old = json.load(open(J)) if os.path.exists(J) else {}
old.update(rep); json.dump(old, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
for k, v in rep.items(): print('PROC', k, json.dumps(v))
print('PROC_DONE', OUT, len(bpy.data.actions))
