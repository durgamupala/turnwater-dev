# Weight on one leg for the still field pose (Duet, 15 Dec, flag POSE_WEIGHT in pose_idle.py). Ama's talking idle stands
# square on both feet with level hips, which reads as a mannequin put on its base; a person standing at ease rests on
# one leg: the pelvis slides over the standing foot and drops on the free side, the free knee softens, the chest tilts
# back the other way (contrapposto) and the head stays level. The feet stay where the clip put them (leg IK), and the
# standing foot is laid level on the ground (its rest orientation turned to the clip's heading), so the sole rests flat.
#   weight_shift.apply(armature, scene) -> report dict; env POSE_WEIGHT_SIDE=l|r (default: the lower ankle),
#   POSE_WEIGHT_MM (25 lateral shift), POSE_WEIGHT_DEG (3.5 hip drop)
import os, math, bpy
from mathutils import Matrix, Vector
def apply(am, sc):
  pb = am.pose.bones; M = am.matrix_world; Mi = M.inverted()
  need = ('pelvis', 'thigh_l', 'calf_l', 'foot_l', 'thigh_r', 'calf_r', 'foot_r')
  if any(n not in pb for n in need): return {'skipped': 'bones'}
  bpy.context.view_layer.update()
  W = lambda n: M @ pb[n].matrix
  ank = {s: (M @ pb['calf_' + s].tail).copy() for s in 'lr'}   # IK target = the calf's tail (MakeHuman: not the foot head)
  def knee(s): a = W('thigh_' + s).translation; k = W('calf_' + s).translation; f_ = M @ pb['calf_' + s].tail; return round(180 - math.degrees((a - k).angle(f_ - k)), 1)
  rep0 = {s: knee(s) for s in 'lr'}
  side = os.environ.get('POSE_WEIGHT_SIDE') or min('lr', key=lambda s: rep0[s]); free = 'r' if side == 'l' else 'l'   # the straighter leg takes the weight
  rep = {'standing': side, 'knee_bend_before': rep0}
  def foot_tilt(s):   # deg the foot's rest-up axis leans from vertical
    up_rest = (am.data.bones['foot_' + s].matrix_local.to_3x3().inverted() @ Vector((0, 0, 1)))
    return round(math.degrees(((M.to_3x3() @ pb['foot_' + s].matrix.to_3x3()) @ up_rest).angle(Vector((0, 0, 1)))), 1)
  rep['foot_tilt_before'] = {s: foot_tilt(s) for s in 'lr'}
  # 1) legs: IK to the ankles where they are now
  tg = {}
  for s in 'lr':
    e = bpy.data.objects.new('ik_' + s, None); sc.collection.objects.link(e); e.location = ank[s]; tg[s] = e
    c = pb['calf_' + s].constraints.new('IK'); c.target = e; c.chain_count = 2; c.use_stretch = False
  # 2) pelvis over the standing foot, free hip down
  lat = ank[side] - ank[free]; lat.z = 0; lat = lat.normalized() if lat.length > 1e-6 else Vector((1, 0, 0))
  mm = float(os.environ.get('POSE_WEIGHT_MM', '25')) / 1000; deg = float(os.environ.get('POSE_WEIGHT_DEG', '3.5'))
  fwd = Vector((0, 0, 1)).cross(lat).normalized()
  piv = W('pelvis').translation
  def rot_about(axis, a, c): return Matrix.Translation(c) @ Matrix.Rotation(a, 4, axis) @ Matrix.Translation(-c)
  # dropping the free hip = rotating about the forward axis so the free side goes down
  sgn = 1 if (Matrix.Rotation(0.1, 3, fwd) @ (-lat)).z < 0 else -1
  Tw = Matrix.Translation(lat * mm + Vector((0, 0, -0.008))) @ rot_about(fwd, sgn * math.radians(deg), piv)
  d0 = (W('thigh_' + side).translation - ank[side]).length   # standing hip-to-ankle before
  pb['pelvis'].matrix = Mi @ Tw @ W('pelvis'); bpy.context.view_layer.update()
  # keep the standing leg as long as it was (straight if it was straight): lift or lower the pelvis to match
  H = W('thigh_' + side).translation; dv = H - ank[side]; hz = dv.z; r2 = dv.x ** 2 + dv.y ** 2
  dz = math.sqrt(max(0.0, d0 * d0 - r2)) - hz
  pb['pelvis'].matrix = Mi @ Matrix.Translation((0, 0, dz)) @ W('pelvis'); bpy.context.view_layer.update(); rep['pelvis_dz_mm'] = round(dz * 1000, 1)
  # 3) chest back the other way, head level
  for n, f in (('spine_02', -0.6), ('spine_03', -0.5), ('neck_01', 0.3)):
    if n in pb:
      c_ = W(n).translation; pb[n].matrix = Mi @ rot_about(fwd, f * sgn * math.radians(deg), c_) @ W(n); bpy.context.view_layer.update()
  # 4) standing foot level on the ground: rest orientation turned to the clip's heading
  b = am.data.bones['foot_' + side]; R0 = (M.to_3x3() @ b.matrix_local.to_3x3())
  cur = W('foot_' + side).to_3x3(); h = lambda R: math.atan2((R @ Vector((0, 1, 0))).y, (R @ Vector((0, 1, 0))).x)
  dy = h(cur) - h(R0); Rl = Matrix.Rotation(dy, 3, 'Z') @ R0
  Mf = Rl.to_4x4(); Mf.translation = W('foot_' + side).translation
  pb['foot_' + side].matrix = Mi @ Mf; bpy.context.view_layer.update()
  rep['ankle_slide_mm'] = {s: round((M @ pb['calf_' + s].tail - ank[s]).length * 1000, 1) for s in 'lr'}
  rep['foot_tilt_after'] = {s: foot_tilt(s) for s in 'lr'}
  rep['knee_bend_deg'] = {s: knee(s) for s in 'lr'}
  rep['hip_drop_deg'] = deg; rep['shift_mm'] = mm * 1000
  return rep
