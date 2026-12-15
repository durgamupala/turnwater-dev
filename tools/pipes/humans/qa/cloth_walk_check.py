# Cloth through the body over a walk cycle (Duet, 15 Dec, CPU). The W figure's garment is skinned to the same rig as
# the body; where it stands off the skin (ease, folds, a tunic layer) a bending joint can drive it into the body (the
# arm swinging into the torso cloth, the thighs into each other, the forearm into the inner elbow). rig_check poses
# the body only. This poses the W file's garment and a CLOSED copy of the same body (before scan_wear cut the skin
# away under the clothes) with the same clip, at N points over the cycle, and counts garment vertices inside the body.
#   python3 cloth_walk_check.py -- W.glb CLOSED_BODY.glb [MOTION.glb] [--clip Walk_Loop_cmu02_01] [--n 8] [--json OUT]
# Prints CLOTH_WALK file {rest_inside_pct, inside_pct per sample (only vertices the motion drove in: not inside at
# rest), worst, mean, depth p95 mm}. A vertex counts as inside when it is
# more than 2 mm under the closed body's nearest surface (within 4 cm of it); 'where' counts them by the bone that
# weights each most. No gate yet: an A/B number for the flags.
# Also: sleeve_in_torso_cloth (sleeve vertices inside the garment's own torso cloth, per sample: the clash that shows on
# the W figure, where there is no skin under the clothes), arm_crosses_torso (arm skin triangles through trunk skin
# triangles, the closed body: the arm swing check) and body_arm_in_torso (the closed body's own upper-arm
# vertices inside its torso, and how deep: a floor no cloth flag can go under; the cmu02_01 walk puts it at 3-4 cm).
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
CLIP = opt('--clip', 'Walk_Loop_cmu02_01'); NS = int(opt('--n', '8')); OUTJ = opt('--json', None)
HERE = os.path.dirname(os.path.abspath(__file__))
WF, BF = A[0], A[1]; MOT = A[2] if len(A) > 2 else os.path.join(HERE, '..', 'motion', 'mocap_fit.glb')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(f):
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); return [o for o in bpy.data.objects if o not in b0]
Bo = imp(BF); Wo = imp(WF); Mo = imp(MOT)
for o in Mo: bpy.data.objects.remove(o, do_unlink=True)
act = next((a for a in bpy.data.actions if a.name.startswith(CLIP)), None)
if act is None: print('CLOTH_WALK', os.path.basename(WF), 'SKIP', '(no clip %s)' % CLIP); sys.exit(2)
def isgar(o): return o.type == 'MESH' and (o.name.startswith('scan_wear') or any(m and m.name.startswith('scan_cloth') for m in o.data.materials)) and not o.name.startswith('cloth_threads')
def isskin(o): return o.type == 'MESH' and any(m and m.name.lower().startswith('skin') for m in o.data.materials)
gar = [o for o in Wo if isgar(o)]; bod = max([o for o in Bo if isskin(o)] or [o for o in Bo if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
if not gar: print('CLOTH_WALK', os.path.basename(WF), 'SKIP', '(no garment)'); sys.exit(2)
for o in [o for o in Bo + Wo if o.type == 'ARMATURE']:
  o.animation_data_create(); o.animation_data.action = act
  if hasattr(act, 'slots') and len(act.slots): o.animation_data.action_slot = act.slots[0]
f0, f1 = act.frame_range; where = {}
isarmn = lambda nm: nm.startswith(('upperarm', 'lowerarm', 'hand'))
bdom = [bod.vertex_groups[max(v.groups, key=lambda x: x.weight).group].name if len(v.groups) else '-' for v in bod.data.vertices]
b_ua = np.array([n.startswith('upperarm') for n in bdom]); b_arm = np.array([isarmn(n) or n.startswith('clavicle') for n in bdom])
# for arm_crosses_torso: arm triangles (any corner on the arm, hand or fingers) and trunk triangles (every corner on
# the spine, pelvis or neck); a pair that overlaps without sharing a corner is skin passing through skin
b_lim = np.array([n.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')) for n in bdom])
b_trk = np.array([n.startswith(('spine', 'pelvis', 'neck')) for n in bdom])
dom = {g.name: [g.vertex_groups[max(v.groups, key=lambda x: x.weight).group].name.rstrip('_lr').rstrip('_') if len(v.groups) else '-' for v in g.data.vertices] for g in gar}
arms = [o for o in Bo + Wo if o.type == 'ARMATURE']
def sample():
  dg = bpy.context.evaluated_depsgraph_get()
  be = bod.evaluated_get(dg); bm_ = be.to_mesh(); M = bod.matrix_world
  V = [M @ v.co for v in bm_.vertices]; bm_.calc_loop_triangles(); T = [tuple(t.vertices) for t in bm_.loop_triangles]
  bvh = BVHTree.FromPolygons(V, T); be.to_mesh_clear(); out = {}; tot = 0
  Ta = np.array(T); tT = [tuple(t) for t in Ta[~b_arm[Ta].any(1)]] if len(Ta) else []; bt = BVHTree.FromPolygons(V, tT) if tT else None
  ai = []; sc_ = 0; xa = 0
  if len(Ta):
    aT = Ta[b_lim[Ta].any(1)]; tT2 = Ta[b_trk[Ta].all(1)]
    if len(aT) and len(tT2):
      ba = BVHTree.FromPolygons(V, [tuple(x) for x in aT]); bk = BVHTree.FromPolygons(V, [tuple(x) for x in tT2])
      xa = len({i for i, j in ba.overlap(bk) if not set(aT[i]) & set(tT2[j])})
  for i in (np.flatnonzero(b_ua) if bt else []):
    loc, nn, _, dd = bt.find_nearest(V[i])
    if loc is not None and dd < 0.06 and (V[i] - loc).dot(nn) < -0.002: ai.append(-(V[i] - loc).dot(nn))
  for g in gar:
    ge = g.evaluated_get(dg); gm = ge.to_mesh(); Mg = g.matrix_world
    GV = [Mg @ v.co for v in gm.vertices]; gm.calc_loop_triangles(); ga = np.array([isarmn(nm) for nm in dom[g.name]])
    gt = [tuple(t.vertices) for t in gm.loop_triangles if not ga[list(t.vertices)].any()]
    if gt and ga.any():
      bvc = BVHTree.FromPolygons(GV, gt)
      for i in np.flatnonzero(ga):
        loc, nn, _, dd = bvc.find_nearest(GV[i])
        if loc is not None and dd < 0.04 and (GV[i] - loc).dot(nn) < -0.002: sc_ += 1
    for v in gm.vertices:
      p = Mg @ v.co; loc, nn, _, dd = bvh.find_nearest(p); tot += 1
      if loc is not None and dd < 0.04:
        s_ = (p - loc).dot(nn)
        if s_ < -0.002: out[(g.name, v.index)] = -s_
    ge.to_mesh_clear()
  sample.extra = (sc_, len(ai), max(ai) if ai else 0.0, xa)
  return out, tot
# rest first (no clip): what is inside at rest is a fixed offset (a stiffness sink over skin that scan_wear cut away
# reads as inside the closed body), not something the motion did
for o in arms: o.animation_data.action = None
for o in arms:
  for pb in o.pose.bones: pb.matrix_basis.identity()
rest, tot = sample(); rest_x = sample.extra[3]; res = []; depths = []; ex = []
for o in arms:
  o.animation_data.action = act
  if hasattr(act, 'slots') and len(act.slots): o.animation_data.action_slot = act.slots[0]
for k in range(NS):
  sc.frame_set(int(round(f0 + (f1 - f0) * k / NS))); ins, _ = sample(); new_ = [kk for kk in ins if kk not in rest]; ex.append(sample.extra)
  for kk in new_:
    depths.append(ins[kk]); b_ = dom[kk[0]][kk[1]] if kk[1] < len(dom[kk[0]]) else '-'; where[b_] = where.get(b_, 0) + 1
  res.append(round(100.0 * len(new_) / max(tot, 1), 2))
rep = {'clip': CLIP, 'samples': NS, 'rest_inside_pct': round(100.0 * len(rest) / max(tot, 1), 2), 'inside_pct': res, 'worst_pct': max(res), 'mean_pct': round(float(np.mean(res)), 2),
       'depth_p95_mm': round(float(np.percentile(depths, 95)) * 1000, 1) if depths else 0.0, 'garment_verts': tot,
       'where': dict(sorted(where.items(), key=lambda kv: -kv[1])[:6]),
       'sleeve_in_torso_cloth': [e[0] for e in ex], 'sleeve_in_torso_cloth_mean': round(float(np.mean([e[0] for e in ex])), 1),
       'body_arm_in_torso': [e[1] for e in ex], 'body_arm_in_torso_mm_max': round(1000 * max(e[2] for e in ex), 1),
       # arm skin triangles crossing trunk skin triangles (rest subtracted): the honest count; body_arm_in_torso above
       # also counts upper-arm points near the shoulder, where the trunk mesh has a hole round the arm (false depth)
       'arm_crosses_torso_tris': [max(0, e[3] - rest_x) for e in ex], 'arm_crosses_torso_mean': round(float(np.mean([max(0, e[3] - rest_x) for e in ex])), 1)}
if OUTJ: json.dump(rep, open(OUTJ, 'w'), indent=1)
print('CLOTH_WALK', os.path.basename(WF), json.dumps(rep))
