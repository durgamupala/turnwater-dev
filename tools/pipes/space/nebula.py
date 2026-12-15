# Emission nebula generator: a young star cluster lights up the gas cloud it formed in (an H II region), seen the way
# telescope colour photos show them. Invented nebulae: no real nebula's shape is copied; shape follows from physics.
#   python3 nebula.py NAME OUT_DIR [RES]      (bodies in nebulae.json)
# Physics (sources: Osterbrock & Ferland, Astrophysics of Gaseous Nebulae, 2006; Stromgren 1939):
#   - the hot stars' ionising photons (Q per second) balance recombination: Stromgren radius
#     R_s = (3 Q / (4 pi n^2 alpha_B))^(1/3), alpha_B = 2.6e-13 cm^3/s at 10^4 K
#   - emission measure ~ integral n_e^2 dl: H-alpha (red, 656 nm), [O III] (teal, 501 nm) needs harder photons so it
#     sits in the inner part, [S II] (deep red) peaks at the ionisation front; stratification is measured by the gate
#   - the clumpy, turbulent cloud has a log-normal density (supersonic turbulence, Padoan 1997): fbm with beta ~ 3.7
#   - dust in the neutral gas outside the front absorbs (pillars and dark lanes facing the cluster); inside, the
#     stars' winds and radiation have cleared a cavity
#   - the camera integrates column emission (optically thin lines) through dust extinction; stars of the cluster and
#     the field are added as point sources with seeing blur
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PC = 3.086e18; ALPHA_B = 2.6e-13


def fbm3(n, beta, rng):
  k = np.fft.fftfreq(n); kx, ky, kz = np.meshgrid(k, k, k, indexing='ij'); kk = np.sqrt(kx ** 2 + ky ** 2 + kz ** 2); kk[0, 0, 0] = 1
  f = np.fft.ifftn(np.exp(2j * np.pi * rng.random((n, n, n))) * kk ** (-beta / 2)).real
  return ((f - f.mean()) / f.std()).astype(np.float32)


def smooth3(f, sig):
  """Gaussian blur of a periodic 3D field (FFT), sigma in voxels"""
  if sig <= 0: return f
  n = f.shape[0]; k = np.fft.fftfreq(n); kx, ky, kz = np.meshgrid(k, k, k, indexing='ij')
  return np.fft.ifftn(np.fft.fftn(f) * np.exp(-2 * (np.pi * sig) ** 2 * (kx ** 2 + ky ** 2 + kz ** 2))).real.astype(np.float32)


def stromgren_pc(Q, n): return (3 * Q / (4 * math.pi * n ** 2 * ALPHA_B)) ** (1 / 3) / PC


def build(name, N=160):
  B = json.load(open(os.path.join(HERE, 'nebulae.json')))['bodies'][name]; rng = np.random.default_rng(B['seed'])
  Rs = stromgren_pc(B['Q_per_s'], B['n_cm3']); box = B.get('box_rs', 2.6) * Rs     # box side in pc
  ax = (np.arange(N) + 0.5) / N - 0.5; X, Y, Z = np.meshgrid(ax * box, ax * box, ax * box, indexing='ij')
  # log-normal turbulent density, sigma from the Mach number: sigma^2 = ln(1 + (b M)^2), b = 0.4
  sig = math.sqrt(math.log(1 + (0.4 * B.get('mach', 6)) ** 2))
  ln = fbm3(N, B.get('beta', 3.7), rng); dens = np.exp(sig * ln - sig ** 2 / 2)
  # cluster offset from the cloud centre (blister geometry: the cloud is denser on one side, open toward us/other)
  c = np.array(B.get('cluster_offset', [0.0, 0.0, 0.0])) * Rs
  r = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2)
  grad = np.exp(np.clip((X * B.get('gradient', [0.4, 0.2, 0.0])[0] + Y * B.get('gradient', [0.4, 0.2, 0.0])[1] + Z * B.get('gradient', [0.4, 0.2, 0.0])[2]) / Rs, -3, 3))
  dens = dens * grad
  # the cloud is finite: it thins out to the dark sky well inside the frame (13 Dec, by eye: the gas filled the whole
  # box like cotton wool; real H II photos show the glowing region framed by darker, emptier space)
  rc = np.sqrt(X ** 2 + Y ** 2 + Z ** 2) / (box / 2)
  dens = dens * np.exp(-(rc / B.get('cloud_r', 0.85)) ** 4)
  # ionisation front: each ray from the cluster is ionised out to where its column of n^2 uses up the photons;
  # approximate per voxel by the local Stromgren radius for the smoothed density along that direction
  # (ray-by-ray: accumulate n^2 r^2 dr in shells along 600 directions)
  nd = 2400; g_ = (1 + 5 ** 0.5) / 2; i_ = np.arange(nd) + 0.5
  th = np.arccos(1 - 2 * i_ / nd); ph = 2 * np.pi * i_ / g_
  dirs = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], 1)
  rr = np.linspace(0, box * 0.9, 220); dr = rr[1] - rr[0]
  pts = c[None, None, :] + dirs[:, None, :] * rr[None, :, None]
  idx = np.clip(((pts / box + 0.5) * N).astype(int), 0, N - 1)
  dsm = dens  # sample along rays
  nr = dsm[idx[..., 0], idx[..., 1], idx[..., 2]]
  # photons used per steradian along each ray: n^2 alpha r^2 dr (in units where the uniform cloud ends at Rs)
  use = np.cumsum(nr ** 2 * rr[None] ** 2 * dr, 1) / (Rs ** 3 / 3)
  rf = np.array([rr[min(int(np.searchsorted(u, 1.0)), len(rr) - 1)] for u in use])   # front radius per direction
  # diffuse light (recombination photons, scattering) and the finite ray grid: soften the front across ~6 deg of
  # neighbouring directions, so shadows behind clumps have soft edges instead of the grid's straight facets
  cosn = dirs @ dirs.T; wn = np.exp((cosn - 1) / (1 - math.cos(math.radians(B.get('front_soft_deg', 3.0))))); rf = (wn @ rf) / wn.sum(1)
  # per voxel: front radius in its direction (nearest of the 600)
  v = np.stack([X - c[0], Y - c[1], Z - c[2]], -1).reshape(-1, 3); vn = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
  KI = int(B.get('front_interp', 0))
  if KI > 1:   # (15 Dec) blend the KI nearest directions: the nearest-only lookup tiled the front into ~4 deg patches, and the
    # dark gas behind it showed them as stepped, comb-like shadow rays from the cluster (shell views turned 90 deg)
    Rf = np.empty(len(vn), np.float32); w0 = 1 - math.cos(math.radians(B.get('front_soft_deg', 3.0)))
    d32 = dirs.T.astype(np.float32); C_ = 40000   # float32 chunks: 200k x 2400 in float64 ran a 16 GB box out of memory
    for s in range(0, len(vn), C_):
      cs = vn[s:s + C_].astype(np.float32) @ d32; kk = np.argpartition(cs, -KI, 1)[:, -KI:]; ck = np.take_along_axis(cs, kk, 1)
      w = np.exp((ck - 1) / w0); Rf[s:s + C_] = (w * rf[kk]).sum(1) / np.maximum(w.sum(1), 1e-12)
    Rf = Rf.reshape(r.shape)
  else:
    near = np.empty(len(vn), np.int32)
    for s in range(0, len(vn), 400000): near[s:s + 400000] = np.argmax(vn[s:s + 400000] @ dirs.T, 1)
    Rf = rf[near].reshape(r.shape)
  x = r / np.maximum(Rf, 1e-3)                                     # 0 at cluster, 1 at the front
  ion = 1 / (1 + np.exp((x - 1) / 0.04))                           # sharp front (mean free path << R_s)
  cavity = 1 - B.get('cavity', 0.8) * np.exp(-(r / (0.2 * Rs)) ** 2)   # wind-blown bubble round the cluster
  # ionised gas is ~10^4 K: its pressure (sound speed ~10 km/s) smooths the turbulent clumps that the cold neutral
  # gas keeps, so the glow is soft inside the front while the dust and the rims stay sharp (the cold clumps' log-normal
  # n^2 made every photo of ours a field of red cotton balls)
  ne = smooth3(dens, B.get('ion_smooth_vox', 1.5) * N / 256) * ion * cavity
  # bright rims: dense neutral gas at the front is photo-evaporated into a thin dense ionised skin (the bright edges of
  # pillars and dark bays in every H II photo); its emission ~ density of the cloud behind it
  rim = B.get('rim', 1.0) * smooth3(dens, 0.5 * N / 256) ** 2 * np.exp(-((x - 1.0) / 0.05) ** 2) * cavity
  ha = ne ** 2 + rim
  oiii = ne ** 2 * np.clip(1 - x / B.get('o3_reach', 0.6), 0, 1) ** 1.5 * B.get('o3_strength', 0.5)   # hard photons: inner part only
  sii = ne ** 2 * np.exp(-((x - 0.97) / 0.06) ** 2) * 0.35 + rim * 0.6        # low ionisation: the partly ionised skin at the front (photo-evaporating rims are S II bright)
  dust = dens * (1 - ion) * B.get('dust', 2.0)                     # neutral gas outside the front carries the dust
  # box faces: rays clipped at the box wall left a bright one-voxel sheet at its edge; fade the last 15 % to nothing (a dense side met the wall as a straight cut)
  edge = np.clip((0.5 - np.maximum(np.maximum(np.abs(X), np.abs(Y)), np.abs(Z)) / box) / 0.15, 0, 1) ** 1.5
  ha, oiii, sii, dust = ha * edge, oiii * edge, sii * edge, dust * edge
  return B, Rs, box, ha, oiii, sii, dust, c


SAT = float(os.environ.get('NEB_SAT', '0.55')); NOISE = float(os.environ.get('NEB_NOISE', '0.015'))
SUBGRID = float(os.environ.get('NEB_SUBGRID', '0.15'))
STRETCH = float(os.environ.get('NEB_STRETCH', '0.1')); HALO = float(os.environ.get('NEB_HALO', '0.3')); SPIKES = float(os.environ.get('NEB_SPIKES', '1.0')); WHITE = float(os.environ.get('NEB_WHITE', '0.8'))
COLS = [(1.0, 0.2, 0.3), (0.15, 0.8, 0.75), (0.8, 0.08, 0.08)]; REFL_COL = (0.35, 0.5, 1.0)
SHARP = float(os.environ.get('NEB_SHARP', '4.0')); EMG = float(os.environ.get('NEB_EMG', '1.0')); DUSTLIT = float(os.environ.get('NEB_DUSTLIT', '0')); SHARP_R = float(os.environ.get('NEB_SHARP_R', '4'))
def render(B, box, ha, oiii, sii, dust, c, res, rng):
  k_ = 1.0
  STRETCH = B.get('stretch', globals()['STRETCH'])   # display stretch is the photographer's choice per target
  SAT = B.get('sat', globals()['SAT']); WHITE = B.get('white', globals()['WHITE'])   # (15 Dec) per target, like the stretch
  COLS_ = [tuple(B.get('col_ha', COLS[0])), tuple(B.get('col_o3', COLS[1])), tuple(B.get('col_s2', COLS[2]))]
  N = ha.shape[0]; dl = box / N
  # observer looks along +z: integrate back to front with extinction (dust optical depth per pc per unit density)
  # observer at z = -inf: dust in front = cells with smaller z. Scale: the median full column through the cloud gets the
  # body's tau_V (dark clouds round H II regions: A_V ~ 2-10 mag, tau ~ 2-9); the turbulent density sets the spread
  col = dust.sum(2) * dl; cc_ = col[col > 0.2 * col.max()]; k_ = B.get('tau_median', 2.5) / max(float(np.median(cc_)) if cc_.size else 1.0, 1e-9)   # median over the cloud, not the empty sky round it
  tau = (np.cumsum(dust, 2) - dust * 0.5) * dl * k_
  att = np.exp(-tau)
  # line colours as photographed in true colour (hydrogen: H-alpha red plus the H-beta/gamma blue lines read pink-magenta, [O III] teal, [S II] red) + scattered blue starlight off dust
  img = np.zeros((N, N, 3), np.float32)
  for em, col in zip((ha, oiii, sii), COLS_):
    img += (em * att).sum(2)[..., None] * np.array(col, np.float32)
  refl = (dust * att * np.exp(-0.5 * np.maximum(0, 0))).sum(2) * B.get('reflection', 0.02)
  img += refl[..., None] * np.array(REFL_COL, np.float32)
  if DUSTLIT > 0:   # dust lit by the nebula's own light (warm brown-orange in broadband photos)
    lit = (dust * att * (ha.sum(2, keepdims=True) > 0)).sum(2); img += DUSTLIT * lit[..., None] / max(float(lit.max()), 1e-9) * float(img.max()) * np.array((1.0, 0.55, 0.3), np.float32)
  # upsample to the photo size
  from PIL import Image
  img = np.stack([np.asarray(Image.fromarray(img[..., k].T).resize((res, res), Image.BICUBIC)) for k in range(3)], -1)
  img = np.maximum(img, 0)
  if EMG != 1.0: img = img ** EMG
  if SHARP > 0:   # ionisation fronts and filaments are sharp in photos: unsharp mask on the gas
    fy = np.fft.fftfreq(res)[:, None]; fx = np.fft.rfftfreq(res)[None, :]; f2 = (fx ** 2 + fy ** 2) * res ** 2
    g = np.exp(-f2 * (2 * np.pi * SHARP_R * res / 1024) ** 2 / (2 * res ** 2))
    bl = np.stack([np.fft.irfft2(np.fft.rfft2(img[..., k]) * g, s=(res, res)) for k in range(3)], -1)
    img = np.maximum(img + SHARP * (img - bl), 0)
  # sub-grid turbulence: the cascade goes on far below one voxel (filaments and wisps in every real photo), so the
  # projected brightness keeps its power-law spectrum past the grid scale: modulate by the missing high frequencies
  SUBGRID = B.get('subgrid', globals()['SUBGRID'])
  if SUBGRID > 0:
    fy = np.fft.fftfreq(res)[:, None]; fx = np.fft.rfftfreq(res)[None, :]; f = np.sqrt(fx ** 2 + fy ** 2); f[0, 0] = 1
    hp = np.clip((f * N - 0.5) / 0.5, 0, 1)                         # only scales finer than ~1 voxel
    n2 = np.fft.irfft2(hp * f ** (-1.4) * (rng.standard_normal(f.shape) + 1j * rng.standard_normal(f.shape)), s=(res, res))
    img = img * np.exp(SUBGRID * (n2 / (n2.std() + 1e-12)))[..., None]
  # stars: the cluster (a few dozen bright, concentrated) + field stars (power-law brightness), seeing blur
  st = np.zeros((res, res, 3), np.float32)
  kr = res / 1024   # star PSF, spikes and grain keep their look at any output size (p62 1536 px scored apart from 1024)
  pts = []
  def put(x, y, f, col):
    if 0 <= x < res and 0 <= y < res: st[int(y), int(x)] += f * np.array(col, np.float32); pts.append((f, int(y), int(x), col))
  cx = (c[0] / box + 0.5) * res; cy = (c[1] / box + 0.5) * res
  for _ in range(B.get('cluster_stars', 40)):
    rr_ = abs(rng.normal(0, B.get('cluster_spread', 0.03) * res)); a_ = rng.uniform(0, 2 * np.pi); put(cx + rr_ * math.cos(a_), cy + rr_ * math.sin(a_), rng.pareto(1.3) * 3 + 1, (0.8, 0.88, 1.0))
  for _ in range(int(B.get('field_stars', 1800) * (res / 1024) ** 2)):
    t_ = rng.uniform(3500, 9000); col = (1.0, min(1, 0.55 + t_ / 20000), min(1, 0.2 + t_ / 11000))
    put(rng.uniform(0, res), rng.uniform(0, res), (rng.pareto(1.25) + 0.02) * 0.12, col)   # most field stars faint, a few bright (13 Dec: an even snow of white dots)
  try:
    from scipy.ndimage import gaussian_filter
    st = np.stack([gaussian_filter(st[..., k], 1.1 * kr) for k in range(3)], -1) * 7 * kr ** 2
  except ImportError:   # same blur without scipy (separable 7-tap, sigma 1.1 px)
    h_ = int(3 * kr + 0.5); w_ = np.exp(-np.arange(-h_, h_ + 1) ** 2 / (2 * (1.1 * kr) ** 2)); w_ /= w_.sum()
    for a_ in (0, 1): st = sum(w * np.roll(st, d, a_) for d, w in zip(range(-h_, h_ + 1), w_))
    st = st * 7 * kr ** 2
  # field stars behind the cloud are dimmed by its dust (same column)
  tot = np.asarray(Image.fromarray(np.exp(-tau[:, :, -1] - 0.5 * dust[:, :, -1] * dl * k_).T.astype(np.float32)).resize((res, res), Image.BICUBIC))
  st *= 0.08 + 0.92 * np.clip(tot, 0, 1)[..., None] ** 0.7   # a few foreground stars stay in front of any dark cloud
  # diffraction spikes on the bright stars (secondary-mirror spider of a reflector: 4 thin rays, length ~ sqrt flux)
  if SPIKES > 0:
    pts.sort(key=lambda p_: -p_[0]); top = pts[:int(B.get('spike_stars', 10))]; thr = top[-1][0] if top else 1
    L_ = np.arange(2, int(0.05 * res))
    for f_, y0, x0, col_ in top:
      ln = 0.006 * res * math.sqrt(f_ / thr)
      w = (np.exp(-L_ / max(ln, 1)) * 0.04 * f_ * SPIKES * kr)[:, None] * np.array(col_, np.float32)[None, :]
      for dy, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        yy = y0 + dy * L_; xx = x0 + dx * L_; ok = (yy >= 0) & (yy < res) & (xx >= 0) & (xx < res)
        st[yy[ok], xx[ok]] += w[ok]
  lin = img / np.percentile(img.max(-1), float(os.environ.get('NEB_PCT', '98.5'))) * 0.9 + st
  # optics + atmosphere scatter a few per cent of all light into wide power-law wings (every real photo: a glow round
  # the bright core and haloes round bright stars; without it the gas reads as hard-edged render clumps)
  if HALO > 0:
    fy = np.fft.fftfreq(res)[:, None]; fx = np.fft.rfftfreq(res)[None, :]; f = np.sqrt(fx ** 2 + fy ** 2) * res
    otf = (1 + (f / 4.0) ** 2) ** -0.75                               # Moffat-like wide wing, ~res/25 core
    wing = np.stack([np.fft.irfft2(np.fft.rfft2(lin[..., k]) * otf, s=(res, res)) for k in range(3)], -1)
    lin = (1 - HALO) * lin + HALO * np.maximum(wing, 0)   # gas bright enough that its cores clip to white, as real stretched photos do
  # display stretch as astrophotographers do (asinh), sky background ~0.04
  y = lin.mean(-1, keepdims=True); s = np.arcsinh(y / STRETCH) / np.arcsinh(1 / STRETCH)
  out = lin / np.maximum(y, 1e-6) * s
  # bright gas saturates the sensor towards white, as in every stretched nebula photo (p62 space13: ours stayed
  # flat saturated pink even at its brightest, 'reads as a 3D render')
  out = out + (s - out.mean(-1, keepdims=True)) * np.clip((s - 0.35) / 0.65, 0, 1) ** 1.5 * WHITE
  g_ = out.mean(-1, keepdims=True); out = g_ + (out - g_) * SAT                   # line colours through a broadband camera are less pure than the line ratios
  out = out + 0.035 + NOISE * kr * rng.standard_normal(out.shape[:2] + (1,)).astype(np.float32) * (0.5 + 0.5 * rng.random((1, 1, 3)).astype(np.float32))   # sensor grain
  out = np.clip(out, 0, 1)
  return (out * 255 + 0.5).astype(np.uint8), tau


if __name__ == '__main__':
  # NEB_VIEW (15 Dec, three-view pre-check, as qa/views.sh VIEWS=turn for round things): v1 looks along z as before, v2
  # along x, v3 along y (the same cloud seen from two other sides). Writes NAME.vN.png and NAME.vN_stats.json; empty or
  # unset writes NAME.png as before. The gates read each view's own projection.
  name, OUT = sys.argv[1], sys.argv[2]; res = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
  os.makedirs(OUT, exist_ok=True); VIEW = os.environ.get('NEB_VIEW', ''); tag = name + ('.' + VIEW if VIEW else '')
  if VIEW not in ('', 'v1', 'v2', 'v3'): sys.exit('NEB_VIEW must be v1, v2 or v3')
  B, Rs, box, ha, oiii, sii, dust, c = build(name, int(os.environ.get('NEB_N', 160)))
  perm = {'v2': (1, 2, 0), 'v3': (2, 0, 1)}.get(VIEW, (0, 1, 2))
  ha, oiii, sii, dust = [np.ascontiguousarray(a.transpose(perm)) for a in (ha, oiii, sii, dust)]; c = np.array(c)[list(perm)]
  rgb, tau = render(B, box, ha, oiii, sii, dust, c, res, np.random.default_rng(B['seed'] + 1))
  from PIL import Image
  Image.fromarray(rgb).save(os.path.join(OUT, tag + '.png'))
  # stats for the gates: radial line profiles round the cluster (projected), dust optical depths, sizes
  N = ha.shape[0]; ax = (np.arange(N) + 0.5) / N - 0.5
  Xp, Yp = np.meshgrid(ax * box, ax * box, indexing='ij'); rp = np.hypot(Xp - c[0], Yp - c[1]) / Rs
  bins = np.linspace(0, 2.4, 25); H_ = ha.sum(2); O_ = oiii.sum(2); S_ = sii.sum(2)
  prof = lambda m: [float(m[(rp >= bins[k]) & (rp < bins[k + 1])].mean()) if ((rp >= bins[k]) & (rp < bins[k + 1])).any() else 0.0 for k in range(len(bins) - 1)]
  st = {'name': name, 'stromgren_pc': Rs, 'box_pc': box, 'n_cm3': B['n_cm3'], 'Q_per_s': B['Q_per_s'], 'bins_rs': bins.tolist(),
        'ha_profile': prof(H_), 'o3_profile': prof(O_), 's2_profile': prof(S_), 'tau_max': float(tau[:, :, -1].max()),
        'tau_median': float(np.median(tau[:, :, -1][dust.sum(2) > 0.2 * dust.sum(2).max()])), 'ionised_share': float((ha > 0).mean())}
  json.dump(st, open(os.path.join(OUT, tag + '_stats.json'), 'w'), indent=1)
  print('NEBULA', tag, 'R_s %.1f pc' % Rs, 'box %.1f pc' % box, 'tau max %.1f' % st['tau_max'])
