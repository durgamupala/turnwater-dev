# Spiral galaxy generator: a neighbouring galaxy seen through Veyra's telescopes ("the wider galaxy", Beyond era),
# photographed the way telescope colour photos show galaxies. Invented galaxies: no real galaxy is copied; the look
# follows from the stellar populations, dust and density-wave physics below.
#   python3 galaxy.py NAME OUT_DIR [RES]      (galaxies in galaxies.json)
# Physics (sources: Binney & Tremaine, Galactic Dynamics 2008; Freeman 1970; Kennicutt 1981; Seigar & James 1998;
# Roberts 1969; Cardelli, Clayton & Mathis 1989):
#   - old stars: exponential disk Sigma(R) = Sigma0 exp(-R/Rd) with sech^2(z/hz) layers, truncated near 4.5 Rd;
#     bulge: de Vaucouleurs (Sersic n = 4) spheroid, flattened q; bulge-to-total light B/T sets the type
#   - spiral arms: a two-armed density wave, logarithmic spiral of pitch angle phi; tighter arms in bulgier
#     galaxies (pitch falls with B/T, Kennicutt 1981 / Seigar & James 1998): the gate measures both
#   - young blue stars and H II regions (pink H-alpha knots) are born where gas is compressed on the arms; the
#     dust lane sits on the arms' inner (upstream) edge where the gas is shocked (Roberts 1969)
#   - dust: thinner layer than the stars (hd ~ hz / 2.5), extinction rising to blue (A_B : A_V : A_R ~ 1.32 : 1 : 0.75,
#     CCM 1989), so the near side of an inclined disk shows dark lanes and the bulge looks reddened behind them
#   - the camera integrates emission through dust along each line of sight (ray march), then adds foreground stars
#     of Veyra's own galaxy, faint background galaxies, sky noise, and an asinh display stretch
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
TAU_RGB = np.array([0.75, 1.0, 1.32], np.float32)   # A_R/A_V, A_V/A_V, A_B/A_V


def pitch_from_bt(bt):
  """empirical pitch angle (deg) of the arms for a bulge-to-total light ratio: Sa (B/T ~0.4) ~10 deg, Sc (~0.05) ~26 deg"""
  return 28.0 - 45.0 * bt


def fbm2(n, beta, rng):
  k = np.fft.fftfreq(n); kx, ky = np.meshgrid(k, k, indexing='ij'); kk = np.sqrt(kx ** 2 + ky ** 2); kk[0, 0] = 1
  f = np.fft.ifft2(np.exp(2j * np.pi * rng.random((n, n))) * kk ** (-beta / 2)).real
  return ((f - f.mean()) / f.std()).astype(np.float32)


class Galaxy:
  def __init__(s, G, rng):
    s.G = G; s.Rd = G['Rd_kpc']; s.hz = G.get('hz_kpc', 0.3); s.hd = s.hz / G.get('dust_thin', 2.5)
    s.Re = G['bulge_Re_kpc']; s.q = G.get('bulge_q', 0.65); s.bt = G['bt']
    s.pitch = math.radians(G.get('pitch_deg', pitch_from_bt(s.bt))); s.m = G.get('arms', 2)
    s.Rt = G.get('trunc_Rd', 4.5) * s.Rd; s.R0 = G.get('arm_R0_Rd', 0.6) * s.Rd
    s.dphi = math.radians(G.get('dust_lead_deg', 18.0))    # dust lane upstream of the stellar arm crest (gas shock first)
    # turbulence on the disk (flocculent arm spurs, patchy dust): one 2D field in units of kpc over a 12 Rd box
    s.box = 12 * s.Rd; s.N = 512; s.tx = fbm2(s.N, 2.6, rng); s.td = fbm2(s.N, 2.2, rng)
    # H II regions: clusters born on arm crests (log-normal sizes), a few hundred
    nh = int(G.get('hii', 400)); R_ = s.Rd * (0.6 + rng.gamma(2.2, 0.9, nh)); R_ = R_[R_ < 0.9 * s.Rt]
    k_ = rng.integers(0, s.m, len(R_)); th = np.log(R_ / s.R0) / math.tan(s.pitch) + 2 * np.pi * k_ / s.m + rng.normal(0, 0.12, len(R_))
    s.hii = np.stack([R_ * np.cos(th), R_ * np.sin(th), np.exp(rng.normal(math.log(0.08 * s.Rd / 3), 0.5, len(R_))), rng.lognormal(0, 0.8, len(R_))], 1)
    # (15 Dec) stars form in giant complexes, not one by one: real arms show H II regions in clumps of a few knots of
    # very different sizes and a scatter of blue OB clusters along and just past the crest (not an even bead string).
    # Drawn after the fields above, so the disk, arms and dust texture stay the same for a given seed.
    s.clump = G.get('hii_clump', 0)
    if s.clump > 0:
      nc = len(s.hii); kids = []
      for x0, y0, r0, l0 in s.hii:
        for _ in range(int(rng.integers(0, 2 * s.clump + 1))):   # 0..2c satellite knots round each complex
          d_ = abs(rng.normal(0, 0.035 * s.Rd)); a_ = rng.uniform(0, 2 * np.pi)
          kids.append((x0 + d_ * math.cos(a_), y0 + d_ * math.sin(a_), r0 * math.exp(rng.normal(-0.4, 0.6)), l0 * rng.lognormal(-1.0, 0.9)))
      if kids: s.hii = np.concatenate([s.hii, np.array(kids, np.float64)], 0)
    s.ob = np.zeros((0, 4))
    nob = int(G.get('ob_clusters', 0))
    if nob:   # OB associations: young clusters on the arms, born at the shock (dust lane) and drifting downstream as they age
      R_ = s.Rd * (0.6 + rng.gamma(2.2, 0.9, nob)); R_ = R_[R_ < 0.95 * s.Rt]
      k_ = rng.integers(0, s.m, len(R_)); age = rng.random(len(R_))
      th = np.log(R_ / s.R0) / math.tan(s.pitch) + 2 * np.pi * k_ / s.m + rng.normal(0, G.get('ob_spread', 0.2), len(R_)) + (age - 0.3) * 0.25
      s.ob = np.stack([R_ * np.cos(th), R_ * np.sin(th), np.exp(rng.normal(math.log(0.012 * s.Rd), 0.4, len(R_))), rng.lognormal(-0.2, 0.7, len(R_))], 1)   # lognormal, not a power law: a few very bright knots swung the near/far dust test
    s.fil = None
    if G.get('dust_fil', 0) > 0:   # thin dense dust filaments (sheared by the differential rotation into arm-parallel lanes)
      f_ = fbm2(1024, 2.0, rng); s.fil = (np.exp(-np.abs(f_) / 0.35) - 0.3).astype(np.float32)
    # bulge normalisation so that integrated bulge light / total = B/T (disk total = 2 pi Sigma0 Rd^2 with Sigma0 = 1)
    disk_tot = 2 * math.pi * s.Rd ** 2 * (1 - (1 + s.Rt / s.Rd) * math.exp(-s.Rt / s.Rd))
    s.bnorm = 1.0; bulge_tot = s._bulge_total(); s.bnorm = s.bt / (1 - s.bt) * disk_tot / bulge_tot
    s.young_frac = G.get('young_frac', 0.22)

  def _bulge_total(s):
    r = np.linspace(0, 12 * s.Re, 4000); dr = r[1] - r[0]
    return float((4 * math.pi * r ** 2 * s.bnorm * np.exp(-7.669 * ((r / s.Re) ** 0.25 - 1)) / (r / s.Re + 0.05) ** 0.6).sum() * dr * s.q)

  def tex(s, f, X, Y):
    i = ((X / s.box + 0.5) * s.N).astype(np.int64) % s.N; j = ((Y / s.box + 0.5) * s.N).astype(np.int64) % s.N; return f[i, j]

  def arm(s, R, th, lead=0.0):
    """density-wave crest strength in [0, 1]: 1 on the log-spiral crest (shifted by lead), falling off in phase"""
    ph = s.m * (th - np.log(np.maximum(R, 1e-3) / s.R0) / math.tan(s.pitch)) + s.m * lead
    return (0.5 + 0.5 * np.cos(ph)) ** s.G.get('arm_sharp', 4.0)

  def fields(s, X, Y, Z):
    """emission (old, young, bulge) and dust density at points (kpc)"""
    R = np.hypot(X, Y); th = np.arctan2(Y, X)
    trunc = 1 / (1 + np.exp((R - s.Rt) / (0.4 * s.Rd)))   # disk break: a soft edge, not a cut
    disk = np.exp(-R / s.Rd) * trunc / np.cosh(Z / s.hz) ** 2 / (2 * s.hz)
    a = s.arm(R, th); tx = s.tex(s.tx, X, Y); td = s.tex(s.td, X, Y)
    ring = np.clip((R - 0.5 * s.Rd) / (0.4 * s.Rd), 0, 1)                  # no arms inside the bulge (inner Lindblad region)
    old = disk * (1 + 0.25 * a * ring)                                          # old stars respond weakly to the wave
    young = np.exp(-R / (s.G.get('young_Rd', 1.6) * s.Rd)) * trunc / np.cosh(Z / (0.5 * s.hz)) ** 2 / s.hz * ring * s.young_frac * a * np.exp(0.8 * tx) * 3.0   # young stars: longer scale length (disks grow inside-out), thinner layer
    rb = np.sqrt(R ** 2 + (Z / s.q) ** 2)
    bulge = s.bnorm * np.exp(-7.669 * ((rb / s.Re) ** 0.25 - 1)) / (rb / s.Re + 0.05) ** 0.6
    ad = s.arm(R, th, lead=-s.dphi)
    dust = np.exp(-R / (1.3 * s.Rd)) * trunc / np.cosh(Z / s.hd) ** 2 / (2 * s.hd) * (0.35 + 1.6 * ad * ring) * np.exp(0.5 * td) * (R > 0.25 * s.Rd)
    if s.fil is not None:
      fl = s.fil[((X / s.box + 0.5) * 1024).astype(np.int64) % 1024, ((Y / (0.5 * s.box) + 0.5) * 1024).astype(np.int64) % 1024]   # stretched along y: lanes, not blobs
      dust = dust * np.exp(s.G['dust_fil'] * fl)
    return old, young, bulge, dust

  def hii_em(s, X, Y, Z):
    out = np.zeros(X.shape, np.float32)
    for x0, y0, r0, l0 in s.hii:
      d2 = ((X - x0) ** 2 + (Y - y0) ** 2) / r0 ** 2 + (Z / (0.6 * s.hd)) ** 2
      m_ = d2 < 9
      if m_.any(): out[m_] += l0 * np.exp(-d2[m_]) / r0 ** 2
    return out * s.G.get('hii_gain', 0.004)


def splat(out, pts, Xp, Yp, x2pix, pix, col_f):
  """add thin-layer Gaussian knots (x0, y0, r0, l0 in the disk plane) to out (H, W) at plane coords Xp, Yp; only a
  window round each knot is touched (the full-frame loop per knot per ray sample was most of the render time)"""
  H, W = out.shape
  for x0, y0, r0, l0 in pts:
    cx, cy = x2pix(x0, y0); h = int(3.2 * r0 / pix) + 2
    i0, i1, j0, j1 = max(int(cy) - h, 0), min(int(cy) + h + 1, H), max(int(cx) - h, 0), min(int(cx) + h + 1, W)
    if i0 >= i1 or j0 >= j1: continue
    d2 = ((Xp[i0:i1, j0:j1] - x0) ** 2 + (Yp[i0:i1, j0:j1] - y0) ** 2) / r0 ** 2
    out[i0:i1, j0:j1] += col_f * l0 * np.exp(-np.minimum(d2, 30)) / r0 ** 2


def render(g, inc_deg, pa_deg, res, rng, ns=96, fov_Rd=10.0):
  """ray-march the disk; returns linear RGB image (H, W, 3) and per-population linear maps for the gates"""
  G = g.G; W = res; H = int(res * 0.75); ci, si = math.cos(math.radians(inc_deg)), math.sin(math.radians(inc_deg))
  span = fov_Rd * g.Rd; u = (np.arange(W) + 0.5 - W / 2) / W * span; v = (np.arange(H) + 0.5 - H / 2) / W * span
  U, V = np.meshgrid(u, v); pa = math.radians(pa_deg); Ur = U * math.cos(pa) + V * math.sin(pa); Vr = -U * math.sin(pa) + V * math.cos(pa)
  # sample each ray around where it crosses the disk plane (Z = 0 at s0 = Vr tan i), over the bulge's and layers'
  # thickness seen along the slant (a fixed window missed the outer disk of near face-on galaxies)
  s0 = Vr * si / max(ci, 0.05); L = min(max(4 * g.hz, 3 * g.Re) / max(ci, 0.05), 6 * g.Rd)
  sv = np.linspace(L, -L, ns); ds = sv[0] - sv[1]   # observer at +s
  cols = {'old': np.array(G.get('col_old', [1.0, 0.86, 0.68]), np.float32), 'bulge': np.array(G.get('col_bulge', [1.0, 0.80, 0.55]), np.float32),
          'young': np.array(G.get('col_young', [0.55, 0.72, 1.0]), np.float32), 'hii': np.array(G.get('col_hii', [1.0, 0.38, 0.6]), np.float32)}
  img = np.zeros((H, W, 3), np.float32); tau = np.zeros((H, W, 3), np.float32); kap = G.get('dust_kappa', 2.2)
  mp = {k: np.zeros((H, W), np.float32) for k in ('old', 'young', 'bulge', 'hii')}
  tau_mid = None
  for s_ in sv:
    # galaxy frame: X along the major axis, the disk normal tilted toward the observer by inc
    sp = s0 + s_; X = Ur; Y = Vr * ci + sp * si; Z = -Vr * si + sp * ci
    if tau_mid is None and s_ <= 0: tau_mid = tau.copy()   # Z = s_ cos i: the mid-plane is crossed at s_ = 0
    old, young, bulge, dust = g.fields(X, Y, Z)
    dt = dust * kap * ds; att = np.exp(-(tau + 0.5 * dt[..., None] * TAU_RGB))
    for k, e in (('old', old), ('young', young), ('bulge', bulge)):
      img += (e * ds)[..., None] * cols[k] * att; mp[k] += e * ds
    tau += dt[..., None] * TAU_RGB
  # H II regions and OB clusters lie in a layer much thinner than the dust (0.6 hd): integrated along the slant they are
  # their surface density / cos i at the plane crossing (X, Y) = (Ur, Vr / cos i), behind the near half of the dust
  ci_ = max(ci, 0.05); Yp = Vr / ci_; pix = span / W; cp, sp_ = math.cos(pa), math.sin(pa)
  def x2pix(x0, y0):
    ur, vr = x0, y0 * ci_; uu = ur * cp - vr * sp_; vv = ur * sp_ + vr * cp
    return uu / pix + W / 2 - 0.5, vv / pix + H / 2 - 0.5
  att_mid = np.exp(-tau_mid)
  hm = np.zeros((H, W), np.float32); splat(hm, g.hii, Ur, Yp, x2pix, pix, math.sqrt(math.pi) * 0.6 * g.hd / ci_ * G.get('hii_gain', 0.004))
  img += hm[..., None] * cols['hii'] * att_mid; mp['hii'] += hm
  if len(g.ob):
    om = np.zeros((H, W), np.float32); splat(om, g.ob, Ur, Yp, x2pix, pix, G.get('ob_gain', 0.02) / ci_)
    img += om[..., None] * np.array(G.get('col_ob', [0.62, 0.78, 1.0]), np.float32) * att_mid; mp['young'] += om
  return img, mp, tau, Ur, Vr


def photo(lin, rng, G, res):
  H, W = lin.shape[:2]; kr = W / 1024
  st = np.zeros((H, W, 3), np.float32)
  nfs = int(G.get('field_stars', 600) * (W * H) / (1024 * 768))
  for _ in range(nfs):   # foreground stars of Veyra's own galaxy
    t_ = rng.uniform(3500, 9000); col = np.array((1.0, min(1, 0.55 + t_ / 20000), min(1, 0.2 + t_ / 11000)), np.float32)
    y, x = int(rng.uniform(0, H)), int(rng.uniform(0, W)); st[y, x] += (rng.pareto(1.2) + 0.03) * 0.25 * col * kr ** 2
  for _ in range(int(G.get('bg_galaxies', 120) * W * H / (1024 * 768))):   # faint background galaxies: tiny smudges
    y, x = int(rng.uniform(2, H - 2)), int(rng.uniform(2, W - 2)); st[y - 1:y + 2, x - 1:x + 2] += rng.uniform(0.002, 0.01) * np.array((1.0, 0.9, 0.75), np.float32)
  fy = np.fft.fftfreq(H)[:, None]; fx = np.fft.rfftfreq(W)[None, :]
  def blur(a, sig):   # Gaussian blur (no scipy on the pod image)
    if sig < 2.0:   # (15 Dec) small sigmas spatially: an FFT Gaussian at ~1 px rings, and the asinh stretch lifted the
      # ringing into dashed bars along rows and columns through bright stars (LESSONS 13 Dec, comets; same here)
      h_ = int(math.ceil(3 * sig)); w_ = np.exp(-np.arange(-h_, h_ + 1) ** 2 / (2 * sig ** 2)); w_ = (w_ / w_.sum()).astype(np.float32)
      for ax_ in (0, 1):
        pad = [(0, 0)] * a.ndim; pad[ax_] = (h_, h_); ap = np.pad(a, pad, mode='edge'); n_ = a.shape[ax_]
        a = sum(w * np.take(ap, np.arange(k, k + n_), axis=ax_) for k, w in enumerate(w_))
      return a.astype(np.float32)
    g_ = np.exp(-2 * (np.pi * sig) ** 2 * (fx ** 2 + fy ** 2))
    return np.stack([np.fft.irfft2(np.fft.rfft2(a[..., c]) * g_, s=(H, W)) for c in range(3)], -1).astype(np.float32)
  st = blur(st, max(0.9, 1.0 * kr)) * 6
  if os.environ.get('SPRITE') == '1': st = st * 0   # billboard for the game sky (space/sprite.py)
  lin = blur(lin, G.get('seeing_px', 0.8) * kr)
  lin = lin / np.percentile(lin.max(-1), G.get('pct', 99.7)) * G.get('gain', 0.9) + st
  # optics wing: a few per cent of the light in a wide halo round the bright core (every real photo)
  halo = blur(lin, 18 * kr); lin = (1 - G.get('halo', 0.12)) * lin + G.get('halo', 0.12) * halo
  y = lin.mean(-1, keepdims=True); S = G.get('stretch', 0.06); s = np.arcsinh(y / S) / np.arcsinh(1 / S)
  out = lin / np.maximum(y, 1e-6) * s
  out = out + (s - out.mean(-1, keepdims=True)) * np.clip((s - 0.5) / 0.5, 0, 1) ** 1.5 * G.get('white', 0.6)   # bright core saturates to white
  g_ = out.mean(-1, keepdims=True); out = g_ + (out - g_) * G.get('sat', 0.75)
  # (15 Dec) shoulder instead of a hard clip: the open spiral's core clipped to a flat white disc with a sharp rim (a
  # render tell); a stretched photo's core rolls off into white over many pixels
  K = G.get('knee', 0.0)
  if K > 0: out = np.where(out > K, K + (1 - K) * np.tanh((out - K) / (1 - K)), out)
  if os.environ.get('SPRITE') != '1': out = out + G.get('sky', 0.03) + G.get('noise', 0.012) * kr * rng.standard_normal((H, W, 1)).astype(np.float32)
  return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def faceon_stats(g, n=256):
  """face-on surface maps (no dust) for the gates: disk scale length, B/T, spiral pitch, H II on the arms"""
  ext = 5 * g.Rd; ax = (np.arange(n) + 0.5) / n * 2 * ext - ext; X, Y = np.meshgrid(ax, ax, indexing='ij')
  zs = np.linspace(-4 * g.hz, 4 * g.hz, 41); dz = zs[1] - zs[0]
  maps = {k: np.zeros((n, n)) for k in ('old', 'young', 'bulge', 'hii')}
  for z_ in zs:
    Z = np.full_like(X, z_); o, y_, b, _ = g.fields(X, Y, Z)
    maps['old'] += o * dz; maps['young'] += y_ * dz; maps['bulge'] += b * dz
  # thin H II layer: its z integral is sqrt(pi) 0.6 hd (same as hii_em summed over z); the grid is X down rows, Y across
  hm = np.zeros((n, n)); px_ = ax[1] - ax[0]
  splat(hm, g.hii, X, Y, lambda x0, y0: ((y0 + ext) / px_ - 0.5, (x0 + ext) / px_ - 0.5), px_, math.sqrt(math.pi) * 0.6 * g.hd * g.G.get('hii_gain', 0.004))
  maps['hii'] = hm
  # the bulge reaches far above the disk: integrate it on its own over a deep column
  zb = np.linspace(-6 * g.Re, 6 * g.Re, 121); db = zb[1] - zb[0]; maps['bulge'][:] = 0
  for z_ in zb:
    maps['bulge'] += g.fields(X, Y, np.full_like(X, z_))[2] * db
  R = np.hypot(X, Y); th = np.arctan2(Y, X); da = (ax[1] - ax[0]) ** 2
  rb = np.arange(0.25, 4.5, 0.25) * g.Rd; prof = []; ph2 = []
  for k in range(len(rb) - 1):
    m_ = (R >= rb[k]) & (R < rb[k + 1]); prof.append(float(maps['old'][m_].mean()))
    w = maps['young'][m_]; ph2.append(float(np.angle((w * np.exp(-1j * g.m * th[m_])).sum())) if w.sum() > 0 else 0.0)
  rc = 0.5 * (rb[1:] + rb[:-1])
  tot_light = {k: float(v.sum() * da) for k, v in maps.items()}
  # H II flux within +-45 deg (m=2 phase +-90 deg) of the young-star arm crest
  crest = g.arm(R, th)   # same crest function
  hii_on = float((maps['hii'] * (crest > 0.5 ** 4 * 0.9)).sum() / max(maps['hii'].sum(), 1e-12))
  return {'Rd_kpc': g.Rd, 'bt_in': g.bt, 'pitch_in_deg': math.degrees(g.pitch), 'pitch_bt_deg': pitch_from_bt(g.bt), 'arms': g.m,
          'r_kpc': rc.tolist(), 'old_profile': prof, 'young_phase_m': ph2,
          'light': tot_light, 'hii_on_arms': hii_on, 'trunc_kpc': g.Rt}


if __name__ == '__main__':
  # GAL_VIEW (15 Dec, three-view pre-check, as qa/views.sh VIEWS=frame): v1 as built; v2 framed wider (the galaxy fills
  # 0.85 of its v1 size); v3 the telescope sees the disk 8 deg more tilted. Writes NAME.vN.png and NAME.vN_stats.json
  # (empty or unset: NAME.png as before). The photo step keeps its own seed, so every view has the same field stars.
  name, OUT = sys.argv[1], sys.argv[2]; res = int(sys.argv[3]) if len(sys.argv) > 3 else 768
  G = dict(json.load(open(os.path.join(HERE, 'galaxies.json')))['galaxies'][name]); os.makedirs(OUT, exist_ok=True)
  VIEW = os.environ.get('GAL_VIEW', ''); tag = name + ('.' + VIEW if VIEW else '')
  if VIEW == 'v2': G['fov_Rd'] = G.get('fov_Rd', 10.0) / 0.85
  elif VIEW == 'v3': G['inc_deg'] = min(G['inc_deg'] + 8, 85)
  elif VIEW not in ('', 'v1'): sys.exit('GAL_VIEW must be v1, v2 or v3')
  rng = np.random.default_rng(G['seed']); g = Galaxy(G, rng)
  lin, mp, tau, Ur, Vr = render(g, G['inc_deg'], G.get('pa_deg', 0.0), res, rng, ns=int(os.environ.get('GAL_NS', 64)), fov_Rd=G.get('fov_Rd', 10.0))
  from PIL import Image
  img_ = photo(lin, np.random.default_rng(G['seed'] + 7), G, res)
  if os.environ.get('SPRITE') == '1':
    from sprite import to_rgba; Image.fromarray(to_rgba(img_), 'RGBA').save(os.path.join(OUT, tag + '.sprite.png')); sys.exit(0)
  Image.fromarray(img_).save(os.path.join(OUT, tag + '.png'))
  st = faceon_stats(g)
  # inclined view: near side (dust in front of the bulge light) vs far side across the major axis, centre band
  H, W = lin.shape[:2]; band = slice(int(W * 0.35), int(W * 0.65)); yl = lin.mean(-1)
  # the near side of a disk tilted toward +s is at negative v (screen top) for the frame above: compare halves
  ci_ = math.cos(math.radians(G['inc_deg'])); win = (np.abs(Ur) < 1.0 * g.Rd) & (np.abs(Vr) > 0.25 * g.Rd * ci_) & (np.abs(Vr) < 1.5 * g.Rd * ci_)
  top = float(yl[win & (Vr < 0)].sum()); bot = float(yl[win & (Vr > 0)].sum())
  st['near_far_ratio'] = min(top, bot) / max(top, bot, 1e-12); st['inc_deg'] = G['inc_deg']
  core = yl[int(H * 0.47):int(H * 0.53), int(W * 0.47):int(W * 0.53)]; armw = mp['young'] / np.maximum(mp['old'] + mp['bulge'], 1e-9)
  ys, xs = np.unravel_index(np.argsort(armw.ravel())[-2000:], armw.shape)
  def br(a): r_, b_ = a[..., 0].sum(), a[..., 2].sum(); return float(r_ / max(b_, 1e-12))
  st['core_red_blue'] = br(lin[int(H * 0.47):int(H * 0.53), int(W * 0.47):int(W * 0.53)]); st['arm_red_blue'] = br(lin[ys, xs][None])
  st['tau_V_median_disk'] = float(np.median(tau[..., 1][win]))
  json.dump(st, open(os.path.join(OUT, tag + '_stats.json'), 'w'), indent=1)
  print('GALAXY', tag, 'Rd %.1f kpc' % g.Rd, 'B/T %.2f' % g.bt, 'pitch %.1f deg' % math.degrees(g.pitch), 'inc %d' % G['inc_deg'])
