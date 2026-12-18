# Era I pump drill (exec'd by devices/make.py after recipes_era1.py and recipes_era1_kit.py, so the _e1_ and _k1_
# helpers are in scope). b3, 15 Dec. A bead maker's drill as it is put down between jobs: lying on its side on the
# flywheel rim and the crossbar's edge, the cord wound up so the bar sits high, ready for the next stroke. Our own design
# for Veyra's first people, at measured sizes:
#   spindle  - a straight peeled shoot (460 mm, 17-19 mm), whittled down at the foot to the bit's width and split there
#   point    - a knapped flint borer (42 mm) set in the split and bound with a sinew wrap that bears on bit and shaft
#   flywheel - a pecked-and-ground stone disc (150 mm, 24 mm at the centre, thinner at the rim) with a biconical bore,
#              drilled from both faces, jammed on the swell of the spindle low down
#   cord     - one two-ply rawhide thong through a hole in the spindle head, wound 1.75 turns round the head, its two
#              ends down to the crossbar's end holes with a stop knot under each
#   crossbar - a split and shaved oak bar (330 mm), thicker round its centre bore, which rides loose on the spindle
# The game drives it as the real thing works (use_check 'spin' measures it): press the bar down, the cord unwinds and
# spins the spindle and flywheel; the flywheel carries on and winds the cord the other way, lifting the bar.
# Fine detail (cord twist, peck marks, the bore's drilling rings) is baked into normal maps, so it survives the LODs.
# Helpers here are prefixed _p1_ (all recipes_*.py share one namespace).

def _p1_frames(pts):
  """unit tangents and parallel-transport normals along a polyline (no sudden flips in a rope's rings)"""
  T = []
  for i in range(len(pts)):
    a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]; T.append((b - a).normalized())
  N = [T[0].orthogonal().normalized()]
  for i in range(1, len(pts)):
    ax = T[i - 1].cross(T[i])
    if ax.length < 1e-9: n = N[-1].copy()
    else: n = Matrix.Rotation(T[i - 1].angle(T[i]), 3, ax.normalized()) @ N[-1]
    n = (n - T[i] * n.dot(T[i])).normalized(); N.append(n)
  return T, N

def _p1_rope(pts, r, seg=8, vlen=0.02):
  """round cord along pts, capped. UV: u once round the cord (0..1), v = length / vlen, so a twisted-cord texture
  keeps its ply angle whatever the run (box projection smeared a 3 mm thong: glb_audit uvstretch)"""
  pts = [Vector(p) for p in pts]; T, N = _p1_frames(pts); bm = bmesh.new(); rows = []
  for p, t, n in zip(pts, T, N):
    b = t.cross(n); rows.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
  cum = [0.0]
  for i in range(1, len(pts)): cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
  uv = bm.loops.layers.uv.verify()
  for j in range(len(rows) - 1):
    for k in range(seg):
      f = bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
      for lp, (jj, kk) in zip(f.loops, ((j, k), (j, k + 1), (j + 1, k + 1), (j + 1, k))): lp[uv].uv = (kk / seg, cum[jj] / vlen)
  for row, j_ in ((rows[0][::-1], 0), (rows[-1], len(rows) - 1)):
    f = bm.faces.new(row)
    for lp in f.loops:
      d = lp.vert.co - pts[j_]; lp[uv].uv = (0.5 + d.dot(N[j_]) / vlen, cum[j_] / vlen + d.dot(T[j_].cross(N[j_])) / vlen)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def _p1_revolve_loop(loop, seg, rfun=None):
  """closed ring solid: the (r, z) loop swept round z (a holed disc, a bead). rfun(theta, r, z) -> (r, z) lets the
  outline wander (a pecked stone is never quite round). Returns bmesh and the ring index of every vertex."""
  bm = bmesh.new(); R = []
  for k in range(seg):
    th = 2 * math.pi * k / seg; c, s = math.cos(th), math.sin(th); row = []
    for (r, z) in loop:
      r2, z2 = rfun(th, r, z) if rfun else (r, z); row.append(bm.verts.new((r2 * c, r2 * s, z2)))
    R.append(row)
  n = len(loop)
  for k in range(seg):
    a, b = R[k], R[(k + 1) % seg]
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def _p1_bm_of(o):
  """take an object's mesh (with its UVs) back as a bmesh in world space and remove the object"""
  bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return bm

def _p1_cord_mat():
  """two-ply twisted rawhide thong: the plies' ridges and grooves are a baked normal map (u round, v along 20 mm)"""
  def mk():
    n = 512; g = np.random.default_rng(SEED + 71); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    ph = 2 * np.pi * (2 * xx + 3 * yy)   # two plies, three twists in 20 mm
    ply = (0.5 + 0.5 * np.cos(ph)) ** 0.45   # rounded ply crowns, narrow grooves between them
    fib = _k1_smooth(g, n, 96) * 0.12 + np.sin(2 * np.pi * (14 * xx + 21 * yy) + 2 * _k1_smooth(g, n, 12)) * 0.05   # fibres run along the plies
    hgt = ply + fib
    base = np.array((0.205, 0.140, 0.082), np.float32)   # smoked rawhide, handled dark
    col = base[None, None] * (0.72 + 0.34 * ply[..., None]) * (1 + 0.10 * _k1_smooth(g, n, 5)[..., None] + 0.05 * fib[..., None])
    rough = np.clip(0.52 + 0.20 * (1 - ply) + 0.05 * fib, 0.45, 0.85).astype(np.float32)   # crowns polished by the bar's holes
    m = image_mat('rawhide thong, two-ply twisted', np.dstack([_k1_srgb(col), np.ones((n, n), np.float32)]).astype(np.float32), rough, spec=0.3, nrm=height_to_normal(hgt, 22.0).astype(np.float32))
    m['tile'] = 0.02; return m
  return mat_once('p1_cord', mk)

def _p1_shell_mat():
  """freshwater mussel shell, chalky outside, faint growth lines (baked into colour and normal)"""
  def mk():
    n = 512; g = np.random.default_rng(SEED + 83); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    rr = np.hypot(xx + 0.7, yy + 0.4) * 40 + 1.5 * _k1_smooth(g, n, 6)
    lines = np.sin(2 * np.pi * rr) * 0.5 + 0.5
    col = np.array((0.27, 0.245, 0.20), np.float32)[None, None] * (0.92 + 0.10 * lines[..., None] + 0.06 * _k1_smooth(g, n, 8)[..., None])
    m = image_mat('mussel shell, chalky', np.dstack([_k1_srgb(col), np.ones((n, n), np.float32)]).astype(np.float32), np.full((n, n), 0.62, np.float32), spec=0.35, nrm=height_to_normal(lines * 0.4, 3.0).astype(np.float32))
    m['tile'] = 0.05; return m
  return mat_once('p1_shell', mk)

def _p1_fly_mat(R, rw, zr, zb):
  """the flywheel's own atlas, built from the shipped rock_face_03 scan (fine siltstone, graded) plus what the maker
  did to it, baked: peck marks all over the rim (pale, rough: a pecked stone bruises white), only the deepest left on
  the ground faces (dark, smoother), drilling rings in the bore. Atlas: top face u 0-0.5 v 0.5-1, bottom face u 0.5-1
  v 0.5-1, rim u 0-1 v 0.40-0.45 (square texels), bore u 0-0.5 v 0-0.2. zr, zb: z ranges of the rim and the bore."""
  def mk():
    def ld(sfx):   # Blender's own image reader: the pod's Blender python has no PIL (dev6pump_drill MAKE FAIL)
      im_ = bpy.data.images.load(os.path.join(SHIPPED, 'rock_face_03_' + sfx + '.webp'), check_existing=False); im_.colorspace_settings.name = 'Non-Color'
      w_, h_ = im_.size; a_ = np.array(im_.pixels[:], np.float32).reshape(h_, w_, 4)[::-1, :, :3].copy(); bpy.data.images.remove(im_); return a_
    D, A, Nn = ld('d'), ld('arm'), ld('n'); W_ = D.shape[1]; H_ = D.shape[0]; tile = SHIP_TILE.get('rock_face_03', 2.0)
    N_ = 1024; v_, u_ = np.mgrid[0:N_, 0:N_].astype(np.float32); U = (u_ + 0.5) / N_; V = 1.0 - (v_ + 0.5) / N_   # row 0 = top (image_mat flips)
    Rm = R * 1.08; C = 2 * math.pi * R; Cb = 2 * math.pi * rw
    top = (U < 0.5) & (V >= 0.5); bot = (U >= 0.5) & (V >= 0.5); rim = (V >= 0.40) & (V < 0.45); bore = (V < 0.2) & (U < 0.56)   # bore runs on past u 0.5: faces across its seam
    sx = np.zeros_like(U); sy = np.zeros_like(U)
    sx = np.where(top, (U - 0.25) / 0.25 * Rm, sx); sy = np.where(top, (V - 0.75) / 0.25 * Rm, sy)
    sx = np.where(bot, (U - 0.75) / 0.25 * Rm + 0.31, sx); sy = np.where(bot, (V - 0.75) / 0.25 * Rm + 0.17, sy)   # other face, other part of the stone
    sx = np.where(rim, U * C + 0.57, sx); sy = np.where(rim, (V - 0.40) / 0.05 * (zr[1] - zr[0]) + 0.9, sy)
    sx = np.where(bore, U / 0.5 * Cb + 1.3, sx); sy = np.where(bore, V / 0.2 * (zb[1] - zb[0]) + 1.6, sy)
    def samp(img, x, y):   # bilinear, wrapped, x/y in metres
      H_, W_ = img.shape[:2]; fx = (x / tile * W_) % W_; fy = (y / tile * H_) % H_; x0 = np.floor(fx).astype(int); y0 = np.floor(fy).astype(int); tx = (fx - x0)[..., None]; ty = (fy - y0)[..., None]
      x1 = (x0 + 1) % W_; y1 = (y0 + 1) % H_; x0 %= W_; y0 %= H_
      return (img[y0, x0] * (1 - tx) + img[y0, x1] * tx) * (1 - ty) + (img[y1, x0] * (1 - tx) + img[y1, x1] * tx) * ty
    def seamless(img, period, region, ox):   # rim/bore wrap: fade the last 12 % of the way round into the start
      a = samp(img, sx, sy); b = samp(img, sx - period, sy); w = np.clip((sx - ox - 0.88 * period) / (0.12 * period), 0, 1)[..., None]
      return np.where(region[..., None], a * (1 - w) + b * w, a)
    col = samp(D, sx, sy); arm = samp(A, sx, sy); nrm = samp(Nn, sx, sy)
    for per, reg, ox in ((C, rim, 0.57), (Cb, bore, 1.3)):
      col = np.where(reg[..., None], seamless(D, per, reg, ox), col); arm = np.where(reg[..., None], seamless(A, per, reg, ox), arm); nrm = np.where(reg[..., None], seamless(Nn, per, reg, ox), nrm)
    # peck marks: one dimple per 1.6 mm cell (hashed), radius 0.45-0.9 mm; the rim's cells wrap round exactly
    def hsh(ix, iy, k): return np.modf(np.abs(np.sin(ix * 12.9898 + iy * 78.233 + k * 37.719) * 43758.5453))[0]
    cell = 0.0016; pk = np.zeros_like(U)
    ncr = max(1, int(round(C / cell))); cr_ = C / ncr; ncb = max(1, int(round(Cb / cell))); cb_ = Cb / ncb
    for reg, cx, per_n, ox in ((rim, cr_, ncr, 0.57), (bore, cb_, ncb, 1.3), (top | bot, cell, 0, 0.0)):
      px_ = (sx - ox) if per_n else sx; ix0 = np.floor(px_ / cx).astype(int); iy0 = np.floor(sy / cell).astype(int); acc = np.zeros_like(U)
      for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
          ix = ix0 + di; iy = iy0 + dj; ixw = (ix % per_n) if per_n else ix
          cxp = (ix + 0.2 + 0.6 * hsh(ixw, iy, 1)) * cx; cyp = (iy + 0.2 + 0.6 * hsh(ixw, iy, 2)) * cell; rr = 0.00045 + 0.00045 * hsh(ixw, iy, 3)
          d2 = (px_ - cxp) ** 2 + (sy - cyp) ** 2; acc = np.maximum(acc, np.clip(1 - d2 / (rr * rr), 0, 1) * (0.6 + 0.4 * hsh(ixw, iy, 4)))
      pk = np.where(reg, acc, pk)
    face = top | bot
    pk = np.where(face, np.clip((pk - 0.72) / 0.28, 0, 1), pk)   # grinding took all but the deepest pecks off the faces
    ring = np.where(bore, 0.5 + 0.5 * np.sin(2 * np.pi * sy / 0.0007), 0.0)   # the bore's drilling rings
    hgt = -0.9 * pk + 0.5 * ring
    # colour: fine grey-brown siltstone; ground faces darker and closer, pecks bruised pale
    tgt = np.array((0.150, 0.132, 0.108), np.float32); col = col * tgt / np.maximum(col.reshape(-1, 3).mean(0), 1e-3)   # first render (15 Dec) read chalk-white: the scaling had slipped into a comment
    lum = (col @ np.array((0.2126, 0.7152, 0.0722), np.float32))[..., None]; col = lum + (col - lum) * 0.55
    col = col * np.where(face[..., None], 0.86, 1.0) * (1 + 0.22 * pk[..., None]) * np.where(bore[..., None], 0.80, 1.0)
    rough = np.clip(arm[..., 1] * 0.5 + 0.38, 0.4, 0.9); rough = np.where(face, rough * 0.82, rough); rough = np.clip(rough + 0.25 * pk, 0.35, 0.92).astype(np.float32)
    # normal: the scan's own tangent normal with the baked pecks and rings added on top
    ns = nrm * 2 - 1; ns[..., :2] *= np.where(face, 0.3, 1.0)[..., None]   # grinding flattened the faces: the scan's relief stays on the rim only
    hp = height_to_normal(hgt.astype(np.float32), 9.0)[..., :3] * 2 - 1
    nx = ns[..., 0] + hp[..., 0]; ny = ns[..., 1] + hp[..., 1]; nz = ns[..., 2] * hp[..., 2]; L_ = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nm = np.dstack([nx / L_ * 0.5 + 0.5, ny / L_ * 0.5 + 0.5, nz / L_ * 0.5 + 0.5, np.ones_like(nx)]).astype(np.float32)
    col = np.clip(col, 0, 1)
    m = image_mat('pecked and ground siltstone flywheel', np.dstack([_k1_srgb(col), np.ones((N_, N_), np.float32)]).astype(np.float32), rough, spec=0.3, nrm=nm)
    info['sources'].append('rock_face_03'); info.setdefault('shipped_1k', []).append('rock_face_03'); m['tile'] = 1.0; return m
  return mat_once('p1_fly', mk)

def _p1_fly_uv(bm, R, rw):
  """the flywheel atlas UVs (see _p1_fly_mat); returns the rim's and the bore's z ranges"""
  bm.normal_update(); uv = bm.loops.layers.uv.verify(); Rm = R * 1.08; cls = {}
  for f in bm.faces:
    c = f.calc_center_median(); rad = Vector((c.x, c.y, 0)); rad = rad.normalized() if rad.length > 1e-9 else Vector((1, 0, 0))
    if f.normal.dot(rad) < -0.3 and c.to_2d().length < rw + 0.008: cls[f] = 'bore'
    elif f.normal.z > 0.5: cls[f] = 'top'
    elif f.normal.z < -0.5: cls[f] = 'bot'
    else: cls[f] = 'rim'
  def zr(kind):
    zs = [v.co.z for f, k in cls.items() if k == kind for v in f.verts]; return (min(zs), max(zs)) if zs else (0.0, 0.01)
  ZR, ZB = zr('rim'), zr('bore')
  for f, k in cls.items():
    if k in ('top', 'bot'):
      for lp in f.loops:
        x, y = lp.vert.co.x, lp.vert.co.y
        lp[uv].uv = ((0.25 if k == 'top' else 0.75) + 0.25 * x / Rm, 0.75 + 0.25 * y / Rm)
    else:
      z0, z1 = ZR if k == 'rim' else ZB
      ang = [math.atan2(lp.vert.co.y, lp.vert.co.x) % (2 * math.pi) for lp in f.loops]
      if max(ang) - min(ang) > math.pi: ang = [a + 2 * math.pi if a < math.pi else a for a in ang]   # across the seam: run on past u 1 (rim repeats; bore strip drawn on past its end)
      for lp, a in zip(f.loops, ang):
        t = (lp.vert.co.z - z0) / max(1e-6, z1 - z0)
        lp[uv].uv = (a / (2 * math.pi), 0.40 + 0.05 * t) if k == 'rim' else (a / (2 * math.pi) * 0.5, 0.2 * t)
  # a face across the seam may now sit at u just under 0 or over 1 (or 0.5 for the bore): the texture's rim and bore
  # are drawn seamless across that wrap, so the repeat is clean
  return ZR, ZB

def pump_drill():
  global KIND; Z = Vector((0, 0, 1)); g_ = random.Random(SEED * 13 + 5)
  # ---------------------------------------------------------------- measures (upright frame: tip at the origin, z up)
  L_pt, W_pt, T_pt = 0.042, 0.0135, 0.0068   # flint borer: length, width at the tang, thickness
  z_end = 0.020   # shaft end (the point stands 20 mm proud)
  z_kerf = L_pt + 0.0006   # split runs up past the tang
  z_f, R_f = 0.115, 0.075   # flywheel centre and radius
  z_b = 0.335; bar_a = 0.165; bar_e = 0.150; bt, bw = 0.021, 0.032   # crossbar: centre, half length, cord holes, thick (along the spindle), wide
  cord_r = 0.0016; N_turns = 1.75; pitch = 0.0075; z_t = 0.4311; H_w = N_turns * pitch; z_l = z_t - H_w; z_top = 0.458
  def hw_bit(z):   # half width of the flint at height z (knapped() outline, base 0.42)
    u = (L_pt - z) / L_pt; return W_pt / 2 * max(0.0, math.sin(math.pi * (0.42 + 0.58 * u))) ** 0.8
  def r_s(z):   # spindle radius
    if z < 0.046: return min(0.0095, hw_bit(z) - 0.0004) if z < L_pt else hw_bit(L_pt - 0.0005) - 0.0004 + (0.0095 - hw_bit(L_pt - 0.0005) + 0.0004) * (z - L_pt) / (0.046 - L_pt)   # whittled to the bit's width
    if z < 0.075: t = (z - 0.046) / 0.029; return 0.0063 + (0.0098 - 0.0063) * (t * t * (3 - 2 * t))   # flares back to the full shoot
    if z < 0.13: return 0.0098   # the swell the flywheel is jammed on
    if z < 0.40: t = (z - 0.13) / 0.27; return 0.0098 - 0.0016 * t   # tapering up the shoot
    if z < z_top - 0.012: return 0.0082 - 0.0004 * (z - 0.40) / (z_top - 0.012 - 0.40)
    t = (z - (z_top - 0.012)) / 0.012; return 0.0078 * math.sqrt(max(0.0, 1 - t * t * 0.92))   # domed head, rubbed smooth by the palm
  rc = r_s(z_l + H_w / 2) + cord_r   # cord centre on the wound head
  # ---------------------------------------------------------------- spindle: lofted shoot, then split at the foot and bored for the cord
  wood = mat_once('p1_shoot', lambda: cp_scan('peeled straight shoot, hand-polished', 'rough_wood', rough_min=0.5, sat=0.55, target=(0.46, 0.38, 0.28), spec=0.15))
  oak = mat_once('p1_oak', lambda: cp_scan('split and shaved oak crossbar', 'rough_wood', rough_min=0.55, sat=0.6, target=(0.33, 0.25, 0.17), spec=0.14))
  k_ = 18; zs = [z_end + 0.0004 * i for i in range(6)] + [z_end + 0.002 + (z_top - 0.012 - z_end - 0.002) * j / 70 for j in range(71)][1:] + [z_top - 0.012 + 0.012 * (j / 8) ** 0.7 for j in range(1, 9)]
  rows = []
  for z in zs:
    r = r_s(z) * (1 + 0.012 * math.sin(z * 41 + SEED)) if z < z_top - 0.012 else r_s(z)
    if z < z_end + 0.002: r = r_s(z_end + 0.002) * (0.93 + 0.07 * (z - z_end) / 0.002)   # end chamfered where it was cut
    rows.append(sec_ring(Vector((0.00015 * math.sin(z * 23), 0.00015 * math.cos(z * 17), z)), Vector((1, 0, 0)), Vector((0, 1, 0)), max(r, 0.0006) * 1.01, max(r, 0.0006) * 0.99, 2.0, k_, rot=0.2))
  rows[-1] = [Vector((0, 0, z_top)) + (p - Vector((0, 0, z_top))) * 0.15 for p in rows[-1]]
  sp_o = mesh_obj(ID + '_tmp_shaft', _k1_loft_uv(rows, k_, v0=0.2, vs=0.06), wood, uv=False)
  kerf = bm_box(0.04, T_pt + 0.0003, z_kerf + 0.01, (0, 0, (z_kerf - 0.01) / 2))   # the split, from below the end up past the tang
  phi = math.acos(min(0.999, rc / bar_e)); Th = N_turns * 2 * math.pi; a_hole = phi + Th   # cord leaves tangent toward its bar end
  hd = Vector((math.cos(a_hole), math.sin(a_hole), 0))
  hole = _k1_cyl(Vector((0, 0, z_t)) - hd * 0.015, Vector((0, 0, z_t)) + hd * 0.015, cord_r + 0.00035, seg=12)
  _k1_cut(sp_o, [kerf, hole]); sp_bm = _p1_bm_of(sp_o)
  # ---------------------------------------------------------------- flint borer, standing in the split
  pt_o = knapped('tmp_point', L_pt, W_pt, T_pt, _e1_flint(), at=(0, 0, 0), base=0.42, scars=30)
  Mpt = Matrix(((0, 1, 0, 0), (0, 0, -1, 0), (-1, 0, 0, L_pt), (0, 0, 0, 1)))   # length -> down to the tip at z 0, width -> x, thickness -> y
  pt_o.data.transform(Mpt); pt_bm = _p1_bm_of(pt_o)
  # ---------------------------------------------------------------- sinew wrap over the split, bearing on the shaft and the bit's edges
  ha, hb_ = 0.0011, 0.0005
  lash_bm = _k1_wrap([sp_bm, pt_bm], Vector((0, 0, 0)), Z, Vector((1, 0, 0)), Vector((0, 1, 0)), z_end + 0.0022, 7, ha, hb_)
  bmesh.ops.recalc_face_normals(lash_bm, faces=lash_bm.faces[:])
  # ---------------------------------------------------------------- flywheel: lens section, biconical bore, a little out of true
  rw = r_s(z_f) * 1.03 + 0.0002; ro = rw + 0.0042; e_ = 0.006   # bore clears the spindle's wobble and out-of-round
  def hh(r): return 0.0072 + 0.0048 * (1 - (r / R_f) ** 2)   # half thickness: 24 mm at the centre, ~15 mm at the rim
  hb0 = hh(ro); loop = []
  for i in range(11): z = -hb0 + 2 * hb0 * i / 10; loop.append((rw + (ro - rw) * (abs(z) / hb0) ** 1.4, z))
  for i in range(1, 11): r = ro + (R_f - e_ - ro) * i / 10; loop.append((r, hh(r)))
  he = hh(R_f - e_)
  for i in range(1, 10): a = math.pi / 2 - math.pi * i / 10; loop.append((R_f - e_ + e_ * math.cos(a) ** 0.8, he * math.sin(a)))
  for i in range(10, 0, -1): r = ro + (R_f - e_ - ro) * i / 10; loop.append((r, -hh(r)))
  ph1, ph2 = g_.uniform(0, 6.28), g_.uniform(0, 6.28)
  def wob(th, r, z):
    if r > ro + 0.002: r = r * (1 + 0.007 * math.sin(3 * th + ph1) + 0.004 * math.sin(5 * th + ph2)); z = z * (1 + 0.035 * math.sin(2 * th + ph2))
    return r, z
  fly_bm = _p1_revolve_loop(loop, 72, wob); ZR, ZB = _p1_fly_uv(fly_bm, R_f, rw)
  bmesh.ops.translate(fly_bm, verts=fly_bm.verts[:], vec=(0, 0, z_f))
  # ---------------------------------------------------------------- cord: through the head, wound 1.75 turns, down to the bar
  def helix(a_leave):
    return [Vector((rc * math.cos(a_leave + Th * (1 - t)), rc * math.sin(a_leave + Th * (1 - t)), z_t - H_w * t)) for t in [q / 56 for q in range(57)]]
  hA, hB = helix(phi), helix(phi + math.pi)
  thru = [hB[0] + (hA[0] - hB[0]) * (q / 8) for q in range(1, 8)]   # straight through the hole, B side to A side
  wound_bm = _p1_rope(hB[::-1][:-1] + [hB[0]] + thru + [hA[0]] + hA[1:], cord_r, seg=8)
  zbt, zbb = z_b + bt / 2, z_b - bt / 2
  runs = []; knots = []; ends = []; leaves = []
  for sx, hx in ((1, hA), (-1, hB)):
    pe = Vector((sx * bar_e, 0, zbt)); pl = hx[-1]; ends.append(pe); leaves.append(pl)
    d_ = (pe - pl); pts = [pl + d_ * (q / 24) for q in range(25)]
    pts += [pe + Vector((0, 0, -bt * q / 4)) for q in range(1, 5)] + [pe + Vector((0, 0, -bt - 0.0035))]   # down through the bar's end hole
    runs.append(_p1_rope(pts, cord_r, seg=8))
    # stop knot under the bar: an overhand knot read as a fat lump of thong (two crossing loops) and a short tail
    kc = Vector((sx * bar_e, 0, zbb - 0.0038)); kp = []
    for q in range(25):
      t = 2 * math.pi * q / 24; kp.append(kc + Vector((0.0030 * math.cos(t) + 0.0011 * math.cos(2 * t), 0.0030 * math.sin(t) - 0.0011 * math.sin(2 * t), 0.0012 * math.sin(3 * t))))
    kp += [kc + Vector((sx * (0.004 + 0.002 * q), 0.001 * q, -0.0012 - 0.0009 * q)) for q in range(1, 5)]
    knots.append(_p1_rope(kp, cord_r * 1.05, seg=8))
  cord_len = (ends[0] - leaves[0]).length + math.sqrt((rc * Th) ** 2 + H_w ** 2)   # free run + wound helix, per side (hole exit to the bar top)
  # ---------------------------------------------------------------- crossbar: split oak, thicker round the centre bore
  brows = []; kb = 20
  for j in range(61):
    x = -bar_a + 2 * bar_a * j / 60; t = x / bar_a
    w_ = bw / 2 * (1 - 0.10 * t * t) + 0.0045 * math.exp(-(x / 0.032) ** 2); h_ = bt / 2 * (1 - 0.06 * t * t) + 0.0030 * math.exp(-(x / 0.030) ** 2)
    if abs(x) > bar_a - 0.010: e2 = (abs(x) - (bar_a - 0.010)) / 0.010; w_ *= math.sqrt(max(0.05, 1 - e2 * e2)); h_ *= math.sqrt(max(0.12, 1 - 0.85 * e2 * e2))   # rounded ends
    yb = 0.0018 * math.sin(math.pi * (t + 1) / 2 + 0.3)   # the split followed the grain: a slight bow in plan
    brows.append(sec_ring(Vector((x, yb, z_b)), Vector((0, 1, 0)), Z, w_, h_, 2.6, kb))
  # _k1_loft_uv puts grain along V = along the rings' run (x here)
  bar_o = mesh_obj(ID + '_tmp_bar', _k1_loft_uv(brows, kb, v0=0.55, vs=0.09), oak, uv=False)
  rb = r_s(z_b - 0.17) + 0.0017   # centre bore: clears the spindle all the way down the stroke
  cuts = [_k1_cyl((0, 0, z_b - 0.03), (0, 0, z_b + 0.03), rb, seg=24)] + [_k1_cyl((sx * bar_e, 0, z_b - 0.03), (sx * bar_e, 0, z_b + 0.03), cord_r + 0.0007, seg=12) for sx in (1, -1)]
  _k1_cut(bar_o, cuts); bar_bm = _p1_bm_of(bar_o)
  # ---------------------------------------------------------------- lay it down: on the flywheel rim and the bar's lower edge
  # upright x (bar) -> world y, upright y (bar width) -> world z, upright z (spindle) -> world x; then tilt about y until
  # the flywheel rim and the lowest of the rest touch the ground together
  R0 = Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))).to_4x4()
  fly_v = [v.co.copy() for v in fly_bm.verts]; rest_v = [v.co.copy() for bm_ in (sp_bm, pt_bm, lash_bm, wound_bm, bar_bm) + tuple(runs) + tuple(knots) for v in bm_.verts]
  best = None
  for i in range(-600, 601):
    a = math.radians(i * 0.05); M_ = Matrix.Rotation(a, 4, 'Y') @ R0
    zf_ = min((M_ @ p).z for p in fly_v[::3]); zr_ = min((M_ @ p).z for p in rest_v[::2])
    if best is None or abs(zf_ - zr_) < best[0]: best = (abs(zf_ - zr_), a)
  M_ = Matrix.Rotation(best[1], 4, 'Y') @ R0
  allp = [M_ @ p for p in fly_v + rest_v]; lo = min(p.z for p in allp); cx = (min(p.x for p in allp) + max(p.x for p in allp)) / 2; cy = (min(p.y for p in allp) + max(p.y for p in allp)) / 2
  M = Matrix.Translation((-cx, -cy, -lo)) @ M_; M3 = M.to_3x3(); P = lambda q: M @ Vector(q); D = lambda q: (M3 @ Vector(q)).normalized()
  info['lay_tilt_deg'] = round(math.degrees(best[1]), 2)
  # ---------------------------------------------------------------- objects: spindle node (turns), bar node (slides), cords (rope)
  ax = D((0, 0, 1)); loc_s = P((0, 0, 0)); loc_b = P((0, 0, z_b))
  # the game drives the spindle by the bar: stroke and turns from the cord (use_check 'spin' recomputes them)
  sp_n = node('spindle', tuple(loc_s), {'use': 'spin', 'joint': 'spin', 'axis': list(ax), 'driven_by': 'use_spin'})
  bar_n = node('bar', tuple(loc_b), {'use': 'hold', 'joint': 'slide', 'axis': list(-ax), 'range_m': [0.0, 0.0], 'driven_by': 'use_spin', 'note': 'rides loose on the spindle; the cord pulls it back up'})
  cd_n = node('cord', tuple(loc_s), {'joint': 'rope', 'note': 'two free runs from the wound head to the bar ends: follow bar and spindle', 'ends': [list(P(e)) for e in ends], 'leaves': [list(P(l)) for l in leaves]})
  def place(bm_, name, mat, parent, at):
    bm_.transform(Matrix.Translation(-Vector(at)) @ M); return mesh_obj(name, bm_, mat, parent=parent, uv=False)
  place(sp_bm, ID + '_shaft', wood, sp_n, loc_s); place(pt_bm, ID + '_point', _e1_flint(), sp_n, loc_s); place(lash_bm, ID + '_wrap', _e1_sinew(), sp_n, loc_s)   # named wrap, not lash: penetrate.py skips 'lash' (eyelashes)
  place(fly_bm, ID + '_flywheel', _p1_fly_mat(R_f, rw, ZR, ZB), sp_n, loc_s); place(wound_bm, ID + '_wound', _p1_cord_mat(), sp_n, loc_s)
  place(bar_bm, ID + '_crossbar', oak, bar_n, loc_b)
  for i, k in enumerate(knots): place(k, ID + '_knot%d' % (i + 1), _p1_cord_mat(), bar_n, loc_b)   # the knots ride with the bar
  for i, r_ in enumerate(runs): place(r_, ID + '_cordrun%d' % (i + 1), _p1_cord_mat(), cd_n, loc_s)
  info['parts'] += ['spindle (split foot, cord hole)', 'flint borer', 'sinew lashing', 'stone flywheel', 'wound rawhide cord', 'oak crossbar', 'cord runs and stop knots']
  # ---------------------------------------------------------------- use points
  tool_point('hold', tuple(P((0.075, 0, z_b))), 'hold', grip_axis=list(D((1, 0, 0))), grip='overhand', note='fingers either side of the spindle; press the bar down')
  hole_exits = [list(P(hA[0])), list(P(hB[0]))]
  tool_point('spin', tuple(P((0, 0, (z_f + z_b) / 2))), 'spin', target='spindle', bar='bar', cords='cord', flywheel=ID + '_flywheel', axis=list(ax),
             ends=[list(P(e)) for e in ends], leaves=[list(P(l)) for l in leaves], hole_exits=hole_exits, wrap_r=rc, wound_turns=N_turns, cord_len_m=round(cord_len, 4), min_gap_mm=5)
  tool_point('bore', tuple(P((0, 0, 0))), 'pierce', tip=list(P((0, 0, 0.0002))), dir=list(D((0, 0, -1))), max_mm=6, part=ID + '_point')
  tool_point('bind', tuple(P((r_s(0.03), 0, 0.03))), 'bind', wraps=[ID + '_wrap'], parts=[ID + '_point', ID + '_shaft'], thread_mm=[ha * 2000, hb_ * 2000])
  # ---------------------------------------------------------------- with it: shell bead blanks and a spare borer, put down in front
  tipw = P((0, 0, 0)); shell = _p1_shell_mat()
  n = content('blanks', 'shell bead blanks (one started, one bored)', 'tool', ['hold', 'bore', 'string'], ROOT, (tipw.x + 0.03, tipw.y - 0.115, 0.0))
  spots = [(0.0, 0.0, 0.0084, 'blank'), (0.024, 0.006, 0.0078, 'blank'), (0.012, -0.020, 0.0090, 'started'), (0.040, -0.016, 0.0072, 'bored'), (-0.020, -0.012, 0.0081, 'blank')]
  for k, (x, y, r, kind) in enumerate(spots):
    t_ = 0.0026 + 0.0004 * g_.random()
    if kind == 'bored':
      lp = [(0.0012, 0.0), (r * 0.97, 0.0), (r, t_ * 0.5), (r * 0.97, t_), (0.0012, t_), (0.0009, t_ * 0.5)]
      bm_ = _p1_revolve_loop(lp[::-1], 28)
    else:
      prof = [(0, 0.0), (r * 0.96, 0.0), (r, t_ * 0.5), (r * 0.95, t_)] + ([(0.0016, t_), (0.0, t_ - 0.0009)] if kind == 'started' else [(0.0, t_)])
      bm_ = bm_lathe(prof, 24)
    ph = g_.uniform(0, 6.28)
    for v in bm_.verts:   # chipped round, not turned
      a = math.atan2(v.co.y, v.co.x); rr = math.hypot(v.co.x, v.co.y)
      if rr > 0.003 and kind != 'bored': s = 1 + 0.06 * math.sin(7 * a + ph) + 0.035 * math.sin(11 * a + 2 * ph); v.co.x *= s; v.co.y *= s
    bmesh.ops.translate(bm_, verts=bm_.verts[:], vec=(x, y, 0.0)); mesh_obj(n.name + '_b%d' % k, bm_, shell, parent=n)
  c_use(n, 'hold', (0.0, 0.0, 0.003)); c_use(n, 'bore', (0.012, -0.020, 0.0028), normal=[0, 0, 1])
  n2 = content('spare_point', 'spare flint borer', 'tool', ['hold', 'fit'], ROOT, (tipw.x + 0.095, tipw.y - 0.125, 0.0), (0, 0, 0.6), fits_item=ID + '_spindle')
  sp2 = knapped('spare', L_pt * 0.95, W_pt * 0.95, T_pt * 0.95, _e1_flint(), at=(-L_pt * 0.47, 0, T_pt * 0.95 / 2), base=0.42, scars=26, parent=n2)
  lo2 = min(v.co.z for v in sp2.data.vertices)
  for v in sp2.data.vertices: v.co.z -= lo2
  c_use(n2, 'hold', (0, 0, 0.003))
  # the bar's travel and the spindle's turns per stroke come from the cord (use_check recomputes and sweeps them)
  info['pump'] = {'cord_len_m': round(cord_len, 4), 'wrap_r_mm': round(rc * 1000, 2), 'turns': N_turns, 'phi_deg': round(math.degrees(phi), 1)}
  KIND = 'tool'; era_meta(era='I', type='pump_drill', stable_margin_m=0.005, mass_kg=0.85, front=[0, -1], rest='ground', note='bead maker\'s drill: bores shell, stone and bone beads')
R_['pump_drill'] = pump_drill
