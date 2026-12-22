# Ground contact for things that stand on the ground (review 21 Dec, era I camp: windbreak brush hung 0.4 m up, hold-down
# stones floated at rail height, a fish-rack frame's feet floated, the stone fire pit rested on one point of a convex plug).
# Every viewer that stands a glb on its LOWEST point (the factory hall view, the game's resting placement) puts the ground
# there. So:
#   deep   : a part (glTF node) that rests at grade (its lowest point within REST 3 cm of z = 0) floats by the depth of the
#            glb's lowest point when that is more than DEEP (8 cm) below grade (stakes driven 30 cm in lifted the
#            windbreak's stones 0.3 m in the hall): FAIL. Planted racks with nothing resting at grade pass.
#   float  : every connected piece must be grounded (lowest point within TOUCH 3 cm of the glb's lowest point) or touch
#            (within ~2 cm) a piece that is, through any chain of touching pieces. Pieces left over hang in the air: FAIL
#            when one is bigger than SPECK (2 cm), else WARN.
#   point  : each grounded piece wider than 15 cm both ways must seat within SEAT_CAP (3 cm) by qa/settle.py (a convex
#            underside resting on one point): FAIL.
#   rim gap: a grounded piece wider than 40 cm both ways (hearth, litter bed, platform) whose outline stands > GAP (4 cm)
#            off the ground on more than half its length rests on its middle with a gap all round (the fire pit dish): FAIL.
# Used by world_rules.py (rule 'grounded', items and buildings). Standalone:
#   python3 grounded.py FILE.glb [OUT.json]       (bpy module or blender -b -P grounded.py -- FILE.glb [OUT.json])
import os, sys, json
import numpy as np
E = lambda k, d: float(os.environ.get(k, d))
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

def load_parts(path):
  """[(node name, V (n,3) world z-up, T (m,3))] from a glb (meshopt files decoded first)"""
  import bpy, glb_audit
  p = glb_audit.unpack_if_needed(path) or path
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=p)
  out = []
  for o in bpy.context.scene.objects:
    if o.type != 'MESH' or not len(o.data.vertices): continue
    if '_LOD' in o.name and not o.name.endswith('_LOD0'): continue   # judge the detailed level only
    M = np.array(o.matrix_world); V = np.array([v.co[:] for v in o.data.vertices], np.float64) @ M[:3, :3].T + M[:3, 3]
    o.data.calc_loop_triangles(); T = np.array([t.vertices[:] for t in o.data.loop_triangles], np.int64).reshape(-1, 3)
    out.append((o.name, V, T))
  return out

def components(V, T):
  """vertex labels of connected pieces (by shared vertices, and by position: glTF splits verts at UV seams)"""
  key = np.round(V / 1e-5).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
  par = np.arange(inv.max() + 1)
  def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
  for a, b, c in inv[T] if len(T) else []:
    ra, rb, rc = find(a), find(b), find(c)
    if ra != rb: par[rb] = ra
    rc = find(c); ra = find(a)
    if ra != rc: par[rc] = ra
  roots = np.array([find(i) for i in range(len(par))]); _, lab = np.unique(roots[inv], return_inverse=True)
  return lab.ravel()

def samples(V, T, step=0.012):
  """surface points: vertices + area-weighted points on large triangles (a stone on a big litter quad touches it)"""
  P = [V]
  if len(T):
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; ar = 0.5 * np.linalg.norm(np.cross(B - A, C - A), axis=1)
    n = np.minimum((ar / step ** 2).astype(int), 400); idx = np.repeat(np.arange(len(T)), n)
    if len(idx):
      g = np.random.default_rng(0); u, v = g.random(len(idx)), g.random(len(idx)); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
      P.append(A[idx] + (B[idx] - A[idx]) * u[:, None] + (C[idx] - A[idx]) * v[:, None])
    P.append((A + B + C) / 3)
  return np.concatenate(P)

def grade_of_scene():
  """a building whose origin is its floor declares where the street meets it (tw street_z_m, town clock tower 22 Dec:
  floor at 0, two steps down to the street at -0.34): that is its grade, not z = 0"""
  import bpy, json as _j
  for o in bpy.context.scene.objects:
    t = o.get('tw')
    try: t = _j.loads(t) if isinstance(t, str) else (dict(t) if t else {})
    except Exception: t = {}
    if t.get('street_z_m') is not None: return float(t['street_z_m'])
  return 0.0

def check(parts, grade=0.0):
  from settle import settle
  DEEP, REST, TOUCH, SPECK, VOX, CAP, GAP = E('GR_DEEP', '0.08'), E('GR_REST', '0.03'), E('GR_TOUCH', '0.03'), E('GR_SPECK', '0.02'), E('GR_VOX', '0.012'), E('GR_SEAT_CAP', '0.03'), E('GR_GAP', '0.04')
  issues, warns = [], []
  allV = np.concatenate([V for _, V, _ in parts]); zg = float(allV[:, 2].min())
  # deep
  if zg < grade - DEEP:
    rest = [(n, float(V[:, 2].min())) for n, V, _ in parts if abs(float(V[:, 2].min()) - grade) <= REST]
    for n, z in rest: issues.append('deep: %s rests at grade (lowest %.0f mm) but the glb reaches %.0f mm below grade: stood on its lowest point it floats %.0f mm' % (n, (z - grade) * 1000, (grade - zg) * 1000, (z - zg) * 1000))
  # pieces
  pieces = []   # (name, k, verts, sample points)
  for n, V, T in parts:
    lab = components(V, T)
    for k in range(lab.max() + 1 if len(lab) else 0):
      vm = lab == k; ids = np.nonzero(vm)[0]; remap = -np.ones(len(V), np.int64); remap[ids] = np.arange(len(ids))
      Tk = T[vm[T[:, 0]]] if len(T) else T; Vk = V[ids]
      pieces.append((n, k, Vk, samples(Vk, remap[Tk] if len(Tk) else Tk)))
  lo = np.array([p[2][:, 2].min() for p in pieces]); size = np.array([float(np.ptp(p[2], 0).max()) for p in pieces])
  grounded = lo <= zg + TOUCH
  # touching pieces: shared or neighbouring voxels (VOX 12 mm: touching within ~2 cm)
  tab = {}
  for i, (_, _, _, S) in enumerate(pieces):
    for key in set(map(tuple, np.floor(S / VOX).astype(np.int64))): tab.setdefault(key, set()).add(i)
  adj = [set() for _ in pieces]; offs = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1)]
  for key, s in tab.items():
    if len(s) > 1:
      for i in s: adj[i] |= s
    for o in offs:
      t = tab.get((key[0] + o[0], key[1] + o[1], key[2] + o[2]))
      if t and t is not s:
        for i in s: adj[i] |= t
  held = grounded.copy(); st = list(np.nonzero(grounded)[0])
  while st:
    i = st.pop()
    for j in adj[i]:
      if not held[j]: held[j] = True; st.append(j)
  loose = [i for i in range(len(pieces)) if not held[i]]
  for i in sorted(loose, key=lambda i: -size[i])[:12]:
    msg = 'float: %s piece %d (%.0f mm across) hangs %.0f mm above the ground touching nothing that reaches it' % (pieces[i][0], pieces[i][1], size[i] * 1000, (lo[i] - zg) * 1000)
    (issues if size[i] > SPECK else warns).append(msg)
  if len(loose) > 12: (issues if any(size[i] > SPECK for i in loose) else warns).append('float: %d loose pieces in all' % len(loose))
  # a part fixed into another held part (a yoke bow through its beam, cart batch4 21 Dec) that tips onto the ground at
  # its far end is carried at two ends, not balanced on a point: its centre of mass (xy) lies inside the hull of its
  # ground contact and its joint with the held part
  def hull(P):
    P = sorted(set(map(tuple, np.round(P, 4))))
    if len(P) < 3: return P
    def half(Q):
      h = []
      for q in Q:
        while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
        h.append(q)
      return h
    return half(P)[:-1] + half(P[::-1])[:-1]
  def spans(i, S):
    own = set(map(tuple, np.floor(S / VOX).astype(np.int64))); others = set()
    for j in adj[i]:
      if j != i and held[j]: others |= {k for k in map(tuple, np.floor(pieces[j][3] / VOX).astype(np.int64))}
    jt = np.array([np.array(k) * VOX for k in own if any((k[0] + o[0], k[1] + o[1], k[2] + o[2]) in others for o in offs)])
    gp = S[S[:, 2] <= zg + 0.01]
    if not len(jt) or not len(gp): return False
    H = hull(np.concatenate([gp[:, :2], jt[:, :2] + VOX / 2]))
    if len(H) < 3: return False
    c = S[:, :2].mean(0)
    return all((H[(k + 1) % len(H)][0] - H[k][0]) * (c[1] - H[k][1]) - (H[(k + 1) % len(H)][1] - H[k][1]) * (c[0] - H[k][0]) >= 0 for k in range(len(H)))
  # point rest + rim gap: each grounded piece wider than 15 cm both ways (posts, stakes, branches are held by the ground
  # they go into and are left out; so is the whole of a planted rack)
  for i in np.nonzero(grounded & (size > 0.15))[0]:
    V = pieces[i][3]; ext = np.ptp(V[:, :2], 0)
    ev = np.sort(np.linalg.eigvalsh(np.cov((V[:, :2] - V[:, :2].mean(0)).T)))
    if float(ext.min()) < 0.15 or float(np.ptp(V[:, 2])) > max(0.25, float(ext.min())) or ev[0] < 0.1 * ev[1]: continue   # posts, leant branches, a stick or log lying along the ground: judged where they touch, not as a seat   # long or tall pieces (leant branches) are held where they go in
    r = settle(V - [0, 0, zg - V[:, 2].min()], cap=CAP)
    if r['verdict'] == 'FAIL' and spans(i, V):
      warns.append('point: %s piece %d tips onto the ground at one end but is fixed to a held part at the other (centre of mass between): carried, not balanced' % (pieces[i][0], pieces[i][1]))
    elif r['verdict'] == 'FAIL': issues.append('point: %s piece %d %s' % (pieces[i][0], pieces[i][1], r['issues'][0]))
    if float(ext.min()) >= 0.4:   # a broad base (hearth, platform, litter bed): its outline must come down to the ground
      g = float(ext.max()) / 60; lo_ = V[:, :2].min(0); ij = ((V[:, :2] - lo_) / g).astype(int); nx, ny = ij.max(0) + 1
      und = np.full((nx + 2, ny + 2), np.inf); np.minimum.at(und, (ij[:, 0] + 1, ij[:, 1] + 1), V[:, 2] - zg); have = np.isfinite(und)
      edge = have & ~(np.roll(have, 1, 0) & np.roll(have, -1, 0) & np.roll(have, 1, 1) & np.roll(have, -1, 1))
      gap = float((und[edge] > GAP).mean()) if edge.any() else 0.0
      if gap > 0.5: issues.append('rim gap: %s piece %d: %.0f%% of its outline stands more than %.0f mm off the ground (a dish resting on its middle: a gap all round)' % (pieces[i][0], pieces[i][1], gap * 100, GAP * 1000))
  return {'verdict': 'FAIL' if issues else 'PASS', 'issues': issues, 'warnings': warns, 'ground_z': round(zg, 4), 'pieces': len(pieces),
          'grounded': int(grounded.sum()), 'loose': len(loose)}

if __name__ == '__main__':
  a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
  P_ = load_parts(a[0]); r = check(P_, grade_of_scene()); r['file'] = a[0]
  if len(a) > 1: json.dump(r, open(a[1], 'w'), indent=1)
  print('GROUNDED', r['verdict'], json.dumps({k: r[k] for k in ('ground_z', 'pieces', 'grounded', 'loose')}))
  for s in r['issues'][:20]: print('  FAIL', s)
  for s in r['warnings'][:5]: print('  warn', s)
