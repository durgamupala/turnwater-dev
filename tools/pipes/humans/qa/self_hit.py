# Self-intersection gate (owner 11 Dec: "hands going inside thighs"): play every clip on a skinned body and, every
# STEP frames, measure how deep one body part goes INSIDE another. Parts by dominant bone: forearm+hand L/R, upper
# arm L/R, thigh L/R, shin+foot L/R, trunk (pelvis, spine, clavicles, neck, head). Pairs that meet at a joint
# (upper arm/trunk, thigh/trunk, upper arm/forearm...) are not tested. Depth of a vertex = distance to the nearest
# vertex of the other part when it lies behind that vertex's normal, searched within 6 cm.
# Ground: no skin point below the floor by more than TOL (lying, sliding); FIX lifts the pelvis (smoothed).
# Gate per clip: worst depth (p99.5 over the part's vertices, so a single noisy vertex cannot fail it) <= TOL (1.5 cm):
# skin that touches (sitting hands on thighs) compresses a little in life; deeper is the limb passing through.
#   blender -b -P self_hit.py -- BODY_bl.glb MOTION.glb OUT.json [CLIP_PREFIX ...]     env STEP (2), TOL (0.015)
#   LIMBS=0: repair only the floor (chain: nudge limbs on ONE body, then only lift on the others, so nudges never add up
#   across bodies; 11 Dec: three bodies x rounds of 20 deg re-posed the crouch and unfolded folded arms).
#   FIX=OUT_MOTION.glb: also repair the failing frames (see fix_frame) and write the clips back with the repair keyed.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOT, OUT = A[:3]; ONLY = A[3:]
STEP = int(os.environ.get('STEP', '2')); SUB = int(os.environ.get('SUB', '3')); TOL = float(os.environ.get('TOL', '0.015')); FIX = os.environ.get('FIX'); MAXDEG = float(os.environ.get('MAXDEG', '12')); LIMBS = os.environ.get('LIMBS', '1') == '1'
# SWIVEL=1: an upper arm inside a thigh/the trunk is fixed by turning the arm about the shoulder->wrist line (the elbow
# swings out, the hand keeps its place and orientation, so grips and hand contacts survive); cap SWMAX degrees. Safe on
# every body (no re-posing), unlike LIMBS nudges. SUBF=2: test 2 samples per STEP (STEP=1 SUBF=2 = 60 fps; the animals
# thread found faults hiding between keyframes)
SWIVEL = os.environ.get('SWIVEL', '0') == '1'; SWMAX = math.radians(float(os.environ.get('SWMAX', '40'))); SUBF = int(os.environ.get('SUBF', '1'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=BODY); arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]
body = max([o for o in sc.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
marm = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o not in b0 and o != marm]: bpy.data.objects.remove(o, do_unlink=True)
marm.animation_data_create()
for tr in list(marm.animation_data.nla_tracks): marm.animation_data.nla_tracks.remove(tr)
arm.animation_data_create()
# armature extras tw.pelvis_scale (param/mh_rig.py): the game sets the pelvis translation to clip value x pelvis_scale.
# Blender plays clips as offsets from THIS body's rest, so a child crouched by full adult drops (12 Dec: 31 cm into the
# ground). Same result as the game: pelvis = rest + (played - rest) x pelvis_scale (adult rest x scale = this rest).
def _psc():
  for src in (arm, arm.data):
    tw = src.get('tw')
    if tw:
      try: return float((json.loads(tw) if isinstance(tw, str) else dict(tw)).get('pelvis_scale', 1.0))
      except Exception: pass
  return 1.0
PSC = _psc()
if abs(PSC - 1) > 0.005 and 'pelvis' in arm.pose.bones:
  _PR = arm.pose.bones['pelvis'].bone.matrix_local.translation.copy()
  def _scale_pelvis(scene, *_):
    pb = arm.pose.bones['pelvis']; M = pb.matrix.copy(); M.translation = _PR + (M.translation - _PR) * PSC; pb.matrix = M
  bpy.app.handlers.frame_change_post.append(_scale_pelvis)
print('SELF_HIT pelvis_scale', round(PSC, 3), flush=True)
def part_of(bn):
  s = bn[-1] if bn.endswith(('_l', '_r')) else ''
  if bn.startswith(('lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')): return 'fore_' + s
  if bn.startswith('upperarm'): return 'upper_' + s
  if bn.startswith('thigh'): return 'thigh_' + s
  if bn.startswith(('calf', 'foot', 'ball')): return 'shin_' + s
  return 'trunk'
gn = {g.index: g.name for g in body.vertex_groups}
dom = np.array([part_of(gn[max(v.groups, key=lambda g: g.weight).group]) if len(v.groups) else 'trunk' for v in body.data.vertices])
PARTS = sorted(set(dom)); IDX = {p: np.nonzero(dom == p)[0] for p in PARTS}
tris = []
for poly in body.data.polygons:
  vs = list(poly.vertices)
  for i in range(1, len(vs) - 1): tris.append((vs[0], vs[i], vs[i + 1]))
tris = np.array(tris); tpart = dom[tris[:, 0]]
ADJ = {frozenset(x) for x in [('upper_l', 'trunk'), ('upper_r', 'trunk'), ('thigh_l', 'trunk'), ('thigh_r', 'trunk'), ('upper_l', 'fore_l'),
       ('upper_r', 'fore_r'), ('thigh_l', 'shin_l'), ('thigh_r', 'shin_r'), ('thigh_l', 'thigh_r')]}   # thighs meet at the crotch
TEST = [(a, b) for a in PARTS for b in PARTS if a != b and frozenset((a, b)) not in ADJ and (a.startswith(('fore', 'shin', 'upper', 'thigh')))]
def posed():
  dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
  n = len(me.vertices); p = np.empty(n * 3); me.vertices.foreach_get('co', p); nr = np.empty(n * 3); me.vertices.foreach_get('normal', nr)
  ev.to_mesh_clear(); global NRM; NRM = nr.reshape(-1, 3); return p.reshape(-1, 3)
NRM = None; PUSH = None
def depths(p):
  # numpy nearest-VERTEX test (pods run Blender's own python: no scipy): a vertex of part a is inside part b when it
  # lies behind the normal of b's nearest vertex within 6 cm. Vertex spacing ~1 cm, so depth reads up to ~5 mm high.
  out = {}; BB = {q: (p[IDX[q]].min(0) - 0.01, p[IDX[q]].max(0) + 0.01) for q in PARTS if len(IDX[q])}
  for a, b in TEST:
    if (BB[a][0] > BB[b][1]).any() or (BB[b][0] > BB[a][1]).any(): continue   # boxes apart: no contact possible
    A = p[IDX[a][::SUB]]; B = p[IDX[b]]; NB = NRM[IDX[b]]
    m = (A >= BB[b][0]).all(1) & (A <= BB[b][1]).all(1); A = A[m]
    if len(A) < 3: continue
    d2 = (A * A).sum(1)[:, None] + (B * B).sum(1)[None] - 2 * A @ B.T; j = d2.argmin(1)
    dist = np.sqrt(np.maximum(d2[np.arange(len(A)), j], 0)); side = ((A - B[j]) * NB[j]).sum(1)
    ins = (dist < 0.06) & (side < 0)
    if ins.sum() >= 3:
      dd = dist[ins]; d = float(np.percentile(dd, 99.5)) if len(dd) > 40 else float(np.sort(dd)[-3])
      if d > 0.004:
        out[(a, b)] = d
        if PUSH is not None:
          w = dd; PUSH[(a, b)] = (np.average(NB[j][ins], 0, w), np.average(A[ins], 0, w), d)
  return out
def use(o, a):
  o.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): o.animation_data.action_slot = a.slots[0]
LIMB = lambda part: ('upperarm_' if part.startswith(('fore', 'upper')) else 'thigh_') + part[-1]
def rot_world(bn, R):
  pb = arm.pose.bones[bn]; h = (arm.matrix_world @ pb.matrix).translation
  M = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h); pb.matrix = arm.matrix_world.inverted() @ M @ arm.matrix_world @ pb.matrix
  bpy.context.view_layer.update()
def fix_clip(ac, near=None):
  # per frame: turn the offending limb out along the surface normal it is pushed by (forearm/hand: elbow and shoulder
  # alternately, shin/thigh: hip), until <= TOL/2; lift the pelvis if skin is under the floor. The solved local
  # rotations are then smoothed over time (quaternion average, +-SMOOTH frames) so nothing pops, and keyed.
  global PUSH
  f0, f1 = map(int, ac.frame_range); fr = list(range(f0, f1 + 1)); SOL = {}; touched = set()
  K0 = int(os.environ.get('SMOOTH', '3')) + STEP
  todo = fr if near is None else sorted({g for b_ in near for g in range(b_ - K0, b_ + K0 + 1) if f0 <= g <= f1})
  for f in todo:
    sublift = -1.0
    if SUBF > 1:   # fast moves (slides, falls) dip below the floor BETWEEN frames: deepest half-frame around f
      for dt in (-0.5, 0.5):
        if f0 <= f + dt <= f1:
          sc.frame_set(int(math.floor(f + dt)), subframe=float((f + dt) - math.floor(f + dt))); sublift = max(sublift, float(-posed()[:, 2].min()) - 0.002)
    sc.frame_set(f); tb = set(); spent = {}
    for it in range(12):
      PUSH = {}; depths(posed()); bad = {k: v for k, v in PUSH.items() if v[2] > TOL * 0.5 and (LIMBS or (SWIVEL and (k[0].startswith('upper') or k[1].startswith(('thigh', 'shin', 'upper')))))}
      if not bad: break
      for (a, b), (n, c, d) in bad.items():
        if SWIVEL and b.startswith(('thigh', 'shin')) and (it % 2 == 1 or not a.startswith('upper')) and 'thigh_' + b[-1] in arm.pose.bones:
          # leg swivel about hip->ankle: the knee moves away from the arm (along -n), the foot stays planted
          sd = b[-1]; th, cf, ft = arm.pose.bones['thigh_' + sd], arm.pose.bones['calf_' + sd], arm.pose.bones['foot_' + sd]
          W_ = arm.matrix_world; hp = np.array((W_ @ th.matrix).translation); an = np.array((W_ @ ft.matrix).translation)
          kn = np.array((W_ @ cf.matrix).translation); ax = an - hp; ax /= max(np.linalg.norm(ax), 1e-6)
          r = (kn - hp) - ax * (kn - hp).dot(ax); R_ = np.linalg.norm(r); key = 'legsw_' + sd
          if R_ < 0.02:   # straight leg: swing the thigh sideways about the hip instead (capped like a nudge)
            R_ = 0.25; tg = None
          else: tg = np.cross(ax, r) / R_
          if tg is not None:
            tn = -tg.dot(n); sgn = 1.0 if tn >= 0 else -1.0
            ang = min((d + 0.006) / R_ / max(abs(tn), 0.3), SWMAX - spent.get(key, 0.0))
            if ang > 0.002:
              Fm = (W_ @ ft.matrix).copy(); rot_world(th.name, Matrix.Rotation(sgn * ang, 3, Vector(ax)))
              ft.matrix = W_.inverted() @ Fm; bpy.context.view_layer.update()
              tb |= {th.name, ft.name}; spent[key] = spent.get(key, 0.0) + ang; continue
        if SWIVEL and (a.startswith('upper') or b.startswith('upper')):
          # arm a pushed out along n, or (folded arms) arm b's elbow moved away along -n
          sg_n = 1.0 if a.startswith('upper') else -1.0; sd = a[-1] if a.startswith('upper') else b[-1]; ua, la, hd = arm.pose.bones['upperarm_' + sd], arm.pose.bones['lowerarm_' + sd], arm.pose.bones['hand_' + sd]
          W_ = arm.matrix_world; sh = np.array((W_ @ ua.matrix).translation); wr = np.array((W_ @ hd.matrix).translation)
          el = np.array((W_ @ la.matrix).translation); ax = wr - sh; ax /= max(np.linalg.norm(ax), 1e-6)
          r = (el - sh) - ax * (el - sh).dot(ax); R_ = np.linalg.norm(r); key = 'swivel_' + sd
          if R_ < 0.02: continue
          tg = np.cross(ax, r) / R_; tn = sg_n * tg.dot(n); sgn = 1.0 if tn >= 0 else -1.0
          ang = min((d + 0.006) / R_ / max(abs(tn), 0.3), SWMAX - spent.get(key, 0.0))
          if ang <= 0.002: continue
          Hm = (W_ @ hd.matrix).copy(); rot_world(ua.name, Matrix.Rotation(sgn * ang, 3, Vector(ax)))
          hd.matrix = W_.inverted() @ Hm; bpy.context.view_layer.update()
          tb |= {ua.name, hd.name}; spent[key] = spent.get(key, 0.0) + ang; continue
        if not LIMBS: continue
        bn = LIMB(a)
        if a.startswith('fore') and it % 2 == 0: bn = 'lowerarm_' + a[-1]
        h = np.array((arm.matrix_world @ arm.pose.bones[bn].matrix).translation); r = c - h; L = np.linalg.norm(r)
        ax = np.cross(r, n)
        if L < 0.05 or np.linalg.norm(ax) < 1e-6: continue
        # a repair may nudge a limb, never re-pose it: total turn per bone per frame <= MAXDEG (11 Dec sheet: an
        # uncapped repair flung the crouch arm sideways and unfolded folded arms). Unsolved frames stay FIX.
        ang = min(0.35, (d + 0.006) / L, math.radians(MAXDEG) - spent.get(bn, 0.0))
        if ang <= 0.002: continue
        rot_world(bn, Matrix.Rotation(ang, 3, Vector(ax / np.linalg.norm(ax)))); tb.add(bn); spent[bn] = spent.get(bn, 0.0) + ang
    PUSH = None
    lift = float(-posed()[:, 2].min()) - 0.002
    lift = max(lift, sublift)
    if lift > TOL * 0.5 and os.environ.get('NOLIFT') != '1':   # NOLIFT=1: shared-clip repair on a non-lead body (floor handled per body by ground_offsets)
      pb = arm.pose.bones['pelvis']; M = arm.matrix_world @ pb.matrix; M.translation.z += lift
      pb.matrix = arm.matrix_world.inverted() @ M; bpy.context.view_layer.update(); tb.add('pelvis')
    else: lift = 0.0
    if os.environ.get('DBG'): print('DBG', ac.name, f, it, sorted(tb))
    if tb:
      touched |= tb; SOL[f] = {bn: (arm.pose.bones[bn].rotation_quaternion.copy(), arm.pose.bones[bn].location.copy()) for bn in tb}; SOL[f]['_lift'] = max(lift, 0.0)
  if not SOL: return 0
  # original values where a frame needed no turn
  ORIG = {}
  for f in fr:
    sc.frame_set(f); ORIG[f] = {bn: (arm.pose.bones[bn].rotation_quaternion.copy(), arm.pose.bones[bn].location.copy()) for bn in touched}
  K = int(os.environ.get('SMOOTH', '3')); g = np.exp(-0.5 * (np.arange(-K, K + 1) / max(K / 2, 1)) ** 2)
  LF = np.array([SOL.get(f, {}).get('_lift', 0.0) for f in fr]); LF = np.array([LF[max(0, i - K):i + K + 1].max() for i in range(len(fr))])
  LF = np.convolve(np.pad(LF, K, mode='edge'), g / g.sum(), 'valid'); LF = np.maximum(LF, [SOL.get(f, {}).get('_lift', 0.0) for f in fr])
  for bn in touched:
    Qs = []; Ls = []
    for f in fr:
      q, l = SOL.get(f, {}).get(bn, ORIG[f][bn]); Qs.append(np.array(q[:])); Ls.append(np.array(l[:]))
    Qs = np.array(Qs); Ls = np.array(Ls)
    for i in range(1, len(Qs)):
      if Qs[i] @ Qs[i - 1] < 0: Qs[i] = -Qs[i]
    pb = arm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'
    for i, f in enumerate(fr):
      j = np.arange(i - K, i + K + 1).clip(0, len(fr) - 1); q = (Qs[j] * g[:, None]).sum(0); q /= np.linalg.norm(q)
      pb.rotation_quaternion = Quaternion(q); pb.keyframe_insert('rotation_quaternion', frame=f, group=bn)
      if bn == 'pelvis':   # lift is in WORLD z (pelvis local axes are not up): original location, then raise
        pb.location = ORIG[f][bn][1]; bpy.context.view_layer.update()
        if LF[i] > 0:
          M = arm.matrix_world @ pb.matrix; M.translation.z += LF[i]; pb.matrix = arm.matrix_world.inverted() @ M; bpy.context.view_layer.update()
        pb.keyframe_insert('location', frame=f, group=bn)
  return len(SOL)
def TIMES(f0, f1): return [f0 + k * STEP / SUBF for k in range(int((f1 - f0) * SUBF / STEP) + 1)]
def settime(t):
  sc.frame_set(int(math.floor(t)), subframe=float(t - math.floor(t))); return int(round(t))
rep = {}
for ac in list(bpy.data.actions):
  if ONLY and not ac.name.startswith(tuple(ONLY)): continue
  use(arm, ac); f0, f1 = map(int, ac.frame_range); worst = 0.0; wpair = None; badf = []
  for t in TIMES(f0, f1):
    f = settime(t); p_ = posed(); D = depths(p_); g_ = float(-p_[:, 2].min())
    if g_ > 0.004: D[('body', 'ground')] = g_
    if D:
      k = max(D, key=D.get)
      if D[k] > worst: worst, wpair = D[k], '%s in %s' % k
      if D[k] > TOL: badf.append(f)
  rounds = 0
  while FIX and badf and rounds < int(os.environ.get('ROUNDS', '3')):
    rounds += 1; nfix = fix_clip(ac, badf); n0 = len(badf); worst = 0.0; wpair = None; badf = []
    for t in TIMES(f0, f1):
      f = settime(t); p_ = posed(); D = depths(p_); g_ = float(-p_[:, 2].min())
      if g_ > 0.004: D[('body', 'ground')] = g_
      if D:
        k = max(D, key=D.get)
        if D[k] > worst: worst, wpair = D[k], '%s in %s' % k
        if D[k] > TOL: badf.append(f)
    print('SELFHIT_FIXED', ac.name, 'round', rounds, nfix, 'frames turned; bad frames', n0, '->', len(badf))
  rep[ac.name] = {'worst_depth_m': round(worst, 4), 'pair': wpair, 'bad_frames': len(badf), 'frames_tested': len(TIMES(f0, f1)), 'fps_tested': round(30 * SUBF / STEP, 1),
                  'verdict': 'PASS' if worst <= TOL else 'FIX'}
  print('SELFHIT', ac.name, json.dumps(rep[ac.name]))
json.dump(rep, open(OUT, 'w'), indent=1)
if FIX:
  arm.animation_data.action = None
  for pb in marm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
  for a in bpy.data.actions:
    tr = marm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
  for o in bpy.data.objects: o.select_set(o == marm)
  bpy.ops.export_scene.gltf(filepath=FIX, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
  J = os.path.splitext(MOT)[0] + '.json'; old = json.load(open(J)) if os.path.exists(J) else {}
  for k, v in rep.items(): old.setdefault(k, {})['self_hit'] = v
  json.dump(old, open(os.path.splitext(FIX)[0] + '.json', 'w'), indent=1)
bad = [k for k, v in rep.items() if v['verdict'] != 'PASS']
print('SELFHIT_DONE', len(rep), 'clips', len(rep) - len(bad), 'pass; fail:', bad)
