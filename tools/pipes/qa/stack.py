# Stacked pieces sit on each other (owner 12 Dec: "things stacking one on one like wood, rock showed gaps"). A pile is
# one joined mesh, so solids/settle see it as one body and never notice a log hovering 2 cm over the log under it.
# Here every loose piece (connected part >= STACK_MIN of the item's size) must:
#   - touch what carries it: gap from its lowest skin to the ground or another piece <= STACK_GAP (4 mm)   'hovers'
#   - be carried: its centre of mass over the hull of its contact points (grown by its own half-thickness)   'would roll'
#   - not sink into another piece deeper than STACK_PEN (1 cm): bark meets bark, logs don't merge             'merged'
# Blender side (needs bpy + mathutils): call check(objs) with the LOD0 mesh objects already in the scene.
#   from stack import check; r = check([o for o in scene.objects if ...])
import os, math
import numpy as np
E = lambda k, d: float(os.environ.get(k, d))

def _pieces(objs):
  import bmesh
  out = []
  for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    seen = set()
    for f0 in bm.faces:
      if f0.index in seen: continue
      st = [f0]; seen.add(f0.index); fs = []
      while st:
        f = st.pop(); fs.append(f)
        for e in f.edges:
          for g in e.link_faces:
            if g.index not in seen: seen.add(g.index); st.append(g)
      vi = sorted({v.index for f in fs for v in f.verts}); es = {e for f in fs for e in f.edges}
      bnd = sum(1 for e in es if len(e.link_faces) < 2) / max(1, len(es))   # open sheets (ash bed, bark flakes) carry but don't enclose
      out.append({'V': np.array([bm.verts[i].co[:] for i in vi]), 'T': [[v.co[:] for v in f.verts] for f in fs], 'closed': bnd <= 0.02})
    bm.free()
  return out

def _hull(P):
  P = sorted(set(map(tuple, np.round(P, 4))))
  if len(P) < 3: return P
  def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]

def _dist_poly(H, c):   # distance from c to convex polygon / segment / point H (negative = inside)
  H = [np.array(p) for p in H]
  if len(H) == 1: return float(np.linalg.norm(c - H[0]))
  def seg(p, q):
    t = np.clip((c - p) @ (q - p) / max((q - p) @ (q - p), 1e-12), 0, 1); return float(np.linalg.norm(c - (p + t * (q - p))))
  if len(H) == 2: return seg(H[0], H[1])
  inside = True; dmin = 1e9
  for i in range(len(H)):
    p, q = H[i], H[(i + 1) % len(H)]; e = q - p; n = np.array([e[1], -e[0]])
    if (c - p) @ n > 0: inside = False
    dmin = min(dmin, seg(p, q))
  return -dmin if inside else dmin

def check(objs, zground=None):
  from mathutils import Vector
  from mathutils.bvhtree import BVHTree
  P = _pieces(objs)
  if len(P) < 2: return {'verdict': 'NOTE', 'pieces': len(P), 'issues': ['one piece: nothing stacked']}
  allV = np.vstack([p['V'] for p in P]); ext = float((allV.max(0) - allV.min(0)).max())
  z0 = float(allV[:, 2].min()) if zground is None else zground
  big = [p for p in P if float((p['V'].max(0) - p['V'].min(0)).max()) >= E('STACK_MIN', '0.08') * ext]
  gap_max, pen_max = E('STACK_GAP', '0.004'), E('STACK_PEN', '0.01'); touch_max = E('STACK_TOUCH', '0.01'); iss = []; rows = []
  for i, p in enumerate(big):
    others = [q for q in big if q is not p]
    vs, fs, fclosed = [], [], []
    for q in others:
      for tri in q['T']:
        b = len(vs); vs += [Vector(c) for c in tri]; fs.append(list(range(b, b + len(tri)))); fclosed.append(q['closed'])
    bvh = BVHTree.FromPolygons(vs, fs) if fs else None
    cfs = [f for f, c in zip(fs, fclosed) if c]; bvc = BVHTree.FromPolygons(vs, cfs) if cfs else None
    def parity_in(v):   # Duet b3 15 Dec: the nearest-face normal alone calls a point just past another piece's END
      n_in = 0          # 'inside' (nearest point on an edge, normal facing away): a handstone in a quern saddle
      for dr in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (0, 1, 0), (-1, 0, 0)):   # read 'slab sinks 19 mm' with the rim 18 mm clear of it.
        o, k = Vector(v), 0                                                 # Confirm with ray parity (majority of 5), as penetrate.py does
        while k < 64:
          h = bvc.ray_cast(o, Vector(dr), 2.0)
          if h[0] is None: break
          k += 1; o = h[0] + Vector(dr) * 1e-5
        n_in += k % 2
      return n_in >= 3
    V = p['V']; d = V[:, 2] - z0; pen = 0.0; touch = d <= touch_max   # bearing points: a convex-hull rest leaves the mesh up to ~1 cm off between them
    for k, v in enumerate(V):
      if bvh is None: break
      hit = bvh.find_nearest(Vector(v), max(touch_max * 2, pen_max * 2))
      if hit[0] is None: continue
      dd = hit[3]; inside = (Vector(v) - hit[0]).dot(hit[1]) < 0 and fclosed[hit[2]] and parity_in(v)
      if inside: pen = max(pen, dd); touch[k] = True; d[k] = 0.0
      else: d[k] = min(d[k], dd); touch[k] |= dd <= touch_max
    gap = float(d.min()); sz = V.max(0) - V.min(0); r_minor = float(np.sort(sz)[0]) / 2
    com = V.mean(0)
    cp = V[touch][:, :2] if touch.any() else np.zeros((0, 2))
    over = _dist_poly(_hull(cp), com[:2]) if len(cp) else 1e9
    row = {'piece': i, 'size_m': round(float(sz.max()), 3), 'gap_mm': round(gap * 1000, 1), 'merged_mm': round(pen * 1000, 1), 'com_off_mm': round(max(over, 0) * 1000, 1)}
    rows.append(row)
    if gap > gap_max: iss.append('piece %d (%.0f cm) hovers %.0f mm over what is under it' % (i, sz.max() * 100, gap * 1000))
    elif over > r_minor: iss.append('piece %d (%.0f cm) has its weight %.0f mm outside its contacts: would roll or slide off' % (i, sz.max() * 100, (over - r_minor) * 1000))
    if pen > pen_max: iss.append('piece %d sinks %.0f mm into another piece' % (i, pen * 1000))
  return {'pieces': len(P), 'judged': len(big), 'worst': sorted(rows, key=lambda r: -max(r['gap_mm'], r['merged_mm']))[:6],
          'issues': iss[:10], 'n_issues': len(iss), 'verdict': 'FAIL' if iss else 'PASS'}
