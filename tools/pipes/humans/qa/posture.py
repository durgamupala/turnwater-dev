# Posture gate (owner 18 Dec: "humpback"; the photo score passed a hunched figure). Plays clips on a rigged body and
# measures, from the bones, what reads as a hunch at any range:
#   cva   craniovertebral angle: neck base (neck_01) -> head joint above the horizontal, deg (forward head < ~48)
#   kyph  bend between the lower trunk (pelvis -> spine_03) and the upper trunk (spine_03 -> neck_01), deg, + = rounded
#   tilt  head axis forward of the vertical, deg (+ = chin down)
#   lean  whole trunk (pelvis -> neck_01) forward of the vertical, deg
#   blender -b -P posture.py -- RIG_bl.glb MOTION.glb CLIP[,CLIP...] [OUT.json]
# Env: POSTURE_CVA_MIN 48, POSTURE_KYPH_MAX 25, POSTURE_TILT 25 (|tilt|), POSTURE_LEAN_MAX 15 (not for Jog/Sprint/Run).
import bpy, sys, json, math, os
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; RIG, MOT, CLIPS = A[0], A[1], A[2].split(','); OUT = A[3] if len(A) > 3 else None
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=RIG)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); b0 = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=MOT)
for o in [o for o in bpy.data.objects if o not in b0]: bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
def J(n, tail=False):
  pb = arm.pose.bones[n]; return np.array(arm.matrix_world @ (pb.tail if tail else pb.head))
def measure():
  side = J('clavicle_l') - J('clavicle_r'); side[2] = 0; side /= np.linalg.norm(side)
  fwd = np.cross(np.array([0, 0, 1.0]), side)    # left x up = backward for a figure facing -Y with +X left... fix sign below
  # sign: the face is ahead of the head joint (Head bone's front = toward the nose); use the feet: toes ahead of ankles
  toe = (J('ball_l') + J('ball_r')) / 2 - (J('foot_l') + J('foot_r')) / 2; toe[2] = 0
  if fwd @ toe < 0: fwd = -fwd
  def sag(v):   # angle of v from the vertical toward fwd, in the sagittal plane
    return math.degrees(math.atan2(v @ fwd, v[2]))
  pel, s3, nk, hd, ht = J('pelvis'), J('spine_03'), J('neck_01'), J('Head'), J('Head', True)
  v = hd - nk; cva = math.degrees(math.atan2(v[2], max(v @ fwd, 1e-6))) if v @ fwd > 0 else 90 + math.degrees(math.atan2(-(v @ fwd), v[2]))
  return {'cva': round(cva, 1), 'kyph': round(sag(nk - s3) - sag(s3 - pel), 1), 'tilt': round(sag(ht - hd), 1), 'lean': round(sag(nk - pel), 1)}
res = {}
for p in arm.pose.bones: p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
bpy.context.view_layer.update(); res['rest'] = measure()
fails = []
for c in CLIPS:
  act = next((a for a in bpy.data.actions if a.name.startswith(c)), None)
  if act is None: res[c] = 'missing'; continue
  arm.animation_data_create(); arm.animation_data.action = act
  if hasattr(act, 'slots') and len(act.slots): arm.animation_data.action_slot = act.slots[0]
  f0, f1 = map(int, act.frame_range); ms = []
  for f in range(f0, f1 + 1, max(1, (f1 - f0) // 24)):
    sc.frame_set(f); ms.append(measure())
  agg = {k: [round(float(np.min([m[k] for m in ms])), 1), round(float(np.median([m[k] for m in ms])), 1), round(float(np.max([m[k] for m in ms])), 1)] for k in ms[0]}
  run = any(k in c for k in ('Jog', 'Sprint', 'Run'))
  why = []
  if agg['cva'][1] < E('POSTURE_CVA_MIN', 48): why.append('forward head cva %.0f' % agg['cva'][1])
  if agg['kyph'][1] > E('POSTURE_KYPH_MAX', 25): why.append('rounded back %.0f' % agg['kyph'][1])
  if abs(agg['tilt'][1]) > E('POSTURE_TILT', 25): why.append('head tilt %.0f' % agg['tilt'][1])
  if not run and agg['lean'][1] > E('POSTURE_LEAN_MAX', 15): why.append('trunk lean %.0f' % agg['lean'][1])
  res[c] = {'min_med_max': agg, 'pass': not why, 'why': why}
  if why: fails.append(c)
res['verdict'] = 'PASS' if not fails else 'FAIL ' + ','.join(fails)
print('POSTURE', json.dumps(res))
if OUT: json.dump(res, open(OUT, 'w'), indent=1)
