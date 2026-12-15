# Upright posture for the motion library (15 Dec, owner on the Ama sheet: "back went back, shoulders came front").
# Measured on every body (ama, walker, elder; MH rest upper spine -2..+7 deg): the retargeted clips flex spine_02 +
# spine_03 forward by 12-14 deg EACH on top of the MakeHuman rest curve, so the chest rounds 15-25 deg forward
# (spine_03 -> neck), the shoulders sit 12-19 cm in front of the mid spine (rest: 1-5 cm), the hips push back and the
# head tips up to look ahead. The stock game Idle_Loop does it too (+14 deg): the clips were made on rigs whose spine rest
# already leans back, so the same local rotations hunch a MakeHuman spine.
# Fix: per clip, one constant extension on spine_02 + spine_03 (half each, about the bone's own sideways axis) that brings
# the clip's mean upper-spine lean to rest + UP_TARGET. Constant per clip keeps every breath/sway of the motion. The neck is
# NOT compensated, so the head comes down from looking up to level. Only clips that stand (pelvis >= 0.8 of rest height,
# mean trunk lean < 25 deg): crouches, sits, bows and kneels keep their bend.
# Then the posture gate (also qa use): upright clips must have mean upper lean <= rest + UP_MAX and shoulders <= SH_MAX mm
# in front of spine_03 on this skeleton.
# The neck then gets its own constant offset so the head's lean comes back to its rest lean (+HEAD_TARGET): straightening
# the chest alone tips the head further back (it was already tipped up to look ahead over the hunch).
# Measured on a real body (BODY_bl.glb): the motion file's own armature has another rest curve (upper -11 deg).
#   blender -b -P posture.py -- IN_MOTION.glb OUT_MOTION.glb BODY_bl.glb   (writes OUT .json with a 'posture' entry per clip)
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; INM, OUT, BODY = A[:3]
HEAD_TARGET = float(os.environ.get('HEAD_TARGET', '0')); HYAW_MAX = float(os.environ.get('HYAW_MAX', '8'))
UP_TARGET = float(os.environ.get('UP_TARGET', '8'))   # deg of forward upper-spine lean over rest a relaxed stander keeps
SH_TARGET = float(os.environ.get('SH_TARGET', '60'))   # mm the shoulder joints may sit further forward than at rest
HAND_CLEAR = float(os.environ.get('HAND_CLEAR', '0.025')); ABD_MAX = float(os.environ.get('ABD_MAX', '14'))
STANCE_MAX = float(os.environ.get('STANCE_MAX', '1.3')); STANCE_DEG_MAX = float(os.environ.get('STANCE_DEG_MAX', '10'))
UP_MAX = float(os.environ.get('UP_MAX', '12')); SH_MAX = float(os.environ.get('SH_MAX', '80'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=INM)
arm = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o not in b0 and o.type != 'ARMATURE']: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(tr)
b1 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BODY)
meas = [o for o in bpy.data.objects if o not in b1 and o.type == 'ARMATURE'][0]; meas.animation_data_create()
P = meas.pose.bones
def fcurves_of(ac):
  try: return list(ac.fcurves)
  except Exception: return [fc for l in ac.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
def W(n, tail=False): return meas.matrix_world @ (P[n].tail if tail else P[n].head)
def frame_fwd():
  # body forward in armature space at the current frame (from the shoulder line and toes, as frame_meas)
  bpy.context.view_layer.update(); Mi = meas.matrix_world.inverted().to_3x3()
  l, r = W('upperarm_l'), W('upperarm_r'); side = l - r; side.z = 0; side.normalize()
  fwd = Vector((0, 0, 1)).cross(side)
  toe = (W('ball_l') + W('ball_r')) / 2 - (W('foot_l') + W('foot_r')) / 2; toe.z = 0
  if fwd.dot(toe) < 0: fwd = -fwd
  return (Mi @ fwd).normalized()
from mathutils.kdtree import KDTree
BMESH = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature() is not None]
def hand_clear(ac, n=5):
  # smallest distance (m) from the hand and finger joints to the body's skin away from the arms, over n frames:
  # a hand closer than HAND_CLEAR to the thigh sinks into the shorts once a garment is on (owner 15 Dec)
  use(ac); f0, f1 = ac.frame_range; worst = 9.0
  for f in np.linspace(f0, f1, n):
    sc.frame_set(int(round(f))); dg = bpy.context.evaluated_depsgraph_get(); kd_pts = []
    for o in BMESH:
      ev = o.evaluated_get(dg); me_ = ev.to_mesh(); names_ = [g.name for g in o.vertex_groups]
      for v in me_.vertices:
        gs = [names_[g.group] for g in o.data.vertices[v.index].groups if g.weight > 0.3] if v.index < len(o.data.vertices) else []
        if any(('arm' in x or 'hand' in x or x.startswith(('index', 'middle', 'ring', 'pinky', 'thumb'))) for x in gs): continue
        kd_pts.append(o.matrix_world @ v.co)
      ev.to_mesh_clear()
    kd = KDTree(len(kd_pts))
    for i, q in enumerate(kd_pts): kd.insert(q, i)
    kd.balance()
    for sd in ('l', 'r'):
      for q in (W('hand_' + sd), W('hand_' + sd, True), W('middle_02_' + sd), W('index_02_' + sd), W('pinky_02_' + sd)):
        worst = min(worst, kd.find(q)[2])
      for b in ('index_03_', 'middle_03_', 'ring_03_', 'pinky_03_', 'thumb_03_'):   # fingertips: thinner, 15 mm less needed
        if b + sd in P: worst = min(worst, kd.find(W(b + sd, True))[2] + 0.015)
  return worst
def frame_meas():
  bpy.context.view_layer.update()
  l, r = W('upperarm_l'), W('upperarm_r'); side = l - r; side.z = 0; side.normalize()
  fwd = Vector((0, 0, 1)).cross(side)
  toe = (W('ball_l') + W('ball_r')) / 2 - (W('foot_l') + W('foot_r')) / 2; toe.z = 0
  if fwd.dot(toe) < 0: fwd = -fwd
  lean = lambda a, b: math.degrees(math.atan2((b - a).dot(fwd), (b - a).z))
  pel, s3, nk = W('pelvis'), W('spine_03'), W('neck_01'); hd = W('head' if 'head' in P else 'Head', True)
  hb = 'head' if 'head' in P else 'Head'; hf = (meas.matrix_world.to_3x3() @ P[hb].matrix.to_3x3() @ HEAD_AX); hf.z = 0
  hy = math.degrees(math.atan2(fwd.cross(hf).z, fwd.dot(hf))) if hf.length > 1e-6 else 0.0
  return dict(trunk=lean(pel, nk), upper=lean(s3, nk), head=lean(nk, hd), sh=((l + r) / 2 - s3).dot(fwd) * 1000, pz=pel.z, hyaw=hy)
def use(ac):
  for o in (arm, meas):
    o.animation_data.action = ac
    if hasattr(ac, 'slots') and len(ac.slots): o.animation_data.action_slot = ac.slots[0]
def clip_meas(ac, n=9):
  use(ac); f0, f1 = ac.frame_range; ms = []
  for f in np.linspace(f0, f1, n): sc.frame_set(int(round(f))); ms.append(frame_meas())
  return {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}
meas.animation_data.action = None
for pb in P: pb.matrix_basis = Matrix.Identity(4)
HEAD_AX = Vector((0, 1, 0))
def _rest_head_axis():
  # the head bone's local axis that points where the face looks, from the rest pose (body forward from toes)
  bpy.context.view_layer.update(); l, r = W('upperarm_l'), W('upperarm_r'); side = l - r; side.z = 0; side.normalize()
  fwd = Vector((0, 0, 1)).cross(side); toe = (W('ball_l') + W('ball_r')) / 2 - (W('foot_l') + W('foot_r')) / 2; toe.z = 0
  if fwd.dot(toe) < 0: fwd = -fwd
  hb = 'head' if 'head' in P else 'Head'
  return ((meas.matrix_world.to_3x3() @ P[hb].matrix.to_3x3()).inverted() @ fwd).normalized()
HEAD_AX = _rest_head_axis()
REST = frame_meas()
SP = [b for b in ('spine_02', 'spine_03') if b in P]
def quat_curves(ac, bn):
  fc = {f.array_index: f for f in fcurves_of(ac) if f.data_path == 'pose.bones["%s"].rotation_quaternion' % bn}
  return fc if len(fc) == 4 else None
def set_ext(ac, orig, ang, bones, axis=(1, 0, 0)):
  # extension = rotation about the bone's own X (sideways) axis, applied before the clip's own rotation
  for bn in bones:
    fc = quat_curves(ac, bn); Q = Quaternion(axis, math.radians(ang / len(bones)))
    for i, kq in enumerate(orig[bn]):
      q = Q @ Quaternion(kq)
      for c in range(4): fc[c].keyframe_points[i].co.y = q[c]
    for c in range(4): fc[c].update()
def ensure_keys(ac, bones):
  for bn in bones:
    if quat_curves(ac, bn) is None:   # clip leaves this bone at rest: key it so it can be corrected
      use(ac); P[bn].rotation_mode = 'QUATERNION'; P[bn].rotation_quaternion = (1, 0, 0, 0)
      for f in ac.frame_range: P[bn].keyframe_insert('rotation_quaternion', frame=int(f), group=bn)
def solve_clav(ac, want):
  # shoulders rolled forward = clavicles protracted: ease their rotations toward rest (slerp t) until the shoulder
  # joints sit <= want mm in front of spine_03
  bones = [b for b in ('clavicle_l', 'clavicle_r') if b in P]; ensure_keys(ac, bones)
  orig = {bn: [Quaternion(tuple(quat_curves(ac, bn)[c].keyframe_points[i].co.y for c in range(4))) for i in range(len(quat_curves(ac, bn)[0].keyframe_points))] for bn in bones}
  def put(t):
    for bn in bones:
      fc = quat_curves(ac, bn)
      for i, q in enumerate(orig[bn]):
        r = q.slerp(Quaternion(), t)
        for c in range(4): fc[c].keyframe_points[i].co.y = r[c]
      for c in range(4): fc[c].update()
    return clip_meas(ac, 5)['sh']
  if put(0.0) <= want: return 0.0
  lo, hi = 0.0, 1.0
  if put(hi) > want: return 1.0
  for _ in range(6):
    mid = (lo + hi) / 2
    if put(mid) > want: lo = mid
    else: hi = mid
  put(hi); return round(hi, 2)
def solve(ac, bones, key, want, axis=(1, 0, 0)):
  orig = {bn: [tuple(quat_curves(ac, bn)[c].keyframe_points[i].co.y for c in range(4)) for i in range(len(quat_curves(ac, bn)[0].keyframe_points))] for bn in bones}
  # the sign of 'about X' depends on the rig's bone rolls: probe, then secant to the target
  set_ext(ac, orig, -10.0, bones, axis); u1 = clip_meas(ac, 5)[key]; set_ext(ac, orig, 0.0, bones, axis); u0 = clip_meas(ac, 5)[key]
  k = (u1 - u0) / -10.0 if abs(u1 - u0) > 1e-3 else -1.0
  ang = (want - u0) / k
  for _ in range(3):
    ang = max(-40.0, min(40.0, ang)); set_ext(ac, orig, ang, bones, axis); u = clip_meas(ac, 5)[key]
    if abs(u - want) < 0.7: break
    ang += (want - u) / k
  return round(ang, 1)
ARMS = [b for b in ('upperarm_l', 'upperarm_r') if b in P]
def arm_record(ac, bones=None):
  # armature-space rotation of each upper arm at every key of its curves (the arms hung right for the clip as authored)
  use(ac); rec = {}
  for bn in (bones or ARMS):
    fc = quat_curves(ac, bn)
    if fc is None: continue
    fr = [k.co.x for k in fc[0].keyframe_points]; rec[bn] = []
    for f in fr:
      sc.frame_set(int(f), subframe=f - int(f)); bpy.context.view_layer.update(); rec[bn].append(P[bn].matrix.to_quaternion())
  return rec
def arm_restore(ac, rec, abd=0.0, mid_bone='spine_03'):
  # after the spine/clavicle change, re-key the upper arms so they keep their armature-space direction: else the arm
  # swing rotates back with the chest and the forearms pass through the hips (self_hit: 4-6 cm in walk/jog)
  use(ac)
  for bn, qs in rec.items():
    fc = quat_curves(ac, bn); pb = P[bn]; par = pb.parent; bone = pb.bone
    for i, k in enumerate(fc[0].keyframe_points):
      f = k.co.x; sc.frame_set(int(f), subframe=f - int(f)); bpy.context.view_layer.update()
      pm = par.matrix if par else Matrix.Identity(4)
      rest_rel = (bone.parent.matrix_local.inverted() @ bone.matrix_local) if bone.parent else bone.matrix_local
      qa = qs[i]
      if abd:   # abduct: turn the arm about the body's forward axis, away from the midline
        fw = frame_fwd(); sh = (meas.matrix_world.inverted() @ W(bn)); mid = meas.matrix_world.inverted() @ W(mid_bone)
        out = sh - mid; out = out - fw * out.dot(fw); out.normalize()
        d = qa @ Vector((0, 1, 0)); Rp = Quaternion(fw, math.radians(abs(abd))); Rm = Quaternion(fw, -math.radians(abs(abd)))
        outw, inw = (Rp, Rm) if (Rp @ d).dot(out) > (Rm @ d).dot(out) else (Rm, Rp)
        qa = (outw if abd > 0 else inw) @ qa   # abd < 0: toward the midline (stance)
      basis = (pm @ rest_rel).to_quaternion().inverted() @ qa
      if basis.dot(Quaternion(tuple(fc[c].keyframe_points[i].co.y for c in range(4)))) < 0: basis.negate()
      for c in range(4): fc[c].keyframe_points[i].co.y = basis[c]
    for c in range(4): fc[c].update()
rep = {}
for ac in list(bpy.data.actions):
  m0 = clip_meas(ac); e = {'before': {k: round(v, 1) for k, v in m0.items() if k != 'pz'}}
  stand = m0['pz'] >= 0.8 * REST['pz'] and m0['trunk'] < 25
  # runners lean into the run (real jog/sprint trunk +5..+15 deg): only idles, talks and walks are straightened
  # (straightened jog left a forearm 2.4 cm in the trunk on ama that no 60 fps repair could clear)
  if any(w in ac.name for w in os.environ.get('POSTURE_SKIP', 'Jog_,Sprint_,Run_').split(',') if w): stand = False
  want = REST['upper'] + UP_TARGET
  rec = arm_record(ac) if stand and os.environ.get('KEEP_ARMS', '1') == '1' else {}
  if stand and m0['upper'] > want + 1:
    ensure_keys(ac, SP + ['neck_01'])
    e['ext_deg'] = solve(ac, SP, 'upper', want)
    e['neck_deg'] = solve(ac, ['neck_01'], 'head', REST['head'] + HEAD_TARGET)
  if stand and abs(m0['hyaw']) > HYAW_MAX:
    # owner 15 Dec: head twisted back over the shoulder (talk clip: performer looks at someone to the side). One constant
    # turn about the neck's own long axis brings the clip's MEAN head turn (vs the chest) to 0; the turns while talking stay
    hbs = [b for b in ('neck_01', 'head') if b in P]; ensure_keys(ac, hbs)
    e['head_yaw_deg'] = solve(ac, hbs, 'hyaw', 0.0, (0, 1, 0))
  if stand: e['clav_t'] = solve_clav(ac, REST['sh'] + SH_TARGET)
  if rec:
    arm_restore(ac, rec); e['hand_clear_mm'] = round(hand_clear(ac) * 1000); abd = 0.0
    while e['hand_clear_mm'] < HAND_CLEAR * 1000 and abd < ABD_MAX:
      abd += 2.0; arm_restore(ac, rec, abd); e['hand_clear_mm'] = round(hand_clear(ac) * 1000)
    e['abduct_deg'] = abd
  m1 = clip_meas(ac); e['after'] = {k: round(v, 1) for k, v in m1.items() if k != 'pz'}
  # STANCE (owner 15 Dec back view: legs splayed, knock-kneed look): the talk clip stands with the ankles 42 cm apart on
  # a 20 cm hip. Idle/talk clips (not walks or runs) get one constant thigh adduction until the mean ankle spacing is
  # <= STANCE_MAX x hip spacing; the feet keep their armature-space orientation (soles stay flat)
  if stand and not any(w in ac.name for w in ('Walk', 'Jog', 'Run', 'Sprint')) and all(b in P for b in ('thigh_l', 'thigh_r', 'foot_l', 'foot_r')):
    def feet_ratio(n=5):
      use(ac); f0_, f1_ = ac.frame_range; r_ = []
      for f in np.linspace(f0_, f1_, n):
        sc.frame_set(int(round(f))); bpy.context.view_layer.update()
        d_ = W('foot_l') - W('foot_r'); d_.z = 0; h_ = W('thigh_l') - W('thigh_r'); h_.z = 0; r_.append(d_.length / max(h_.length, 1e-6))
      return float(np.mean(r_))
    r0 = feet_ratio(); e['stance_ratio'] = round(r0, 2)
    if r0 > STANCE_MAX:
      ensure_keys(ac, ['thigh_l', 'thigh_r', 'foot_l', 'foot_r'])
      rt = arm_record(ac, ['thigh_l', 'thigh_r']); rf_ = arm_record(ac, ['foot_l', 'foot_r']); a_ = 0.0
      while a_ < STANCE_DEG_MAX:
        a_ += 1.0; arm_restore(ac, rt, -a_, 'pelvis'); arm_restore(ac, rf_)
        r1 = feet_ratio()
        if r1 <= STANCE_MAX: break
      e['stance_adduct_deg'] = a_; e['stance_ratio_after'] = round(r1, 2)
  e['stand'] = bool(stand)
  e['verdict'] = 'PASS' if (not stand or (m1['upper'] <= REST['upper'] + UP_MAX and m1['sh'] <= SH_MAX and e.get('hand_clear_mm', 99) >= HAND_CLEAR * 1000 - 3)) else 'FIX'
  rep[ac.name] = e
  print('POSTURE %-30s %s trunk %+5.1f -> %+5.1f upper %+5.1f -> %+5.1f  sh %4.0f -> %4.0f mm  head %+5.1f -> %+5.1f yaw %+4.0f -> %+4.0f  ext %s neck %s clav %s abd %s  %s' % (ac.name[:30], 'stand' if stand else 'bend ', m0['trunk'], m1['trunk'], m0['upper'], m1['upper'], m0['sh'], m1['sh'], m0['head'], m1['head'], m0['hyaw'], m1['hyaw'], e.get('ext_deg', '-'), e.get('neck_deg', '-'), e.get('clav_t', '-'), str(e.get('abduct_deg', '-')) + ' hand ' + str(e.get('hand_clear_mm', '-')), e['verdict']), flush=True)
  if 'stance_ratio' in e: print('POSTURE_STANCE %-24s ratio %.2f -> %s  adduct %s deg' % (ac.name[:24], e['stance_ratio'], e.get('stance_ratio_after', '-'), e.get('stance_adduct_deg', 0)))
print('POSTURE_REST upper %+.1f sh %.0f mm head %+.1f' % (REST['upper'], REST['sh'], REST['head']))
for o in (arm, meas): o.animation_data.action = None
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
for a in bpy.data.actions:
  tr = arm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
J = os.path.splitext(INM)[0] + '.json'; old = json.load(open(J)) if os.path.exists(J) else {}
for k, v in rep.items(): old.setdefault(k, {})['posture'] = v
old.setdefault('_posture_note', 'motion/posture.py 15 Dec: standing clips get one constant spine_02+spine_03 extension so the chest is not hunched; gate upper <= rest+%g deg, shoulders <= %g mm ahead of spine_03' % (UP_MAX, SH_MAX))
json.dump(old, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
bad = [k for k, v in rep.items() if v['verdict'] != 'PASS']
print('POSTURE_DONE', OUT, len(rep), 'clips', len(bad), 'FIX', bad[:8])
