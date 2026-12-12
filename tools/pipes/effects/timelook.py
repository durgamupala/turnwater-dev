# Time-power looks (Freeze, Rewind, Echo, Unmaking). Each look is built ONLY from things real cameras and real light
# do, so it reads as something that happened in front of a lens, not a CGI filter:
#   Freeze   = schlieren photography + a 1/100000 s shutter: the air itself becomes visible. Heat above a fire, breath,
#              wind and the wake of anything moving show as frozen glassy ripples (refractive-index gradients through a
#              knife edge), airborne specks turn into sharp sunlit points, colour cools slightly (no warm motion).
#   Rewind   = a Harris shutter run backwards: red, green and blue are exposed at three different moments, so anything
#              still stays neutral and anything moving splits into red/green/blue ghosts that lead it the way it came;
#              plus a reverse long-exposure trail (light streaks ahead of motion, fading into the past).
#   Echo     = chronophotography (one plate, a strobe every interval): ghosts of other moments stacked by lighten
#              blend, each older one dimmer and warmer (tungsten-to-candle colour temperature drop), roots of light
#              drawn as light-painting strokes between them.
#   Unmaking = a front that moves through an object: behind it the material loses its structure and falls as fine
#              dust (real settling, Stokes drag), the front edge glows like an incandescent filament (blackbody, cool
#              white ~3200 K), nothing explodes and nothing is blue sci-fi glow.
# Reference implementation in numpy (frames HxWx3 float 0..1, sRGB). The engine port takes the parameters from
# looks.json; judge_looks.py checks every look on REAL footage frames.
import numpy as np, json, os


def lin(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055)
def blur(a, r):
  if r <= 0: return a
  from scipy.ndimage import gaussian_filter
  return gaussian_filter(a, (r, r, 0) if a.ndim == 3 else r)
def luma(a): return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722

# ---- camera-motion compensation. In the game the powers act on things that MOVE IN THE WORLD; a moving camera must
# not smear the whole frame (round-1 judge: rewind/echo on walking footage = full-frame RGB split / ghosting,
# 'world unreadable' + 'stock glitch look'). Each other moment is warped onto frame t with a global zoom + shift
# (the engine has exact camera matrices, so it gets this for free).
# How the zoom + shift is found (round 2, duet/timelook-align-zoom): a synthetic zooming camera with one small thrown
# ember showed the old estimator (phase correlation on a 2% zoom grid, 4 px shift steps) locking onto the EMBER, not
# the wall: a sharp-edged mover is a clean translation, a slightly mis-zoomed background is not, so the ember's
# correlation peak won and the whole wall split into colours in Rewind. Now: (1) candidates = no motion + the best
# phase-correlation peaks over a 1% zoom grid (0.85..1.18), (2) each candidate is refined by Gauss-Newton on
# (log zoom, dy, dx) with Tukey weights (IRLS), so pixels that disagree with the majority (the mover) get weight 0,
# (3) the candidate whose warp leaves the lowest median residual wins (the camera is what MOST of the frame agrees
# on), (4) it is refined coarse-to-fine to sub-pixel. A mover covering more than about half the frame is truly
# ambiguous from pixels alone (it IS the majority); tests.py plants one and the Rewind check catches it.
_AL = {}
def _shift_zoom(img, z, dy, dx, cval=None):
  # out(o) = img(c + (o - c - d) / z): zoom by z about the centre, then shift by d
  from scipy.ndimage import affine_transform
  H, W = img.shape[:2]; c = np.array([H / 2, W / 2]); m = np.array([1 / z, 1 / z]); off = c - m * c - np.array([dy, dx]) / z
  kw = dict(order=1, mode='nearest') if cval is None else dict(order=1, mode='constant', cval=cval)
  if img.ndim == 2: return affine_transform(img, m, off, **kw)
  return np.stack([affine_transform(img[..., k], m, off, **kw) for k in range(img.shape[2])], -1)
def _pc(a, b, n=1):
  # phase correlation: the n strongest peaks (score, dy, dx) of the shift that best lays b onto a
  A = np.fft.fft2(a - a.mean()); B = np.fft.fft2(b - b.mean()); R = A * np.conj(B); R /= np.abs(R) + 1e-9
  r = np.fft.ifft2(R).real; H, W = a.shape; out = []
  for _ in range(n):
    i = np.unravel_index(np.argmax(r), r.shape); dy, dx = (i[0] if i[0] < H // 2 else i[0] - H), (i[1] if i[1] < W // 2 else i[1] - W)
    out.append((float(r[i]), dy, dx)); r[max(0, i[0] - 2):i[0] + 3, max(0, i[1] - 2):i[1] + 3] = -1   # suppress, take the next peak
  return out[0] if n == 1 else out
def _down(a, k):
  if k <= 1: return a
  from scipy.ndimage import gaussian_filter
  return gaussian_filter(a, 0.5 * k)[::k, ::k]
def _resid(a, b, p):
  # median |a - warped b| over pixels the warp actually covers (robust: a minority of movers does not move it)
  v = _shift_zoom(np.ones_like(b), *p, cval=0.0) > 0.999
  if v.mean() < 0.4: return np.inf
  return float(np.median(np.abs(a - _shift_zoom(b, *p))[v]))
def _lk(a, b, p, iters=20):
  # Gauss-Newton on (log z, dy, dx) of out(o) = b(c + (o - c - d)/z) ~ a, Tukey-weighted (IRLS)
  H, W = a.shape; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); lz, dy, dx = np.log(p[0]), float(p[1]), float(p[2])
  for _ in range(iters):
    z = np.exp(lz); wb = _shift_zoom(b, z, dy, dx); v = _shift_zoom(np.ones_like(b), z, dy, dx, cval=0.0) > 0.999
    if v.mean() < 0.3: break
    gy, gx = np.gradient(wb); r = (a - wb)[v]
    J = -np.stack([(gy * (yy - H / 2 - dy) + gx * (xx - W / 2 - dx))[v], gy[v], gx[v]], 1)
    s = 1.4826 * np.median(np.abs(r)) + 1e-4; u = r / (4.685 * s); w = np.where(np.abs(u) < 1, (1 - u * u) ** 2, 0.0)
    Jw = J * w[:, None]; A = Jw.T @ J; A += 1e-6 * np.trace(A) * np.eye(3) + 1e-12 * np.eye(3)
    step = np.linalg.solve(A, Jw.T @ r)
    lz += step[0]; dy += step[1]; dx += step[2]
    if abs(step[0]) < 1e-5 and abs(step[1]) < 0.01 and abs(step[2]) < 0.01: break
  return float(np.exp(lz)), float(dy), float(dx)
def align_params(a, b):
  # (z, dy, dx) that warps luma image b onto luma image a's camera
  H, W = a.shape; top = max(1, int(round(max(H, W) / 480)))       # finest level: about 480 px on the long side
  k = 4 * top; a4, b4 = _down(a, k), _down(b, k); cand = [(1.0, 0.0, 0.0)]
  for z in np.exp(np.arange(np.log(0.85), np.log(1.18) + 1e-9, 0.01)):
    for sc, dy, dx in _pc(a4, _shift_zoom(b4, z, 0, 0), 2): cand.append((sc, z, dy * k, dx * k))
  best = [cand[0]] + [c[1:] for c in sorted(cand[1:], key=lambda c: -c[0])[:6]]
  scored = []
  for p in best:
    q = _lk(a4, b4, (p[0], p[1] / k, p[2] / k)); scored.append((_resid(a4, b4, q), q))
  _, q = min(scored, key=lambda s: s[0]); p = (q[0], q[1] * k, q[2] * k)
  for k in (2 * top, top):
    ak, bk = _down(a, k), _down(b, k); q = _lk(ak, bk, (p[0], p[1] / k, p[2] / k)); p = (q[0], q[1] * k, q[2] * k)
  return p
def align(F, s, t):
  # frame s warped to frame t's camera
  if s == t: return F[s]
  key = (s, t, F[s].shape, float(F[s][::7, ::7].sum()), float(F[t][::7, ::7].sum()))   # content, not list identity
  if key not in _AL: _AL[key] = align_params(luma(F[t]), luma(F[s]))
  z, dy, dx = _AL[key]; return _shift_zoom(F[s], z, dy, dx)

def motion_energy(F, t, span=3):
  # where things move or air churns: temporal variance around frame t, camera motion removed
  lo, hi = max(0, t - span), min(len(F), t + span + 1); L = np.stack([luma(align(F, s, t)) for s in range(lo, hi)]); return L.std(0)

def kelvin_rgb(T):
  # linear sRGB of a blackbody (normalised) via the same CIE path as vrender (import lazily to avoid torch here)
  lam = np.arange(380, 781, 5.0)
  def g(x, mu, s1, s2): s = np.where(x < mu, s1, s2); return np.exp(-0.5 * ((x - mu) / s) ** 2)
  x = 1.056 * g(lam, 599.8, 37.9, 31.0) + 0.362 * g(lam, 442.0, 16.0, 26.7) - 0.065 * g(lam, 501.1, 20.4, 26.2)
  y = 0.821 * g(lam, 568.8, 46.9, 40.5) + 0.286 * g(lam, 530.9, 16.3, 31.1)
  z = 1.217 * g(lam, 437.0, 11.8, 36.0) + 0.681 * g(lam, 459.0, 26.0, 13.8)
  L = lam * 1e-9; B = 1 / L ** 5 / (np.exp(1.4388e-2 / (L * T)) - 1); XYZ = np.array([(B * x).sum(), (B * y).sum(), (B * z).sum()])
  rgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]]) @ XYZ; rgb = np.maximum(rgb, 0); return rgb / rgb.max()

# ---------------- Freeze ----------------
def freeze(F, t, P, seed=1):
  rng = np.random.default_rng(seed); f = lin(F[t]); H, W, _ = f.shape
  # 1. refractive field: smooth noise, strong where the air was moving (heat, wind, wakes) + a weak everywhere-field
  me = motion_energy(F, t); me = blur(me / (me.max() + 1e-6), P.get('heat_blur', 3)) ** 0.7
  n = blur(rng.standard_normal((H, W)), P.get('cell_px', 6) * H / 540) + 0.5 * blur(rng.standard_normal((H, W)), P.get('cell_px', 6) * 0.35 * H / 540)
  n = n / (n.std() + 1e-6); field = n * (P.get('air', 0.15) + me * P.get('heat', 1.0))
  # 2. schlieren: brightness follows the refractive gradient along the knife-edge direction (real schlieren optics)
  a = np.radians(P.get('knife_deg', 35)); gy, gx = np.gradient(field); sch = (gx * np.cos(a) + gy * np.sin(a))
  sch = sch / (np.abs(sch).max() + 1e-6)
  # 3. the same field bends the light behind it (frozen shimmer): displace the image by the gradient
  k = P.get('bend_px', 2.0) * H / 540; yy, xx = np.mgrid[0:H, 0:W]
  sy = np.clip((yy + gy / (np.abs(gy).max() + 1e-6) * k).round().astype(int), 0, H - 1); sx = np.clip((xx + gx / (np.abs(gx).max() + 1e-6) * k).round().astype(int), 0, W - 1)
  out = f[sy, sx]
  # 4. cool the world a little (stopped motion = no warm blur; a high-speed flash is daylight ~5600 K) and hold the
  # brightest specks as crisp points with a short 4-point diffraction star (aperture blades of a real lens)
  wb = kelvin_rgb(P.get('flash_K', 6200)) / kelvin_rgb(P.get('scene_K', 5000)); out = out * (1 + (wb / wb.mean() - 1) * P.get('cool', 0.6))
  out = out * (1 + sch[..., None] * P.get('schlieren', 0.35))
  Y = luma(out); thr = np.percentile(Y, 99.7)
  if P.get('stars', 0.5) > 0:
    pk = np.clip(Y - thr, 0, None); st = np.zeros_like(pk); L_ = int(P.get('star_px', 9) * H / 540)
    for d in range(1, L_):
      w = (1 - d / L_) ** 2
      st[d:] += pk[:-d] * w; st[:-d] += pk[d:] * w; st[:, d:] += pk[:, :-d] * w; st[:, :-d] += pk[:, d:] * w
    out = out + st[..., None] * P.get('stars', 0.5)
  # the moment is lit by one high-speed flash from the viewer: near things (lower frame ~ ground close to camera)
  # catch more of it than far ones (inverse square), the falloff every real flash photo shows
  if P.get('flash', 0) > 0:
    H_ = out.shape[0]; yv = np.linspace(0, 1, H_)[:, None, None]; out = out * (1 - P['flash'] + P['flash'] * (0.55 + 0.9 * yv ** 2))
  # desaturate slightly: colour drains from the frozen world, but light sources keep theirs
  g = luma(out)[..., None]; keep = np.clip((g - 0.6) * 3, 0, 1); out = g + (out - g) * (1 - P.get('drain', 0.25) * (1 - keep))
  return srgb(out)

# ---------------- Freeze on lightning (era I "frozen lightning") ----------------
def shock_radius_m(t_s, E_J_per_m=2e5, rho=1.2):
  # cylindrical strong blast (Sedov-Taylor, line source): r = (E / rho)^(1/4) t^(1/2), ~0.6 m at 1 ms for 2e5 J/m
  # (return-stroke energy 1e5-1e6 J/m, measured channel shocks ~0.5-1 m at 1 ms); weak beyond ~1-2 m (becomes thunder)
  return (E_J_per_m / rho) ** 0.25 * max(t_s, 0.0) ** 0.5

def freeze_bolt(img, channel, px_m, t_ms, P, seed=5):
  # img HxWx3 sRGB frame at the return stroke; channel HxW 0..1 the bolt's luminous core; px_m metres per pixel.
  # What a real high-speed schlieren camera shows an instant after a stroke, held still: the channel stays white-violet
  # hot (30 000 K plasma, its spectrum is N II lines, not orange), and a thin cylindrical SHOCK ring stands around it
  # at the Sedov-Taylor radius, a sharp refractive shell that bends the scene behind it (light + dark knife-edge pair).
  from scipy.ndimage import distance_transform_edt
  rng = np.random.default_rng(seed); f = lin(img); H, W = channel.shape
  r_px = shock_radius_m(t_ms / 1000.0, P.get('E_J_m', 2e5)) / px_m
  d = distance_transform_edt(channel < 0.5)                              # px from the channel
  d = d + blur(rng.standard_normal((H, W)), 4) * P.get('shell_wobble', 0.06) * r_px   # tortuous channel -> lumpy shell
  w = max(1.0, P.get('shell_px', 1.6))
  # density jump at the front: weakens as the blast spreads (overpressure ~ 1/r^2 for a line blast while strong), and
  # the ground reflects it, so nothing is drawn below the ground row (P['ground_row'])
  shell = np.exp(-((d - r_px) / w) ** 2) * min(1.0, (P.get('r_ref_m', 0.6) / max(r_px * P.get('px_m', 1e-9), 1e-6)) ** 2 if P.get('px_m') else 1.0)
  if P.get('ground_row') is not None: shell[int(P['ground_row']):] = 0
  gy, gx = np.gradient(shell); a = np.radians(P.get('knife_deg', 35)); sch = gx * np.cos(a) + gy * np.sin(a)
  sch = sch / (np.abs(sch).max() + 1e-6)
  k = P.get('bend_px', 2.5); yy, xx = np.mgrid[0:H, 0:W]
  sy = np.clip((yy + gy / (np.abs(gy).max() + 1e-6) * k).round().astype(int), 0, H - 1); sx = np.clip((xx + gx / (np.abs(gx).max() + 1e-6) * k).round().astype(int), 0, W - 1)
  out = f[sy, sx] * (1 + sch[..., None] * P.get('schlieren', 0.5))
  # hot gas inside the shell glows faintly (fading with radius), the core keeps the stroke's colour, no blue sci-fi rim
  inner = np.clip(1 - d / max(r_px, 1), 0, 1) ** 3 * P.get('inner_glow', 0.15)
  out = out + inner[..., None] * kelvin_rgb(P.get('gas_K', 9000))[None, None] * f.max()
  g = luma(out)[..., None]; keep = np.clip((g - 0.6) * 3, 0, 1); out = g + (out - g) * (1 - P.get('drain', 0.35) * (1 - keep))
  return srgb(out), r_px

# ---------------- Rewind ----------------
def rewind(F, t, P):
  d = int(P.get('gap', 3)); T = len(F); idx = lambda k: min(T - 1, max(0, k))
  # time runs backwards, so the "later" exposures are earlier frames: R = now, G = d earlier, B = 2d earlier
  r = lin(F[idx(t)])[..., 0]; g = lin(align(F, idx(t - d), t))[..., 1]; b = lin(align(F, idx(t - 2 * d), t))[..., 2]
  out = np.stack([r, g, b], -1)
  # reverse long-exposure trail: the frames we are about to rewind INTO (earlier ones) leave light ahead of motion
  acc = np.zeros_like(out); wsum = 0
  for k in range(1, int(P.get('trail', 8)) + 1):
    w = np.exp(-k / P.get('trail_decay', 3.0)); acc += lin(align(F, idx(t - k), t)) * w; wsum += w
  trail = acc / wsum; out = np.maximum(out, out * (1 - P.get('trail_mix', 0.35)) + trail * P.get('trail_mix', 0.35))
  # rewinding costs light: slight exposure drop toward the frame edges (the moment is being pulled in)
  H, W = out.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]; r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
  out = out * (1 - P.get('pull', 0.25) * np.clip(r2, 0, 1.5)[..., None])
  return srgb(out)

# ---------------- Echo ----------------
def echo(F, t, P):
  T = len(F); n = int(P.get('ghosts', 4)); every = int(P.get('every', 6)); base = lin(F[t]); out = base.copy()
  for k in range(1, n + 1):
    s = t + k * every * P.get('dir', 1)
    if s < 0 or s >= T: break
    gK = P.get('K0', 4500) - k * P.get('K_step', 600)     # each further moment is lit by a cooler, older light
    tint = kelvin_rgb(max(1800, gK)); tint = tint / luma(tint[None, None])[0, 0]
    gh = lin(align(F, s, t)) * tint * (P.get('ghost_gain', 0.75) ** k)
    # lighten blend = what a strobe on one plate records: a ghost shows only where it is brighter than now
    diff = np.clip(luma(gh) - luma(base), 0, None)[..., None]; m = np.clip(diff * P.get('ghost_edge', 6), 0, 1)
    out = out * (1 - m) + np.maximum(out, gh) * m
  return srgb(out)

# ---------------- Unmaking ----------------
def unmaking(rgb, alpha, prog, P, seed=3):
  # rgb HxWx3 sRGB of an object, alpha its mask (render or cut-out), prog 0..1 of the front through it
  rng = np.random.default_rng(seed); H, W = alpha.shape; f = lin(rgb)
  yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
  # the front runs along the thing's own long axis (principal axis of its silhouette), from the end named in P['from']
  # (the newest part: a spear's head before its shaft), with a ragged, grain-following edge
  m = alpha > 0.5; ys, xs = np.nonzero(m); c = np.array([ys.mean(), xs.mean()]); cv = np.cov(np.stack([ys - c[0], xs - c[1]]))
  ev, evec = np.linalg.eigh(cv); ax = evec[:, -1]
  # default 'top': the front starts at the UPPER end, so what is left always stands on the ground (12 Dec CPU sheet on
  # real scans: a bottom-up front left the top half of a jug and a vase hanging in the air). 'start'/'end' force a side.
  fr_ = P.get('from', 'top')
  if fr_ == 'top': ax = np.array([1.0, 0.0])            # straight down the gravity axis (along a stool's long axis its top was left with no legs)
  elif fr_ == 'end': ax = -ax
  proj = (yy - c[0]) * ax[0] + (xx - c[1]) * ax[1]; lo, hi = proj[m].min(), proj[m].max(); u = (proj - lo) / max(hi - lo, 1)
  n = blur(rng.standard_normal((H, W)), 3) * P.get('ragged', 0.06) + blur(rng.standard_normal((H, W)), 0.8) * 0.015
  front = 1 - u + n                                       # higher = unmade earlier
  level = 1.0 - prog * (1 + P.get('ragged', 0.06) * 4)
  gone = (blur((front > level).astype(np.float32), 0.7) > 0.2).astype(np.float32) * (alpha > 0.01)   # antialiased rim goes too (else a ghost outline stays)
  # islands: a ragged front can cut a piece off above it; nothing holds it up, so it goes too (12 Dec test: a table
  # unmade top-down left 3-row slivers of its legs floating over the front)
  from scipy.ndimage import label as _label
  keep = (alpha > 0.5) & (gone < 0.5); lab, n = _label(keep)
  if n > 1:
    ground = set(np.unique(lab[max(0, int(ys.max()) - 2):int(ys.max()) + 1])) - {0}
    float_ = (lab > 0) & ~np.isin(lab, list(ground)); gone = np.maximum(gone, float_.astype(np.float32))
  edge = np.clip(1 - np.abs(front - level) / P.get('edge_w', 0.012), 0, 1) * (alpha > 0.5) * (prog > 0)
  if P.get('bloom', True): edge = np.maximum(edge, blur(edge, 1.5) * 0.6)          # the filament glows into the air around it (bloom)
  out = f * (1 - gone)[..., None]
  # char band (P['char_w'] > 0): just ahead of the front the material is already scorched dark, the way a burning
  # sheet's edge shows black char before its thin orange ember line. fx19 (12 Dec): a white-hot line with bloom over
  # untouched material read to CLIP as a stock game dissolve on every scan (cliche 0.22 vs plain 0.17)
  if P.get('char_w', 0) > 0:
    ch_ = np.clip(1 - (level - front) / P['char_w'], 0, 1) * (front <= level) * (alpha > 0.5) * (prog > 0)
    ch_ = ch_ * (0.6 + 0.4 * blur(rng.random((H, W)), 1.0) / 0.5).clip(0, 1.4)
    out = out * (1 - P.get('char_k', 0.85) * np.clip(ch_, 0, 1))[..., None]
  # incandescent filament line (blackbody) at the front
  out = out + edge[..., None] * kelvin_rgb(P.get('edge_K', 3200)) * P.get('edge_gain', 3.0)
  # dust: what the front passes crumbles into grains that fall freely (fall = 1/2 g t^2 in pixels) from where they were
  # released, fade as they spread, and land on the ground line under the thing, where they build a low heap (the
  # material goes somewhere: nothing vanishes into the air). Time since release comes from how far the front has moved on.
  bot = int(ys.max()); spd = 1 + P.get('ragged', 0.06) * 4; Td = P.get('dust_s', 0.25)       # dust_s: visible fall time as share of prog
  tau = (front - level) / spd                                                               # prog units since this pixel was unmade
  rel = (gone > 0.5) & (tau < Td) & (rng.random((H, W)) < P.get('dust_rate', 0.12))
  dust = np.zeros((H, W), np.float32); ys2, xs2 = np.nonzero(rel)
  if len(ys2):
    tt = tau[ys2, xs2] / Td; fall = (tt * tt * P.get('fall_px', 160) * H / 540).astype(int)
    yd = np.minimum(bot, ys2 + fall); xd = np.clip(xs2 + rng.normal(0, 1 + 3 * tt, len(xs2)).astype(int), 0, W - 1)
    np.maximum.at(dust, (yd, xd), (1 - tt) * 0.9)
  dust = np.maximum(dust, blur(dust, 0.7) * 2.5)   # a grain is about a pixel: keep its core, soften its edge
  # heap: the unmade share of the object, spread over its footprint at the ground line, a few pixels high at most
  share = float((gone * (alpha > 0.5)).sum() / max(m.sum(), 1)); cols = np.nonzero(m[max(0, bot - 3):bot + 1].any(0))[0]
  if share > 0 and len(cols):
    c0, c1 = cols.min(), cols.max(); xx_ = np.arange(W); prof = np.clip(1 - ((xx_ - (c0 + c1) / 2) / max((c1 - c0) / 2 * 1.3, 1)) ** 2, 0, 1)
    hpx = prof * share * P.get('heap_px', 10) * H / 540; heap = ((bot - yy) < hpx[None]) & (yy <= bot)
    dust = np.maximum(dust, blur(heap.astype(np.float32), 0.8) * (1 - (alpha > 0.5) * (1 - gone)))
  dcol = f[m].mean(0) * 0.7 + 0.02                                                          # the thing's own material, a little darker (rough grains)
  out = out + dust[..., None] * dcol
  a = np.clip(alpha * (1 - gone) + edge + dust, 0, 1)
  return srgb(out), a

def unmaking_stages(stages, prog, P, seed=3):
  # the prologue's Unmaking: a thing falls back through what it was made from (glass skin -> steel frame -> timber ->
  # stacked stone). stages = [(rgb, alpha) newest first, all the same framing]; prog 0..1 runs through every stage
  # transition in turn. Each transition is one Unmaking front: the newer stage dissolves to dust behind a filament line,
  # revealing the older stage beneath it (which was always there, so the shape stays readable mid-change).
  k = len(stages) - 1; x = min(prog * k, k - 1e-6); i = int(x); p = x - i
  new_rgb, new_a = stages[i]; old_rgb, old_a = stages[i + 1]
  top, ta = unmaking(new_rgb, new_a, p, P, seed + i)
  out = top * ta[..., None] + old_rgb * old_a[..., None] * (1 - ta[..., None])
  a = np.clip(ta + old_a * (1 - ta), 0, 1)
  return np.where(a[..., None] > 1e-4, out / np.maximum(a[..., None], 1e-4), 0), a
