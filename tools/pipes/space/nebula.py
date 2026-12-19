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


def fbm3_axis(n, beta, rng, axis=None, aniso=1.0):
  """fbm3 with an elongation axis: wavenumbers along AXIS count ANISO times less, so structures stretch ANISO x along it
  (gas threaded by a magnetic field forms striations and filaments that run along the field)"""
  if axis is None or aniso == 1.0: return fbm3(n, beta, rng)
  a = np.asarray(axis, float); a = a / np.linalg.norm(a)
  k = np.fft.fftfreq(n); kx, ky, kz = np.meshgrid(k, k, k, indexing='ij'); kp = kx * a[0] + ky * a[1] + kz * a[2]
  kk = np.sqrt(np.maximum(kx ** 2 + ky ** 2 + kz ** 2 - kp ** 2 * (1 - 1 / aniso ** 2), 0)); kk[0, 0, 0] = 1
  f = np.fft.ifftn(np.exp(2j * np.pi * rng.random((n, n, n))) * kk ** (-beta / 2)).real
  return ((f - f.mean()) / f.std()).astype(np.float32)


def front_sphere(dens, c, box, Rs, nth=180, nph=360, nr=320, soft_deg=1.5):
  """(15 Dec) ionisation front on a fine angular grid: march rays from the cluster through the trilinear density,
  find where the column of n^2 r^2 dr uses up the photons (sub-sample), soften by soft_deg (diffuse recombination
  light), return a function giving the front radius for any set of unit vectors by BILINEAR lookup. The old lookup took
  the nearest of 2400 directions: the front was tiled into ~4 deg facets that the gas behind showed as stepped comb rays."""
  from scipy.ndimage import map_coordinates, gaussian_filter1d
  N = dens.shape[0]; th = (np.arange(nth) + 0.5) / nth * np.pi; ph = np.arange(nph) / nph * 2 * np.pi
  rr = np.linspace(0, box * 0.9, nr); dr = rr[1] - rr[0]; rf = np.empty((nth, nph), np.float32)
  for i in range(nth):
    d = np.stack([np.sin(th[i]) * np.cos(ph), np.sin(th[i]) * np.sin(ph), np.full(nph, np.cos(th[i]))], 1)
    p = c[None, None, :] + d[:, None, :] * rr[None, :, None]
    q = (p / box + 0.5) * N - 0.5
    n_ = map_coordinates(dens, [q[..., 0].ravel(), q[..., 1].ravel(), q[..., 2].ravel()], order=1, mode='nearest').reshape(nph, nr)
    u = np.cumsum(n_ ** 2 * rr[None] ** 2 * dr, 1) / (Rs ** 3 / 3)
    k = np.minimum((u < 1).sum(1), nr - 1); k0 = np.maximum(k - 1, 0)
    u0 = np.take_along_axis(u, k0[:, None], 1)[:, 0]; u1 = np.take_along_axis(u, k[:, None], 1)[:, 0]
    rf[i] = rr[k0] + dr * np.clip((1 - u0) / np.maximum(u1 - u0, 1e-12), 0, 1)
  s_th = soft_deg / (180 / nth); s_ph = soft_deg / (360 / nph)
  if soft_deg > 0:
    rf = gaussian_filter1d(rf, s_th, 0, mode='nearest'); rf = gaussian_filter1d(rf, s_ph, 1, mode='wrap')
  rfp = np.concatenate([rf, rf[:, :1]], 1)
  def look(v):
    t = np.arccos(np.clip(v[:, 2], -1, 1)) / np.pi * nth - 0.5; p_ = (np.arctan2(v[:, 1], v[:, 0]) % (2 * np.pi)) / (2 * np.pi) * nph
    return map_coordinates(rfp, [np.clip(t, 0, nth - 1), p_], order=1, mode='nearest')
  return look


def build2(B, N, rng):
  """(15 Dec, structure 2) the cloud as photos show it from ANY side: turbulent gas compressed into sheets and
  filaments by shocks (zero sets of further turbulent fields, stretched along a magnetic field axis), an irregular
  cloud edge, a smooth ionisation front (front_sphere) whose wrinkles seen edge-on become the bright rims, neutral
  fingers left in the shadows of dense clumps, dust mixed into the ionised gas too, and [O III] set by the distance
  from the cluster (the hard photons' reach) with patchy ionisation, so the line layers hold in projection from every side"""
  Rs = stromgren_pc(B['Q_per_s'], B['n_cm3']); box = B.get('box_rs', 2.6) * Rs; dl = box / N
  ax = (np.arange(N) + 0.5) / N - 0.5; X, Y, Z = np.meshgrid(ax * box, ax * box, ax * box, indexing='ij')
  sig = math.sqrt(math.log(1 + (0.4 * B.get('mach', 6)) ** 2)); fa = B.get('field_axis', [0.8, 0.5, 0.3]); an = B.get('aniso', 1.6)
  dens = np.exp(sig * fbm3_axis(N, B.get('beta', 3.7), rng, fa, an) - sig ** 2 / 2)
  w = B.get('sheet_w', 0.1); g1 = fbm3_axis(N, B.get('sheet_beta', 3.4), rng, fa, an); g2 = fbm3_axis(N, B.get('sheet_beta', 3.4), rng, fa, an)
  sp_ = B.get('shock_patch', 0.8); inter = np.exp(sp_ * fbm3(N, 4.5, rng) - sp_ ** 2 / 2)                  # shocks are intermittent: strong in some regions only
  dens = dens * (1 + inter * (B.get('sheets', 2.5) * np.exp(-(g1 / w) ** 2) + B.get('filaments', 4.0) * np.exp(-(g1 ** 2 + g2 ** 2) / (1.5 * w) ** 2)))
  del g1, g2
  c = np.array(B.get('cluster_offset', [0.0, 0.0, 0.0])) * Rs
  gv = B.get('gradient', [0.4, 0.2, 0.0])
  # the large-scale gradient (the cloud's dense side) is wrinkled too: a plane of dense gas seen edge-on drew a ruler-straight front
  gw = (X * gv[0] + Y * gv[1] + Z * gv[2]) / Rs + B.get('grad_wrinkle', 0.0) * fbm3(N, 4.6, rng)
  dens = dens * np.exp(np.clip(gw, -3, 3))
  rc = np.sqrt(X ** 2 + Y ** 2 + Z ** 2) / (box / 2)
  cr = B.get('cloud_r', 0.85) * np.exp(B.get('edge_amp', 0.3) * fbm3(N, 4.2, rng))   # irregular edge, not a ball
  dens = dens * np.exp(-(rc / cr) ** 4)
  # recombinations go as n^2: scale so <n^2> inside R_s is n_cm3^2 (the clumpy cloud keeps the cluster's photon budget;
  # the parent cloud's shell below comes on top, so it bounds the glow instead of dimming it)
  dens = dens / math.sqrt(float(np.mean(dens[np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) < Rs] ** 2))) * B.get('dens_norm', 1.0)
  # the parent molecular cloud: H II regions sit inside the cloud they formed in, so from ANY side some of its cold
  # sheets lie between us and the glow (the dark lanes and bays with bright rims in every H II photo); a torn shell
  # of large-scale sheets round the region, with holes where the hot gas broke out
  if B.get('gmc', 0) > 0:
    g3 = fbm3_axis(N, B.get('gmc_beta', 3.9), rng, fa, an); holes = fbm3(N, 4.4, rng)
    sh = np.exp(-((rc - B.get('gmc_r', 0.62)) / B.get('gmc_w', 0.16)) ** 2) * np.exp(-(g3 / B.get('gmc_sheet', 0.45)) ** 2)
    sh = sh * np.clip((holes + B.get('gmc_cover', 0.3)) / 0.5, 0, 1) * np.clip(1 + 0.6 * holes, 0.3, 3)
    dens = dens + B['gmc'] * sh * np.exp(np.clip(gw, -3, 3)); del g3, holes, sh
  del rc, cr
  look = front_sphere(dens, c, box, Rs, soft_deg=B.get('front_soft_deg', 1.5))
  v = np.stack([X - c[0], Y - c[1], Z - c[2]], -1).reshape(-1, 3); r = np.linalg.norm(v, axis=1); vn = v / np.maximum(r[:, None], 1e-9); del v
  Rf = np.empty(len(vn), np.float32)
  for s in range(0, len(vn), 2000000): Rf[s:s + 2000000] = look(vn[s:s + 2000000])
  del vn; Rf = Rf.reshape(X.shape); r = r.reshape(X.shape).astype(np.float32)
  dd = (r - Rf) / dl                                                 # voxels past the front (negative inside)
  ion = 1 / (1 + np.exp(np.clip(dd / B.get('front_vox', 0.7), -40, 40)))
  cavity = 1 - B.get('cavity', 0.5) * np.exp(-(r / (0.2 * Rs)) ** 2)
  ne = smooth3(dens, B.get('ion_smooth_vox', 1.0) * N / 256) * ion * cavity
  flux = np.minimum(Rs / np.maximum(r, 1e-3), 2.0)                 # photo-evaporated skin is brighter where the starlight is stronger
  ds_ = smooth3(dens, 0.6 * N / 256)
  # an ionisation-bounded front recombines what reaches it: its skin brightness follows the incoming flux and stops growing
  # with density (a soft cap): dense pebbles no longer outshine the front as a speckle of hot dots
  dc = B.get('rim_cap', 1e9); dsc = ds_ / (1 + ds_ / dc)
  rim = B.get('rim', 1.0) * dsc ** 2 * np.exp(-((dd - 0.5) / B.get('rim_vox', 1.3)) ** 2) * cavity * flux
  ha = ne ** 2 + rim
  patch = np.exp(B.get('o3_patch', 0.5) * fbm3(N, 3.8, rng))     # ionisation is uneven: clumps shield, gaps let hard light through
  oiii = ne ** 2 * np.clip(1 - r / (B.get('o3_reach', 0.6) * Rs), 0, 1) ** 1.5 * B.get('o3_strength', 0.5) * patch
  # [S II] needs low ionisation: its ratio to H-alpha climbs as the ionisation parameter U ~ Q / (r^2 n) falls (outer and
  # far-front gas), on top of the partly ionised skin just past the front
  ru = np.minimum(r / Rs, 2.0)
  sii = (ne ** 2 * (np.exp(-((dd + 0.5) / 1.5) ** 2) * 0.35 + B.get('s2_u', 0.15) * ru ** B.get('s2_pow', 1.5)) + rim * 0.6 * ru ** 0.5
         + B.get('s2_skin', 0.0) * dsc ** 2 * np.exp(-((dd - 1.5) / 1.5) ** 2) * flux)
  dust = (dens * (1 - ion) + B.get('dust_ion', 0.08) * ne) * B.get('dust', 2.0)
  # dust columns are drawn at voxel scale and stretched 4 x to the photo: single dense voxels came out as square black
  # pixels in a patch of 'pebbles'; a light blur keeps the lanes sharp at the photo's scale without the voxel grid
  dust = smooth3(dust, B.get('dust_smooth_vox', 0.0) * N / 256)
  # blue reflection light: dust only scatters starlight it receives, ~1/r^2 from the cluster and dimmed by the neutral
  # gas it crosses past the front (the old term lit every dusty cell alike: a flat blue fog cut by the box walls)
  B = dict(B); B['_refl'] = (dust * np.minimum((Rs / np.maximum(r, 1e-3)) ** 2, 9.0) * np.exp(-np.maximum(dd, 0) * dl / (B.get('refl_depth', 0.12) * Rs))).astype(np.float32)
  ef = np.clip((0.5 - np.maximum(np.maximum(np.abs(X), np.abs(Y)), np.abs(Z)) / box) / B.get('edge_fade', 0.25), 0, 1); edge = ef * ef * (3 - 2 * ef)   # smoothstep: no straight wall
  ha, oiii, sii, dust = ha * edge, oiii * edge, sii * edge, dust * edge; B['_refl'] *= edge
  return B, Rs, box, ha.astype(np.float32), oiii.astype(np.float32), sii.astype(np.float32), dust.astype(np.float32), c


def build(name, N=160):
  B = json.load(open(os.path.join(HERE, 'nebulae.json')))['bodies'][name]; rng = np.random.default_rng(B['seed'])
  if B.get('structure', 1) >= 2: return build2(B, N, rng)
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


SPRITE = os.environ.get('SPRITE') == '1'
SAT = float(os.environ.get('NEB_SAT', '0.55')); NOISE = float(os.environ.get('NEB_NOISE', '0.015'))
SUBGRID = float(os.environ.get('NEB_SUBGRID', '0.15'))
STRETCH = float(os.environ.get('NEB_STRETCH', '0.1')); HALO = float(os.environ.get('NEB_HALO', '0.3')); SPIKES = float(os.environ.get('NEB_SPIKES', '1.0')); WHITE = float(os.environ.get('NEB_WHITE', '0.8'))
COLS = [(1.0, 0.2, 0.3), (0.15, 0.8, 0.75), (0.8, 0.08, 0.08)]; REFL_COL = (0.35, 0.5, 1.0)
SHARP = float(os.environ.get('NEB_SHARP', '4.0')); EMG = float(os.environ.get('NEB_EMG', '1.0')); DUSTLIT = float(os.environ.get('NEB_DUSTLIT', '0')); SHARP_R = float(os.environ.get('NEB_SHARP_R', '4'))
def render(B, box, ha, oiii, sii, dust, c, res, rng):
  k_ = 1.0
  STRETCH = B.get('stretch', globals()['STRETCH'])   # display stretch is the photographer's choice per target
  SAT = B.get('sat', globals()['SAT']); WHITE = B.get('white', globals()['WHITE']); SHARP = B.get('sharp', globals()['SHARP']); SAT_F = B.get('sat_faint', None)   # (15 Dec) per target, like the stretch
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
  refl = ((B['_refl'] if '_refl' in B else dust) * att).sum(2) * B.get('reflection', 0.02)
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
  # (15 Dec) the unresolved floor of the Milky Way: H II regions lie in the galactic plane, where deep photos show many
  # thousands of stars just above the sky noise (2000 clean dots on black read as a planetarium dome)
  nf = int(B.get('faint_stars', 0) * (res / 1024) ** 2)
  if nf:
    fx_, fy_ = rng.uniform(0, res, nf), rng.uniform(0, res, nf); ff = 0.01 + 0.06 * rng.random(nf) ** 2.5; tt = rng.uniform(3500, 9000, nf)
    np.add.at(st, (fy_.astype(int), fx_.astype(int)), ff[:, None] * np.stack([np.ones(nf), np.minimum(1, 0.55 + tt / 20000), np.minimum(1, 0.2 + tt / 11000)], 1).astype(np.float32))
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
  if SPRITE: st = st * 0   # billboard for the game sky (space/sprite.py): object light only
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
  g_ = out.mean(-1, keepdims=True)
  if SAT_F is not None:   # (15 Dec) faint gas keeps its deep line colour, bright gas washes toward white as the sensor fills (one SAT for all turned faint wisps grey)
    out = g_ + (out - g_) * (SAT_F + (SAT - SAT_F) * np.clip(g_ / 0.6, 0, 1))
  else: out = g_ + (out - g_) * SAT                   # line colours through a broadband camera are less pure than the line ratios
  if not SPRITE: out = out + 0.035 + NOISE * kr * rng.standard_normal(out.shape[:2] + (1,)).astype(np.float32) * (0.5 + 0.5 * rng.random((1, 1, 3)).astype(np.float32))   # sensor grain
  out = np.clip(out, 0, 1)
  return (out * 255 + 0.5).astype(np.uint8), tau


VIEWS_OK = ('v1', 'v2', 'v3', 'wide', 'tilt')
def orient(B, box, ha, oiii, sii, dust, c, view):
  """one camera on the built cloud. v1 looks along z (as before), v2 along x, v3 along y: the same cloud from three
  sides (Wavecairn's three-side check). wide = v1 with a 1.3 x wider field (empty sky padded round the box); tilt = v1
  with the cloud turned +8 deg about the screen's horizontal (as qa/views.sh frames props and run_galaxies.sh galaxies)."""
  F = [ha, oiii, sii, dust] + ([B['_refl']] if '_refl' in B else []); c = np.array(c, float)
  if view in ('v2', 'v3'):
    perm = {'v2': (1, 2, 0), 'v3': (2, 0, 1)}[view]; F = [np.ascontiguousarray(a.transpose(perm)) for a in F]; c = c[list(perm)]
  elif view == 'wide':
    N = F[0].shape[0]; p = int(round(N * 0.15)); F = [np.pad(a, p) for a in F]; box = box * (N + 2 * p) / N
  elif view == 'tilt':
    from scipy.ndimage import rotate
    F = [np.maximum(rotate(a, 8.0, axes=(1, 2), reshape=False, order=1, mode='constant'), 0) for a in F]
    t = math.radians(8.0); y, z = c[1], c[2]; c = np.array([c[0], y * math.cos(t) + z * math.sin(t), -y * math.sin(t) + z * math.cos(t)])
    # scipy turns axes (1, 2) so that index y' = y cos - z sin; check the sign once on a point
    pt = np.zeros((9, 9, 9), np.float32); pt[4, 7, 4] = 1; q = np.unravel_index(np.argmax(rotate(pt, 8.0, axes=(1, 2), reshape=False, order=1)), pt.shape)
    if q[2] < 4: c = np.array([c[0], y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)])
  B = dict(B)
  if len(F) == 5: B['_refl'] = F.pop()
  return B, box, F[0], F[1], F[2], F[3], c


def view_stats(name, B, Rs, box, ha, oiii, sii, dust, tau, c):
  """stats for the gates: radial line profiles round the cluster (projected), dust optical depths, sizes"""
  N = ha.shape[0]; ax = (np.arange(N) + 0.5) / N - 0.5
  Xp, Yp = np.meshgrid(ax * box, ax * box, indexing='ij'); rp = np.hypot(Xp - c[0], Yp - c[1]) / Rs
  bins = np.linspace(0, 2.4, 25); H_ = ha.sum(2); O_ = oiii.sum(2); S_ = sii.sum(2)
  prof = lambda m: [float(m[(rp >= bins[k]) & (rp < bins[k + 1])].mean()) if ((rp >= bins[k]) & (rp < bins[k + 1])).any() else 0.0 for k in range(len(bins) - 1)]
  return {'name': name, 'stromgren_pc': Rs, 'box_pc': box, 'n_cm3': B['n_cm3'], 'Q_per_s': B['Q_per_s'], 'bins_rs': bins.tolist(),
          'ha_profile': prof(H_), 'o3_profile': prof(O_), 's2_profile': prof(S_), 'tau_max': float(tau[:, :, -1].max()),
          'tau_median': float(np.median(tau[:, :, -1][dust.sum(2) > 0.2 * dust.sum(2).max()])), 'ionised_share': float((ha > 0).mean())}


if __name__ == '__main__':
  # Views: NEB_VIEWS (15 Dec, space-separated, any of v1 v2 v3 wide tilt; see orient()) builds the cloud ONCE and renders
  # each view as NAME.<view>.png + NAME.<view>_stats.json (the gates read each view's own projection). NEB_VIEW=vN (one
  # view) still works; neither set writes NAME.png as before.
  name, OUT = sys.argv[1], sys.argv[2]; res = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
  os.makedirs(OUT, exist_ok=True); VIEWS = (os.environ.get('NEB_VIEWS') or os.environ.get('NEB_VIEW') or '').split() or ['']
  bad = [v for v in VIEWS if v and v not in VIEWS_OK]
  if bad: sys.exit('NEB_VIEWS: unknown view %s (use %s)' % (bad, ' '.join(VIEWS_OK)))
  B0, Rs, box0, ha0, oiii0, sii0, dust0, c0 = build(name, int(os.environ.get('NEB_N', 160)))
  from PIL import Image
  for VIEW in VIEWS:
    tag = name + ('.' + VIEW if VIEW else '')
    B, box, ha, oiii, sii, dust, c = orient(B0, box0, ha0, oiii0, sii0, dust0, c0, VIEW or 'v1')
    rgb, tau = render(B, box, ha, oiii, sii, dust, c, res, np.random.default_rng(B['seed'] + 1))
    if SPRITE:
      from sprite import to_rgba; Image.fromarray(to_rgba(rgb), 'RGBA').save(os.path.join(OUT, tag + '.sprite.png')); continue
    Image.fromarray(rgb).save(os.path.join(OUT, tag + '.png'))
    st = view_stats(name, B, Rs, box, ha, oiii, sii, dust, tau, c)
    json.dump(st, open(os.path.join(OUT, tag + '_stats.json'), 'w'), indent=1)
    print('NEBULA', tag, 'R_s %.1f pc' % Rs, 'box %.1f pc' % box, 'tau max %.1f' % st['tau_max'], flush=True)
