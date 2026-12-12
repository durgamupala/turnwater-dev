# Clip repair driven by the solids check itself (qa/penetrate.py's inside test, 1 cm depth, 0.3% share).
# For each clip that fails on any body, it tries small, smooth, artist-style corrections over the failing window and
# keeps the smallest one that clears every body:
#   legswivel : the knee turns out about the hip->ankle line, the foot stays planted (knee into chest, elbow on knee)
#   armswivel : the elbow turns out about the shoulder->wrist line, the hand keeps its place and grip
#   shrug     : the clavicle lifts the shoulder away from a raised knee (kneeling, deep crouch)
# The correction rises and falls with a smoothstep over RAMP frames either side of the failing frames, so nothing
# pops, and is keyed on every frame of that window. All three cast bodies play the same clip, judged together.
# Duet chat (owner's Claude, 12 Dec): the solids check (qa/penetrate.py, 60 fps, ground) failed 6 of 43 game clips on
# the MakeHuman cast (Walker: kneel, knockback, crouch walk, harvest, ninja landing; Elder: kneel, folded arms).
#   blender -b -P solids_fix.py -- MOTION.glb OUT.glb SPEC.json BODY.glb [BODY.glb ...]
#   SPEC = {clip: {"frames": [..failing frames..], "side": "l"|"r"}}: frames from the penetrate reports (PEN_ALL=1);
#   the windows are widened to every frame the stricter repair test (6 mm, half the share) flags, side picked per window
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; MOT, OUT, SPEC = A[0], A[1], json.load(open(A[2])); BODIES = A[3:]
DEPTH = 0.01; SHARE = 0.003; FPS = 60.0; RAMP = float(os.environ.get('RAMP', '6'))
# the solids check's own regions and inside test, read from qa/penetrate.py so the two never drift apart
_src = open(os.environ.get('PEN_SRC', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa', 'penetrate.py'))).read()
exec(_src[_src.index('KEYS = ['):_src.index('def regions(')] + _src[_src.index('DIRS = '):_src.index('# bodies:')])   # KEYS, NEAR, region_of, inside
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
B = []
for f in BODIES:
  b4 = set(sc.objects); bpy.ops.import_scene.gltf(filepath=f); new = [o for o in sc.objects if o not in b4]
  arm = [o for o in new if o.type == 'ARMATURE'][0]; body = max([o for o in new if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
  B.append((os.path.basename(f).split('_')[0], arm, body))
b4 = set(sc.objects); bpy.ops.import_scene.gltf(filepath=MOT)
marm = [o for o in sc.objects if o not in b4 and o.type == 'ARMATURE'][0]
for o in [o for o in sc.objects if o not in b4 and o != marm]: bpy.data.objects.remove(o, do_unlink=True)
ORIG_NAMES = [a.name for a in bpy.data.actions]
marm.animation_data_create()
for tr in list(marm.animation_data.nla_tracks): marm.animation_data.nla_tracks.remove(tr)
names = [r for r, _ in KEYS]
REG = {}
for nm, arm, body in B:
  gname = {g.index: region_of(g.name) for g in body.vertex_groups}; reg = np.full(len(body.data.vertices), -1)
  for v in body.data.vertices:
    bst = max(v.groups, key=lambda g: g.weight, default=None)
    if bst is not None and gname.get(bst.group) in names: reg[v.index] = names.index(gname[bst.group])
  F = [list(p.vertices) for p in body.data.polygons]
  REG[nm] = (reg, {ib: [f for f in F if all(reg[v] == ib for v in f)] for ib in range(len(names))})
def use(o, ac):
  ad = o.animation_data_create(); ad.action = ac
  if ad.action_slot is None and len(ad.action_suitable_slots): ad.action_slot = ad.action_suitable_slots[0]
def setf(t): sc.frame_set(int(math.floor(t)), subframe=float(t - math.floor(t)))
def hits_at(t):
  """penetrate's self test on every body at time t: list of (body, a, b, share, depth)"""
  setf(t); dg = bpy.context.evaluated_depsgraph_get(); out = []
  for nm, arm, body in B:
    e = body.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices); p = np.empty(n * 3); me.vertices.foreach_get('co', p); e.to_mesh_clear()
    Vn = p.reshape(-1, 3); V = [Vector(x) for x in Vn]; reg, RF = REG[nm]
    for ia, ra in enumerate(names):
      ida = np.where(reg == ia)[0]
      if len(ida) < 20: continue
      for ib, rb in enumerate(names):
        if ib == ia or (ra, rb) in NEAR or (rb, ra) in NEAR: continue
        idb = np.where(reg == ib)[0]; fb = RF[ib]
        if len(idb) < 20 or len(fb) < 20: continue
        lo = Vn[idb].min(0) - DEPTH; hi = Vn[idb].max(0) + DEPTH; cand = ida[np.all((Vn[ida] > lo) & (Vn[ida] < hi), 1)]
        if not len(cand): continue
        bvh = BVHTree.FromPolygons(V, fb); step = max(1, len(cand) // 400); deep = 0; dmax = 0.0
        for j in cand[::step]:
          nb = bvh.find_nearest(V[j])
          if nb[0] is None or nb[3] < DEPTH * 0.6: continue      # margin: clear 6 mm, not just 10
          if inside(bvh, V[j]): deep += 1; dmax = max(dmax, nb[3])
        share = deep * step / len(ida)
        if share > SHARE * 0.5: out.append((nm, ra, rb, round(share, 4), round(dmax, 3)))
    floor = Vn[:, 2] < -0.02
    if floor.mean() > SHARE * 0.5: out.append((nm, 'body', 'ground', round(float(floor.mean()), 4), round(float(-Vn[:, 2].min()), 3)))
  return out
W_ = lambda: marm.matrix_world
def wm(bn): return W_() @ marm.pose.bones[bn].matrix
def rot_world(bn, R):
  pb = marm.pose.bones[bn]; h = wm(bn).translation
  M = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h); pb.matrix = W_().inverted() @ M @ W_() @ pb.matrix
  bpy.context.view_layer.update()
def swivel(root, mid, end, ang):
  """turn root about the root->end line by ang (rad); end keeps its world matrix"""
  a = wm(root).translation; e = wm(end).translation; ax = (e - a).normalized(); Em = wm(end).copy()
  rot_world(root, Matrix.Rotation(ang, 3, ax)); marm.pose.bones[end].matrix = W_().inverted() @ Em; bpy.context.view_layer.update()
def apply_op(op, s, ang):
  if op == 'legswivel': swivel('thigh_' + s, 'calf_' + s, 'foot_' + s, ang); return ['thigh_' + s, 'foot_' + s]
  if op == 'armswivel': swivel('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, ang); return ['upperarm_' + s, 'hand_' + s]
  if op == 'shrug':   # clavicle up and back about the body's forward axis; the arm follows
    c = wm('clavicle_' + s); ax = (wm('spine_03').to_3x3() @ Vector((0, 0, 1)))   # not used for direction: see below
    fwd = (wm('spine_03').to_3x3() @ Vector((0, 1, 0))).normalized()
    rot_world('clavicle_' + s, Matrix.Rotation(ang * (1 if s == 'l' else -1), 3, fwd)); return ['clavicle_' + s]
  raise ValueError(op)
def smooth(t, t0, t1, R, period=None):
  if t0 <= t <= t1: return 1.0
  x = (t0 - t) / R if t < t0 else (t - t1) / R
  if period:   # loop clips: distance around the loop, so the correction is the same at the first and last frame
    x = min(x, ((t0 - t) % period) / R, ((t - t1) % period) / R)
  if x >= 1: return 0.0
  x = 1 - x; return x * x * (3 - 2 * x)
OPB = {'legswivel': ('thigh_', 'foot_'), 'armswivel': ('upperarm_', 'hand_'), 'shrug': ('clavicle_',)}
def build(src, plan, win, loop=False):
  """copy of src with plan = [(op, side, deg), ..] over win=(t0,t1) with ramps. Each frame's correction is computed
  on the SOURCE pose (a sparse channel, e.g. a clavicle keyed twice, would otherwise carry the last corrected key into
  the next frame and the turns would add up), and every touched bone is keyed on every frame of the clip."""
  use(marm, src); f0, f1 = map(int, src.frame_range); t0, t1 = win
  bones = sorted({p + s for op, s, _ in plan for p in OPB[op]}); vals = {}
  for f in range(f0, f1 + 1):
    w = smooth(f, t0, t1, RAMP, (f1 - f0) if loop else None); sc.frame_set(f)
    if w > 0:
      for op, s, deg in plan: apply_op(op, s, math.radians(deg) * w)
    vals[f] = {bn: marm.pose.bones[bn].rotation_quaternion.copy() for bn in bones}
  ac = src.copy(); ac.name = src.name + '_try'; use(marm, ac)
  for nm, arm, body in B: use(arm, ac)
  for f in range(f0, f1 + 1):
    for bn in bones:
      pb = marm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = vals[f][bn]
      pb.keyframe_insert('rotation_quaternion', frame=f, group=bn)
  return ac
def judge(ac, times):
  use(marm, ac)
  for nm, arm, body in B: use(arm, ac)
  bad = []
  for t in times:
    h = hits_at(t)
    if h: bad.append((t, h))
  return bad
rep = {}
for clip, sp in SPEC.items():
  orig = bpy.data.actions[clip]; f0, f1 = map(int, orig.frame_range); loop = '_Loop' in clip
  # windows from the strict (margin) test over the whole clip, not only the gate's failing frames: a near-miss just
  # outside a window cannot be cleared by that window's correction
  allt = [t for t in np.arange(f0, f1 + 1e-6, 30.0 / FPS)]
  fr = sorted({float(t) for t, _ in judge(orig, allt)} | set(sp['frames'])); print('FIX', clip, 'strict bad times', len(fr), flush=True)
  wins = [[fr[0], fr[0]]]                 # separate failing moments get their own correction
  for t in fr[1:]:
    if t - wins[-1][1] > 2 * RAMP: wins.append([t, t])
    else: wins[-1][1] = t
  s = sp['side']; ops = sp.get('ops') or ['shrug', 'legswivel', 'armswivel']; cur = orig; done = []; ok = True
  for w0, w1 in wins:
    win = (max(f0, w0 - 1), min(f1, w1 + 1))
    times = [t for t in np.arange(f0, f1 + 1e-6, 30.0 / FPS) if smooth(t, win[0], win[1], RAMP, (f1 - f0) if loop else None) > 0 or abs(t - win[0]) < RAMP + 1 or abs(t - win[1]) < RAMP + 1]
    base = judge(cur, times); print('FIX', clip, 'window', win, 'bad times before', len(base), base[:1], flush=True)
    if not base: continue
    import collections as _c   # side of this moment: the limbs named in its hits
    sc_ = _c.Counter(x[-1] for _, hs in base for h in hs for x in h[1:3] if x[-2:] in ('_l', '_r'))
    s = sc_.most_common(1)[0][0] if sc_ else sp['side']
    cands = []
    for deg in (3, 5, 7, 9, 12, 15, 18, 22, 26, 30, 35, 40):
      for op in ops:
        for sg in (1, -1): cands.append([(op, s, sg * deg)])
      for sa in (1, -1):
        for sb in (1, -1):
          cands.append([('shrug', s, sa * deg * 0.6), ('legswivel', s, sb * deg * 0.6)])
          cands.append([('shrug', s, sa * deg * 0.6), ('armswivel', s, sb * deg * 0.6)])
          cands.append([('legswivel', s, sa * deg * 0.6), ('armswivel', s, sb * deg * 0.6)])
    best = None
    for plan in cands:
      ac = build(cur, plan, win, loop); bad = judge(ac, times)
      print('  TRY', clip, win, plan, 'bad', len(bad), (bad[0][1][:2] if bad else ''), flush=True)
      if not bad: best = (plan, ac); break
      bpy.data.actions.remove(ac)
    if not best: ok = False; print('FIX_FAIL', clip, win, flush=True); continue
    plan, ac = best
    if cur is not orig: bpy.data.actions.remove(cur)
    cur = ac; done.append({'window': win, 'plan': plan})
  if cur is not orig:
    nm0 = orig.name; orig.name = nm0 + '_old'; cur.name = nm0
  rep[clip] = {'fixes': done, 'ramp_frames': RAMP, 'loop': loop, 'verdict': 'PASS' if ok else 'FAIL'}
  print('FIX_RESULT', clip, json.dumps(rep[clip]), flush=True)
# export: every clip (fixed ones replace the originals) as NLA tracks on the motion armature
for o in [o for o in sc.objects if o.type == 'ARMATURE']:
  if o.animation_data: o.animation_data.action = None
for pb in marm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
for a in [bpy.data.actions[n] for n in ORIG_NAMES]:
  tr = marm.animation_data.nla_tracks.new(); tr.name = a.name; st = tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
for o in sc.objects: o.select_set(o == marm)
bpy.context.view_layer.objects.active = marm
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
json.dump(rep, open(os.path.splitext(OUT)[0] + '_fix.json', 'w'), indent=1)
print('FIX_DONE', json.dumps(rep))
