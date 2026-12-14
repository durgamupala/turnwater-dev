# Planted things really stand in the ground (stones thread 12 Dec). world_rules.py lets anything that declares
# tw planted_m >= 0.3 skip the 'stable' rule ("a post set >= 0.3 m into the ground is held by the ground") and never
# checks the claim: a 3 m stone set on the turf with a planted_m in its extras passed every rule. This rule checks the
# claim and what holding a stone or post up in the ground really takes:
#   claim    : whatever declares planted_m reaches that deep (lowest point <= -(planted_m - 5 cm))
# and for every socketed part (tw part 'standing_stone' or socketed true), measured from the mesh, not from its extras:
#   socket   : in the ground at least WR_PLANT_FRAC (1/3) of its visible height, and as deep as it says (+-5 cm)
#   packing  : wedged by packing stones (tw part 'packing', for = the stone): >= 4 within 2 cm of its face, below the
#              turf top, on >= 3 of 4 sides; none inside the stone or inside another packing stone (> 1 cm)
#   upright  : leans <= WR_LEAN_DEG (10 deg) and its centre of mass stands over its own section at the turf
#   means    : its mass (volume x density_kg_m3, default 2600) is one the era's people could move and raise
#              (era I: 12 t, about 120 haulers on a greased sledge track; later eras more; unknown era: NOTE only)
#   raise    : tipped over the pit edge or lying on two bearers it must not snap: bending stress at its weakest
#              section <= WR_RAISE_MPA (1.5 MPa; weathered sandstone breaks at ~3)
# and for a ring of stones (root tw ring):
#   gaps     : a person passes between any two neighbours (clear gap >= WR_RING_GAP 0.6 m); the passage is as wide as
#              the ring says (ring.passage_m, -10 cm)
# Used by world_rules.py (rule 'planted'). Standalone:  blender -b -P planted.py -- OUT.json FILE.glb
import os, sys, json, math
import numpy as np
E = lambda k, d: float(os.environ.get(k, d))
ERA_CAP_KG = {'P': 12000, 'I': 12000, 'II': 25000, 'III': 60000, 'IV': 120000, 'V': 400000, 'VI': 2e6, 'VII': 2e6}
G = 9.81

def tw(o):
  v = o.get('tw')
  if not v: return {}
  try: return json.loads(v) if isinstance(v, str) else dict(v)
  except Exception: return {}

def _world(o):
  M = np.array(o.matrix_world); V = np.array([v.co[:] for v in o.data.vertices], np.float64)
  V = V @ M[:3, :3].T + M[:3, 3]; o.data.calc_loop_triangles(); T = np.array([t.vertices[:] for t in o.data.loop_triangles], np.int64)
  return V, T

def _hull(P):
  P = sorted(set(map(tuple, np.round(np.asarray(P), 4))))
  if len(P) < 3: return P
  def cr(o_, a, b): return (a[0] - o_[0]) * (b[1] - o_[1]) - (a[1] - o_[1]) * (b[0] - o_[0])
  lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]

def _inside_margin(H, p):
  """signed distance of 2D point p inside convex hull H (ccw); negative = outside"""
  d = 1e9
  for i in range(len(H)):
    a, b = np.array(H[i]), np.array(H[(i + 1) % len(H)]); e = b - a; n = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-12)
    d = min(d, float((np.asarray(p) - a) @ -n))
  return d

def _poly_dist(A, B):
  """clear distance between two convex polygons (0 if they overlap)"""
  if any(_inside_margin(B, p) >= 0 for p in A) or any(_inside_margin(A, p) >= 0 for p in B): return 0.0
  def seg(p, a, b):
    p, a, b = map(np.asarray, (p, a, b)); t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a) + 1e-12), 0, 1); return float(np.linalg.norm(p - (a + t * (b - a))))
  d = 1e9
  for P, Q in ((A, B), (B, A)):
    for p in P:
      for i in range(len(Q)): d = min(d, seg(p, Q[i], Q[(i + 1) % len(Q)]))
  return d

def _volume_com(V, T):
  a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; v6 = np.einsum('ij,ij->i', a, np.cross(b, c)); vol = v6.sum() / 6.0
  if abs(vol) < 1e-9: return 0.0, V.mean(0)
  return abs(vol), ((a + b + c) * v6[:, None]).sum(0) / (4 * v6.sum())

def _islands(o):
  """connected parts of a mesh (packing stones joined in one object) -> list of world vertex arrays"""
  V, _ = _world(o); n = len(V); par = list(range(n))
  def f(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
  for e in o.data.edges:
    a, b = f(e.vertices[0]), f(e.vertices[1])
    if a != b: par[a] = b
  # glTF splits verts at UV seams: weld by position too
  key = {}
  for i, p in enumerate(np.round(V, 5)):
    k = tuple(p)
    if k in key:
      a, b = f(i), f(key[k])
      if a != b: par[a] = b
    else: key[k] = i
  g = {}
  for i in range(n): g.setdefault(f(i), []).append(i)
  return [V[ix] for ix in g.values() if len(ix) >= 8]

def _bvh(V, T):
  from mathutils.bvhtree import BVHTree
  return BVHTree.FromPolygons([tuple(p) for p in V], [tuple(t) for t in T])

def _inside(bvh, p):
  from mathutils import Vector
  odd = 0
  for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
    d = Vector(d); n = 0; q = Vector(p)
    for _ in range(30):
      h = bvh.ray_cast(q + d * 1e-5, d)
      if h[0] is None: break
      n += 1; q = h[0] + d * 1e-4
    odd += n % 2
  return odd >= 4

def stone_check(o, packs, era):
  V, T = _world(o); t_ = tw(o); iss = []; r = {'name': o.name}
  zmin, zmax = float(V[:, 2].min()), float(V[:, 2].max()); d, h = -zmin, zmax
  r.update(depth_m=round(d, 3), height_m=round(h, 3))
  frac = E('WR_PLANT_FRAC', 1 / 3.0)
  if d < frac * h - 1e-3: iss.append('socket only %.2f m deep for a %.2f m stone: needs %.2f m (%.0f%% of its height) to stand' % (max(d, 0), h, frac * h, frac * 100))
  dec = t_.get('planted_m')
  if dec is not None and abs(float(dec) - d) > 0.05: iss.append('says it is planted %.2f m but goes %.2f m into the ground' % (float(dec), max(d, 0)))
  # upright: axis from the turf section's centre to the crown's
  turf = V[np.abs(V[:, 2]) < 0.06]; crown = V[V[:, 2] > zmax - max(0.25 * h, 0.1)]
  if len(turf) >= 3 and len(crown):
    ax = crown.mean(0) - turf.mean(0); lean = math.degrees(math.atan2(float(np.hypot(ax[0], ax[1])), max(float(ax[2]), 1e-6))); r['lean_deg'] = round(lean, 1)
    if lean > E('WR_LEAN_DEG', 10.0): iss.append('leans %.0f deg (more than %.0f): a fresh-raised stone stands near upright' % (lean, E('WR_LEAN_DEG', 10.0)))
    vol, com = _volume_com(V, T); H2 = _hull(turf[:, :2])
    if len(H2) >= 3:
      m_ = _inside_margin(H2, com[:2]); r['com_margin_m'] = round(m_, 3)
      if m_ < 0: iss.append('centre of mass %.2f m outside its own section at the turf: it leans out over its socket' % -m_)
  else:
    vol, com = _volume_com(V, T); iss.append('nothing of it at the turf (it does not reach the ground)')
  rho = float(t_.get('density_kg_m3', 2600)); mass = vol * rho; r['mass_kg'] = round(mass)
  cap = ERA_CAP_KG.get(str(era)) if era else None
  if cap is None: r['means'] = 'NOTE: no era, mass not judged'
  else:
    r['haul_crew'] = int(math.ceil(mass / 100.0))
    if mass > cap: iss.append('%.1f t: more than era %s people could haul and raise (%.0f t, ~%d haulers on a greased sledge track)' % (mass / 1000, era, cap / 1000, cap / 100))
  # raise: lying on bearers at its ends (or tipped over the pit edge), the weakest section must not snap
  ax_ = crown.mean(0) - V[V[:, 2] < zmin + 0.1].mean(0) if len(crown) else np.array([0, 0, 1.0]); L = float(np.linalg.norm(ax_)) or (h + d); u = ax_ / L
  s = (V - V[V[:, 2] < zmin + 0.1].mean(0)) @ u; worst = 0.0
  for f_ in np.linspace(0.2, 0.8, 13):
    band = V[np.abs(s - f_ * L) < 0.06]
    if len(band) < 6: continue
    P = band - np.outer(band @ u, u); P = P - P.mean(0); w_, vec = np.linalg.eigh(P.T @ P); ext = sorted(float((P @ vec[:, k]).max() - (P @ vec[:, k]).min()) for k in (1, 2))
    t_m, b_m = ext[0], ext[1]
    if t_m < 1e-3: continue
    x = f_ * L; Mb = mass * G / L * x * (L - x) / 2.0; sig = 6 * Mb / (b_m * t_m ** 2) * 0.85 / 1e6   # 0.85: rounded section, not a full rectangle
    worst = max(worst, sig)
  r['raise_mpa'] = round(worst, 2)
  if worst > E('WR_RAISE_MPA', 1.5): iss.append('would snap when tipped into its pit: %.1f MPa bending at its thinnest section (> %.1f)' % (worst, E('WR_RAISE_MPA', 1.5)))
  # packing: islands of this stone's packing objects
  bv = _bvh(V, T); cen = turf.mean(0)[:2] if len(turf) else V[:, :2].mean(0); quads = set(); n_wedge = 0; deep_in = 0; isl_all = []
  for po in packs:
    for I in _islands(po):
      isl_all.append(I)
      dmin = min((bv.find_nearest(tuple(p))[3] or 9.0) for p in I)
      inside_n = sum(1 for p in I[::4] if _inside(bv, p))
      if inside_n: deep_in += 1
      if dmin <= 0.02 and I[:, 2].max() < 0.2:
        n_wedge += 1; a = math.atan2(I[:, 1].mean() - cen[1], I[:, 0].mean() - cen[0]); quads.add(int(((a + math.pi / 4) % (2 * math.pi)) // (math.pi / 2)))
  r.update(packing_wedged=n_wedge, packing_sides=len(quads))
  if n_wedge < 4 or len(quads) < 3: iss.append('socket not packed: %d packing stones wedge it, on %d of 4 sides (needs >= 4 on >= 3): it rocks in loose earth' % (n_wedge, len(quads)))
  if deep_in: iss.append('%d packing stones sit inside the stone' % deep_in)
  over = 0
  for i in range(len(isl_all)):
    for j in range(i + 1, len(isl_all)):
      A_, B_ = isl_all[i], isl_all[j]
      if np.linalg.norm(A_.mean(0) - B_.mean(0)) > (np.ptp(A_, 0).max() + np.ptp(B_, 0).max()) / 2: continue
      ch = _hull_mesh(B_)
      if ch is not None and sum(1 for p in A_[::3] if _inside(ch, p) and (ch.find_nearest(tuple(p))[3] or 0) > 0.01) > 2: over += 1
  if over: iss.append('%d pairs of packing stones pass through each other' % over)
  r['issues'] = iss; r['verdict'] = 'FAIL' if iss else 'PASS'
  return r

def _hull_mesh(P):
  """convex hull of an island as a BVH (packing stones are near-convex lumps)"""
  try:
    import bmesh
    bm = bmesh.new()
    for p in P: bm.verts.new(tuple(p))
    res = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=[g for g in res['geom_interior'] + res['geom_unused']], context='VERTS')
    bm.verts.ensure_lookup_table(); from mathutils.bvhtree import BVHTree; t_ = BVHTree.FromBMesh(bm); bm.free(); return t_
  except Exception: return None

def check(objs, lod0=lambda o: True):
  """objs: scene objects of one glb. Returns the 'planted' rule dict, or None when nothing in it is planted."""
  meshes = [o for o in objs if o.type == 'MESH' and lod0(o) and len(o.data.vertices) >= 8]
  roots = [o for o in objs if tw(o).get('kind') and o.parent is None]; root = tw(roots[0]) if roots else {}
  stones = [o for o in meshes if tw(o).get('part') == 'standing_stone' or tw(o).get('socketed')]
  claim = float(root.get('planted_m', 0) or 0)
  if not stones and claim <= 0: return None
  iss = []; out = {'stones': []}
  if claim > 0 and meshes:
    low = min(float(_world(o)[0][:, 2].min()) for o in meshes); out['lowest_m'] = round(low, 3)
    if low > -(claim - 0.05): iss.append('claims to be planted %.2f m in the ground, but nothing goes deeper than %.2f m' % (claim, max(-low, 0)))
  era = root.get('era')
  for s in stones:
    packs = [o for o in meshes if tw(o).get('part') == 'packing' and tw(o).get('for') in (s.name, s.name.split('.')[0])]
    r = stone_check(s, packs, era); out['stones'].append(r); iss += ['%s: %s' % (s.name, x) for x in r['issues']]
  ring = root.get('ring')
  if ring and len(stones) >= 3:
    secs = []
    for s in stones:
      V, _ = _world(s); P = V[(V[:, 2] > -0.05) & (V[:, 2] < 1.0)][:, :2]
      if len(P) >= 3: secs.append((math.atan2(P[:, 1].mean(), P[:, 0].mean()), s.name, _hull(P)))
    secs.sort(); gaps = []
    for i in range(len(secs)):
      a, b = secs[i], secs[(i + 1) % len(secs)]; gaps.append((round(_poly_dist(a[2], b[2]), 2), a[1], b[1]))
    out['gaps_m'] = [g[0] for g in gaps]
    tight = [g for g in gaps if g[0] < E('WR_RING_GAP', 0.6)]
    for g in tight: iss.append('only %.2f m between %s and %s: a person cannot pass' % g)
    want = float(ring.get('passage_m', 0) or 0)
    if want and max(g[0] for g in gaps) < want - 0.1: iss.append('the passage is %.2f m wide, not the %.2f m the ring says' % (max(g[0] for g in gaps), want))
  out['issues'] = iss; out['verdict'] = 'FAIL' if iss else 'PASS'
  return out

if __name__ == '__main__':
  import bpy
  A = sys.argv[sys.argv.index('--') + 1:]; OUT, GLB = A[0], A[1]
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
  r = check(list(bpy.context.scene.objects)) or {'verdict': 'PASS', 'issues': [], 'note': 'nothing planted'}
  json.dump(r, open(OUT, 'w'), indent=1); print('PLANTED', r['verdict'], os.path.basename(GLB), '; '.join(r['issues'])[:600])
