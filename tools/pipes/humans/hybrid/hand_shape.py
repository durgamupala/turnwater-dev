# Reshape the swapped D-body hands (ama_hands) for close-ups: the D fingers are thin, long and dead straight, which reads
# as spidery claws next to the scan body. Works on rest-pose vertices against the figure's finger bones (bones unchanged,
# so game clips still drive the fingers; the relaxed curl is added on top of any finger rotation a clip carries).
#   blender -b -P hand_shape.py -- IN.glb OUT.glb
#   env HSH_FAT 1.25 (radial scale of finger flesh about its bone), HSH_LEN .88 (proximal+middle segment length),
#       HSH_CURL 8,10,6 (a strong end-joint curl read as hooked tips) (deg at the knuckle, middle joint, end joint; thumb gets HSH_TCURL), HSH_SIGN 1,
#       HSH_TIPFAT 1.3 (extra girth at the fingertip, rising along the end segment), HSH_SPREAD .6 (fraction of each finger's fan angle away from the middle finger that is closed)
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
for o in [o for o in sc.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); hb = next(o for o in sc.objects if o.type == 'MESH' and o.name.startswith(E('HSH_OBJ', 'ama_hands')))
FING = ('index', 'middle', 'ring', 'pinky'); FAT = float(E('HSH_FAT', '1.25')); LEN = float(E('HSH_LEN', '.88'))
CURL = [float(x) for x in E('HSH_CURL', '8,10,6').split(',')]; TC = [float(x) for x in E('HSH_TCURL', '0,4,6').split(',')]
SIGN = float(E('HSH_SIGN', '1')); SPREAD = float(E('HSH_SPREAD', '.6')); TIPFAT = float(E('HSH_TIPFAT', '1.3'))
Mw = arm.matrix_world; B = {b.name: (Mw @ b.head_local, Mw @ b.tail_local) for b in arm.data.bones}
def bn(f, k, s): return f'{f}_0{k}_{s}'
bm = bmesh.new(); bm.from_mesh(hb.data); dl = bm.verts.layers.deform.active
Mh = hb.matrix_world; Mi = Mh.inverted(); gname = {g.index: g.name for g in hb.vertex_groups}
P = np.array([tuple(Mh @ v.co) for v in bm.verts]); W = [{gname[k]: x for k, x in v[dl].items() if k in gname} for v in bm.verts]
def wsum(names): return np.array([sum(w.get(n, 0) for n in names) for w in W])
# the hand mesh came from another rig: its fingers do not lie on this armature's finger bones (fan ~3x wider).
# Take each segment's axis from its own vertices (PCA), head/tail from their extent along it, chained knuckle to tip.
for s in ('l', 'r'):
  for f in FING + ('thumb',):
    prev = None
    for k in (1, 2, 3):
      nm = bn(f, k, s); w = wsum([nm] + ([f'{f}_04_leaf_{s}'] if k == 3 else [])); sel = w > .5
      if sel.sum() < 20: continue
      Q = P[sel]; c = Q.mean(0); u = np.linalg.svd(Q - c, full_matrices=False)[2][0]
      if nm in B and np.dot(u, np.array(B[nm][1] - B[nm][0])) < 0: u = -u
      t = (Q - c) @ u; h = c + u * t.min(); tl = c + u * t.max()
      if prev is not None: h = (h + prev) / 2
      B[nm] = (Vector(h), Vector(tl)); prev = tl
nf = 0
for s in ('l', 'r'):
  if bn('middle', 1, s) not in B: continue
  d = (B[bn('middle', 3, s)][1] - B[bn('middle', 1, s)][0]).normalized()
  side = B[bn('index', 1, s)][0] - B[bn('pinky', 1, s)][0]
  n = d.cross(side).normalized() * (SIGN if s == 'l' else -SIGN)  # palm-side normal (sign from the side vector's mirror)
  for f in FING + ('thumb',):
    if bn(f, 1, s) not in B: continue
    names = [bn(f, k, s) for k in (1, 2, 3)] + [f'{f}_04_leaf_{s}']
    # 0) close the rest-pose fan (D fingers splay wide): turn the finger about its knuckle toward the middle finger
    if f not in ('middle', 'thumb') and SPREAD:
      h0 = B[names[0]][0]; fd = (B[names[2]][1] - h0); fd -= n * fd.dot(n); fd.normalize()
      md = d - n * d.dot(n); md.normalize(); th = math.atan2(fd.cross(md).dot(n), fd.dot(md)) * SPREAD
      R = Matrix.Rotation(th, 3, n); Rn = np.array(R); w = np.clip(wsum(names), 0, 1); sel = w > 1e-3
      q = P[sel] - np.array(h0); P[sel] = np.array(h0) + q + ((q @ Rn.T) - q) * w[sel][:, None]
      for nm in names[:3]: B[nm] = tuple(h0 + R @ (x - h0) for x in B[nm])
      print("HSH_SPREAD", s, f, round(math.degrees(th), 1), int(sel.sum()))
    # 1) fatten: radial push away from each bone's axis, weighted by that bone
    dP = np.zeros_like(P)
    for k, nm in enumerate(names[:3]):
      h, t = B[nm]; a = np.array(t - h); L = np.linalg.norm(a); a /= L
      w = wsum([nm] + ([names[3]] if k == 2 else []))
      if not w.any(): continue
      q = P - np.array(h); tt = np.clip(q @ a, 0, L); rad = q - tt[:, None] * a[None]
      fk = (FAT - 1) * w
      if k == 2:  # end segment tapers to a point (read as claws): extra girth rising toward the tip, rounds it off
        fk = fk + (TIPFAT - 1) * w * np.clip(tt / L, 0, 1)
      dP += rad * fk[:, None]
    P += dP
    # 2) shorten proximal + middle segments (everything distal slides back along the finger)
    for k in (1, 2):
      h, t = B[names[k - 1]]; a = np.array(t - h); L = np.linalg.norm(a); a /= L
      wdist = wsum(names[k:]); wseg = wsum([names[k - 1]])
      q = P - np.array(h); tt = np.clip(q @ a, 0, L)
      P -= a[None] * ((1 - LEN) * (L * wdist + tt * wseg))[:, None]
    # 3) relaxed curl, distal joint first: rotate everything from joint k outward about head_k
    cu = TC if f == 'thumb' else CURL
    for k in (3, 2, 1):
      ang = cu[k - 1]
      if not ang: continue
      h, t = B[names[k - 1]]; bd = (t - h).normalized(); ax = bd.cross(n).normalized()
      R = np.array(Matrix.Rotation(math.radians(ang), 3, ax)); w = np.clip(wsum(names[k - 1:]), 0, 1)
      sel = w > 1e-3; q = P[sel] - np.array(h)
      P[sel] = np.array(h) + q + ((q @ R.T) - q) * w[sel][:, None]
    nf += 1
for v, p in zip(bm.verts, P): v.co = Mi @ Vector(p)
bm.to_mesh(hb.data); bm.free(); hb.data.update()
print('HAND_SHAPE fingers', nf, 'fat', FAT, 'len', LEN, 'curl', CURL, 'thumb', TC)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_yup=True, export_apply=False)
