# Hair solids check: hair must never sit inside the body (shoulders, back, chest, face) in ANY frame of ANY game motion.
# (penetrate.py and self_hit.py skip hair on purpose, so nothing caught hair through a shoulder or a braid inside the back.)
#   blender -b -P solids.py -- BODY_bl.glb HAIR_bl.glb [MORE_HAIR_bl.glb ...] MOTION.glb OUT.json      env STEP (1), TOL (0.005)
# Every frame (STEP=1) of every clip in MOTION.glb plays on the body's armature; the hair glbs are re-bound to that
# armature by bone name. A hair vertex is INSIDE when it lies behind the nearest body face (signed distance < -TOL).
# Per clip: worst frame share of hair vertices inside and the deepest one, with the body region it is in.
# Gate per clip: share <= SHARE (0.2%) and p99.9 depth <= TOL in every frame. Verdict FAIL names clip@frame:region.
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, HAIRS, MOT, OUT = A[0], A[1:-2], A[-2], A[-1]
STEP = int(os.environ.get('STEP', '1')); TOL = float(os.environ.get('TOL', '0.005')); SHARE = float(os.environ.get('SHARE', '0.002'))
ONLY = [x for x in os.environ.get('CLIPS', '').split(',') if x]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=BODY); arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]
body = max([o for o in sc.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in [o for o in sc.objects if o.type == 'MESH' and o != body]: bpy.data.objects.remove(o, do_unlink=True)
hair = []
for f in HAIRS:
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); new = [o for o in bpy.data.objects if o not in b0]
  for o in new:
    if o.type == 'MESH':
      o.parent = arm; o.matrix_parent_inverse.identity()
      for m in o.modifiers:
        if m.type == 'ARMATURE': m.object = arm
      hair.append(o)
  for o in new:
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
for o in [o for o in bpy.data.objects if o not in b0]: bpy.data.objects.remove(o, do_unlink=True)
acts = [a for a in bpy.data.actions if not ONLY or any(k.lower() in a.name.lower() for k in ONLY)]
gn = {g.index: g.name for g in body.vertex_groups}
def region(bn):
  for k in ('hand', 'lowerarm', 'upperarm', 'clavicle', 'thigh', 'calf', 'foot', 'neck', 'Head', 'spine', 'pelvis'):
    if bn.startswith(k): return k.lower() + (bn[-2:] if bn.endswith(('_l', '_r')) else '')
  return bn
vreg = [region(gn[max(v.groups, key=lambda g: g.weight).group]) if len(v.groups) else '?' for v in body.data.vertices]
ad = arm.animation_data_create()
def ev(o):
  dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); n = len(m.vertices)
  p = np.empty(n * 3); m.vertices.foreach_get('co', p); p = p.reshape(-1, 3)
  F = [tuple(q.vertices) for q in m.polygons] if o == body else None; e.to_mesh_clear()
  M = np.array(o.matrix_world); return (M @ np.c_[p, np.ones(n)].T).T[:, :3], F
def frame_check():
  BV, BF = ev(body); bvh = BVHTree.FromPolygons([Vector(p) for p in BV], BF)
  H = np.concatenate([ev(h)[0] for h in hair]); depth = np.zeros(len(H)); where = [None] * len(H)
  for i, p in enumerate(H):
    loc, nrm, fi, d = bvh.find_nearest(Vector(p), 0.06)
    if loc is None: continue
    s = (Vector(p) - loc).dot(nrm)
    if s < -TOL: depth[i] = -s; where[i] = vreg[BF[fi][0]]
  bad = depth > TOL; regs = {}
  for i in np.nonzero(bad)[0]: regs[where[i]] = regs.get(where[i], 0) + 1
  return float(bad.mean()), float(np.percentile(depth, 99.9)), float(depth.max()), regs
rep = {'body': os.path.basename(BODY), 'hair': [os.path.basename(h) for h in HAIRS], 'tol_m': TOL, 'share_tol': SHARE, 'clips': {}}
frames = 0
sh, p999, dmax, regs = frame_check(); rep['rest'] = {'share': round(sh, 5), 'p999_mm': round(p999 * 1000, 1), 'regions': regs}
for ac in acts:
  ad.action = ac
  if hasattr(ad, 'action_suitable_slots') and len(ad.action_suitable_slots): ad.action_slot = ad.action_suitable_slots[0]
  f0, f1 = [int(round(x)) for x in ac.frame_range]; worst = {'share': 0.0, 'p999_mm': 0.0, 'max_mm': 0.0, 'frame': None, 'regions': {}}; nbad = 0
  for fr in range(f0, f1 + 1, STEP):
    sc.frame_set(fr); sh, p999, dm, regs = frame_check(); frames += 1
    ok = sh <= SHARE and p999 <= TOL
    if not ok: nbad += 1
    if sh * (p999 + 1e-4) > worst['share'] * (worst['p999_mm'] / 1000 + 1e-4) or (worst['frame'] is None):
      worst = {'share': round(sh, 5), 'p999_mm': round(p999 * 1000, 1), 'max_mm': round(dm * 1000, 1), 'frame': fr, 'regions': regs}
  worst['bad_frames'] = nbad; worst['frames'] = len(range(f0, f1 + 1, STEP)); worst['verdict'] = 'PASS' if nbad == 0 else 'FAIL'
  rep['clips'][ac.name] = worst
fails = ['%s@%s %s %.2f%% %.0fmm' % (k, v['frame'], ','.join(sorted(v['regions'], key=lambda r: -v['regions'][r])[:2]), v['share'] * 100, v['p999_mm']) for k, v in rep['clips'].items() if v['verdict'] == 'FAIL']
rep.update({'frames': frames, 'fails': fails, 'verdict': 'PASS' if not fails else 'FAIL'})
json.dump(rep, open(OUT, 'w'), indent=1)
print('HAIR_SOLIDS', rep['verdict'], 'clips', len(acts), 'frames', frames, 'fails', len(fails), '; '.join(fails[:10]))
