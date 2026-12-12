# Highward walk-through and door-swing test (Blender, CPU): every door, gate, hatch and lid on a Highward build is
# checked as a person would use it, on the crafted glb with its opening panels as their own nodes.
#   python walk.py -- RAW.glb ITEM.json OUT.json          (reads RAW.movers.json and RAW.use.json beside the glb)
# Openings: panels that sit edge to edge when shut (a bi-parting pair, two gate leaves) make one opening. Its plane and
# extent come from the shut panels themselves (normal = the panels' thinnest direction), so nothing is typed twice.
#   swing   - every panel is moved from rest to its other end, all panels of the opening together, in steps that move
#             no point more than SWING_MM (15 mm); at every step no panel may touch any other solid or another panel
#   shut    - with the panels shut a person squeezing sideways (a ball of ENC_RAD, 0.1 m) swept through the opening
#             at every 25 mm of it finds no way through
#   open    - with the panels open a body fits through, swept the whole depth (DEPTH each side): a door or gate takes a
#             0.8 x 1.95 m person (wheelchair width), a hatch a 0.45 x 0.5 m climber, a lid under 0.4 m a 0.1 m hand
# Places (fit.walk in the spec): {"enclosed": "stand"} - a cabin: with the doors shut a walker from outside can't get in
# (ENC_RAD), with them open a 0.25 m walker reaches >= 60 % of the free floor inside, >= 50 % of it with 1.9 m headroom.
# {"barrier": "walk"} - a deck at the height of that use point: a walker from it (support under every step, standing or
# ducking to 0.95 m under a lone top rail) never stands next to a drop beyond the doors (or anywhere, for a hatch) with
# them shut, and reaches every board point with them open ("edges": "all" - a deck guarded all round: no drop anywhere). {"openings": N}: the build has at least N openings, and every
# openable feature it declares has a panel that moves (a gate drawn as two posts, a locker with no lid, fail).
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, ITEM, OUT = A[0], A[1], A[2]
BASE = IN[:-len('.glb')]
MOV = json.load(open(BASE + '.movers.json')) if os.path.exists(BASE + '.movers.json') else []
MOV = [m for m in MOV if m.get('kind') == 'door']
USEP = json.load(open(BASE + '.use.json')) if os.path.exists(BASE + '.use.json') else []
FIT = json.load(open(ITEM))['fit']; WALK = FIT.get('walk', {})
SWING_MM = float(os.environ.get('SWING_MM', '15')); ENC = float(os.environ.get('ENC_RAD', '0.1'))
DEPTH = float(os.environ.get('WALK_DEPTH', '0.5')); CELL = 0.025; STEP = 0.1
TOL = float(os.environ.get('WALK_TOL', '0.004'))   # the baked glb moves vertices by a few mm: a roller resting on its rail, a lid on its seat
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
dg = bpy.context.evaluated_depsgraph_get()
def geo(o):
  e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
  v = [M @ x.co for x in me.vertices]; f = [list(p.vertices) for p in me.polygons]; e.to_mesh_clear(); return v, f
def join(parts):
  vs, fs = [], []
  for v, f in parts: b = len(vs); vs += v; fs += [[b + i for i in q] for q in f]
  return vs, fs
def tree(vf): return BVHTree.FromPolygons(vf[0], vf[1], epsilon=0.0) if vf[1] else None
def _plane(vf, i):
  p = [vf[0][k] for k in vf[1][i]]; c = sum(p, Vector()) / len(p)
  n = (p[1] - p[0]).cross(p[2] - p[0]) if len(p) > 2 else Vector((0, 0, 1)); return p, c, (n.normalized() if n.length > 1e-12 else n)
def cuts(ga, gb, pairs):
  """overlapping face pairs that really cut into each other: each face crosses the other's plane by more than TOL on
  both sides (a grazing contact - roller on rail, lid on rim - stays within TOL of the other face)"""
  out = []
  for ia, ib in pairs:
    pa, ca, na = _plane(ga, ia); pb, cb, nb = _plane(gb, ib)
    da = [(x - cb).dot(nb) for x in pa]; db = [(x - ca).dot(na) for x in pb]
    if min(-min(da), max(da), -min(db), max(db)) > TOL: out.append((ia, ib))
  return out
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
node = {m['node']: m for m in MOV}
static = join([geo(o) for o in meshes if o.name not in node])
LEAF = {m['name']: geo(next(o for o in meshes if o.name == m['node'])) for m in MOV}
allv = np.array([list(v) for v in static[0]] + [list(v) for m in LEAF.values() for v in m[0]])
lo, hi = allv.min(0), allv.max(0); size = np.maximum(hi - lo, 1e-6)
B_static = tree(static)
def pose(m, s):
  if m.get('slide'): return Matrix.Translation(Vector(m['slide']) * s)
  p = Vector(m['pivot']); return Matrix.Translation(p) @ Matrix.Rotation(math.radians(m['open_deg']) * s, 4, Vector(m['axis'])) @ Matrix.Translation(-p)
def s_shut(m): return 1.0 if m.get('rest') == 'open' else 0.0
def s_open(m): return 0.0 if m.get('rest') == 'open' else 1.0
def leaf_at(m, s): v, f = LEAF[m['name']]; M = pose(m, s); return [M @ x for x in v], f
def reach(m, v):   # farthest any point of the panel moves over its whole travel (arc for a swing)
  if m.get('slide'): return Vector(m['slide']).length
  p, a = Vector(m['pivot']), Vector(m['axis']).normalized()
  r = max(((x - p) - a * (x - p).dot(a)).length for x in v); return r * abs(math.radians(m['open_deg']))
rep = {'file': IN, 'panels': len(MOV), 'openings': [], 'swing_mm': SWING_MM, 'enc_rad': ENC}
gates = {}
# ---- openings: panels whose shut bounding boxes come within 5 cm of each other
shutv = {m['name']: leaf_at(m, s_shut(m))[0] for m in MOV}
def bb(v): a = np.array([list(x) for x in v]); return a.min(0), a.max(0)
grp = {m['name']: m['name'] for m in MOV}
def root(n):
  while grp[n] != n: n = grp[n]
  return n
for i, a in enumerate(MOV):
  for b in MOV[i + 1:]:
    (a0, a1), (b0, b1) = bb(shutv[a['name']]), bb(shutv[b['name']])
    if (np.maximum(0, np.maximum(a0 - b1, b0 - a1)) <= 0.05).all(): grp[root(b['name'])] = root(a['name'])
OPEN = {}
for m in MOV: OPEN.setdefault(root(m['name']), []).append(m)
def frame(ms):
  pts = np.array([list(x) for m in ms for x in shutv[m['name']]]); c = pts.mean(0)
  w, V = np.linalg.eigh(np.cov((pts - c).T)); n = Vector(V[:, 0]).normalized()
  if abs(n.z) > 0.7: n = Vector((0, 0, 1)); w2, V2 = np.linalg.eigh(np.cov((pts[:, :2] - c[:2]).T)); u = Vector((V2[0, 1], V2[1, 1], 0)).normalized(); v = n.cross(u)
  else: n = Vector((n.x, n.y, 0)).normalized(); u = Vector((0, 0, 1)).cross(n).normalized(); v = Vector((0, 0, 1))
  P = pts - c; U, Vv, N = P @ np.array(u), P @ np.array(v), P @ np.array(n)
  return Vector(c) + n * float(N.mean()), n, u, v, (float(U.min()), float(U.max())), (float(Vv.min()), float(Vv.max()))
def sweep(B, o, n, us, vs, r, depth):
  """pass map: True where a ball of radius r swept along n from -depth to +depth through o + u*U + v*V touches nothing"""
  ok = np.ones((len(vs), len(us)), bool); k = max(2, int(2 * depth / max(r, 0.02)) + 1)
  for j, (vv, vd) in enumerate(vs):
    for i, (uu, ud) in enumerate(us):
      p0 = o + uu * ud + vv * vd
      for q in range(k + 1):
        p = p0 + n * (-depth + 2 * depth * q / k)
        if any(b.find_nearest(p, r)[0] is not None for b in B if b): ok[j, i] = False; break
  return ok
def fits(ok, nw, nh):   # a nw x nh block of passing cells anywhere in the map (either way round)
  if nw <= 0 or nh <= 0: return True
  S = np.zeros((ok.shape[0] + 1, ok.shape[1] + 1)); S[1:, 1:] = ok.cumsum(0).cumsum(1)
  for a, b in ((nh, nw), (nw, nh)):
    if a > ok.shape[0] or b > ok.shape[1]: continue
    T = S[a:, b:] - S[:-a, b:] - S[a:, :-b] + S[:-a, :-b]
    if (T >= a * b).any(): return True
  return False
for key, ms in OPEN.items():
  o, n, u, v, (u0, u1), (v0, v1) = frame(ms); horiz = abs(n.z) < 0.7
  rec = {'panels': [m['name'] for m in ms], 'normal': [round(x, 3) for x in n], 'span_m': [round(u1 - u0, 3), round(v1 - v0, 3)]}
  # swing: all panels of the opening move together; each against every solid and every other panel
  oth = [m for m in MOV if m not in ms]; G_oth = join([leaf_at(m, s_shut(m)) for m in oth]); B_oth = tree(G_oth) if oth else None
  nst = max(10, int(math.ceil(max(reach(m, LEAF[m['name']][0]) for m in ms) / (SWING_MM / 1000.0)))); clash = []
  for k in range(nst + 1):
    t = k / nst; lv = {m['name']: leaf_at(m, s_shut(m) + (s_open(m) - s_shut(m)) * t) for m in ms}; T = {nm: tree(g) for nm, g in lv.items()}
    for nm, Tl in T.items():
      if Tl is None: continue
      hits = len(cuts(lv[nm], static, Tl.overlap(B_static))) + (len(cuts(lv[nm], G_oth, Tl.overlap(B_oth))) if B_oth else 0) + sum(len(cuts(lv[nm], lv[n2], Tl.overlap(T2))) for n2, T2 in T.items() if n2 > nm and T2)
      if hits: clash.append((nm, round(t, 3), hits))
      if hits and os.environ.get('WALK_DEBUG') and len(clash) == 1:
        pr = cuts(lv[nm], static, Tl.overlap(B_static))[:1]
        if pr: print('CLASH', nm, t, 'static poly at', [round(x, 3) for x in sum((static[0][i] for i in static[1][pr[0][1]]), Vector()) / len(static[1][pr[0][1]])], 'leaf poly at', [round(x, 3) for x in sum((lv[nm][0][i] for i in lv[nm][1][pr[0][0]]), Vector()) / len(lv[nm][1][pr[0][0]])])
  rec['swing'] = {'frames': nst + 1, 'clashes': len(clash), 'first': clash[:3]}
  # shut: the opening is closed to a person squeezing through
  B_shut = [B_static, B_oth, tree(join([leaf_at(m, s_shut(m)) for m in ms]))]
  us = [(u, x) for x in np.arange(u0, u1 + 1e-6, CELL)]; vs_ = [(v, x) for x in np.arange(v0, v1 + 1e-6, CELL)]
  ok_s = sweep(B_shut, o, n, us, vs_, ENC, max(DEPTH, 0.3)); rec['shut'] = {'leak_cells': int(ok_s.sum()), 'cells': int(ok_s.size)}
  if ok_s.any():
    j, i = [int(x[0]) for x in np.nonzero(ok_s)]; p = o + u * us[i][1] + v * vs_[j][1]; rec['shut']['first_leak'] = [round(x, 3) for x in p]
  # open: a body fits through, swept the whole depth; open panels (and every other panel, shut) are solids too
  if horiz: bw, bh, kind = 0.8, 1.95, 'person'; vtop = max(v1, v0 + bh + 0.05)
  elif min(u1 - u0, v1 - v0) >= 0.4: bw, bh, kind = 0.45, 0.5, 'climber'; vtop = v1
  else: bw, bh, kind = 0.1, 0.1, 'hand'; vtop = v1
  B_open = [B_static, B_oth, tree(join([leaf_at(m, s_open(m)) for m in ms]))]
  dep = DEPTH if kind != 'hand' else 0.2
  vs_o = [(v, x) for x in np.arange(v0, vtop + 1e-6, CELL)]
  ok_o = sweep(B_open, o, n, us, vs_o, 0.02, dep)
  nw, nh = int(math.ceil((bw - 0.04) / CELL)) + 1, int(math.ceil((bh - 0.04) / CELL)) + 1
  if os.environ.get('WALK_DEBUG'):
    print('MAP', rec['panels'], 'u', [round(x, 2) for x in u], round(u0, 2), round(u1, 2), 'v', [round(x, 2) for x in v], round(v0, 2), round(vtop, 2), 'o', [round(x, 2) for x in o])
    for row in ok_o[::-2]: print('  ' + ''.join('.' if c_ else '#' for c_ in row[::2]))
  rec['open'] = {'body': kind, 'body_m': [bw, bh], 'clear_cells': int(ok_o.sum()), 'cells': int(ok_o.size), 'fits': bool(fits(ok_o, nw, nh))}
  if horiz:   # a person stands upright: the body block must sit on the bottom row (no stepping over a sill > 5 cm)
    rec['open']['fits'] = bool(fits(ok_o[:nh + 2], nw, nh)) if ok_o.shape[0] >= nh else False
  rec['ok'] = rec['swing']['clashes'] == 0 and rec['shut']['leak_cells'] == 0 and rec['open']['fits']
  rep['openings'].append(rec); gates['opening ' + '+'.join(rec['panels'])] = rec['ok']
# ---- every door the spec counts is there, and every openable feature has a panel that moves
need = int(WALK.get('openings', 0)); rep['openings_found'] = len(OPEN); gates['openings'] = len(OPEN) >= need
FJ = BASE + '.features.json'; FEATS = json.load(open(FJ)) if os.path.exists(FJ) else []
lone = []
for f in FEATS:
  if f.get('kind') != 'openable': continue
  p = np.array([lo[k] + f['frac'][k] * size[k] for k in range(3)]); best = 9.0
  for m in MOV:
    for s_ in (s_shut(m), s_open(m)):
      a0, a1 = bb(leaf_at(m, s_)[0]); best = min(best, float(np.linalg.norm(np.maximum(0, np.maximum(a0 - p, p - a1)))))
  if best > 0.3: lone.append(f['name'])
rep['openable_without_panel'] = lone; gates['openables_move'] = not lone
# ---- places
def use_pts(kind):
  return [Vector([lo[k] + u['frac'][k] * size[k] for k in range(3)]) for u in USEP if u['kind'] == kind]
def grid_free(Bs, z0, rad, xs, ys, top=1.66):
  F = np.ones((len(ys), len(xs)), bool); hs = [z0 + h for h in np.arange(max(0.25, rad + 0.06), top, 0.1)]   # body column; the lowest ball clears the floor
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      for h in hs:
        if any(b.find_nearest(Vector((x, y, h)), rad)[0] is not None for b in Bs if b): F[j, i] = False; break
  return F
def grid_support(Bs, z0, xs, ys):
  S = np.zeros((len(ys), len(xs)), bool)
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      for dx, dy in ((0, 0), (0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05)):
        if any(b.ray_cast(Vector((x + dx, y + dy, z0 + 0.2)), Vector((0, 0, -1)), 0.5)[0] is not None for b in Bs if b): S[j, i] = True; break
  return S
def flood(F, starts):
  R = np.zeros_like(F)
  for j, i in starts:
    if 0 <= j < F.shape[0] and 0 <= i < F.shape[1] and F[j, i]: R[j, i] = True
  while True:
    N = R.copy(); N[1:] |= R[:-1]; N[:-1] |= R[1:]; N[:, 1:] |= R[:, :-1]; N[:, :-1] |= R[:, 1:]; N &= F
    if (N == R).all(): return R
    R = N
def cell(p, xs, ys): return int(round((p.y - ys[0]) / STEP)), int(round((p.x - xs[0]) / STEP))
shut_all = tree(join([leaf_at(m, s_shut(m)) for m in MOV])) if MOV else None
open_all = tree(join([leaf_at(m, s_open(m)) for m in MOV])) if MOV else None
if WALK.get('enclosed'):
  st = use_pts(WALK['enclosed'])[0]; z0 = st.z
  xs = np.arange(lo[0] - 1.0, hi[0] + 1.0, STEP); ys = np.arange(lo[1] - 1.0, hi[1] + 1.0, STEP)
  INT = np.zeros((len(ys), len(xs)), bool); HEAD = np.zeros_like(INT); B_int = [B_static, shut_all]
  ray_max = float(max(size[0], size[1]) + 1.0)
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      up = [b.ray_cast(Vector((x, y, z0 + 0.1)), Vector((0, 0, 1)), 6.0) for b in B_int if b]; up = [h for h in up if h[0] is not None]
      if not up: continue
      if all(any(b.ray_cast(Vector((x, y, z0 + 1.0)), Vector((math.cos(a), math.sin(a), 0)), ray_max)[0] is not None for b in B_int if b) for a in [2 * math.pi * k / 8 for k in range(8)]):
        INT[j, i] = True; HEAD[j, i] = min(h[3] for h in up) >= 1.8
  outside = [(0, 0), (0, len(xs) - 1), (len(ys) - 1, 0), (len(ys) - 1, len(xs) - 1)]
  R_s = flood(grid_free([B_static, shut_all], z0, ENC, xs, ys) | grid_free([B_static, shut_all], z0, ENC, xs, ys, top=0.96), outside); leak = int((R_s & INT).sum())
  F_o = grid_free([B_static, open_all], z0, 0.25, xs, ys); R_o = flood(F_o, outside)
  share = float((R_o & INT).sum() / max(1, (F_o & INT).sum())); head = float((R_o & INT & HEAD).sum() / max(1, (R_o & INT).sum()))
  rep['enclosed'] = {'floor_z': round(z0, 3), 'interior_m2': round(float(INT.sum()) * STEP * STEP, 2), 'reached_shut': leak, 'entry_share': round(share, 3), 'headroom_1p8_share': round(head, 3)}
  gates['enclosed_shut'] = leak == 0 and INT.sum() > 0; gates['entry_open'] = share >= 0.6; gates['headroom'] = head >= 0.5
if WALK.get('barrier'):
  st = use_pts(WALK['barrier'])[0]; z0 = st.z
  xs = np.arange(lo[0] - 1.0, hi[0] + 1.0, STEP); ys = np.arange(lo[1] - 1.0, hi[1] + 1.0, STEP)
  SUP = grid_support([B_static, shut_all], z0, xs, ys)
  vert = [frame(ms)[:2] for ms in OPEN.values() if abs(frame(ms)[1].z) < 0.7]
  side0 = [float((st - o_).dot(n_)) for o_, n_ in vert]
  def beyond(x, y):
    if not vert or WALK.get('edges') == 'all': return True
    p = Vector((x, y, z0)); return any(float((p - o_).dot(n_)) * s0 < 0 for (o_, n_), s0 in zip(vert, side0))
  out = {}
  for tag, Bm in (('shut', shut_all), ('open', open_all)):
    F = grid_free([B_static, Bm], z0, ENC if tag == 'shut' else 0.25, xs, ys)
    if tag == 'shut': F |= grid_free([B_static, Bm], z0, ENC, xs, ys, top=0.96)   # or ducking under a lone top rail
    if tag == 'open': SUP_ = grid_support([B_static, Bm], z0, xs, ys)
    else: SUP_ = SUP
    sc_ = cell(st, xs, ys)
    if not (F & SUP_)[sc_]: out.setdefault('_blocked', []).append(tag)
    R = flood(F & SUP_, [cell(st, xs, ys)]); drop = F & ~SUP_
    N = np.zeros_like(R); N[1:] |= drop[:-1]; N[:-1] |= drop[1:]; N[:, 1:] |= drop[:, :-1]; N[:, :-1] |= drop[:, 1:]
    edge = R & N; eb = [(j, i) for j, i in zip(*np.nonzero(edge)) if beyond(xs[i], ys[j])]
    out[tag] = {'reached_m2': round(float(R.sum()) * STEP * STEP, 2), 'edge_cells_beyond_doors': len(eb), 'first_edge': [round(float(xs[eb[0][1]]), 2), round(float(ys[eb[0][0]]), 2)] if eb else None}
    if tag == 'open':
      bp = [p for p in use_pts('board')]; got = []
      ry, rx = np.nonzero(R); C = np.stack([xs[rx], ys[ry]], 1) if len(rx) else np.zeros((0, 2))
      for p in bp: got.append(bool(len(C) and float(np.sqrt(((C - np.array([p.x, p.y])) ** 2).sum(1)).min()) <= 0.35))
      out[tag]['board_points_reached'] = '%d of %d' % (sum(got), len(got)); out[tag]['_ok'] = all(got)
  rep['barrier'] = {'deck_z': round(z0, 3), **{k: {a: b for a, b in v.items() if not a.startswith('_')} for k, v in out.items() if isinstance(v, dict)}}
  if out.get('_blocked'): rep['barrier']['start_blocked'] = out['_blocked']
  gates['barrier_shut'] = out['shut']['edge_cells_beyond_doors'] == 0 and 'shut' not in out.get('_blocked', []); gates['board_open'] = out['open']['_ok']
gates = {k: bool(v) for k, v in gates.items()}
rep['gates'] = gates; rep['verdict'] = 'PASS' if gates and all(gates.values()) else ('NONE' if not gates else 'FAIL')
json.dump(rep, open(OUT, 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('WALK', rep['verdict'], json.dumps(gates))
for r_ in rep['openings']: print('  OPENING', '+'.join(r_['panels']), 'ok' if r_['ok'] else 'FAIL', json.dumps({k: r_[k] for k in ('swing', 'shut', 'open')}))
for k in ('enclosed', 'barrier'):
  if k in rep: print('  ' + k.upper(), json.dumps(rep[k]))
