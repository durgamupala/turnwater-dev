# Wattle and daub as it ages (era I-III walls; house.py and longhouse.py). A daub wall is never a flat render: the
# clay coat is laid by hand in lumps, it shrinks into cracks that run from the corners of doors and windows and wander
# across the panels, and where rain and frost hit it (low on the wall, beside the door) the outer coat falls away and
# shows the woven hazel behind. This builds that outer coat as real geometry in front of the wall's core:
#   - a lumpy coat DC thick (default 5 cm) over the wall face, never proud of the face plane (timbers, sills and frames
#     set on the face stay where they were; the core box is built DC thinner on its outer side)
#   - cracks: narrow slots through the coat (3-6 mm wide, the full coat deep), from opening corners and a few free ones
#   - fallen patches with ragged rims, the wattle inside them: upright stakes and horizontal rods woven in and out
# Wall-local coordinates: u along the wall, d outward from the coat's BACK plane (0 = core face, DC = the wall face
# plane), z up; Pw(u, d, z) -> the caller's world point. Pieces = the wall face minus its openings, (u0, u1, z0, z1).
#   info = daub.coat(bm, uv, Pw, mi, pieces, seed, wattle=(bm2, uv2, mi2), corners=[(u, z, su, sz)], ...)
# Vertex layer 'ao' (float) on bm: 1 on the coat face, low at the bottom of cracks and patch rims; callers multiply
# their weathering colour by it, so cracks read dark in game too (glTF COLOR_0).
# stain=True (b3 follow-up, DAUB_STAIN): cracks that read from across the street, not only up close. Wider, darker
# cracks with a damp halo; rain that runs out of every crack and off every fallen patch leaves a dark streak down the
# coat; and the clay itself varies (patches re-daubed or limewashed at different times, warmer and cooler). Written
# to a vertex float_color layer 'tint' (rgb multiplier) that callers fold into COLOR_0 with 'ao'.
# top=f(u) (gables): the coat follows a sloping upper edge (under a rafter or the roof) instead of a level one.
import math, random, os
from mathutils import Vector, noise
import craft

def _n(x, y, s): return noise.noise(Vector((x, y, s)))

def coat(bm, uv, Pw, mi, pieces, seed=1, wattle=None, corners=(), DC=0.05, cell=0.1, tile=2.0, patch_density=0.11,
         crack_density=0.09, patch_low=True, max_patches=None, shrink=0.004, top=None, stain=False):
  rnd = random.Random(seed * 101 + 7); S = seed * 0.731
  old_faces = set(bm.faces) if top is not None else None   # what the bmesh held before this coat (cuts touch only ours)
  pieces = [p for p in pieces if p[1] - p[0] > 0.05 and p[3] - p[2] > 0.05]
  if not pieces: return {'cells': 0}
  U0, U1 = min(p[0] for p in pieces), max(p[1] for p in pieces); Z0, Z1 = min(p[2] for p in pieces), max(p[3] for p in pieces)
  def breaks(lo, hi, edges):
    edges = sorted(set(round(e, 5) for e in edges)); out = list(edges); n = max(1, int(round((hi - lo) / cell)))
    for k in range(n + 1):
      x = lo + (hi - lo) * k / n
      if all(abs(x - e) > cell * 0.35 for e in edges): out.append(x)
    return sorted(out), set(edges)
  ub, ulock = breaks(U0, U1, [p[0] for p in pieces] + [p[1] for p in pieces])
  zb, zlock = breaks(Z0, Z1, [p[2] for p in pieces] + [p[3] for p in pieces])
  NU, NZ = len(ub) - 1, len(zb) - 1
  kept = [[any(p[0] - 1e-6 <= (ub[i] + ub[i + 1]) / 2 <= p[1] + 1e-6 and p[2] - 1e-6 <= (zb[k] + zb[k + 1]) / 2 <= p[3] + 1e-6 for p in pieces) for k in range(NZ)] for i in range(NU)]
  if top is not None:   # sloping upper edge: a cell stays while its floor is under the line at either side; its corners are pulled down onto the line
    for i in range(NU):
      for k in range(NZ):
        if kept[i][k] and not zb[k] < max(top(ub[i]), top(ub[i + 1])) - 0.015: kept[i][k] = False
  # distance (in cells) to the nearest void cell or the wall's edge: patches keep 2 cells of coat round openings
  INF = 99; dist = [[INF if kept[i][k] else 0 for k in range(NZ)] for i in range(NU)]
  from collections import deque
  q = deque((i, k) for i in range(NU) for k in range(NZ) if not kept[i][k])
  for i in range(NU):
    for k in range(NZ):
      if kept[i][k] and (i in (0, NU - 1) or k in (0, NZ - 1)) and dist[i][k] > 1: dist[i][k] = 1; q.append((i, k))
  while q:
    i, k = q.popleft()
    for a, b in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)):
      if 0 <= a < NU and 0 <= b < NZ and dist[a][b] > dist[i][k] + 1: dist[a][b] = dist[i][k] + 1; q.append((a, b))
  area = sum((p[1] - p[0]) * (p[3] - p[2]) for p in pieces)
  # ---- fallen patches: mostly low (splash and frost zone above the sill), some beside openings, a few anywhere
  hole = [[False] * NZ for _ in range(NU)]; patches = []
  npat = int(area * patch_density + rnd.random())
  if max_patches is not None: npat = min(npat, max_patches)
  for _ in range(npat * 6):
    if len(patches) >= npat: break
    i = rnd.randrange(NU); k = int(NZ * (rnd.random() ** 2.2 if patch_low and rnd.random() < 0.7 else rnd.random()))
    k = min(NZ - 1, k)
    if dist[i][k] < 3: continue
    uc, zc = (ub[i] + ub[i + 1]) / 2, (zb[k] + zb[k + 1]) / 2; ru, rz = rnd.uniform(0.16, 0.42), rnd.uniform(0.11, 0.3); got = 0
    for a in range(NU):
      for b in range(NZ):
        if not kept[a][b] or dist[a][b] < 2: continue
        cu, cz = (ub[a] + ub[a + 1]) / 2, (zb[b] + zb[b + 1]) / 2
        r2 = ((cu - uc) / ru) ** 2 + ((cz - zc) / rz) ** 2
        if r2 < 1.0 + 0.45 * _n(cu * 5.3, cz * 5.3, S + len(patches)): hole[a][b] = True; got += 1
    if got: patches.append((uc, zc, ru, rz))
  present = [[kept[i][k] and not hole[i][k] for k in range(NZ)] for i in range(NU)]
  # ---- cracks: walks over grid lines; an edge in `crack` separates the two cells either side of it
  crack = set()
  def walk(I, K, di, dk, n):
    for _ in range(n):
      if rnd.random() < 0.55: e = ('v', I, K if dk > 0 else K - 1); I2, K2 = I, K + dk   # along a u line (vertical step)
      else: e = ('h', I if di > 0 else I - 1, K); I2, K2 = I + di, K                       # along a z line (horizontal step)
      if not (0 < I2 < NU and 0 < K2 < NZ): return
      if e[0] == 'v':
        a, b = (e[1] - 1, e[2]), (e[1], e[2])
      else:
        a, b = (e[1], e[2] - 1), (e[1], e[2])
      if not (0 <= a[0] < NU and 0 <= b[0] < NU and 0 <= a[1] < NZ and 0 <= b[1] < NZ and present[a[0]][a[1]] and present[b[0]][b[1]]): return
      crack.add(e); I, K = I2, K2
      if rnd.random() < 0.12: di = -di          # cracks wander
  def nearest(u, z):
    I = min(range(1, NU), key=lambda i: abs(ub[i] - u)) if NU > 1 else 0; K = min(range(1, NZ), key=lambda k: abs(zb[k] - z)) if NZ > 1 else 0; return I, K
  for cn in corners:                                             # from the corners of openings and panels, running away diagonally
    u, z, su, sz = cn[:4]
    if rnd.random() < (cn[4] if len(cn) > 4 else 0.75) and NU > 2 and NZ > 2:
      I, K = nearest(u + su * cell * 0.6, z + sz * cell * 0.6); walk(I, K, su, sz, rnd.randint(3, 9))
  for _ in range(int(area * crack_density + rnd.random())):      # free shrinkage cracks, mostly running up and down
    if NU < 3 or NZ < 3: break
    I, K = rnd.randint(1, NU - 1), rnd.randint(1, NZ - 1); walk(I, K, rnd.choice((-1, 1)), rnd.choice((-1, 1)), rnd.randint(3, 8))
  # ---- vertices: corner instances at each grid point, joined across every uncracked edge between present cells
  def cells_at(I, K): return [(a, b) for a, b in ((I - 1, K - 1), (I, K - 1), (I - 1, K), (I, K)) if 0 <= a < NU and 0 <= b < NZ and present[a][b]]
  def joined(c1, c2, I, K):
    (a1, b1), (a2, b2) = c1, c2
    if a1 != a2 and b1 == b2: e = ('v', I, b1)                   # left/right neighbours share the u line I
    elif b1 != b2 and a1 == a2: e = ('h', a1, K)                 # below/above neighbours share the z line K
    else: return False
    return e not in crack
  if stain and bm.verts.layers.float_color.get('tint') is None: bm.verts.layers.float_color.new('tint')   # (a new layer invalidates vertex handles: make it before any vertex)
  ao = bm.verts.layers.float.get('ao') or bm.verts.layers.float.new('ao'); FRONT = []
  VF, VB = {}, {}                                                  # (I, K, cell) -> front / back vertex
  def touches(I, K, grid):
    return any(0 <= a < NU and 0 <= b < NZ and grid(a, b) for a, b in ((I - 1, K - 1), (I, K - 1), (I - 1, K), (I, K)))
  for I in range(NU + 1):
    for K in range(NZ + 1):
      cs = cells_at(I, K)
      if not cs: continue
      par = {c: c for c in cs}
      def fd(c):
        while par[c] != c: c = par[c]
        return c
      for x in cs:
        for y in cs:
          if x < y and joined(x, y, I, K): par[fd(x)] = fd(y)
      groups = {}
      for c in cs: groups.setdefault(fd(c), []).append(c)
      u, z = ub[I], zb[K]
      void = touches(I, K, lambda a, b: not kept[a][b]) or I in (0, NU) or K in (0, NZ)
      rim = touches(I, K, lambda a, b: hole[a][b])
      edge = touches(I, K, lambda a, b: not kept[a][b])           # beside a timber or an opening (not the wall's own end)
      ju = 0.0 if (void or round(u, 5) in ulock) else cell * 0.28 * _n(u * 7.7, z * 7.7, S + 1.3)
      jz = 0.0 if (void or round(z, 5) in zlock) else cell * 0.28 * _n(u * 7.7, z * 7.7, S + 8.9)
      if rim and not void: ju *= 1.25; jz *= 1.25                # ragged rims
      dv_ = min(dist[i_][k_] for i_, k_ in cs) if cs else 0   # cells from the panel edge: daub is laid fuller in the panel, pulled back at the timbers
      lump = 0.012 + 0.008 * _n(u * 1.3, z * 1.3, S + 4.4) + 0.0045 * _n(u * 4.9, z * 4.9, S + 2.2) - 0.007 * min(1.0, dv_ / 3.0)
      dfront = DC - 0.004 - min(0.026, max(0.0, lump)) - (0.009 if rim else 0.0) - (0.007 if edge else 0.0)   # rounded back into the timber
      if edge:   # shrinkage: the daub has pulled away from the timber, a dark gap of a few mm round every panel
        ks = [(a, b) for a, b in ((I - 1, K - 1), (I, K - 1), (I - 1, K), (I, K)) if 0 <= a < NU and 0 <= b < NZ and kept[a][b]]
        if ks:
          cu = sum((ub[a] + ub[a + 1]) / 2 for a, b in ks) / len(ks) - u; cz = sum((zb[b] + zb[b + 1]) / 2 for a, b in ks) / len(ks) - z
          L_ = math.hypot(cu, cz) or 1.0; g_ = shrink * (0.6 + 0.8 * max(0.0, 0.5 + _n(u * 6.3, z * 6.3, S + 3.7)))
          ju += cu / L_ * g_; jz += cz / L_ * g_
      clamp = False   # (the sloping edge is cut by planes after the faces are made, below)
      if clamp: dfront = DC - 0.004 - 0.007 - min(0.026, max(0.0, 0.012 + 0.008 * _n(u * 1.3, top(u) * 1.3, S + 4.4)))   # tucked under the sloping edge
      for g in groups.values():
        uu, zz = u + ju, z + jz; split = len(g) < len(cs)
        if clamp: uu, zz = u, top(u)   # every row above the line lands on the same point: the cell closes to a triangle (welded below)
        if split:                                                 # a crack passes this point: pull this side back from it
          cu = sum((ub[a] + ub[a + 1]) / 2 for a, b in g) / len(g) - u; cz = sum((zb[b] + zb[b + 1]) / 2 for a, b in g) / len(g) - z
          L = math.hypot(cu, cz) or 1.0; gap = (0.0035 + 0.002 * (1 + _n(u * 9.1, z * 9.1, S + 6.6))) if stain else (0.0022 + 0.0012 * (1 + _n(u * 9.1, z * 9.1, S + 6.6)))
          if not clamp: uu += cu / L * gap; zz += cz / L * gap
        if clamp: split = False   # cells meeting only at a corner on the line are not a crack
        vf = bm.verts.new(Pw(uu, dfront - ((0.004 if stain else 0.002) if split else 0.0), zz)); vf[ao] = (0.4 if split else 0.65) if (stain and (split or rim)) else 0.82 if (split or rim) else 1.0
        if stain: FRONT.append((vf, uu, zz, split))
        vb = bm.verts.new(Pw(uu, 0.0, zz)); vb[ao] = 0.3
        for c in g: VF[(I, K, c)] = vf; VB[(I, K, c)] = vb
  out_w = (Vector(Pw(0.0, 1.0, 0.0)) - Vector(Pw(0.0, 0.0, 0.0))).normalized()
  faces = []
  ax = 1 if abs(out_w.x) > abs(out_w.y) else 0                       # texture u runs along the wall: y on x-facing walls
  def F(vs, want):
    f = bm.faces.new(vs); f.material_index = mi; f.normal_update()
    if f.normal.dot(want) < 0: f.normal_flip()
    faces.append(f)
    if uv is not None:
      for l in f.loops: co = l.vert.co; l[uv].uv = (co[ax] / tile, co.z / tile)
    return f
  for i in range(NU):
    for k in range(NZ):
      if not present[i][k]: continue
      c = (i, k); vs = (VF[(i, k, c)], VF[(i + 1, k, c)], VF[(i + 1, k + 1, c)], VF[(i, k + 1, c)])
      F(vs, out_w).smooth = True; F(tuple(VB[(q[0], q[1], c)] for q in ((i, k + 1), (i + 1, k + 1), (i + 1, k), (i, k))), -out_w)   # front, back
      cen = Vector(Pw((ub[i] + ub[i + 1]) / 2, DC * 0.5, (zb[k] + zb[k + 1]) / 2))
      for (pa, pb, nb, e) in (((i, k), (i + 1, k), (i, k - 1), ('h', i, k)), ((i + 1, k), (i + 1, k + 1), (i + 1, k), ('v', i + 1, k)),
                              ((i + 1, k + 1), (i, k + 1), (i, k + 1), ('h', i, k + 1)), ((i, k + 1), (i, k), (i - 1, k), ('v', i, k))):
        nbp = 0 <= nb[0] < NU and 0 <= nb[1] < NZ and present[nb[0]][nb[1]]
        if nbp and e not in crack: continue
        a, b = VF[(pa[0], pa[1], c)], VF[(pb[0], pb[1], c)]; a2, b2 = VB[(pa[0], pa[1], c)], VB[(pb[0], pb[1], c)]
        mid = (a.co + b.co) / 2
        try: F((a, b, b2, a2), (mid - cen).normalized())
        except ValueError: pass   # a one-edge crack closes at both tips: its two walls would be one face
  if stain: _stain(bm, FRONT, crack, ub, zb, patches, S, ao)
  if top is not None:   # sloping upper edge (a gable under its rafters): cut the coat with the plane of each rafter line
    # and close every cut with a flat cap. (Pulling cell corners down onto the line left zero-thickness faces where a
    # crack met the line: non-manifold edges on some seeds.) top is read as two straight lines, one from each end of the
    # run; where both cut the same piece the coat is first split at the apex, and the caps of the two slopes meet on a
    # front-to-back edge there.
    import bmesh as _bmesh
    new_ = [f for f in faces if f.is_valid]
    PL = []
    for ua_, ub_ in ((U0, U0 + 0.25), (U1, U1 - 0.25)):
      A = Vector(Pw(ua_, 0.0, top(ua_))); B = Vector(Pw(ub_, 0.0, top(ub_))); C = Vector(Pw(ua_, 1.0, top(ua_)))
      nn = (B - A).cross(C - A).normalized()
      if nn.dot(Vector(Pw(ua_, 0.0, top(ua_) + 1.0)) - A) < 0: nn = -nn
      PL.append((A, nn))
    def geom():
      nonlocal new_
      new_ = [f for f in bm.faces if f not in old_faces]; fs = new_
      return list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
    outside = [any((v.co - A).dot(nn) > 1e-6 for f in new_ for v in f.verts) for A, nn in PL]
    both = all(outside)
    if both:   # the apex: where the two rafter lines meet (u from slopes), split the coat with the vertical plane there
      s0 = (top(U0 + 0.25) - top(U0)) / 0.25; s1 = (top(U1 - 0.25) - top(U1)) / -0.25
      if abs(s0 - s1) > 1e-6:
        ux = (top(U1) - top(U0) + s0 * U0 - s1 * U1) / (s0 - s1)
        Ax = Vector(Pw(ux, 0.0, 0.0)); nx = (Vector(Pw(ux + 1.0, 0.0, 0.0)) - Ax).normalized()
        _bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=Ax, plane_no=nx, dist=1e-6)
    for (A, nn), o_ in zip(PL, outside):
      if o_: _bmesh.ops.bisect_plane(bm, geom=geom(), plane_co=A, plane_no=nn, clear_outer=True, dist=1e-6)
    geom()
    on = lambda v, A, nn: abs((v.co - A).dot(nn)) < 2e-5
    open_ = {e for f in new_ for e in f.edges if len(e.link_faces) == 1}
    extra = []
    if both:   # tie the two cuts together across the coat's depth at the apex
      ap = sorted({v for e in open_ for v in e.verts if on(v, *PL[0]) and on(v, *PL[1])}, key=lambda v: (v.co - PL[0][0]).dot(PL[0][1].cross(PL[1][1])))
      for a, b in zip(ap[0::2], ap[1::2]):
        if not any(b in e.verts for e in a.link_edges): extra.append(bm.edges.new((a, b)))
    hf_ = []
    for A, nn in PL:
      es = [e for e in list(open_) + extra if e.is_valid and on(e.verts[0], A, nn) and on(e.verts[1], A, nn)]
      if es: hf_ += _bmesh.ops.holes_fill(bm, edges=es, sides=0)["faces"]
    for f in hf_:
      f.material_index = mi
      if uv is not None:
        for l in f.loops: co = l.vert.co; l[uv].uv = (co[ax] / tile + co.z / tile * 0.3, co.z / tile + 0.37)
    new_ = [f for f in new_ if f.is_valid] + hf_
    _bmesh.ops.recalc_face_normals(bm, faces=new_)
    # a crack that opens at the coat's foot can leave one wall face standing alone across the gap (a fin): open on its
    # two short sides, the third face on its long ones. Drop such fins.
    fin_ = [f for f in bm.faces if f not in old_faces and any(len(e.link_faces) == 1 for e in f.edges) and any(len(e.link_faces) > 2 for e in f.edges)
            and all(len(e.link_faces) != 2 for e in f.edges)]
    if fin_:
      _bmesh.ops.delete(bm, geom=fin_, context='FACES_ONLY')
      lo_ = [e for e in bm.edges if not e.link_faces]
      if lo_: _bmesh.ops.delete(bm, geom=lo_, context='EDGES')
    lo_ = [e for e in bm.edges if not e.link_faces]
    if lo_: _bmesh.ops.delete(bm, geom=lo_, context='EDGES')
  # ---- wattle in the patches: stakes every ~0.3 m, rods woven in and out between them
  nrod = 0
  if wattle is not None and patches:
    bm2, uv2, mi2 = wattle; rw, rs = 0.0068, 0.0092; mid = DC * 0.5; A = rs + rw + 0.0005; sp = 0.3; s0 = U0 + rnd.uniform(0, sp)
    import bisect as _bs
    def hole_at(u, z):
      i = _bs.bisect_right(ub, u) - 1; k = _bs.bisect_right(zb, z) - 1
      return 0 <= i < NU and 0 <= k < NZ and hole[i][k]
    m_ = 0.045
    def ok(u, z): return all(hole_at(u + du, z + dz) for du, dz in ((0, 0), (m_, 0), (-m_, 0), (0, m_), (0, -m_), (m_ * 0.7, m_ * 0.7), (-m_ * 0.7, m_ * 0.7), (m_ * 0.7, -m_ * 0.7), (-m_ * 0.7, -m_ * 0.7)))
    def spans(fix, lo, hi, along_u):
      out = []; cur = None; n = int((hi - lo) / 0.01) + 1
      for t in range(n + 1):
        x = lo + (hi - lo) * t / n; g = ok(x, fix) if along_u else ok(fix, x)
        if g and cur is None: cur = [x, x]
        elif g: cur[1] = x
        elif cur is not None: out.append(cur); cur = None
      if cur is not None: out.append(cur)
      return [(a, b) for a, b in out if b - a > 0.06]
    spans_u = lambda z: spans(z, U0, U1, True)
    spans_z = lambda u: spans(u, Z0, Z1, False)
    zs_ = [z for z in [Z0 + 0.02 + (2 * rw + 0.0035) * j for j in range(int((Z1 - Z0) / (2 * rw + 0.0035)) + 1)]]
    for j, z in enumerate(zs_):
      for a, b in spans_u(z):
        ph = 1 if (j // 1) % 2 == 0 else -1; n = max(2, int((b - a) / 0.05)); pts = []
        for t in range(n + 1):
          u = a + (b - a) * t / n; pts.append(Vector(Pw(u, mid + ph * A * math.cos(math.pi * (u - s0) / sp), z + 0.002 * _n(u * 3, z, S))))
        craft.rod(bm2, uv2, pts, rw * rnd.uniform(0.85, 1.12), mi2, ring=5, seed=seed + j); nrod += 1
    u = s0
    while u < U1:
      for a, b in spans_z(u):
        craft.rod(bm2, uv2, [Vector(Pw(u, mid, a)), Vector(Pw(u + 0.004, mid, (a + b) / 2)), Vector(Pw(u, mid, b))], rs, mi2, ring=6, seed=seed + 77); nrod += 1
      u += sp
  return {'cells': sum(map(sum, present)), 'patches': len(patches), 'cracks': len(crack), 'rods': nrod, 'faces': len(faces)}


def _stain(bm, FRONT, crack, ub, zb, patches, S, ao):
  """Colour that carries a daub wall at a distance (stain=True): a damp halo round each crack, a streak run down by rain
  from every crack and from the foot of every fallen patch, and slow variation in the clay (re-daubed and limewashed
  at different times). Writes 'tint' (rgb multiplier) on the front vertices and darkens 'ao' near cracks."""
  tl = bm.verts.layers.float_color['tint']
  src = []   # (u, z, strength, width): where water leaves the coat
  for e in crack:
    if e[0] == 'v': u, z = ub[e[1]], (zb[e[2]] + zb[e[2] + 1]) / 2
    else: u, z = (ub[e[1]] + ub[e[1] + 1]) / 2, zb[e[2]]
    src.append((u, z, 0.6, 0.04))
  for uc, zc, ru, rz in patches:   # the foot of a fallen patch: grit and clay washed out of it
    for t in (-0.6, -0.2, 0.2, 0.6): src.append((uc + ru * t, zc - rz * 0.9, 0.8, 0.06))
  src.sort(key=lambda q: q[0]); import bisect as _bs; us_ = [q[0] for q in src]
  cu = [(ub[e[1]] if e[0] == 'v' else (ub[e[1]] + ub[e[1] + 1]) / 2, (zb[e[2]] + zb[e[2] + 1]) / 2 if e[0] == 'v' else zb[e[2]]) for e in crack]
  cu.sort(); cus = [q[0] for q in cu]
  for v, u, z, split in FRONT:
    st = 0.0
    for q in src[_bs.bisect_left(us_, u - 0.2):_bs.bisect_right(us_, u + 0.2)]:
      dz = q[1] - z
      if dz < -0.01: continue
      w = q[3] * (1.0 + 0.6 * max(0.0, dz)) * (0.8 + 0.4 * (0.5 + 0.5 * _n(q[0] * 13.0, z * 2.0, S + 21)))   # streaks widen and wander as they run
      du = u - q[0] - 0.02 * _n(z * 3.1, q[0], S + 22)
      st = max(st, q[2] * math.exp(-max(0.0, dz) / (0.45 + 0.35 * (0.5 + 0.5 * _n(q[0] * 7.0, 0.0, S + 23)))) * math.exp(-(du / w) ** 2))
    halo = 0.0
    for a, b in cu[_bs.bisect_left(cus, u - 0.07):_bs.bisect_right(cus, u + 0.07)]:
      halo = max(halo, math.exp(-((u - a) ** 2 + (z - b) ** 2) / (0.06 ** 2)))
    if not split: v[ao] = min(v[ao], 1.0 - 0.3 * halo)
    t1 = 0.11 * _n(u * 0.85, z * 0.85, S + 11) + 0.045 * _n(u * 3.2, z * 3.2, S + 12)   # lighter limewashed and darker bare-clay areas
    h_ = 0.07 * _n(u * 0.6, z * 0.6, S + 13)                                         # warmer ochre and cooler grey clay
    r, g, b = (1 + t1 * 1.1) * (1 + h_), 1 + t1, (1 + t1 * 0.85) * (1 - h_)
    k = 1.0 - 0.46 * st
    v[tl] = (max(0.05, r * k * (1 + 0.04 * st)), max(0.05, g * k), max(0.05, b * k * (1 - 0.1 * st)), 1.0)   # damp clay goes darker and browner
