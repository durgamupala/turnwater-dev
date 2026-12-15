# Finger poses for the motion library (11 Dec, owner: "what happened to their hands"). CMU hands flip palms, so the
# retarget drops them, and the procedural clips never set fingers. Without keys, fingers sit at the bind pose:
# straight and splayed (MakeHuman T rest), which reads as stiff claws. This keys every finger joint of every clip
# with a natural hand: RELAXED (real resting hand: knuckles bend most (MCP ~30, PIP ~25, DIP ~10 deg; tips-only curl reads as a claw), more curl toward the pinky, thumb
# slightly in), GRIP (around a handle or tool), FIST (punch). The pose is picked from the clip name.
# Then the hand gate (also in param/mh_rig.py): middle finger curl 25..280 deg summed over 3 joints (straight = stiff),
# index-to-pinky splay <= 25 deg (claw/fan), checked on the posed skeleton at 5 frames per clip.
#   blender -b -P hands.py -- IN_MOTION.glb OUT_MOTION.glb     FORCE=1: also replace finger keys a clip already has
#   (the game's Quaternius clips: their thumb keys assume Quaternius thumbs and stick out as spikes on MakeHuman hands)
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; INM, OUT = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=INM)
arm = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o not in b0 and o.type != 'ARMATURE']: bpy.data.objects.remove(o, do_unlink=True)
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(tr)
FING = ('index', 'middle', 'ring', 'pinky')
# per finger: (MCP, PIP, DIP) flex in degrees; thumb: (01 toward palm, 02, 03 flex)
POSES = {
  'relaxed': {'index': (26, 20, 8), 'middle': (32, 24, 10), 'ring': (36, 28, 12), 'pinky': (40, 30, 12), 'thumb': (22, 12, 14), 'spread': 0.6},
  'grip':    {'index': (58, 68, 30), 'middle': (62, 72, 32), 'ring': (65, 75, 34), 'pinky': (68, 78, 36), 'thumb': (45, 25, 30), 'spread': 0.35},
  # fist: the old (88,100,65)-style curl drove every fingertip 28-33 mm into the palm on all three bodies (qa/rig_check.py
  # fist gate). These angles close the hand with the tips resting just on the palm pad, a little more curl toward the
  # little finger, as a real fist reads. Keep in step with FIST in qa/rig_check.py.
  # (12 Dec: index 80,70,29 -> 77,67,27: a 4-year-old's short index went 2 mm into the palm; adults stay 5-7 mm clear)
  'fist':    {'index': (77, 67, 27), 'middle': (81, 71, 31), 'ring': (81, 72, 31), 'pinky': (81, 70, 29), 'thumb': (60, 35, 40), 'spread': 0.25}}
# HAND_RELAX=1 (Duet 15 Dec, people realism A/B): Ama's sheet showed the relaxed hand as a claw. The fingers fan apart
# from the T rest and bend hard at the middle joints, so each finger reads on its own. A real hanging hand lies as one
# soft cascade: fingers nearly touching, gentle bends that grow toward the little finger, the thumb lying along the
# index instead of reaching forward. Less curl at the middle and tip joints, fingers drawn together, thumb flatter.
if os.environ.get('HAND_RELAX'):
  POSES['relaxed'] = {'index': (16, 13, 6), 'middle': (22, 17, 8), 'ring': (26, 21, 9), 'pinky': (30, 24, 10), 'thumb': (10, 6, 8), 'spread': 0.95,
                       'gather': {'index': 8, 'ring': 7, 'pinky': 8}}
GRIP = ('Carry', 'Pickup', 'Climb', 'Sweep', 'Drink', 'Stir', 'Work', 'Hold', 'Eat', 'Sitting_Work', 'Sitting_Hold', 'Sitting_Eat', 'Crouch_Stir', 'Sitting_Ground_Work',
        'Walk_Carry', 'PickUp', 'Farm', 'Fixing', 'Consume', 'Idle_Lantern', 'TreeChopping', 'OverhandThrow', 'ClimbUp')   # game clip names too
FIST = ('Punch',)
def kind(nm):
  base = nm.split('_cmu')[0].split('_proc')[0]
  if base.startswith(FIST): return 'fist'
  if base.startswith(GRIP): return 'grip'
  return 'relaxed'
R3 = {b.name: b.matrix_local.to_3x3() for b in arm.data.bones}
def local_q(bn, axis_world, deg):   # rest-relative basis rotation = flex about a WORLD (armature) axis
  M = R3[bn]; Rw = Matrix.Rotation(math.radians(deg), 3, Vector(axis_world).normalized())
  return (M.inverted() @ Rw @ M).to_quaternion()
def pose_q(k):
  P = POSES[k]; Q = {}
  for sd, sx in (('l', 1), ('r', -1)):
    if 'hand_' + sd not in R3: continue
    down = Vector((0, 0, -1)); ax = Vector((0, sx, 0))   # rest: fingers along +-X, palm down -> curl about +-Y
    # bring the fingers together a little (the T rest fans them): yaw each MCP toward the middle finger
    mid = R3['middle_01_' + sd].col[1]
    for f in FING:
      for j, ang in zip(('01', '02', '03'), P[f]):
        bn = '%s_%s_%s' % (f, j, sd)
        if bn not in R3: continue
        q = local_q(bn, ax, ang)
        if j == '01' and f != 'middle':
          d = R3[bn].col[1]; yaw = math.degrees(math.atan2(d.cross(mid).z, d.dot(mid))) * P['spread']
          if P.get('gather'):   # HAND_RELAX: lean the finger a few degrees toward the middle one, past parallel, so the
            # fanned rest mesh closes up (bone axes at rest are already near parallel, so 'spread' alone barely moves them)
            tm = arm.data.bones['middle_01_' + sd].head_local - arm.data.bones[bn].head_local; tm -= mid * tm.dot(mid)
            yaw += math.copysign(P['gather'][f], d.cross(tm).z)   # checked by fingertip gaps: index-middle 31 -> 21 mm
          q = local_q(bn, (0, 0, 1), yaw) @ q
        Q[bn] = q
    # thumb folds across toward the middle finger's base: of the two fold directions pick the one that brings the
    # thumb toward it (bone rolls differ between skeletons, so no fixed sign)
    td = R3['thumb_01_' + sd].col[1].normalized(); th = arm.data.bones['thumb_01_' + sd].head_local
    tgt = (arm.data.bones['middle_02_' + sd].head_local - th).normalized()
    tax = td.cross(tgt).normalized()
    for j, ang in zip(('01', '02', '03'), P['thumb']):
      bn = 'thumb_%s_%s' % (j, sd)
      if bn in R3: Q[bn] = local_q(bn, tuple(tax), ang)
  return Q
PQ = {k: pose_q(k) for k in POSES}
def has_fingers(ac):
  return any(('index' in fc.data_path or 'thumb' in fc.data_path) for fc in getattr(ac, 'fcurves', []) or [])
def fcurves_of(ac):
  try: return list(ac.fcurves)
  except Exception: return [fc for l in ac.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
rep = {}
for ac in list(bpy.data.actions):
  fcs = fcurves_of(ac)
  # our own clips (_cmu retargets, _proc) carry identity finger keys from the retarget: always pose those
  if not os.environ.get('FORCE') and not ('_cmu' in ac.name or '_proc' in ac.name) and any('index_0' in fc.data_path or 'thumb_0' in fc.data_path for fc in fcs):
    rep[ac.name] = 'kept'; continue
  k = kind(ac.name); arm.animation_data.action = ac
  if hasattr(ac, 'slots') and len(ac.slots): arm.animation_data.action_slot = ac.slots[0]
  f0, f1 = map(int, ac.frame_range)
  for l in getattr(ac, 'layers', []):   # Blender 5 layered actions: curves live in channelbags
    for st in l.strips:
      for cb in st.channelbags:
        for fc in [fc for fc in cb.fcurves if any('"%s"' % bn in fc.data_path for bn in PQ[k])]: cb.fcurves.remove(fc)
  for bn, q in PQ[k].items():
    pb = arm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
    for f in (f0, f1):
      pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f, group=bn)
  rep[ac.name] = k
# ---- hand gate on the posed skeleton
def hand_metrics(sd):
  W = lambda n: arm.matrix_world @ arm.pose.bones[n].matrix
  d = lambda n: (W(n).col[1].xyz).normalized()
  ch = ['hand_' + sd] + ['middle_0%d_%s' % (i, sd) for i in (1, 2, 3)]
  curl = sum(math.degrees(d(x).angle(d(y))) for x, y in zip(ch, ch[1:]))
  splay = math.degrees(d('index_01_' + sd).angle(d('pinky_01_' + sd)))
  return curl, splay
GATE = {}
for ac in bpy.data.actions:
  arm.animation_data.action = ac
  if hasattr(ac, 'slots') and len(ac.slots): arm.animation_data.action_slot = ac.slots[0]
  f0, f1 = map(int, ac.frame_range); worst = []
  for f in np.linspace(f0, f1, 5).astype(int):
    sc.frame_set(int(f))
    for sd in ('l', 'r'): worst.append(hand_metrics(sd))
  c = [w[0] for w in worst]; s = [w[1] for w in worst]
  GATE[ac.name] = {'pose': rep.get(ac.name), 'curl_deg': [round(min(c)), round(max(c))], 'splay_deg': round(max(s), 1),
                   'verdict': 'PASS' if min(c) >= 25 and max(c) <= 280 and max(s) <= 25 else 'FIX'}
arm.animation_data.action = None
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
for a in bpy.data.actions:
  tr = arm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
J = os.path.splitext(INM)[0] + '.json'; old = json.load(open(J)) if os.path.exists(J) else {}
for k, v in GATE.items(): old.setdefault(k, {})['hands'] = v
json.dump(old, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
bad = {k: v for k, v in GATE.items() if v['verdict'] != 'PASS'}
print('HANDS', len(GATE), 'clips', len(GATE) - len(bad), 'pass', json.dumps(bad)[:600])
