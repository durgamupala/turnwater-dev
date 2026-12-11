# Self-intersection gate (owner 11 Dec: "hands going inside thighs"): play every clip on a skinned body and, every
# STEP frames, measure how deep one body part goes INSIDE another. Parts by dominant bone: forearm+hand L/R, upper
# arm L/R, thigh L/R, shin+foot L/R, trunk (pelvis, spine, clavicles, neck, head). Pairs that meet at a joint
# (upper arm/trunk, thigh/trunk, upper arm/forearm...) are not tested. Depth of a vertex = distance to the nearest
# surface point of the other part when it lies behind that surface (normal side), searched within 6 cm.
# Gate per clip: worst depth (p99.5 over the part's vertices, so a single noisy vertex cannot fail it) <= TOL (1.5 cm):
# skin that touches (sitting hands on thighs) compresses a little in life; deeper is the limb passing through.
#   blender -b -P self_hit.py -- BODY_bl.glb MOTION.glb OUT.json [CLIP_PREFIX ...]     env STEP (2), TOL (0.015)
#   FIX=OUT_MOTION.glb: also repair the failing frames (see fix_frame) and write the clips back with the repair keyed.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOT, OUT = A[:3]; ONLY = A[3:]
STEP = int(os.environ.get('STEP', '2')); TOL = float(os.environ.get('TOL', '0.015')); FIX = os.environ.get('FIX')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=BODY); arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]
body = max([o for o in sc.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
marm = [o for o in bpy.data.objects if o not in b0 and o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o not in b0 and o != marm]: bpy.data.objects.remove(o, do_unlink=True)
marm.animation_data_create()
for tr in list(marm.animation_data.nla_tracks): marm.animation_data.nla_tracks.remove(tr)
arm.animation_data_create()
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
  p = np.array([v.co[:] for v in me.vertices]); ev.to_mesh_clear(); return p
PUSH = None
def depths(p):
  trees = {}
  for q in PARTS:
    tq = tris[tpart == q]
    if len(tq): trees[q] = BVHTree.FromPolygons([Vector(x) for x in p], tq.tolist(), all_triangles=True)
  out = {}
  for a, b in TEST:
    if b not in trees: continue
    tb = trees[b]; dd = []; nn = []; pp = []
    for i in IDX[a][::2]:
      v = Vector(p[i]); hit = tb.find_nearest(v, 0.06)
      if hit[0] is None: continue
      loc, nrm = hit[0], hit[1]
      if (v - loc).dot(nrm) < 0: dd.append((v - loc).length); nn.append(nrm[:]); pp.append(p[i])
    if len(dd) >= 3:
      d = float(np.percentile(dd, 99.5)) if len(dd) > 40 else float(sorted(dd)[-3])
      if d > 0.004:
        out[(a, b)] = d
        if PUSH is not None:
          w = np.array(dd); PUSH[(a, b)] = (np.average(np.array(nn), 0, w), np.average(np.array(pp), 0, w), d)
  return out
def use(o, a):
  o.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): o.animation_data.action_slot = a.slots[0]
LIMB = lambda part: ('upperarm_' if part.startswith(('fore', 'upper')) else 'thigh_') + part[-1]
def rot_world(bn, R):
  pb = arm.pose.bones[bn]; h = (arm.matrix_world @ pb.matrix).translation
  M = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h); pb.matrix = arm.matrix_world.inverted() @ M @ arm.matrix_world @ pb.matrix
  bpy.context.view_layer.update()
def fix_clip(ac):
  # per frame: turn the offending limb at its root (shoulder / hip) along the surface normal it is pushed out by,
  # until it is out (<= TOL/2); then smooth the turns over time (no pops) and key them into the clip
  global PUSH
  f0, f1 = map(int, ac.frame_range); corr = {}
  for f in range(f0, f1 + 1):
    sc.frame_set(f); tot = {}
    for it in range(12):
      PUSH = {}; D = depths(posed()); bad = {k: v for k, v in PUSH.items() if v[2] > TOL * 0.5}
      if not bad: break
      for (a, b), (n, c, d) in bad.items():
        bn = LIMB(a); h = np.array((arm.matrix_world @ arm.pose.bones[bn].matrix).translation)
        r = c - h; L = np.linalg.norm(r)
        if L < 0.05: continue
        ax = np.cross(r, n); 
        if np.linalg.norm(ax) < 1e-6: continue
        ang = min(0.35, (d + 0.006) / L); rv = ax / np.linalg.norm(ax) * ang
        rot_world(bn, Matrix.Rotation(ang, 3, Vector(ax / np.linalg.norm(ax))))
        tot[bn] = tot.get(bn, np.zeros(3)) + rv
    PUSH = None
    if tot: corr[f] = tot
  if not corr: return 0
  bones = sorted({b for t in corr.values() for b in t}); fr = list(range(f0, f1 + 1))
  for bn in bones:
    V = np.array([corr.get(f, {}).get(bn, np.zeros(3)) for f in fr]); mag = np.linalg.norm(V, axis=1)
    k = 6; env = np.array([mag[max(0, i - k):i + k + 1].max() for i in range(len(fr))])   # hold the turn around contact
    dirs = np.array([V[max(0, i - k):i + k + 1][np.argmax(mag[max(0, i - k):i + k + 1])] for i in range(len(fr))])
    dn = np.linalg.norm(dirs, axis=1, keepdims=True); dirs = np.where(dn > 0, dirs / np.maximum(dn, 1e-9), 0)
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / 3.0) ** 2); g /= g.sum()
    env = np.convolve(np.pad(env, k, mode='edge'), g, 'valid')
    corr_s = dirs * env[:, None]
    for f, rv in zip(fr, corr_s):
      corr.setdefault(f, {})['_s_' + bn] = rv
  for f in fr:
    sc.frame_set(f)
    for bn in bones:
      rv = corr[f].get('_s_' + bn, np.zeros(3)); a_ = np.linalg.norm(rv)
      if a_ > 1e-5: rot_world(bn, Matrix.Rotation(a_, 3, Vector(rv / a_)))
      pb = arm.pose.bones[bn]; pb.keyframe_insert('rotation_quaternion', frame=f, group=bn)
  return len(corr)
rep = {}
for ac in list(bpy.data.actions):
  if ONLY and not ac.name.startswith(tuple(ONLY)): continue
  use(arm, ac); f0, f1 = map(int, ac.frame_range); worst = 0.0; wpair = None; badf = []
  for f in range(f0, f1 + 1, STEP):
    sc.frame_set(f); D = depths(posed())
    if D:
      k = max(D, key=D.get)
      if D[k] > worst: worst, wpair = D[k], '%s in %s' % k
      if D[k] > TOL: badf.append(f)
  if FIX and badf:
    nfix = fix_clip(ac); worst = 0.0; wpair = None; badf2 = []
    for f in range(f0, f1 + 1, STEP):
      sc.frame_set(f); D = depths(posed())
      if D:
        k = max(D, key=D.get)
        if D[k] > worst: worst, wpair = D[k], '%s in %s' % k
        if D[k] > TOL: badf2.append(f)
    print('SELFHIT_FIXED', ac.name, nfix, 'frames turned; bad frames', len(badf), '->', len(badf2)); badf = badf2
  rep[ac.name] = {'worst_depth_m': round(worst, 4), 'pair': wpair, 'bad_frames': len(badf), 'frames_tested': len(range(f0, f1 + 1, STEP)),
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
