# Arms that hang clear of the body in every clip (Duet, 15 Dec, part 8, flag ARM_CLEAR). The CMU subjects are slimmer
# through the chest and hips than the cast, so with the clip's own shoulder angles the arms hang too far in: on the
# closed stand-in bodies 20-150 upper-arm and forearm triangles cross the trunk's skin on every frame of every clip
# (8-30 cm down the arm, not at the joint), and the scan garment's sleeve goes into its own torso cloth.
# Per clip and frame, each upper arm is turned out about the chest's forward axis (the elbow and hand go out sideways,
# nothing else changes) by the smallest angle at which no arm triangle further than ARM_CLEAR_NEAR_CM (12) from the
# shoulder crosses the trunk's skin pushed out by ARM_CLEAR_MM (2), found by bisection up to ARM_CLEAR_MAX (18 deg).
# (8 mm of room for the cloth, measured from 6 cm, sent most frames to the 18 deg cap and the arms read held out;
# 2 mm from 12 cm clears the skin and the cloth checks still fall 50-75 %, and the arms read relaxed.) All bodies given are judged together (the largest angle wins, one clip for the whole cast).
# The angles are then widened over +-2 frames and smoothed (wrapping round on _Loop clips), so the arm never pops,
# and keyed on every frame. The arm is taken as rigid about the shoulder for the test (it is, below the armpit).
#   blender -b -P arm_clear.py -- MOTION.glb OUT.glb BODY.glb [BODY.glb ...]   (or python3 with the bpy module)
# motion/mocap_fit_armclear.glb is mocap_fit.glb run once with the three CPU stand-in bodies (walker, elder, Ama;
# all five clips, 7.6 min); run.sh's ARM_CLEAR makes one per figure from its own closed body instead.   env ARM_CLEAR_CLIPS=prefix,prefix (all)
# Prints ARM_CLEAR {clip: {side: [mean, max deg], crossing before/after per frame}}. Check: qa/self_hit.py (gates),
# qa/cloth_walk_check.py --n 34, qa/rig_check.py
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; INM, OUT, BODIES = A[0], A[1], A[2:]; E = os.environ.get
MM = float(E('ARM_CLEAR_MM', '2')) / 1000; MAXD = float(E('ARM_CLEAR_MAX', '18')); NEAR = float(E('ARM_CLEAR_NEAR_CM', '12')) / 100
CLIPS = [c for c in E('ARM_CLEAR_CLIPS', '').split(',') if c]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(f):
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); return [o for o in bpy.data.objects if o not in b0]
Mo = imp(INM); marm = next(o for o in Mo if o.type == 'ARMATURE')
for o in [o for o in Mo if o.type != 'ARMATURE']: bpy.data.objects.remove(o, do_unlink=True)
ALL = list(bpy.data.actions); acts = [a for a in ALL if not CLIPS or a.name.startswith(tuple(CLIPS))]; marm.animation_data_create()
for tr in list(marm.animation_data.nla_tracks): marm.animation_data.nla_tracks.remove(tr)
ARMB = ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'); TRUNK = ('spine', 'pelvis', 'neck')
bods = []
for f in BODIES:
  objs = imp(f); arm = next(o for o in objs if o.type == 'ARMATURE')
  bod = max([o for o in objs if o.type == 'MESH' and any(m and m.name.lower().startswith('skin') for m in o.data.materials)] or [o for o in objs if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
  for o in objs:
    if o not in (arm, bod): bpy.data.objects.remove(o, do_unlink=True)
  dom = [bod.vertex_groups[max(v.groups, key=lambda x: x.weight).group].name if len(v.groups) else '-' for v in bod.data.vertices]
  side = {s: np.array([d.startswith(ARMB) and d.endswith('_' + s) for d in dom]) for s in 'lr'}
  trunk = np.array([d.startswith(TRUNK) for d in dom])
  arm.animation_data_create(); bods.append((os.path.basename(f), arm, bod, side, trunk))
def setact(arm, act):
  arm.animation_data.action = act
  if hasattr(act, 'slots') and len(act.slots): arm.animation_data.action_slot = act.slots[0]
def measure(arm, bod, side, trunk):
  """posed mesh -> per side: function angle -> number of arm triangles crossing the pushed-out trunk"""
  bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); be = bod.evaluated_get(dg); me = be.to_mesh(); M = bod.matrix_world
  V = np.array([(M @ v.co)[:] for v in me.vertices]); N = np.array([(M.to_3x3() @ v.normal).normalized()[:] for v in me.vertices])
  me.calc_loop_triangles(); T = np.array([t.vertices[:] for t in me.loop_triangles]); be.to_mesh_clear()
  tT = T[trunk[T].all(1)]; Vt = V + N * MM * trunk[:, None]
  bt = BVHTree.FromPolygons([tuple(x) for x in Vt], [tuple(x) for x in tT])
  sp = arm.matrix_world @ arm.pose.bones['spine_03'].matrix; fwd = np.array((sp.to_3x3() @ Vector((0, 0, 1)))[:])
  out = {}
  for s in 'lr':
    pb = arm.pose.bones['upperarm_' + s]; h = np.array((arm.matrix_world @ pb.head)[:])
    aT = T[side[s][T].all(1)]; c = V[aT].mean(1); aT = aT[np.linalg.norm(c - h, axis=1) > NEAR]
    # the axis: the chest's forward direction; its sign turns the elbow away from the body's midline
    ax = fwd / np.linalg.norm(fwd)
    el = np.array((arm.matrix_world @ arm.pose.bones['lowerarm_' + s].head)[:]); mid = np.array((arm.matrix_world @ arm.pose.bones['spine_03'].head)[:])
    def rot(deg, ax=ax, h=h):
      R = np.array(Matrix.Rotation(math.radians(deg), 3, Vector(ax)))
      return (V - h) @ R.T + h
    e1 = (el - h) @ np.array(Matrix.Rotation(math.radians(5), 3, Vector(ax))).T + h
    sg = 1.0 if abs(e1[0] - mid[0]) > abs(el[0] - mid[0]) else -1.0
    ids = np.unique(aT)
    def count(deg, aT=aT, ids=ids, sg=sg, rot=rot):   # defaults bind this side (a closure would see the last side)
      if not len(aT): return 0
      W_ = V.copy(); W_[ids] = rot(sg * deg)[ids]
      ba = BVHTree.FromPolygons([tuple(x) for x in W_], [tuple(x) for x in aT])
      return len({i for i, j in ba.overlap(bt)})
    out[s] = (count, sg, ax, h)
  return out
rep = {}
for act in acts:
  f0, f1 = (int(x) for x in act.frame_range); frames = list(range(f0, f1 + 1)); need = {s: np.zeros(len(frames)) for s in 'lr'}
  before = []; sg_ax = {}
  for _, arm, bod, side, trunk in bods:
    setact(arm, act)
  for k, fr in enumerate(frames):
    sc.frame_set(fr); nb = 0
    for nm, arm, bod, side, trunk in bods:
      ms = measure(arm, bod, side, trunk)
      for s in 'lr':
        cnt, sg, ax, h = ms[s]; c0 = cnt(0); nb += c0
        if c0 == 0: continue
        if cnt(MAXD) > 0: need[s][k] = max(need[s][k], MAXD); continue
        lo, hi = 0.0, MAXD
        for _ in range(6):
          m_ = 0.5 * (lo + hi)
          if cnt(m_) > 0: lo = m_
          else: hi = m_
        need[s][k] = max(need[s][k], hi)
    before.append(nb)
  loop = '_Loop' in act.name; ang = {}
  for s in 'lr':
    x = need[s]; L = len(x); idx = np.arange(L)
    g = np.max([np.take(x, idx + d, mode='wrap' if loop else 'clip') for d in range(-2, 3)], 0)   # widen
    for _ in range(3): g = (np.take(g, idx - 1, mode='wrap' if loop else 'clip') + 2 * g + np.take(g, idx + 1, mode='wrap' if loop else 'clip')) / 4
    ang[s] = np.maximum(g, x)
  # key it on the motion armature: the upper arm turned about the chest axis through its head (armature space)
  setact(marm, act); Mi = marm.matrix_world.inverted()
  for k, fr in enumerate(frames):
    sc.frame_set(fr); bpy.context.view_layer.update()
    sp = marm.matrix_world @ marm.pose.bones['spine_03'].matrix; fwd = (sp.to_3x3() @ Vector((0, 0, 1))).normalized()
    mid = marm.matrix_world @ marm.pose.bones['spine_03'].head
    for s in 'lr':
      d = float(ang[s][k])
      pb = marm.pose.bones['upperarm_' + s]
      if d < 1e-3: pb.keyframe_insert('rotation_quaternion', frame=fr); continue
      h = marm.matrix_world @ pb.head; el = marm.matrix_world @ marm.pose.bones['lowerarm_' + s].head
      e1 = Matrix.Rotation(math.radians(5), 3, fwd) @ (el - h) + h; sg = 1.0 if abs(e1.x - mid.x) > abs(el.x - mid.x) else -1.0
      Rw = Matrix.Translation(h) @ Matrix.Rotation(math.radians(sg * d), 4, fwd) @ Matrix.Translation(-h)
      pb.matrix = Mi @ Rw @ marm.matrix_world @ pb.matrix; bpy.context.view_layer.update()
      pb.keyframe_insert('rotation_quaternion', frame=fr)
  # after: same bodies, corrected clip
  bpy.context.view_layer.update(); after = []
  for _, arm, bod, side, trunk in bods: setact(arm, act)
  for fr in frames[::max(1, len(frames) // 12)]:
    sc.frame_set(fr); na = 0
    for nm, arm, bod, side, trunk in bods:
      ms = measure(arm, bod, side, trunk)
      na += sum(ms[s][0](0) for s in 'lr')
    after.append(na)
  rep[act.name] = {s: [round(float(ang[s].mean()), 1), round(float(ang[s].max()), 1)] for s in 'lr'}
  rep[act.name]['crossing_before_mean'] = round(float(np.mean(before)), 1); rep[act.name]['crossing_after_mean'] = round(float(np.mean(after)), 1)
  print('ARM_CLEAR', act.name, json.dumps(rep[act.name]), flush=True)
for nm, arm, bod, side, trunk in bods:
  for o in (arm, bod): bpy.data.objects.remove(o, do_unlink=True)
# export: every clip as NLA tracks on the motion armature, as retarget.py, hands.py and solids_fix.py write them
marm.animation_data.action = None
for pb in marm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
for a in ALL:
  tr = marm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
for o in sc.objects: o.select_set(o == marm)
bpy.context.view_layer.objects.active = marm
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
print('ARM_CLEAR', os.path.basename(OUT), json.dumps(rep))
