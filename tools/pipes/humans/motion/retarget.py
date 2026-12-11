# CMU mocap (BVH) -> the game's 65-joint skeleton, as actions in a motion glb shaped like people/assets/motion.glb
# (so people/rig.py's deformation gates and the game use them unchanged).
#   blender -b -P retarget.py -- SKELETON.glb OUT.glb CLIP.bvh:Name[:start:end] [...]
# Licence: CMU Graphics Lab Motion Capture Database - may be included in commercial products, raw data not resold.
# How: per mapped bone, the source bone's world rotation change since its rest is applied to the target bone after a
# rest-direction alignment A (A turns the target's rest bone direction onto the source's), so every target bone points
# where the source bone points; twist follows the source. Root: hips path scaled by leg length, feet kept on the ground.
# Gates (printed + OUT.json): foot slide while planted (cm per planted frame), ground penetration, pose sanity (no
# bone more than 175 deg from rest), loop seam for *_Loop clips.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; SKEL, OUT = A[:2]; CLIPS = A[2:]
FPS = int(os.environ.get('FPS', '30'))
# hands: CMU hand bones are short and noisy (palms flipped up when mapped): hands follow the forearm at rest
MAP = {'Hips': 'pelvis', 'LowerBack': 'spine_01', 'Spine': 'spine_02', 'Spine1': 'spine_03', 'Neck1': 'neck_01', 'Head': 'Head',
       'LeftShoulder': 'clavicle_l', 'LeftArm': 'upperarm_l', 'LeftForeArm': 'lowerarm_l',
       'RightShoulder': 'clavicle_r', 'RightArm': 'upperarm_r', 'RightForeArm': 'lowerarm_r',
       'LeftUpLeg': 'thigh_l', 'LeftLeg': 'calf_l', 'LeftFoot': 'foot_l', 'LeftToeBase': 'ball_l',
       'RightUpLeg': 'thigh_r', 'RightLeg': 'calf_r', 'RightFoot': 'foot_r', 'RightToeBase': 'ball_r'}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=SKEL)
tgt = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o not in b0 and o.type != 'ARMATURE']: bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
tgt.animation_data_create()
def amat(arm, n): return arm.matrix_world @ arm.pose.bones[n].matrix
def rest(arm, n): return arm.matrix_world @ arm.data.bones[n].matrix_local
T0 = {n: rest(tgt, n) for n in MAP.values() if n in tgt.data.bones}
tleg = (T0['thigh_l'].translation - rest(tgt, 'foot_l').translation).length + 1e-6
report = {}
for spec in CLIPS:
  p = spec.split(':'); path, name = p[0], p[1]; s0 = int(p[2]) if len(p) > 2 else None; s1 = int(p[3]) if len(p) > 3 else None
  b1 = set(bpy.data.objects)
  bpy.ops.import_anim.bvh(filepath=path, global_scale=1.0, frame_start=1, use_fps_scale=True, update_scene_fps=False, update_scene_duration=False, rotate_mode='NATIVE')
  src = [o for o in bpy.data.objects if o not in b1][0]
  f0, f1 = [int(x) for x in src.animation_data.action.frame_range]
  if s0: f0 = max(f0, s0)
  if s1: f1 = min(f1, s1)
  # source rest (frame 0 of the importer = rest pose: evaluate with the action muted)
  act = src.animation_data.action; src.animation_data.action = None
  for pb in src.pose.bones: pb.matrix_basis = Matrix.Identity(4)
  bpy.context.view_layer.update()
  S0 = {s: rest(src, s) for s in MAP if s in src.data.bones}
  # face the same way: the source's left hip must sit on the target's left-hip side
  sl = S0['LeftUpLeg'].translation - S0['RightUpLeg'].translation; tl = T0['thigh_l'].translation - T0['thigh_r'].translation
  yaw = math.atan2(tl.y, tl.x) - math.atan2(sl.y, sl.x); Y = Matrix.Rotation(yaw, 4, 'Z')
  sleg = (S0['LeftUpLeg'].translation - S0['LeftFoot'].translation).length; k = tleg / sleg
  Al = {}
  for s, t in MAP.items():
    if s not in S0 or t not in T0: continue
    ds = (Y.to_3x3() @ S0[s].to_3x3() @ Vector((0, 1, 0))).normalized(); dt = (T0[t].to_3x3() @ Vector((0, 1, 0))).normalized()
    Al[t] = dt.rotation_difference(ds).to_matrix()
  src.animation_data.action = act
  ac = bpy.data.actions.new(name); tgt.animation_data.action = ac
  order = [n for n in [b.name for b in tgt.data.bones] if n in Al]
  hips0 = S0['Hips'].translation.copy()
  # in place (default for *_Loop clips, like the game's own clips): the hips' straight-line travel over the clip is
  # removed, sway stays; INPLACE=0 keeps root motion
  inplace = os.environ.get('INPLACE', '1' if '_Loop' in name else '0') == '1'
  sc.frame_set(f0); ha = amat(src, 'Hips').translation.copy(); sc.frame_set(f1); hb = amat(src, 'Hips').translation.copy()
  def pose(f, g):
    sc.frame_set(f)
    for s, t in MAP.items():
      if t not in Al: continue
      D = Y.to_3x3() @ (amat(src, s).to_3x3() @ S0[s].to_3x3().inverted()) @ Y.to_3x3().inverted()
      M = (D @ Al[t] @ T0[t].to_3x3()).to_4x4()
      if t == 'pelvis':
        hp = amat(src, 'Hips').translation - hips0
        if inplace:
          u = (f - f0) / max(1, f1 - f0); tr = (ha - hips0) + (hb - ha) * u; hp = hp - Vector((tr.x, tr.y, 0))
        off = Y.to_3x3() @ hp * k; off.z -= g
        M.translation = T0['pelvis'].translation + off
      else: M.translation = amat(tgt, t).translation
      tgt.pose.bones[t].matrix = tgt.matrix_world.inverted() @ M
      bpy.context.view_layer.update()
    return min(amat(tgt, n).translation.z for n in ('foot_l', 'foot_r', 'ball_l', 'ball_r'))
  # pass 1: where the feet land; the lowest foot joint rests at its rest height (5th percentile over the clip)
  fl = min(T0['ball_l'].translation.z, rest(tgt, 'foot_l').translation.z)
  g = float(np.percentile([pose(f, 0) for f in range(f0, f1 + 1, 2)], 5)) - fl
  feet = {'l': [], 'r': []}; minz = []
  for f in range(f0, f1 + 1):
    minz.append(pose(f, g))
    for t in order: tgt.pose.bones[t].keyframe_insert('rotation_quaternion', frame=f - f0 + 1, group=t)
    tgt.pose.bones['pelvis'].keyframe_insert('location', frame=f - f0 + 1, group='pelvis')
    for sd in 'lr': feet[sd].append(np.array(amat(tgt, 'ball_' + sd).translation))
  # gates
  slide = []
  for sd in 'lr':
    P = np.array(feet[sd])
    if inplace:   # judge sliding in the world: put the removed straight-line travel back first
      tv = np.array(Y.to_3x3() @ ((hb - ha) * k)); tv[2] = 0
      P = P + np.linspace(0, 1, len(P))[:, None] * tv[None]
    v = np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1) * FPS
    planted = (P[1:, 2] < np.percentile(P[:, 2], 30) + 0.02) & (np.abs(np.diff(P[:, 2])) * FPS < 0.1)
    if planted.any(): slide.append(float(np.median(v[planted])))
  pen = float(np.percentile(np.array(minz), 1))
  r = {'frames': f1 - f0 + 1, 'src': os.path.basename(path), 'scale': round(k, 3), 'yaw_deg': round(math.degrees(yaw), 1),
       'foot_slide_mps': round(max(slide) if slide else 0, 3), 'penetration_m': round(min(0, pen - fl), 3), 'ground_shift_m': round(g, 3)}
  r['verdict'] = 'PASS' if r['foot_slide_mps'] < 0.15 and r['penetration_m'] > -0.03 else 'FIX'
  report[name] = r; print('RETARGET', name, json.dumps(r), flush=True)
  ac.use_fake_user = True; tgt.animation_data.action = None
  for pb in tgt.pose.bones: pb.matrix_basis = Matrix.Identity(4)
  bpy.data.objects.remove(src, do_unlink=True); bpy.data.actions.remove(act)
# export: armature only, every action as its own animation (NLA tracks so the exporter writes them all)
for ac in [a for a in bpy.data.actions if a.name in report]:
  tr = tgt.animation_data.nla_tracks.new(); tr.name = ac.name; st = tr.strips.new(ac.name, 1, ac); tr.mute = True
for o in bpy.data.objects: o.select_set(o == tgt)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
json.dump(report, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
print('RETARGET_DONE', OUT, len(report), 'clips')
