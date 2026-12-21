# Designed footwear for the wear pipeline (duet/shoes, 12 Dec). make.py imports this when an item's shell says
# "last": "designed" and the item carries a "shoe" recipe.
#
# Why: shoes cut from the body skin (convex hulls, then the real foot + toe hulls, pushed out 2 cm) followed every
# bump of the foot and read as a lumpy sock or a blob (owner 11 Dec, defect check 'shoes'). A real shoe is built on a
# LAST: a smooth, designed form a little larger than the foot, flat underneath, with a toe box drawn by the designer
# and a collar line cut on purpose. Then a sole unit is attached, seams are sewn, laces or toggles close it.
#
# How (per foot, in the foot's own frame: u from the heel back along the foot, v sideways (+ = outer side),
# w height above the floor):
#  1. measure the foot skin in slices along u (every SLICE m): convex section of the skin in that slice, grown by the
#     last's ease, with its bottom pushed flat to the floor;
#  2. add the DESIGNED section in each slice (rounded box of the planned width and height): the plan shape of the toe
#     box (round / almond / square, centred toward the big toe as real lasts are), the toe allowance past the toes,
#     a rounded heel, toe spring; the last is the convex hull of skin + design per slice, so it always holds the foot
#     and is never smaller than the design;
#  3. sample each section as NA polar radii round its own centre, smooth the radii along the foot and round the
#     section (never under the foot's own radii), loft the rings into one closed quad mesh, close the ends;
#  4. cut the collar on a designed curve (height above the ankle joint by angle round the ankle: back, sides under the
#     ankle bones, throat) with boundary points snapped onto the curve (a straight edge loop, no voxel stairs);
#  5. later steps in make.py (weights from the skin, push by the layer gap, thickness) run as for any garment; then
#     features(): seams as grooves with a slightly raised panel edge, and sole(): a separate designed sole unit
#     (outline from the shoe bottom + overhang, sidewall, bevel, heel), and trims(): laces through eyelets, toggles.
import math, json
import numpy as np
import bpy, bmesh
from mathutils import Vector

G = {}   # make.py globals (body, arm, bh, skin, sc, plain_mat, ...)
FRAMES = {}   # side -> frame dict (origin, axes, floor, ankle, length)

def _hull2(P):
  """convex hull of 2D points (monotone chain), CCW"""
  P = np.unique(np.round(P, 6), axis=0)
  if len(P) < 3: return P
  P = P[np.lexsort((P[:, 1], P[:, 0]))]
  def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in P[::-1]:
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return np.array(lo[:-1] + up[:-1])

def _polar(H, c, ang):
  """distance from c to the polygon H (convex, contains c) along each angle"""
  out = np.zeros(len(ang)); n = len(H)
  for k, a in enumerate(ang):
    d = np.array([math.cos(a), math.sin(a)]); best = 0.0
    for i in range(n):
      p, q = H[i], H[(i + 1) % n]; e = q - p
      M = np.array([[d[0], -e[0]], [d[1], -e[1]]]); det = np.linalg.det(M)
      if abs(det) < 1e-12: continue
      t, s = np.linalg.solve(M, p - c)
      if t > 0 and -1e-6 <= s <= 1 + 1e-6: best = max(best, t)
    out[k] = best
  return out

def _gauss1(x, s, wrap=False):
  if s <= 0: return x
  r = int(math.ceil(3 * s)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum()
  if wrap: xp = np.concatenate([x[-r:], x, x[:r]], axis=0)
  else: xp = np.concatenate([np.repeat(x[:1], r, 0), x, np.repeat(x[-1:], r, 0)], axis=0)
  out = np.zeros_like(x, dtype=float)
  for i, kk in enumerate(k): out = out + kk * xp[i:i + len(x)]
  return out

def _rbox(W_out, W_in, wb, H, rc, n=10):
  """designed section: flat bottom at wb from -W_in (inner side) to +W_out (outer side), rounded bottom corners
  (radius rc), sides that roll in toward a domed top at H"""
  pts = []
  for sgn, W in ((1, W_out), (-1, W_in)):
    W = max(W, rc + 1e-3)
    for i in range(n + 1):   # bottom corner arc
      a = -math.pi / 2 + (math.pi / 2) * i / n
      pts.append((sgn * (W - rc + rc * math.cos(a)), wb + rc + rc * math.sin(a)))
    hs = wb + rc; top = max(H, hs + 0.004)
    for i in range(1, n + 1):   # side rolling into the top: quarter ellipse
      a = (math.pi / 2) * i / n
      pts.append((sgn * W * math.cos(a) ** 0.85, hs + (top - hs) * math.sin(a)))
  return np.array(pts)

def _plan(t, shape):
  """toe box plan: share of the ball half-width left at t (0 at the ball line, 1 at the toe end)"""
  t = min(max(t, 0.0), 1.0)
  p = {'round': 2.4, 'almond': 1.7, 'square': 5.0, 'foot': 3.0}.get(shape, 2.4)
  return max(0.0, 1 - t ** p) ** (1 / p)

def frame(side):
  """the foot's frame from its bones and skin (rest pose)"""
  body, arm, bh = G['body'], G['arm'], G['bh']
  F = bh('foot_' + side); Bt = bh('ball_' + side, 1.0)
  a = Vector((Bt.x - F.x, Bt.y - F.y, 0)).normalized(); z = Vector((0, 0, 1))
  l = a.cross(z).normalized()
  if l.x * F.x < 0: l = -l   # +v = outer side (away from the body's midline)
  names = {vg.index: vg.name for vg in body.vertex_groups}; BW = body.matrix_world
  keep = {'foot_' + side, 'ball_' + side, 'ball_leaf_' + side, 'calf_' + side}
  P = []
  for v in body.data.vertices:
    tot = sum(g.weight for g in v.groups) or 1.0
    if sum(g.weight for g in v.groups if names.get(g.group) in keep) / tot >= 0.5: P.append(tuple(BW @ v.co))
  P = np.array(P)
  floor = float(np.percentile(P[:, 2], 0.5))
  A = np.array([a.x, a.y]); L_ = np.array([l.x, l.y])
  u = (P[:, :2] - np.array([F.x, F.y])) @ A; v = (P[:, :2] - np.array([F.x, F.y])) @ L_; w = P[:, 2] - floor
  foot = w < (F.z - floor) * 1.15   # below the ankle joint: heel back and toe tip from the foot itself
  u0 = float(u[foot].min()); u1 = float(u[foot].max())
  return {'F': F, 'a': a, 'l': l, 'floor': floor, 'ankle': F.z - floor, 'u0': u0, 'u1': u1, 'L': u1 - u0,
          'pts': np.stack([u - u0, v, w], 1)}

def to_world(fr, u, v, w):
  F = fr['F']; p = Vector((F.x, F.y, 0)) + fr['a'] * (u + fr['u0']) + fr['l'] * v
  return Vector((p.x, p.y, w + fr['floor']))

def to_local(fr, p):
  F = fr['F']; d = Vector((p.x - F.x, p.y - F.y, 0))
  return d.dot(fr['a']) - fr['u0'], d.dot(fr['l']), p.z - fr['floor']

def last_source(spec, R):
  """closed designed last per foot, collar cut, skinned like the body"""
  S = R['shoe']; sc = G['sc']; objs = []
  for side in ('l', 'r'):
    fr = frame(side); FRAMES[side] = fr; FRAMES[side]['S'] = S
    pts = fr['pts']; L = fr['L']; A = fr['ankle']
    e = S.get('ease', 0.003); eb = S.get('bottom_ease', 0.002)
    col = S['collar']; top = A + max(c[1] for c in col) + 0.025
    pts = pts[pts[:, 2] < top]
    toe = S.get('toe', {}); allow = toe.get('allow', 0.012); th = toe.get('height', 0.03); spring = toe.get('spring', 0.006)
    hb = S.get('heel_back', 0.004); SL = S.get('slice', 0.0035); NA = S.get('ring', 64)
    ub0, ub1 = -hb - e, L + allow
    us = np.arange(ub0, ub1 + 1e-6, SL); us[-1] = ub1
    # ball line and widths from the skin (widest slice in the front half)
    half = []
    for u in us:
      m = np.abs(pts[:, 0] - u) < 0.006
      half.append((pts[m, 1].max(), -pts[m, 1].min()) if m.sum() > 4 and u > 0 else (0.0, 0.0))
    half = np.array(half); front = (us > 0.55 * L) & (us < 0.85 * L)
    ib = int(np.argmax(np.where(front, half.sum(1), -1))); u_ball = us[ib]; Wo_b, Wi_b = half[ib] + e
    # big toe: the most forward skin point fixes where the toe box points
    tip = pts[np.argmax(pts[:, 0])]; v_tip = tip[1]
    # heel: rounded back (plan) and the heel's own width
    hm = (pts[:, 0] < 0.05) & (pts[:, 2] < 0.04)
    Wo_h, Wi_h = (pts[hm, 1].max() + e, -pts[hm, 1].min() + e) if hm.sum() > 5 else (Wo_b * 0.7, Wi_b * 0.7)
    rings = []; cents = []
    ang = np.linspace(0, 2 * math.pi, NA, endpoint=False)
    for i, u in enumerate(us):
      m = np.abs(pts[:, 0] - u) < max(0.0045, SL)
      Q = pts[m][:, 1:] if m.sum() else np.zeros((0, 2))
      # spring: the toe rises off the floor past the ball (shoes are not flat boards)
      ts = max(0.0, (u - u_ball) / max(1e-3, ub1 - u_ball)); wb = -eb + spring * ts ** 1.6
      # designed plan: heel round, straight waist, toe box toward the big toe
      if u < 0.06:
        t = max(0.0, (0.06 - u) / (0.06 - ub0)); k = math.sqrt(max(0.0, 1 - t ** 2.2))
        Wo, Wi, cv = Wo_h * k, Wi_h * k, 0.0
      elif u < u_ball:
        t = (u - 0.06) / max(1e-3, u_ball - 0.06); Wo, Wi, cv = Wo_h + (Wo_b - Wo_h) * t, Wi_h + (Wi_b - Wi_h) * t, 0.0
      else:
        t = (u - u_ball) / max(1e-3, ub1 - u_ball)
        # the end of the toe box sits in front of the big toe: the outer side curves in more than the inner side
        cv = v_tip * (t ** 1.5) * toe.get('pull', 0.6)
        Wo = max(0.0, (Wo_b - cv) * _plan(t, toe.get('shape', 'round')) ** toe.get('outer_k', 1.0))
        Wi = max(0.0, (Wi_b + cv) * _plan(t ** toe.get('inner_slow', 1.4), toe.get('shape', 'round')))
      # designed height: toe cap height at the front, rising over the vamp to the skin's instep
      if u > u_ball:
        t = (u - u_ball) / max(1e-3, ub1 - u_ball); Hd = wb + max(0.004, (th - wb) * (1 - t ** 2.5) ** 0.5)
      else: Hd = th
      D = _rbox(Wo, Wi, wb, Hd, min(S.get('corner', 0.008), 0.45 * max(1e-3, min(Wo, Wi) + 1e-3)))
      D[:, 0] += cv
      if len(Q):
        # ease by height: the foot gets the last's own ease, the ankle/shaft more where trousers or leggings tuck in
        es = S.get('ease_shaft', e); sf = A * S.get('shaft_from', 0.8)
        ee = (e + (es - e) * np.clip((Q[:, 1] - sf) / 0.03, 0, 1))[:, None]
        sk = np.concatenate([Q + np.array([dx, dy]) * ee for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))])
        sk[:, 1] = np.maximum(sk[:, 1], wb)   # the bottom is the floor line, not the sole of the foot grown by ease
        bot = Q[Q[:, 1] < 0.02]
        if len(bot): sk = np.concatenate([sk, [[bot[:, 0].min() - e, wb], [bot[:, 0].max() + e, wb]]])
        H = _hull2(np.concatenate([sk, D]))
      else: H = _hull2(D)
      if len(H) < 3: H = _hull2(np.array([[cv - 0.002, wb], [cv + 0.002, wb], [cv, wb + 0.004]]))
      c = np.array([(H[:, 0].min() + H[:, 0].max()) / 2, wb + 0.45 * (H[:, 1].max() - wb)])
      rings.append(H); cents.append(c)
    cents = np.array(cents); cents[:, 0] = _gauss1(cents[:, 0], 3); cents[:, 1] = _gauss1(cents[:, 1], 3)
    Rr = np.array([_polar(H, c, ang) for H, c in zip(rings, cents)])
    raw = Rr.copy()
    mx = np.maximum.reduce([np.roll(Rr, k, 0) for k in (-1, 0, 1)]); mx[0], mx[-1] = Rr[0], Rr[-1]
    Rr = _gauss1(mx, S.get('smooth_u', 2.0)); Rr = np.maximum(Rr, raw)
    Rr = _gauss1(Rr.T, S.get('smooth_a', 1.2), wrap=True).T; Rr = np.maximum(Rr, raw * 0.999)
    # ends close round: the first and last ring shrink toward their centre
    Rr0 = Rr.copy(); Rr[0] *= 0.25; Rr[-1] *= 0.2
    HR = S.get('heel_round', 0.0)   # 21 Dec (Ama moccasins): one shrunk end ring pinched the heel into an X crease;
    if HR > 0:                       # round the back over HR metres instead (quarter-ellipse radius profile)
      for i, u in enumerate(us):
        x = (u - us[0]) / HR
        if x >= 1: break
        Rr[i] = Rr0[i] * max(0.22, math.sqrt(max(0.0, 1 - (1 - x) ** 2)))
    bm = bmesh.new(); V = []
    for i, u in enumerate(us):
      row = []
      for j, a in enumerate(ang):
        vv = cents[i, 0] + Rr[i, j] * math.cos(a); ww = cents[i, 1] + Rr[i, j] * math.sin(a)
        row.append(bm.verts.new(to_world(fr, u, vv, ww)))
      V.append(row)
    for i in range(len(us) - 1):
      for j in range(NA):
        bm.faces.new((V[i][j], V[i][(j + 1) % NA], V[i + 1][(j + 1) % NA], V[i + 1][j]))
    for i, rev in ((0, True), (len(us) - 1, False)):
      cv_ = bm.verts.new(to_world(fr, us[i] + (-0.001 if i == 0 else 0.001), cents[i, 0], cents[i, 1]))
      for j in range(NA):
        f = (V[i][j], V[i][(j + 1) % NA], cv_)
        bm.faces.new(f[::-1] if not rev else f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    _collar(bm, fr, S)
    me = bpy.data.meshes.new('last_' + side); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('last_' + side, me); sc.collection.objects.link(o); objs.append(o)
    print('SHOE last', side, 'L %.3f ball %.3f W %.3f/%.3f ankle %.3f rings %d' % (L, u_ball, Wo_b, Wi_b, A, len(us)), flush=True)
  G['sel'](objs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
  bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
  G['skin'](o, S.get('weight_smooth', 2)); o.hide_render = True
  return o

def collar_h(fr, S, p):
  """collar height (above the floor) over a world point, by its angle round the ankle (0 = front, 180 = back)"""
  u, v, w = to_local(fr, p); ua, va, _ = to_local(fr, fr['F'])
  ang = math.degrees(math.atan2(abs(v - va) if S.get('collar_sym', True) else (v - va), u - ua))
  ang = abs(ang); col = sorted(S['collar']); xs = [c[0] for c in col]; ys = [c[1] for c in col]
  if not S.get('collar_sym', True) and v - va < 0 and S.get('collar_in'):
    col = sorted(S['collar_in']); xs = [c[0] for c in col]; ys = [c[1] for c in col]
  return fr['ankle'] + float(np.interp(ang, xs, ys))

def _collar(bm, fr, S):
  """cut away everything above the collar curve; points on the kept side next to a cut edge move to the crossing"""
  bm.verts.ensure_lookup_table()
  f = {v: to_local(fr, v.co)[2] - collar_h(fr, S, v.co) for v in bm.verts}
  snap = {}
  for v in bm.verts:
    if f[v] > 0: continue
    xs = []
    for e in v.link_edges:
      o = e.other_vert(v)
      if f[o] > 0:
        t = f[v] / (f[v] - f[o]); xs.append(v.co + (o.co - v.co) * t)
    if xs: snap[v] = sum(xs, Vector()) / len(xs)
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if f[v] > 0], context='VERTS')
  for v, x in snap.items():
    if v.is_valid: v.co = x
  fr['collar_v'] = None
  # a collar roll: the edge loop is relaxed along itself (snapped points bunch where edges cross at a shallow angle)
  for _ in range(S.get('collar_relax', 10)):
    bnd = [v for v in bm.verts if v.is_boundary]
    for v in bnd:
      nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
      if len(nb) == 2: v.co = v.co * 0.5 + (nb[0].co + nb[1].co) * 0.25
  # ordered collar loop (world points) for the padded roll
  bnd = [v for v in bm.verts if v.is_boundary]
  if bnd:
    start = max(bnd, key=lambda v: v.co.z); loop = [start]; prev = None; cur = start
    while True:
      nb = [e.other_vert(cur) for e in cur.link_edges if e.is_boundary and e.other_vert(cur) is not prev]
      if not nb or nb[0] is start or len(loop) > 2000: break
      prev, cur = cur, nb[0]; loop.append(cur)
    fr['collar_pts'] = [v.co.copy() for v in loop]

def _side_of(p):
  """which foot a world point belongs to"""
  return min(FRAMES, key=lambda s: abs(p.x - FRAMES[s]['F'].x))

def seam_f(s, un, vv, w, L):
  """signed distance (m, about) from a seam line; > 0 on the panel that lies over it. None: seam not here"""
  k = s['kind']
  if k == 'cap':
    if w < s.get('min_h', 0.01): return None
    return (un - (s['at'] - s.get('bow', 0.05) * (vv / 0.05) ** 2)) * L
  if k == 'vamp':
    if w < s.get('min_h', 0.012): return None
    return (un - s['at']) * L + (w - s.get('min_h', 0.012)) * s.get('slope', 0.6)
  if k == 'heel':
    to = s.get('to', 0.35)
    if un > to + s.get('fade', 0.07): return None
    hh = s['h'] + s.get('rise', 0.02) * max(0.0, (to - un) / max(1e-3, to))
    if un > to: hh *= max(0.0, 1 - ((un - to) / s.get('fade', 0.07)) ** 2)   # counter's front edge curves down to the sole
    return -(w - hh)
  if k == 'throat':   # tongue edges: two lines along the lace area from the vamp to the collar
    if un < s.get('from', 0.3) or un > s.get('to', 0.62) or w < 0.02: return None
    return s.get('half', 0.024) - abs(vv - s.get('cv', 0.0))
  if k == 'heelseam':   # centre-back seam of a one-piece hide shoe
    if un > s.get('to', 0.12) or w < 0.006: return None
    return vv - s.get('cv', 0.0)
  if k == 'vline':   # vertical seam on one side (outer: side 1, inner: -1) at u/L = at
    if vv * s.get('side', 1) < 0.01 or w < s.get('min_h', 0.01): return None
    return (un - s['at']) * L * s.get('dir', 1)
  if k == 'line':
    return -(w - s['h'] - s.get('toe_rise', 0.0) * max(0.0, un - 0.7) / 0.3)
  return None

def features(g, R):
  """seams sewn into the upper: a groove (depth, width) along each seam line, the panel on its 'over' side raised a
  little (a sewn panel edge), optional stitch rows beside the groove (small bumps at the stitch pitch).
  Seam kinds, in the foot frame (u/L along the foot, heights above the floor or the ankle joint):
    cap   : toe cap line across the top of the toe box at u/L = at (bows back by bow at the sides)
    vamp  : vamp/quarter line rising from the sole at u/L = at to the throat (slope)
    heel  : heel counter top, a curve round the back from u/L = to at height h (m above the floor)
    line  : horizontal line round the whole upper at height h (foxing / mudguard top)
    toe_u : moccasin U seam on top of the toe (w, back, len as in make.pucker)"""
  S = R.get('shoe', {}); seams = S.get('seams', [])
  if not seams: return
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); bm.verts.ensure_lookup_table(); W = g.matrix_world; Wi = W.inverted()
  moved = 0; shade = {}   # seam shading into vertex colour 'Col' (13 Dec close-up: 2 mm grooves on a 4 mm mesh read as nothing)
  for v in bm.verts:
    p = W @ v.co; fr = FRAMES[_side_of(p)]; u, vv, w = to_local(fr, p); L = fr['L']; un = u / L; d = 0.0; sh = 1.0
    for s in seams:
      depth, width = s.get('depth', 0.0008), s.get('width', 0.0016); lift = s.get('lift', 0.0004)
      f = seam_f(s, un, vv, w, L)
      if f is None: continue
      g_ = math.exp(-(f / width) ** 2)
      d += -depth * g_ + lift * (1 / (1 + math.exp(-f / (0.6 * width))))   # over side (f > 0) sits proud
      sh *= 1.0 - S.get('seam_shade', 0.3) * math.exp(-(f / max(width, 0.004)) ** 2)   # grime + shadow in the groove, wide enough to land on vertices
      if s.get('stitch'): sh *= 1.0 - S.get('stitch_shade', 0.18) * math.exp(-((f - s['stitch']) / 0.0025) ** 2)   # thread row
      if s.get('stitch'):   # a stitch row s.stitch m off the groove on the over side, pitch 3.5 mm
        sd = math.exp(-((f - s['stitch']) / 0.0006) ** 2); ph = (u * 1000 / 3.5 + w * 1000 / 3.5)
        d += 0.00035 * sd * max(0.0, math.sin(ph * 2 * math.pi))
    if sh < 0.999: shade[v.index] = sh
    if d:
      v.co = Wi @ (p + (W.to_3x3() @ v.normal).normalized() * d); moved += 1
  bm.to_mesh(g.data); bm.free(); g.data.update()
  if shade:   # make.py's ensure_col keeps an existing 'Col'; weathering.apply_vc multiplies into it
    me = g.data; ca = me.color_attributes.get('Col') or me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    import numpy as _np2
    c = _np2.ones((len(me.loops), 4), _np2.float32)
    lv = _np2.empty(len(me.loops), _np2.int64); me.loops.foreach_get('vertex_index', lv)
    for li, vi in enumerate(lv):
      if vi in shade: c[li, :3] = shade[vi]
    ca.data.foreach_set('color', c.ravel())
  print('SHOE seams', moved, 'shaded', len(shade), flush=True)

def _tube(name, pts, r, col, rough=0.7):
  cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
  sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
  for i, q in enumerate(pts): sp.points[i].co = (q.x, q.y, q.z, 1)
  o = bpy.data.objects.new(name, cu); G['sc'].collection.objects.link(o)
  G['sel']([o]); bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
  o.data.materials.append(G['plain_mat'](name.split('_')[0] + '_mat', tuple(col), rough, 0.2)); return o

def _surface(g):
  from mathutils.bvhtree import BVHTree
  W = g.matrix_world; P = [W @ v.co for v in g.data.vertices]
  return BVHTree.FromPolygons(P, [tuple(f.vertices) for f in g.data.polygons])

def _on(bt, fr, u, v, w, out):
  """nearest point of the shoe surface to a local point, pushed out by out"""
  q = to_world(fr, u, v, w); loc, nrm, _, _ = bt.find_nearest(q)
  if loc is None: return q, Vector((0, 0, 1))
  n = (q - loc); n = n.normalized() if n.length > 1e-6 else nrm
  if n.dot(nrm) < 0: n = nrm
  return loc + nrm * out, nrm

def _band(name, pts, nrms, width, thick, col, rough=0.7, closed=False, metal=False):
  """flat strap: a box section of width x thick swept along pts, lying on the surface whose normals are nrms"""
  bm = bmesh.new(); rows = []; n = len(pts)
  for i in range(n):
    q = pts[i]; nn = nrms[i]
    t = (pts[(i + 1) % n] - pts[i - 1]) if closed else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
    t = t.normalized(); up = nn.cross(t).normalized(); nn = t.cross(up).normalized()
    rows.append([bm.verts.new(q + up * sx * width / 2 + nn * sy * thick / 2) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
  m = n if closed else n - 1
  for i in range(m):
    a, b = rows[i], rows[(i + 1) % n]
    for k in range(4): bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
  if not closed:
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  o = bpy.data.objects.new(name, me); G['sc'].collection.objects.link(o)
  o.data.materials.append(G['plain_mat'](name.split('_')[0] + '_mat', tuple(col), rough, 0.5 if metal else 0.2)); return o

def _ring_hits(bt, fr, w, n=72, r0=0.16):
  """outer surface points around the ankle axis at height w (local), front first, going round the outer side"""
  ua, va, _ = to_local(fr, fr['F']); c = to_world(fr, ua, va, w); out = []
  for k in range(n):
    th = 2 * math.pi * k / n
    o_ = to_world(fr, ua + r0 * math.cos(th), va + r0 * math.sin(th), w); d = (c - o_).normalized()
    loc, nrm, _, _ = bt.ray_cast(o_, d, r0 * 1.2)
    if loc is not None: out.append((th, loc, nrm))
  return out

def trims(g, R):
  """laces through eyelets over the throat, or toggles on the outer side; weighted like the shoe under them"""
  S = R.get('shoe', {}); outs = []
  bt = _surface(g)
  for side, fr in FRAMES.items():
    L = fr['L']; A = fr['ankle']
    if S.get('laces'):
      La = S['laces']; n = La.get('pairs', 5); u0, u1 = La.get('from', 0.5) * L, La.get('to', 0.72) * L
      half = La.get('half', 0.016); r = La.get('r', 0.0022)
      ua_ = to_local(fr, fr['F'])[0]
      # eyelet rows follow the top of the throat: for each u find the top of the shoe at v = +-half
      def top_at(u, v):
        best = None
        for w in np.linspace(0.02, A + 0.06, 60)[::-1]:
          q = to_world(fr, u, v, w); loc, nrm, _, dist = bt.find_nearest(q)
          if loc is not None and dist < 0.004 and nrm.z > 0.15: return loc, nrm
        q = to_world(fr, u, v, 0.05); loc, nrm, _, _ = bt.find_nearest(q); return loc, nrm
      ey = []
      for i in range(n):
        u = u1 + (u0 - u1) * i / max(1, n - 1)
        hw = half * (1.0 + La.get('flare', 0.25) * i / max(1, n - 1))
        ey.append([top_at(u, s * hw) for s in (1, -1)])
      for i, pair in enumerate(ey):   # eyelet rings
        for loc, nrm in pair:
          ring = []; t1 = nrm.cross(Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))).normalized(); t2 = nrm.cross(t1)
          for k in range(13):
            a = 2 * math.pi * k / 12; ring.append(loc + nrm * 0.0008 + (t1 * math.cos(a) + t2 * math.sin(a)) * La.get('eyelet_r', 0.0028))
          outs.append(_tube('eyeletmetal_%s_%d_%d' % (side, i, len(outs)), ring, 0.0007, La.get('eyelet_col', (0.45, 0.42, 0.38)), 0.4))   # metal grommets: 'eye' alone reads as a dielectric to the shared material words (glb_audit 'dulled')
      pts = []   # criss-cross lace: over the throat from pair to pair, arched a little off the surface
      for i in range(n - 1):
        for (a_, b_) in ((ey[i][0], ey[i + 1][1]), (ey[i][1], ey[i + 1][0])):
          p0, n0 = a_; p1, n1 = b_
          seg = []
          for k in range(9):
            t = k / 8; q = p0.lerp(p1, t); nn = n0.lerp(n1, t).normalized()
            seg.append(q + nn * (r * 1.3 + 0.0025 * math.sin(math.pi * t)))
          outs.append(_tube('lace_%s_%d_%d' % (side, i, len(outs)), seg, r, La.get('col', (0.9, 0.9, 0.88)), 0.85))
      # bow at the top pair: two loops and two ends
      (pl, nl), (pr_, nr_) = ey[-1]; c = pl.lerp(pr_, 0.5); nc = nl.lerp(nr_, 0.5).normalized()
      ax = (pl - pr_).normalized()
      for sg in (1, -1):
        loop = []
        for k in range(15):
          a = math.pi * k / 14
          loop.append(c + nc * (r * 1.5 + 0.004 * math.sin(a)) + ax * sg * (0.022 * math.sin(a / 1.0) ** 0.8) + fr['a'] * (0.006 * math.sin(2 * a)) * sg)
        outs.append(_tube('lace_%s_bow%d' % (side, sg), loop, r, La.get('col', (0.9, 0.9, 0.88)), 0.85))
        end = [c + nc * r * 1.5 + ax * sg * 0.004 * t + fr['l'] * 0.0 + Vector((0, 0, -0.03 * t)) + fr['a'] * (0.012 * t) for t in np.linspace(0, 1, 6)]
        end = [_on(bt, fr, *to_local(fr, q), r * 1.3)[0] if k_ > 1 else q for k_, q in enumerate(end)]
        outs.append(_tube('lace_%s_end%d' % (side, sg), end, r, La.get('col', (0.9, 0.9, 0.88)), 0.85))
    if S.get('toggles'):
      Tg = S['toggles']; n = Tg.get('n', 3); ua_, va_, _ = to_local(fr, fr['F'])
      for i in range(n):
        w = A + Tg.get('h0', -0.01) + i * Tg.get('step', 0.03)
        u = ua_ + Tg.get('u_off', 0.035) * L / 0.26   # outer side, toward the front of the ankle
        loc, nrm = _on(bt, fr, u, va_ + 0.06, w, 0.0)
        loc, nrm = _on(bt, fr, *to_local(fr, loc), Tg.get('r', 0.004) * 1.1)
        ax = Vector((0, 0, 1)).cross(nrm).normalized(); ln = Tg.get('len', 0.018)
        tg = [loc - ax * ln / 2 + ax * ln * t + nrm * 0.0006 * math.sin(math.pi * t) for t in np.linspace(0, 1, 7)]
        outs.append(_tube('toggle_%s_%d' % (side, i), tg, Tg.get('r', 0.004), Tg.get('col', (0.32, 0.22, 0.12)), 0.6))
        # the strap loop that holds it (from the front edge of the opening)
        lp = [loc + nrm * Tg.get('r', 0.004) * 1.6 + ax * (0.004 * math.cos(math.pi * t)) - fr['a'] * 0.0 + Vector((0, 0, 0.003 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 7)]
        lp = [loc + fr['a'] * (0.014 * (1 - t)) + nrm * (Tg.get('r', 0.004) * (1.2 + 0.8 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 7)]
        outs.append(_tube('strap_%s_%d' % (side, i), lp, 0.0012, Tg.get('strap_col', (0.12, 0.075, 0.045)), 0.7))
    if S.get('strap'):   # ankle strap with a buckle on the outer side and its tail through a keeper
      St = S['strap']; wd, th_ = St.get('width', 0.016), St.get('thick', 0.0025)
      hits = _ring_hits(bt, fr, A + St.get('h', 0.03))
      if len(hits) > 24:
        P = [h[1] + h[2] * (th_ / 2 + 0.0008) for h in hits]; N = [h[2] for h in hits]
        P = [P[i - 1] * 0.25 + P[i] * 0.5 + P[(i + 1) % len(P)] * 0.25 for i in range(len(P))]
        outs.append(_band('strap_%s' % side, P, N, wd, th_, St.get('col', (0.2, 0.13, 0.08)), 0.75, closed=True))
        bth = math.radians(St.get('buckle_deg', 65))   # angle from the front toward the outer side (+v)
        bi = min(range(len(hits)), key=lambda i: abs(math.atan2(math.sin(hits[i][0] - bth), math.cos(hits[i][0] - bth))))
        q = P[bi]; nn = N[bi]; t = (P[(bi + 1) % len(P)] - P[bi - 1]).normalized(); up = nn.cross(t).normalized()
        bw, bh, br = St.get('buckle_w', 0.02), St.get('buckle_h', wd * 1.45), St.get('buckle_r', 0.0013)
        qb = q + nn * (th_ / 2 + br)
        fr_ = [qb + t * (bw / 2 * x) + up * (bh / 2 * y) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        fr_ = [fr_[i // 4].lerp(fr_[i // 4 + 1], (i % 4) / 4) for i in range(16)] + [fr_[0]]   # square frame, softened
        outs.append(_tube('buckle_%s_frame' % side, fr_, br, St.get('buckle_col', (0.42, 0.33, 0.18)), 0.35))
        outs.append(_tube('buckle_%s_prong' % side, [qb - t * bw * 0.45 + nn * br * 0.4, qb + t * bw * 0.2 + nn * br * 0.8], br * 0.6, St.get('buckle_col', (0.42, 0.33, 0.18)), 0.35))
        tail = [qb + nn * (br * 0.5) + t * bw * (0.4 + 0.5 * k / 5) - nn * 0.0015 * (k / 5) for k in range(6)]
        outs.append(_band('strap_%s_tail' % side, tail, [nn] * len(tail), wd * 0.92, th_, St.get('col', (0.2, 0.13, 0.08)), 0.75))
        kp = q + t * (bw * 1.25)   # keeper: a narrow loop across the strap
        outs.append(_band('strap_%s_keeper' % side, [kp - up * wd * 0.62 + nn * th_ * 0.9, kp + up * wd * 0.62 + nn * th_ * 0.9], [nn, nn], 0.005, 0.0016, St.get('col', (0.2, 0.13, 0.08)), 0.75))
    if S.get('pull_loop'):   # leather pull loop stitched to the back of the shaft
      Pl = S['pull_loop']; degs = [c[0] for c in S['collar']]; dz = [c[1] for c in S['collar']]
      top = A + float(np.interp(180, degs, dz))
      hs = np.linspace(top - Pl.get('down', 0.03), top - 0.003, 7); inner = []; nrm_ = None
      for h in hs:
        hits = _ring_hits(bt, fr, h, n=36)
        bk = [x for x in hits if abs(math.cos(x[0]) + 1) < 0.02]
        if not bk: continue
        inner.append(bk[0][1] + bk[0][2] * 0.0014); nrm_ = bk[0][2]
      if len(inner) > 3 and nrm_ is not None:
        upv = Vector((0, 0, 1)); rise = Pl.get('rise', 0.016); rr = Pl.get('out', 0.0035)
        top_p = inner[-1] + upv * rise
        arc = [top_p + nrm_ * rr * (1 - math.cos(math.pi * k / 8)) + upv * rr * math.sin(math.pi * k / 8) for k in range(9)]
        path = inner + [inner[-1].lerp(top_p, k / 3) for k in (1, 2)] + arc + [top_p + nrm_ * 2 * rr - upv * (rise * k / 3) for k in (1, 2, 3)]
        outs.append(_band('strap_%s_pull' % side, path, [nrm_] * len(path), Pl.get('width', 0.011), 0.002, Pl.get('col', S.get('strap', {}).get('col', (0.2, 0.13, 0.08))), 0.75))
    if S.get('collar_roll') and fr.get('collar_pts'):   # padded collar: a soft roll laid on the collar edge
      Cr = S['collar_roll']; rr = Cr.get('r', 0.004); pts = []
      cp = fr['collar_pts'][::max(1, len(fr['collar_pts']) // 90)]
      ax_ = fr['F']   # roll sits on the edge, a little outward from the ankle axis and down from the cut
      for q in cp:
        rad = Vector((q.x - ax_.x, q.y - ax_.y, 0.0)); rad = rad.normalized() if rad.length > 1e-6 else Vector((0, 0, 0))
        pts.append(q + rad * rr * 0.3 + Vector((0, 0, -rr * 0.55)))
      if len(pts) > 8:
        sm = pts
        for _ in range(Cr.get('smooth', 6)):
          sm = [sm[i - 1] * 0.25 + sm[i] * 0.5 + sm[(i + 1) % len(sm)] * 0.25 for i in range(len(sm))]
        sm = sm + sm[:1]
        outs.append(_tube('collar_%s' % side, sm, rr, Cr.get('col', (0.8, 0.78, 0.74)), 0.8))
  res = []
  if outs:   # one mesh per foot, weighted from the shoe
    G['sel'](outs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = R['id'] + '_trims'
    for vg in g.vertex_groups: o.vertex_groups.new(name=vg.name)
    dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    G['sel']([o]); bpy.ops.object.modifier_apply(modifier='dt'); bpy.ops.object.shade_smooth(); G['adopt'](o); res.append(o)
  print('SHOE trims', len(outs), flush=True)
  return res

def sole(g, Sd):
  """a sole unit under each shoe: outline = the shoe's own outline at the floor + overhang, a flat tread (toe rises
  with the spring), heel lift, a bevelled lower edge, a sidewall that climbs the upper (cupsole) with an optional
  groove line; joined to the shoe, its own material, weights from the shoe above it"""
  W = g.matrix_world; P = np.array([tuple(W @ v.co) for v in g.data.vertices])
  me_all = []
  for side, fr in FRAMES.items():
    loc = np.array([to_local(fr, Vector(p)) for p in P]); m = np.abs(P[:, 0] - fr['F'].x) < np.abs(P[:, 0] - FRAMES['r' if side == 'l' else 'l']['F'].x)
    Lc = loc[m]; zb = Lc[:, 2].min(); band = Lc[Lc[:, 2] < zb + max(Sd.get('band', 0.014), Sd.get('sidewall_mm', 0) / 1000 + 0.006)]
    u0, u1 = band[:, 0].min(), band[:, 0].max(); NU = 48
    us = np.linspace(u0, u1, NU); vo = np.zeros(NU); vi = np.zeros(NU); wb_ = np.zeros(NU)
    for i, u in enumerate(us):
      mm = np.abs(band[:, 0] - u) < (u1 - u0) / NU * 1.5
      if mm.sum() < 2: vo[i] = vi[i] = np.nan; continue
      vo[i] = band[mm, 1].max(); vi[i] = band[mm, 1].min(); wb_[i] = band[mm, 2].min()
    # the floor line under the upper (lowest point per slice) sets the tread; the outline is the widest the upper gets
    # below the sidewall top, so the upper never bulges over the sole's edge (wavy white line, first trainer)
    ok = ~np.isnan(vo); vo = np.interp(us, us[ok], vo[ok]); vi = np.interp(us, us[ok], vi[ok]); wb_ = np.interp(us, us[ok], wb_[ok])
    vo = _gauss1(vo, 1.5); vi = _gauss1(vi, 1.5); wb_ = _gauss1(wb_, 2)
    ov = Sd.get('overhang', 0.003); T = Sd.get('mm', 8) / 1000; Hh = Sd.get('heel_mm', 0) / 1000; sw = Sd.get('sidewall_mm', 0) / 1000
    bev = min(Sd.get('bevel', 0.003), 0.4 * T)
    # plan outline: a closed loop round the foot, rounded at both ends (ends: a half-ellipse between the two sides)
    loop = []
    for i in range(NU): loop.append((us[i], vo[i] + ov, wb_[i]))
    for k in range(1, 12):
      a = math.pi / 2 - math.pi * k / 12; c = (vo[-1] + vi[-1]) / 2; r = (vo[-1] - vi[-1]) / 2 + ov
      loop.append((us[-1] + (ov + 0.002) * math.cos(a) * 1.0 + 0.0 * k, c + r * math.sin(a), wb_[-1]))
    for i in range(NU - 1, -1, -1): loop.append((us[i], vi[i] - ov, wb_[i]))
    for k in range(1, 12):
      a = -math.pi / 2 - math.pi * k / 12; c = (vo[0] + vi[0]) / 2; r = (vo[0] - vi[0]) / 2 + ov
      loop.append((us[0] + (ov + 0.002) * math.cos(a), c + r * math.sin(a), wb_[0]))
    loop = np.array(loop)
    # inward points for the bevel and the sidewall top (into the upper so they meet without a gap)
    cen = np.array([loop[:, 0].mean(), loop[:, 1].mean()])
    def inset(d):
      out = []
      n_ = len(loop)
      for i in range(n_):
        p0, p1 = loop[i - 1, :2], loop[(i + 1) % n_, :2]; t = p1 - p0; nn = np.array([t[1], -t[0]]); nn /= max(1e-9, np.linalg.norm(nn))
        if np.dot(nn, loop[i, :2] - cen) < 0: nn = -nn
        out.append(loop[i, :2] - nn * d)
      return np.array(out)
    umax = loop[:, 0].max(); umin = loop[:, 0].min()
    def heel_w(u): return Hh * min(1.0, max(0.0, (0.35 * (umax - umin) + umin - u) / (0.12 * (umax - umin))))
    spring = (fr['S'].get('toe', {}).get('spring', 0.006))
    def spr(u): return spring * max(0.0, (u - (umin + 0.72 * (umax - umin))) / (0.28 * (umax - umin))) ** 1.6
    rings = []   # top (inside the upper) -> sidewall top -> groove -> lower edge -> bevel -> tread
    top_in = inset(0.004); rings.append([(top_in[i, 0], top_in[i, 1], loop[i, 2] + sw + 0.004) for i in range(len(loop))])
    rings.append([(loop[i, 0], loop[i, 1], loop[i, 2] + sw) for i in range(len(loop))])
    if Sd.get('groove') and sw > 0.006:
      g_in = inset(0.0012); hg = Sd['groove']
      rings.append([(loop[i, 0], loop[i, 1], loop[i, 2] + hg + 0.0012) for i in range(len(loop))])
      rings.append([(g_in[i, 0], g_in[i, 1], loop[i, 2] + hg) for i in range(len(loop))])
      rings.append([(loop[i, 0], loop[i, 1], loop[i, 2] + hg - 0.0012) for i in range(len(loop))])
    zt = lambda i: -T - heel_w(loop[i, 0]) + spr(loop[i, 0]) + min(wb_)   # tread level (flat, heel and toe spring)
    rings.append([(loop[i, 0], loop[i, 1], zt(i) + bev) for i in range(len(loop))])
    b_in = inset(bev); rings.append([(b_in[i, 0], b_in[i, 1], zt(i)) for i in range(len(loop))])
    bm = bmesh.new(); V = [[bm.verts.new(to_world(fr, *p)) for p in r] for r in rings]; n_ = len(loop)
    for a, b in zip(V[:-1], V[1:]):
      for j in range(n_): bm.faces.new((a[j], a[(j + 1) % n_], b[(j + 1) % n_], b[j]))
    bm.faces.new(V[0][::-1]); fb = bm.faces.new(V[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], quad_method='BEAUTY', ngon_method='BEAUTY')
    me = bpy.data.meshes.new('sole_' + side); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('sole_' + side, me); G['sc'].collection.objects.link(o); me_all.append(o)
  mat = G['plain_mat']('sole_' + Sd.get('name', 'rubber'), tuple(Sd.get('col', (0.05, 0.05, 0.05))), Sd.get('rough', 0.75), 0.25)
  for o in me_all: o.data.materials.append(mat)
  G['sel'](me_all); bpy.ops.object.join(); so = bpy.context.view_layer.objects.active
  for vg in g.vertex_groups: so.vertex_groups.new(name=vg.name)
  dt = so.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
  dt.vert_mapping = 'NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
  G['sel']([so]); bpy.ops.object.modifier_apply(modifier='dt')
  # sole UVs: plan projection at 0.3 m per unit (plain material, but glTF wants a UV set on every primitive)
  if not so.data.uv_layers: so.data.uv_layers.new(name='UVMap')
  uvd = so.data.uv_layers.active.data
  for li, l in enumerate(so.data.loops):
    co = so.matrix_world @ so.data.vertices[l.vertex_index].co; uvd[li].uv = (co.x / 0.3, co.y / 0.3 + co.z / 0.3)
  # join into the shoe: one part, material slot appended
  G['sel']([g, so], g); bpy.ops.object.join(); bpy.ops.object.shade_smooth()
  print('SHOE sole', Sd.get('name'), 'T %.1f mm heel %.1f mm sidewall %.1f mm' % (Sd.get('mm', 8), Sd.get('heel_mm', 0), Sd.get('sidewall_mm', 0)), flush=True)

def panels(g, R):
  """accent panels: the colour attribute (glTF COLOR_0, multiplies the base colour) is tinted on the panel side of
  each seam that carries "panel", with a soft step a millimetre wide at the seam, so a toe cap, heel counter or eyestay
  reads as a second leather at game distance (per-face material slots made stair-stepped edges on the first try)"""
  S = R.get('shoe', {}); ps = [s for s in S.get('seams', []) if s.get('panel')]
  if not ps: return
  me = g.data; W = g.matrix_world
  ca = me.color_attributes.get('Col')
  if ca is None:   # no mottle on this material: make the attribute white and wire it like mottle() does
    G['mottle'](g, 1e-6, 1.0); ca = me.color_attributes.get('Col')
  tint = []
  for v in me.vertices:
    p = W @ v.co; fr = FRAMES[_side_of(p)]; u, vv, w = to_local(fr, p); L = fr['L']; un = u / L; c = [1.0, 1.0, 1.0]
    for s in ps:
      f = seam_f(s, un, vv, w, L)
      if f is None: continue
      t = 1 / (1 + math.exp(-f / 0.0006)); tc = s['panel']['tint']
      c = [c[i] * (1 + (tc[i] - 1) * t) for i in range(3)]
    tint.append(c)
  n = 0
  for li, l in enumerate(me.loops):
    c = tint[l.vertex_index]; o = ca.data[li].color if ca.domain == 'CORNER' else ca.data[l.vertex_index].color
    if c != [1.0, 1.0, 1.0]:
      ca.data[li].color = (o[0] * c[0], o[1] * c[1], o[2] * c[2], 1.0); n += 1
  print('SHOE panels', n, flush=True)
