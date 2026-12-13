# Veyra's night sky: an invented star population and its galaxy, made from the physics of real star counts, and
# "photographed" the way real night-sky photos are taken, so the real-photo bar can judge it.
#   python3 stars.py OUT_DIR [W]          -> OUT_DIR/veyra_stars_W.hdr (equirect, linear, for the game sky)
#                                            + photo views stars_{band,core,field,zenith}.png + stars_stats.json
# Physics (sources):
#   - star counts: N(<m) ~ 10^(0.48 m) to the naked-eye limit, ~9,000 stars brighter than m 6.5 over the whole sky
#     (Yale Bright Star Catalogue count); slope flattens to ~0.40 by m 12 (Bahcall and Soneira 1980 galaxy model).
#   - faint stars crowd towards the galactic plane (b) more strongly the fainter they are (disk scale height).
#   - colours: effective temperature, blackbody -> linear sRGB; temperatures lognormal round 5,200 K (most stars are
#     cooler than the Sun, a few hot blue ones among the bright ones; Ledrew 2001).
#   - flux 10^(-0.4 m); sky background (airglow + zodiacal) 21.6 mag/arcsec^2 at a dark site; the unresolved galaxy
#     ~20.5 mag/arcsec^2 at its star clouds, bulge brighter towards the galactic centre, dark dust lanes that wander,
#     branch and redden (extinction A_V ~ up to 3 mag in the lanes, reddening E(B-V) = A_V / 3.1).
# Veyra's galaxy is its own: the band sits on a great circle tilted 62 degrees to Veyra's equator (sky engine,
# sky.py), its centre lies at galactic longitude 0, and all of its star clouds and lanes are this seed's.
import sys, os, json, math
import numpy as np
from PIL import Image

TILT = math.radians(62.0)
def band_frame():
  return np.array([[1, 0, 0], [0, math.cos(TILT), -math.sin(TILT)], [0, math.sin(TILT), math.cos(TILT)]])
R = band_frame()   # world (Veyra equatorial, z = north pole) -> galactic: g = R^T w

def bb_rgb(T):
  """linear sRGB colour of a blackbody (normalised to unit luminance), Planck over the CIE 1931 2-degree observer
  (Wyman, Sloan and Shirley 2013 analytic fit)."""
  lam = np.linspace(380, 780, 81) * 1e-9
  def g(x, mu, s1, s2): return np.exp(-0.5 * ((x - mu) / np.where(x < mu, s1, s2)) ** 2)
  l = lam * 1e9
  xb = 1.056 * g(l, 599.8, 37.9, 31.0) + 0.362 * g(l, 442.0, 16.0, 26.7) - 0.065 * g(l, 501.1, 20.4, 26.2)
  yb = 0.821 * g(l, 568.8, 46.9, 40.5) + 0.286 * g(l, 530.9, 16.3, 31.1)
  zb = 1.217 * g(l, 437.0, 11.8, 36.0) + 0.681 * g(l, 459.0, 26.0, 13.8)
  T = np.atleast_1d(T)[:, None]
  B = 1 / (lam[None, :] ** 5 * (np.exp(1.4388e-2 / (lam[None, :] * T)) - 1))
  X, Y, Z = (B * xb).sum(1), (B * yb).sum(1), (B * zb).sum(1)
  M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
  rgb = np.stack([X, Y, Z], 1) @ M.T; rgb = np.clip(rgb, 0, None)
  return rgb / (rgb @ np.array([0.2126, 0.7152, 0.0722]))[:, None]

def fbm2(shape, beta, rng):
  H, W = shape; fy = np.fft.fftfreq(H)[:, None]; fx = np.fft.rfftfreq(W)[None, :]
  f = np.sqrt(fx ** 2 + fy ** 2); f[0, 0] = 1; amp = f ** (-beta / 2); amp[0, 0] = 0
  ph = rng.standard_normal((H, W // 2 + 1)) + 1j * rng.standard_normal((H, W // 2 + 1))
  n = np.fft.irfft2(amp * ph, s=(H, W)); return ((n - n.mean()) / (n.std() + 1e-9)).astype(np.float32)

class Galaxy:
  """surface brightness of the unresolved galaxy and its dust, on a (b, l) grid in galactic coordinates."""
  def __init__(s, seed=7, n=(1024, 2048)):
    rng = np.random.default_rng(seed); s.n = n
    s.clouds = fbm2(n, 2.6, rng); s.fine = fbm2(n, 1.8, rng)
    rid = 1 - np.abs(fbm2(n, 3.0, rng)); s.lanes = np.clip(rid, 0, 1) ** 3          # ridged: filaments, branches
    s.lanes2 = np.clip(1 - np.abs(fbm2(n, 2.4, rng)), 0, 1) ** 5
    s.wander = fbm2((1, n[1]), 2.8, rng)[0] * 0.06
    s.breaks = np.clip(0.55 + 0.6 * fbm2((1, n[1]), 2.2, rng)[0], 0, 1)          # the lane thins, breaks and returns
    s.width = np.radians(3.0) * np.exp(0.45 * fbm2((1, n[1]), 2.5, rng)[0])                                    # the main lane wanders in b
  def sample(s, b, l):
    """(surface brightness in mag-0 flux per arcsec^2, extinction A_V in mag) at galactic latitude b, longitude l (rad)."""
    H, W = s.n
    fi = np.clip((b + math.pi / 2) / math.pi * (H - 1), 0, H - 1.001); fj = ((l + math.pi) / (2 * math.pi)) * W
    i = fi.astype(int); j = fj.astype(int) % W; ti = (fi - i).astype(np.float32); tj = (fj - np.floor(fj)).astype(np.float32); j1 = (j + 1) % W
    # bilinear (space2: nearest lookups showed as square blocks once the photo stretch lifted the glow)
    bl = lambda F: (F[i, j] * (1 - tj) + F[i, j1] * tj) * (1 - ti) + (F[i + 1, j] * (1 - tj) + F[i + 1, j1] * tj) * ti
    bl1 = lambda F: F[j] * (1 - tj) + F[j1] * tj
    lw = np.cos(l)  # 1 at the centre, -1 at the anticentre
    disk_h = np.radians(5.5 + 2.5 * (1 - lw))                       # thicker-looking towards the anticentre (nearer stars)
    disk = np.exp(-np.abs(b) / disk_h) * (0.35 + 0.65 * ((1 + lw) / 2) ** 1.5)
    lw_ = np.degrees(np.arctan2(np.sin(l), np.cos(l))); bulge = np.exp(-(lw_ / 12.0) ** 2 - (np.degrees(b) / 6.5) ** 2) * 1.6   # boxy bulge, flatter than round (13 Dec: the round 11 deg glow read as a smoke ball)
    mott = np.exp(0.8 * bl(s.clouds) + 0.4 * bl(s.fine))         # star clouds
    mu = 19.9 - 2.5 * np.log10(np.maximum((disk + bulge) * mott, 1e-6))   # mag / arcsec^2 (brightest clouds ~19.5-20)
    sb = 10 ** (-0.4 * mu)
    bw = b - bl1(s.wander)
    lane = np.exp(-(bw / (bl1(s.width) * (1 + 0.5 * (1 - lw)))) ** 2) * (0.3 + 0.7 * bl(s.lanes)) * bl1(s.breaks) * ((1 + lw) / 2) ** 0.5
    A = 4.0 * lane * (0.6 + 0.6 * bl(s.lanes2)) + 2.2 * np.exp(-np.abs(b) / np.radians(7)) * bl(s.lanes2) ** 0.7 * (0.5 + 0.5 * (1 + lw) / 2)   # 13 Dec: dust complexes off the main lane (rift, dark nebulae) were too faint to read
    return sb, A

def to_gal(v):  # world directions (N,3) -> galactic b, l
  g = v @ R; return np.arcsin(np.clip(g[..., 2], -1, 1)), np.arctan2(g[..., 1], g[..., 0])

def stars(seed=7, mlim=11.0):
  rng = np.random.default_rng(seed + 1)
  # cumulative counts: 10^(0.48 m) to m 6.5 (9,000), slope easing to 0.40 by m 11
  ms = np.arange(-1.5, mlim + 0.001, 0.05); slope = np.where(ms < 6.5, 0.48, 0.48 - 0.08 * (ms - 6.5) / 4.5)
  logN = np.log10(9000) + np.cumsum(np.r_[0, slope[:-1] * 0.05]) - np.sum(slope[ms < 6.5] * 0.05)
  N = (10 ** logN).astype(np.int64); dN = np.diff(np.r_[0, N])
  m = np.concatenate([rng.uniform(ms[k] - 0.05, ms[k], dN[k]) for k in range(len(ms)) if dN[k] > 0])
  n = m.size
  # positions: the fainter, the more they crowd to the galactic plane (galactic latitude drawn from a mix)
  crowd = np.clip((m - 3) / 8, 0, 1) * 0.75
  zb = rng.uniform(-1, 1, n); thin = rng.random(n) < crowd
  zb[thin] = np.sin(rng.laplace(0, np.radians(9), thin.sum()).clip(-1.5, 1.5))
  lg = rng.uniform(-math.pi, math.pi, n)
  # crowding also towards the galactic centre for the faint ones
  cen = thin & (rng.random(n) < 0.35); lg[cen] = rng.normal(0, np.radians(25), cen.sum())
  g = np.stack([np.sqrt(1 - zb ** 2) * np.cos(lg), np.sqrt(1 - zb ** 2) * np.sin(lg), zb], 1)
  w = g @ R.T
  T = np.clip(rng.lognormal(math.log(5200), 0.42, n), 2600, 30000)
  hot = (m < 3) & (rng.random(n) < 0.35); T[hot] = rng.uniform(9000, 25000, hot.sum())   # bright stars over-sample hot giants/OB
  return w.astype(np.float32), m.astype(np.float32), T.astype(np.float32)

def redden(rgb, A):
  """dust: extinction A_V (mag) with the standard reddening (blue lost ~1.3x, red ~0.75x as much as V)."""
  k = np.array([0.75, 1.0, 1.32], np.float32)
  return rgb * 10 ** (-0.4 * A[..., None] * k)

SKY_MU = 21.6   # dark-site sky background, mag/arcsec^2
SKY_RGB = np.array([0.80, 0.95, 1.25], np.float32)   # airglow + zodiacal: slightly blue-green in photos

GRAIN = float(os.environ.get('STAR_GRAIN', '0.45'))
def photo(cam_dir, up, fov_deg, Wpx, Hpx, gal, st, seed=0, exposure=None, horizon=None):
  """a night-sky photograph: pinhole lens, Gaussian star images with a faint halo (lens + atmosphere), the galaxy's
  glow, the sky background, sensor noise. Returns linear RGB, scaled so the sky background reads like real photos."""
  f = Wpx / 2 / math.tan(math.radians(fov_deg) / 2)
  fwd = np.asarray(cam_dir, float); fwd /= np.linalg.norm(fwd); rt = np.cross(fwd, up); rt /= np.linalg.norm(rt); u = np.cross(rt, fwd)
  yy, xx = np.mgrid[0:Hpx, 0:Wpx].astype(np.float32)
  d = (fwd[None, None] * f + rt[None, None] * (xx - Wpx / 2 + 0.5)[..., None] - u[None, None] * (yy - Hpx / 2 + 0.5)[..., None])
  d /= np.linalg.norm(d, axis=-1, keepdims=True)
  b, l = to_gal(d.reshape(-1, 3)); sb, A = gal.sample(b, l); sb = sb.reshape(Hpx, Wpx); A = A.reshape(Hpx, Wpx)
  pix_as2 = (math.degrees(1 / f) * 3600) ** 2                    # arcsec^2 per pixel at the centre
  glow = np.ones((Hpx, Wpx, 3), np.float32) * (np.array([1.0, 0.93, 0.80], np.float32) * sb[..., None] * pix_as2)   # old disk stars: warm
  # star clouds are stars (13 Dec, owner sheet: our core read as smoke beside real core photos): most of the glow in a
  # real wide-field photo is resolved into faint stars down to ~mag 14-16, so the clouds are grainy, not smooth. Split
  # GRAIN of the glow into Poisson-counted faint stars per pixel (flux kept on average), the rest stays unresolved.
  if GRAIN > 0:
    rg = np.random.default_rng(1000 + seed); Lg = glow.mean(-1); s0 = max(float(np.percentile(Lg, 99.5)) / 8.0, 1e-30)
    nbar = GRAIN * Lg / s0; N = rg.poisson(nbar).astype(np.float32)
    fl = rg.gamma(np.maximum(N, 1e-3), 1.0).astype(np.float32) * (N > 0) * s0          # sum of N stars, each ~ exp(s0)
    tint = np.exp(0.18 * rg.standard_normal((Hpx, Wpx, 1)).astype(np.float32) * np.array([1.0, 0.0, -1.0], np.float32))   # warm and blue stars
    pts = fl[..., None] * tint * (glow / np.maximum(Lg, 1e-30)[..., None])
    for ax_ in (0, 1):   # sigma ~0.6 px star image (3-tap, no scipy on every machine)
      pts = 0.78 * pts + 0.11 * (np.roll(pts, 1, ax_) + np.roll(pts, -1, ax_))
    glow = glow * (1 - GRAIN) + pts
  glow = redden(glow, A)
  img = glow + SKY_RGB * 10 ** (-0.4 * SKY_MU) * pix_as2
  # stars
  w, m, T = st; dots = w @ fwd; keep = dots > math.cos(math.radians(fov_deg) * 0.75)
  w, m, T = w[keep], m[keep], T[keep]
  px = (w @ rt) / (w @ fwd) * f + Wpx / 2 - 0.5; py = -(w @ u) / (w @ fwd) * f + Hpx / 2 - 0.5
  ok = (px > -3) & (px < Wpx + 2) & (py > -3) & (py < Hpx + 2); px, py, m, T, w = px[ok], py[ok], m[ok], T[ok], w[ok]
  bs, ls = to_gal(w); _, As = gal.sample(bs, ls)
  col = redden(bb_rgb(T) * (10 ** (-0.4 * m))[:, None], As)
  sig = 0.75 + 0.35 * np.clip(4 - m, 0, None) ** 0.8                 # bright stars look bigger (scatter, bloom)
  for k in range(len(m)):
    s_ = sig[k]; r_ = int(math.ceil(3 * s_)) + 1; x0, y0 = int(px[k]), int(py[k])
    ys, xs = slice(max(0, y0 - r_), min(Hpx, y0 + r_ + 1)), slice(max(0, x0 - r_), min(Wpx, x0 + r_ + 1))
    if ys.start >= ys.stop or xs.start >= xs.stop: continue
    gy, gx = np.mgrid[ys, xs]; e = np.exp(-((gx - px[k]) ** 2 + (gy - py[k]) ** 2) / (2 * s_ * s_)); e /= 2 * math.pi * s_ * s_
    img[ys, xs] += e[..., None] * col[k]
  bright = m < 2.5                                                   # halo of the brightest (lens flare-free soft glow)
  for k in np.where(bright)[0]:
    r_ = 40; x0, y0 = int(px[k]), int(py[k]); ys, xs = slice(max(0, y0 - r_), min(Hpx, y0 + r_)), slice(max(0, x0 - r_), min(Wpx, x0 + r_))
    if ys.start >= ys.stop or xs.start >= xs.stop: continue
    gy, gx = np.mgrid[ys, xs]; rr = np.hypot(gx - px[k], gy - py[k]) + 1; img[ys, xs] += (0.015 * col[k])[None, None] / rr[..., None] ** 2.2
  if horizon is not None:      # optional airglow brightening towards the horizon (van Rhijn law)
    alt = np.arcsin(np.clip(d @ np.array([0, 0, 1.0]), 1e-3, 1)); img *= (1 / np.sqrt(1 - 0.96 * np.cos(alt) ** 2))[..., None] ** 0.5
  # exposure: real astro photos put the dark sky at ~0.10-0.16 (sRGB) after processing
  sky_lin = float(np.median(img.mean(-1)))
  k = (exposure or 0.016) / max(sky_lin, 1e-30); img = img * k
  rng = np.random.default_rng(seed); img = img + rng.normal(0, 0.0025, img.shape).astype(np.float32) * np.sqrt(np.clip(img, 0, None) / 0.016 + 0.3)
  return np.clip(img, 0, None)

def tone(x):
  """astro-photo processing: soft-clip highlights (stars saturate to white cores), sRGB encode."""
  x = x * 1.0; y = x / (1 + x * 0.35) * 1.35
  return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(np.clip(y, 0, None), 1 / 2.4) - 0.055).clip(0, 1)

def tone_photo(x, bp=0.012, a=0.0042, top=0.6, lift=0.05):
  """processed astro photo (space2 11 Dec: the plain camera curve gave a flat band, contrast z -3 vs real wide-field
  photos): black point just under the sky, asinh stretch on luminance (colour kept), as every Milky Way photo is
  processed. Tuned on our own views to real-photo stats: dark sky ~0.17, band std ~0.14, band p95 ~0.5."""
  Lm = x.mean(-1, keepdims=True); y = lift + (1 - lift) * np.clip(np.arcsinh(np.clip(Lm - bp, 0, None) / a) / np.arcsinh(top / a), 0, 1)
  return np.clip(x * y / np.maximum(Lm, 1e-6), 0, 1)

def write_hdr(path, rgb):
  """Radiance .hdr (flat RGBE, no RLE): readable by Blender, three.js RGBELoader and most tools."""
  H, W, _ = rgb.shape; v = rgb.max(-1); e = np.zeros_like(v, dtype=np.int32); mant = np.frexp(v)[0]; e = np.frexp(v)[1]
  sc = np.where(v > 1e-32, mant * 256.0 / np.maximum(v, 1e-38), 0)
  out = np.zeros((H, W, 4), np.uint8); out[..., :3] = np.clip(rgb * sc[..., None], 0, 255).astype(np.uint8)
  out[..., 3] = np.where(v > 1e-32, e + 128, 0).astype(np.uint8)
  with open(path, 'wb') as fo:
    fo.write(b'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n' % (H, W)); fo.write(out.tobytes())

def equirect(W, gal, st):
  """the whole sky as an equirect map in physical units (mag-0 flux per steradian scaled to 1e-6 lux per unit), for
  the game. Blender's equirect lookup: column u = 0.5 - atan2(y, x) / 2pi, row v = asin(z)."""
  H = W // 2; lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi; lon = (0.5 - (np.arange(W) + 0.5) / W) * 2 * math.pi
  d = np.stack([np.cos(lat)[:, None] * np.cos(lon)[None, :], np.cos(lat)[:, None] * np.sin(lon)[None, :], np.sin(lat)[:, None] * np.ones((1, W))], -1)
  b, l = to_gal(d.reshape(-1, 3)); sb, A = gal.sample(b, l)
  sr_as2 = (180 / math.pi * 3600) ** 2
  img = (np.array([1.0, 0.93, 0.80]) * (sb * sr_as2)[:, None]); img = redden(img.reshape(H, W, 3).astype(np.float32), A.reshape(H, W))
  w, m, T = st; sel = m < 9.5; w, m, T = w[sel], m[sel], T[sel]
  lo = np.arctan2(w[:, 1], w[:, 0]); la = np.arcsin(np.clip(w[:, 2], -1, 1))
  x = (0.5 - lo / (2 * math.pi)) * W - 0.5; y = (0.5 - la / math.pi) * H - 0.5
  pix_sr = (2 * math.pi / W) * (math.pi / H) * np.cos(la)
  bs, ls = to_gal(w); _, As = gal.sample(bs, ls)
  col = redden(bb_rgb(T) * (10 ** (-0.4 * m) / np.maximum(pix_sr, 1e-12))[:, None], As)
  xi, yi = np.floor(x).astype(int), np.clip(np.floor(y).astype(int), 0, H - 1); fx, fy = x - xi, y - yi
  for dx, dy, wg in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
    np.add.at(img, (np.clip(yi + dy, 0, H - 1), (xi + dx) % W), (col * wg[:, None]).astype(np.float32))
  return img * 2.54e-6   # lux per steradian-unit (mag 0 star = 2.54e-6 lx): the sky engine's scale

VIEWS = {   # name: (direction in galactic coords (l, b) degrees, fov, size)
  'core': ((0, 2), 70, (1500, 1000)),          # galactic centre with its lanes, like summer Milky Way photos
  'band': ((60, 0), 90, (1500, 1000)),
  'field': ((150, 35), 40, (1200, 800)),       # off the band: plain star field
  'anticentre': ((180, 0), 60, (1200, 800)),
}
if __name__ == '__main__':
  OUT = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 8192; os.makedirs(OUT, exist_ok=True)
  gal = Galaxy(7); st = stars(7)
  stats = {'n_stars': int(st[1].size), 'n_naked_eye': int((st[1] < 6.5).sum()), 'views': {}}
  for name, ((l0, b0), fov, (Wp, Hp)) in VIEWS.items():
    g = np.array([math.cos(math.radians(b0)) * math.cos(math.radians(l0)), math.cos(math.radians(b0)) * math.sin(math.radians(l0)), math.sin(math.radians(b0))])
    dv = R @ g; upg = R @ np.array([0, 0, 1.0]); upv = upg - dv * (upg @ dv)
    img = photo(dv, upv / np.linalg.norm(upv), fov, Wp, Hp, gal, st, seed=len(name))
    # core already passed with the camera curve (space2); the stretch puffs its bulge
    Image.fromarray(((tone(img) if name == 'core' else tone_photo(img)) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'stars_%s.png' % name))
    print('STARS view', name, flush=True)
  if W > 0:
    eq = equirect(W, gal, st); write_hdr(os.path.join(OUT, 'veyra_stars_%d.hdr' % W), eq)
    stats['equirect'] = 'veyra_stars_%d.hdr' % W
  # count check (what the gate reads): cumulative counts vs magnitude
  m = st[1]; stats['counts'] = {str(k): int((m < k).sum()) for k in (2, 4, 6.5, 9, 11)}
  # crowding check: share of stars within 10 deg of the galactic plane, naked-eye vs the faintest (uniform sky: 0.174)
  bb = np.abs(to_gal(st[0])[0]) < math.radians(10)
  stats['plane_share'] = {'naked_eye': round(float(bb[m < 6.5].mean()), 4), 'faint': round(float(bb[(m >= 9) & (m < 11)].mean()), 4)}
  json.dump(stats, open(os.path.join(OUT, 'stars_stats.json'), 'w'), indent=1); print('STARS_DONE', stats['counts'])
