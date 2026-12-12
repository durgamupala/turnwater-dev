# Airless rocky body maps (moons, asteroids, airless sister planets) from impact physics, not from painted noise.
#   python3 body_maps.py BODY OUT_DIR [W]        (BODY from bodies.json; W = map width, height W/2; default 4096)
# Writes OUT_DIR/BODY_{height.npy (metres), height16.png, albedo.png (sRGB, normal albedo), normal.png, mask.png
# (R = mare, G = fresh ejecta/rays)} + BODY_stats.json (what the gates read).
# The history, oldest first:
#   1. a pre-impact crust with gentle long-wavelength relief and composition patches (highland albedo spread)
#   2. giant basins (peak rings, deep floors) on any side
#   3. the saturated old crater population: N(>D) ~ D^-2 (Neukum slope), shapes from physics.crater_shape
#      (simple bowls below the transition diameter, flat floors + central peaks + terraces above it)
#   4. mare flooding: dark basalt fills the low floors of basins on the side that faces Veyra (tidally locked bodies
#      flood on the near side, where the crust is thinner), up to the body's maria share
#   5. younger craters on top of everything (fewer: maria count about a third of the highland density)
#   6. the youngest few keep bright ejecta and long rays (space weathering has not darkened them yet)
# Each crater is stamped in its own lat/lon window on the sphere (true angular distance), so poles are right.
import sys, os, json, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import physics as PH

def fbm(shape, beta, rng, lo=1.0):
  """power-law noise (spectral slope beta), unit std, tileable in x (equirect wrap)."""
  H, W = shape; fy = np.fft.fftfreq(H)[:, None]; fx = np.fft.rfftfreq(W)[None, :]
  f = np.sqrt(fx ** 2 + fy ** 2); f[0, 0] = 1
  amp = f ** (-beta / 2); amp[0, 0] = 0; amp[f < lo / max(H, W)] = 0
  ph = rng.standard_normal((H, W // 2 + 1)) + 1j * rng.standard_normal((H, W // 2 + 1))
  n = np.fft.irfft2(amp * ph, s=(H, W)); return (n - n.mean()) / (n.std() + 1e-9)

def sph_noise(lat, lon, rng, beta=3.6, kmin=1.0, kmax=24.0, n=600):
  """isotropic noise on the sphere (sum of random plane waves in 3D), seamless at the poles and the date line;
  spectral slope beta like fbm. Unit std."""
  x = np.cos(lat)[:, None] * np.cos(lon)[None, :]; y = np.cos(lat)[:, None] * np.sin(lon)[None, :]; z = np.sin(lat)[:, None] * np.ones_like(lon)[None, :]
  out = np.zeros(x.shape, np.float32)
  k = kmin * (kmax / kmin) ** rng.random(n)                       # log-uniform wavenumbers
  amp = k ** (-(beta - 1) / 2)                                      # 2D-surface spectrum slope
  dv = rng.standard_normal((n, 3)); dv /= np.linalg.norm(dv, axis=1, keepdims=True)
  ph = rng.uniform(0, 2 * math.pi, n)
  for i in range(n):
    out += (amp[i] * np.cos(k[i] * (dv[i, 0] * x + dv[i, 1] * y + dv[i, 2] * z) + ph[i])).astype(np.float32)
  return (out - out.mean()) / (out.std() + 1e-9)

def sph_grid(H, W):
  lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi; lon = ((np.arange(W) + 0.5) / W) * 2 * math.pi - math.pi
  return lat, lon

class Body:
  def __init__(s, name, W):
    s.p = PH.moon_params(name); s.name = name; s.W = W; s.H = W // 2
    s.R = s.p['radius_km']; s.rng = np.random.default_rng(s.p['seed'])
    s.lat, s.lon = sph_grid(s.H, s.W); s.px_km = 2 * math.pi * s.R / W
    s.h = np.zeros((s.H, s.W), np.float32)            # km
    s.alb = np.zeros((s.H, s.W), np.float32)          # relative albedo offset (log units)
    s.mare = np.zeros((s.H, s.W), np.float32); s.fresh = np.zeros((s.H, s.W), np.float32)
    s.craters = []

  def window(s, lat0, lon0, ang):
    """rows/cols (with wrap) covering an angular radius ang around (lat0, lon0) and the distance there (radians)."""
    H, W = s.H, s.W
    r0 = max(0, int((0.5 - (lat0 + ang) / math.pi) * H) - 1); r1 = min(H, int((0.5 - (lat0 - ang) / math.pi) * H) + 2)
    clat = min(abs(lat0) + ang, math.pi / 2 - 1e-3)
    dlon = ang / max(math.cos(clat), 1e-3)
    if dlon >= math.pi or r0 == 0 or r1 == H: cols = np.arange(W)
    else:
      c0 = int(((lon0 - dlon + math.pi) / (2 * math.pi)) * W) - 1; c1 = int(((lon0 + dlon + math.pi) / (2 * math.pi)) * W) + 2
      cols = np.arange(c0, c1) % W
    rows = np.arange(r0, r1)
    la = s.lat[rows][:, None]; lo = s.lon[cols][None, :]
    d = 2 * np.arcsin(np.sqrt(np.clip(np.sin((la - lat0) / 2) ** 2 + np.cos(la) * math.cos(lat0) * np.sin((lo - lon0) / 2) ** 2, 0, 1)))
    # bearing (for rays / asymmetry)
    az = np.arctan2(np.sin(lo - lon0) * np.cos(la), math.cos(lat0) * np.sin(la) - math.sin(lat0) * np.cos(la) * np.cos(lo - lon0))
    return np.ix_(rows, cols), d, az

  def random_point(s):
    z = s.rng.uniform(-1, 1); return math.asin(z), s.rng.uniform(-math.pi, math.pi)

  def crater(s, D, lat0=None, lon0=None, fresh=0.0, rays=False):
    if lat0 is None: lat0, lon0 = s.random_point()
    Rk = D / 2; ang = Rk / s.R; d, hr, kind = PH.crater_shape(D, s.p['transition_km'])
    if s.p.get('ice'):   # warm-ish ice flows over aeons: big craters relax, their floors bow up (Ganymede, Callisto)
      rel = 1 / (1 + (D / s.p.get('relax_km', 60.0)) ** 1.5); d *= 0.35 + 0.65 * rel; hr *= 0.5 + 0.5 * rel
    reach = 5.0 if not rays else 30.0   # great ray systems run 1500 km from an 85 km crater (35 radii)
    ix, dist, az = s.window(lat0, lon0, min(ang * reach, math.pi))
    r = dist / ang
    old = s.h[ix]
    # base level = the surface the impact hit (mean of the old ground around the rim)
    ring = (r > 0.9) & (r < 1.3); base = float(old[ring].mean()) if ring.any() else float(old.mean())
    if kind == 'simple':
      prof = np.where(r < 1, hr - d + d * r ** 2, hr * np.maximum(r, 1) ** -3.0)
    else:
      rf = min(0.25 + 0.15 * math.log10(D / s.p['transition_km'] + 1), 0.6)   # flat floor widens with size
      t = np.clip((r - rf) / (1 - rf), 0, 1)
      wall = hr - d + d * (t ** 1.6)
      nterr = 3 + int(min(4, D / (5 * s.p['transition_km'])))                    # slumped terraces
      wall = wall - 0.06 * d * np.sin(t * nterr * math.pi) ** 2 * (t > 0) * (t < 1)
      prof = np.where(r < 1, wall, hr * np.maximum(r, 1) ** -3.0)
      if D < 12 * s.p['transition_km']:   # central peak
        ph_ = 0.35 * d * (1 + 0.3 * s.rng.standard_normal())
        prof = prof + ph_ * np.exp(-(r / 0.13) ** 2) * (1 + 0.4 * np.sin(az * 3 + s.rng.uniform(0, 6)))
      else:                                 # peak ring basin
        prof = prof + 0.18 * d * np.exp(-((r - 0.5) / 0.05) ** 2)
    # irregular rim (no perfect circles): azimuthal wobble on the outer flank
    wob = 1 + 0.08 * np.sin(az * 5 + s.rng.uniform(0, 6)) + 0.05 * np.sin(az * 9 + s.rng.uniform(0, 6))
    prof = np.where(r >= 1, prof * wob, prof)
    inherit = np.clip((r - 0.8) / 0.5, 0, 1)   # inside: the old ground is erased; outside: ejecta mantles it
    s.h[ix] = np.where(r < 1.3, old * inherit + (base + prof) * (1 - inherit), old + prof)
    if fresh > 0:
      bright = fresh * np.clip(np.where(r < 1, 0.8, np.maximum(r, 1) ** -2.2), 0, 1)
      if rays:
        nr = 9 + int(s.rng.integers(0, 8)); k = np.zeros_like(az)
        for _ in range(nr * 3):
          a0 = s.rng.uniform(-math.pi, math.pi); w = s.rng.uniform(0.015, 0.06); L = s.rng.uniform(6, 28)
          dd = np.angle(np.exp(1j * (az - a0)))
          k = np.maximum(k, np.exp(-(dd / w) ** 2) * np.clip(1 - (r - 1) / L, 0, 1) * (r > 1))
        bright = np.maximum(bright, fresh * 0.9 * k * np.clip(r, 1, None) ** (-0.3 if D > 0.03 * s.R else -0.5))   # the youngest big craters' rays stay bright far out
      s.fresh[ix] = np.maximum(s.fresh[ix], bright)
    s.craters.append((D, lat0, lon0, kind))

  def population(s, density_scale, Dmin, Dmax, slope=2.0, where=None):
    """impact a crater population N(>D) = k D^-slope per km^2 (lunar highland saturation k ~ 0.1 at slope 2)."""
    area = 4 * math.pi * s.R ** 2
    n = int(density_scale * 0.1 * area * (Dmin ** -slope - Dmax ** -slope))
    u = s.rng.random(n); D = (Dmin ** -slope - u * (Dmin ** -slope - Dmax ** -slope)) ** (-1 / slope)
    D = np.sort(D)[::-1]   # big first so small ones land on top
    for Di in D:
      lat0, lon0 = s.random_point()
      if where is not None and not where(lat0, lon0): continue
      # space1 (11 Dec): real full-moon photos are mottled all over by crater ejecta of every age (bright when young,
      # darkening over ~1 Gyr of space weathering); without it highlands read as one flat bright plate (contrast z +2.3)
      u_ = s.rng.random(); s.crater(float(Di), lat0, lon0, fresh=float(0.25 * u_ ** 8) if s.p.get('halos', True) and u_ > 0.3 else 0.0)
    return n

def build(name, W=4096):
  b = Body(name, W); p = b.p; rng = b.rng; H = b.H
  # 1. crust: long-wavelength relief (a few km) and composition patches
  def sub(f):   # 1/4-size field -> full map; wraps at the date line (a plain resize made each edge its own: 70-100 m seam on
    # the red sister and the fire moon, duet space-gate-faults 12 Dec)
    f = np.asarray(f, np.float32); k = W // f.shape[1]; fp = np.concatenate([f[:, -2:], f, f[:, :2]], 1)
    big = np.asarray(__import__('PIL.Image', fromlist=['Image']).fromarray(fp).resize((fp.shape[1] * k, H), 2), np.float32)
    return big[:, 2 * k:2 * k + W]
  la4, lo4 = sph_grid(H // 4, W // 4)    # smooth fields: computed at 1/4 size on the sphere, then upsampled
  b.h += sub(sph_noise(la4, lo4, rng, 3.6, 1, 40) * 0.0012 * b.R)
  comp = sub(sph_noise(la4, lo4, rng, 3.0, 2, 80))
  if p.get('shape_lumps_km'): b.h += sub(sph_noise(la4, lo4, rng, 4.4, 1, 6, 200) * p['shape_lumps_km'])
  if p.get('axes'):   # bodies under ~100 km are too weak to pull themselves round: a triaxial rubble pile (space4: ours
    # was a ball, every real flyby shows an elongated, saddled body); same volume as the sphere of radius R
    ax_ = np.array(p['axes'], float); ax_ = ax_ / np.prod(ax_) ** (1 / 3)
    X = np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]; Y = np.cos(b.lat)[:, None] * np.sin(b.lon)[None, :]; Z = np.sin(b.lat)[:, None] * np.ones((1, W))
    b.h += (b.R * (1 / np.sqrt((X / ax_[0]) ** 2 + (Y / ax_[1]) ** 2 + (Z / ax_[2]) ** 2) - 1)).astype(np.float32); del X, Y, Z
  Dmin = max(3 * b.px_km, 0.5)
  # 2. basins
  basins = []
  for i in range(p['basins']):
    for _try in range(200):   # basins do not pile on one spot: centres at least 0.7 x the sum of radii apart
      D = float(b.R * (0.75 - 0.6 * rng.random() ** 0.6))   # space1: few great basins, more mid-size ones (the Moon's run 300-1200 km on R 1737)
      if i < max(1, int(p['basins'] * 0.6)) and p.get('tidally_locked'):   # near-side basins (lon ~ 0 faces Veyra)
        lat0 = rng.uniform(-0.9, 0.9); lon0 = rng.uniform(-1.3, 1.3)
      else: lat0, lon0 = b.random_point()
      ok = all(math.acos(max(-1, min(1, math.sin(lat0) * math.sin(la) + math.cos(lat0) * math.cos(la) * math.cos(lon0 - lo)))) * b.R
               > 0.62 * (D + Dq) / 2 for Dq, la, lo in basins)
      if ok: break
    b.crater(D, lat0, lon0); basins.append((D, lat0, lon0))
  # 3. old saturated population
  n_old = b.population(p.get('crater_density', 1.0), Dmin, b.R * 0.3)
  # 3b. rocky planets with air (kind rocky_dusty): the crust split into old cratered uplands and younger smooth
  # lowlands (a hemispheric step, like Mars' dichotomy: lowlands resurfaced, so their old craters are buried), a
  # volcanic rise with shield volcanoes whose height gravity caps (H_max ~ 78 km / g: a taller cone sinks into its
  # own crust), and a great rift canyon cut across the rise
  b.dust = np.zeros((H, W), np.float32); b.cap = np.zeros((H, W), np.float32); b.low = np.zeros((H, W), np.float32); b.rift = np.zeros((H, W), np.float32)
  if p.get('kind') == 'rocky_dusty':
    X = np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]; Y = np.cos(b.lat)[:, None] * np.sin(b.lon)[None, :]; Z = np.sin(b.lat)[:, None] * np.ones((1, W))
    pv = np.array([0.25, -0.2, 0.95]); pv /= np.linalg.norm(pv)
    edge = sub(sph_noise(la4, lo4, rng, 2.6, 2, 60)) * 0.12
    low = np.clip(((X * pv[0] + Y * pv[1] + Z * pv[2]) - 0.25 + edge) / 0.08 + 0.5, 0, 1); low = low * low * (3 - 2 * low)
    b.low = low.astype(np.float32)
    b.h = b.h * (1 - 0.8 * low) - p.get('dichotomy_km', 4.0) * low
    gH = 78.0 / b.p['g']; b.vol = []
    rv = np.array([math.cos(-0.15) * math.cos(-1.9), math.cos(-0.15) * math.sin(-1.9), math.sin(-0.15)])   # the rise, away from the near-side centre
    dot = np.clip(X * rv[0] + Y * rv[1] + Z * rv[2], -1, 1); ang = np.arccos(dot)
    rise = p.get('rise_km', 7.0) * np.clip(1 - ang / 0.55, 0, 1) ** 1.6; b.h += rise
    for k in range(int(p.get('volcanoes', 0))):
      Hv = gH * (0.95 if k == 0 else float(rng.uniform(0.25, 0.65))) - (rise.max() if k == 0 else 0) * 0.5
      if k == 0: c = rv + 0.35 * np.cross(rv, [0, 0, 1])
      else: c = rv + rng.uniform(-0.35, 0.35, 3)
      c = c / np.linalg.norm(c); Rv = 20.0 * Hv / b.R   # shield flanks ~3-5 deg
      da = np.arccos(np.clip(X * c[0] + Y * c[1] + Z * c[2], -1, 1)); m = da < Rv * 1.2
      rr = da[m] / Rv; cone = Hv * np.clip(1 - rr, 0, None) ** 1.5
      cone = cone - Hv * 0.12 * np.clip(1 - rr / 0.08, 0, 1) ** 0.5                     # summit caldera
      cone = cone + 0.6 * np.exp(-((rr - 1.0) / 0.06) ** 2) * (Hv / 20)                 # basal scarp
      b.h[m] = b.h[m] + cone
      b.vol.append((round(Hv, 2), round(float(math.degrees(math.asin(c[2]))), 2), round(float(math.degrees(math.atan2(c[1], c[0]))), 2)))
    # rift canyon: an arc east of the rise, steep walls, ragged width, a few side branches
    av = np.cross(rv, [0, 0, 1]); av /= np.linalg.norm(av); nv = np.cross(rv, av)
    wig = sub(sph_noise(la4, lo4, rng, 3.0, 4, 120))
    for j in range(1 + int(p.get('rift_branches', 3))):
      if j == 0: n_ = nv; s0, s1, wk, dk = 0.3, 1.3, 170.0, p.get('rift_km', 6.0)
      else:
        off = rng.uniform(-0.06, 0.06); n_ = nv + off * rv; s0 = rng.uniform(0.4, 1.0); s1 = s0 + rng.uniform(0.12, 0.3); wk = rng.uniform(20, 45); dk = p.get('rift_km', 6.0) * rng.uniform(0.4, 0.8)
      n_ = n_ / np.linalg.norm(n_)
      dd = X * n_[0] + Y * n_[1] + Z * n_[2] + (wk / b.R) * 0.8 * wig
      along = np.arctan2(X * av[0] + Y * av[1] + Z * av[2], X * rv[0] + Y * rv[1] + Z * rv[2])
      wl = (wk / b.R) * (0.6 + 0.5 * np.clip(np.sin(along * 23 + j) * 0.5 + 0.5 + 0.4 * wig, 0, 1.5))
      inr = np.clip(np.minimum(along - s0, s1 - along) / 0.08, 0, 1)
      m = (np.abs(dd) < 1.5 * wl) & (inr > 0)
      prof = np.clip((1.0 - np.abs(dd[m]) / wl[m]) / 0.25, 0, 1)                       # flat floor, steep walls
      b.h[m] = b.h[m] - dk * prof * inr[m]; b.rift[m] = np.maximum(b.rift[m], prof * inr[m])
    # dust: wind piles bright fine dust on high, smooth, old ground; dark sand and bare rock in lowland basins and
    # on slopes the wind sweeps (patchy provinces hundreds of km across, with ragged edges)
    hn_ = (b.h - np.percentile(b.h, 5)) / max(1e-6, float(np.percentile(b.h, 95) - np.percentile(b.h, 5)))
    prov = sub(sph_noise(la4, lo4, rng, 2.8, 2, 90)) + 0.45 * sub(sph_noise(la4, lo4, rng, 2.2, 12, 220))
    b.dust = np.clip(0.62 + 0.55 * prov + 0.45 * (hn_ - 0.5) + 0.5 * rise / max(1e-6, rise.max()), 0, 1).astype(np.float32)
    # polar caps: water ice under a seasonal frost; edges cut by spiral troughs the katabatic winds carve
    for sgn, latc in ((1, p.get('cap_lat', 80.0)), (-1, p.get('cap_lat', 80.0) + 3)):
      colat = (math.pi / 2 - sgn * b.lat)[:, None] * np.ones((1, W))
      ang_ = b.lon[None, :] * np.ones((H, 1))
      spiral = np.sin(2 * ang_ + colat * 18 * sgn + sub(sph_noise(la4, lo4, rng, 3.0, 3, 80)) * 1.2)
      lim = math.radians(90 - latc) * (1 + 0.25 * sub(sph_noise(la4, lo4, rng, 2.4, 2, 60)))
      trough = np.clip((spiral - 0.82) / 0.12, 0, 1)                                       # thin dark spiral troughs (sun-facing slopes bare)
      cap = np.clip((lim - colat) / 0.03 + 0.5, 0, 1) * (1 - 0.6 * trough)
      b.cap = np.maximum(b.cap, cap.astype(np.float32))
      b.h = b.h + 2.5 * np.clip((lim - colat) / 0.12, 0, 1) * (sgn > 0 or 0.8)
  # 3c. tidally heated volcanic moon (kind volcanic): eruptions bury every impact crater, so the surface shows calderas
  # (paterae: steep-walled pits 20-200 km across, black fresh lava floors), long dark lava flows, and plume fallout
  # rings (red short-chain sulphur, white SO2 frost) around the big vents; tall isolated block mountains pushed up by
  # crust sinking under the lava load. Paterae density ~10 per million km^2 (Io: ~400 over 42 million km^2)
  b.pat = np.zeros((H, W), np.float32); b.ring = np.zeros((H, W), np.float32); b.frost = np.zeros((H, W), np.float32); b.flow = np.zeros((H, W), np.float32)
  if p.get('kind') == 'volcanic':
    X = np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]; Y = np.cos(b.lat)[:, None] * np.sin(b.lon)[None, :]; Z = np.sin(b.lat)[:, None] * np.ones((1, W))
    area = 4 * math.pi * b.R ** 2; n_p = int(p.get('paterae_per_Mkm2', 10) * area / 1e6); b.n_pat = n_p
    edge = sub(sph_noise(la4, lo4, rng, 2.2, 8, 200))
    for k in range(n_p):
      v = rng.standard_normal(3); v /= np.linalg.norm(v); Dk = float(np.clip(rng.lognormal(math.log(45), 0.6), 15, 220)); rk = Dk / 2 / b.R
      ix, dist, _ = b.window(math.asin(v[2]), math.atan2(v[1], v[0]), rk * 4 + 0.02)
      shape = dist / rk * (1 + 0.25 * edge[ix])                                  # irregular, scalloped outlines
      fl = np.clip((1.0 - shape) / 0.06, 0, 1)
      b.h[ix] = b.h[ix] - float(rng.uniform(0.5, 2.0)) * fl                          # flat floor, steep wall
      b.pat[ix] = np.maximum(b.pat[ix], fl * float(rng.uniform(0.5, 1.0)))
      if rng.random() < 0.3:   # an active vent: a lava flow running downhill-ish from the rim, and plume fallout
        ang = rng.uniform(0, 2 * math.pi); Lf = rk * rng.uniform(2, 6)
        ca, sa = math.cos(ang), math.sin(ang)
        along = (dist * np.cos(_ - ang) if isinstance(_, np.ndarray) else dist); acr = dist * np.sin(_ - ang) if isinstance(_, np.ndarray) else 0 * dist
        flow = np.clip(1 - np.abs(acr) / (rk * 0.35 * (1 + 0.6 * edge[ix])), 0, 1) * (along > 0) * np.clip(1 - along / Lf, 0, 1)
        b.flow[ix] = np.maximum(b.flow[ix], flow)
      if rng.random() < p.get('plume_share', 0.06):   # big plume: a fallout ring 300-700 km out, red or white
        Rr = rng.uniform(300, 700) / b.R; ix2, d2, _2 = b.window(math.asin(v[2]), math.atan2(v[1], v[0]), Rr * 1.4)
        ringv = 0.6 * np.exp(-((d2 - Rr * (1 + 0.2 * edge[ix2])) / (Rr * 0.3)) ** 2) + 0.25 * np.clip(1 - d2 / Rr, 0, 1)   # diffuse fallout
        if rng.random() < 0.5: b.ring[ix2] = np.maximum(b.ring[ix2], ringv)
        else: b.frost[ix2] = np.maximum(b.frost[ix2], ringv * 0.8)
    for k in range(int(p.get('mountains', 12))):   # block mountains: tilted crust slabs, steep scarps, several km tall
      v = rng.standard_normal(3); v /= np.linalg.norm(v); Lm = rng.uniform(80, 250) / b.R
      ix, dist, az = b.window(math.asin(v[2]), math.atan2(v[1], v[0]), Lm * 1.5)
      tilt = 1 + 0.6 * np.cos(az - rng.uniform(0, 6)) if isinstance(az, np.ndarray) else 1
      b.h[ix] = b.h[ix] + float(rng.uniform(3, 0.9 * p.get('mountain_km', 10))) * np.clip((1 - dist / Lm * (1 + 0.2 * edge[ix])) / 0.15, 0, 1) * 0.5 * tilt
  # 4. mare flooding of near-side basin floors, up to the maria share of the near side
  near = (np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]) > 0
  target = p['maria']
  if target > 0:
    inb = np.zeros((H, W), np.float32)
    for D, la, lo in basins:
      ix, dist, _ = b.window(la, lo, min(D / 2 / b.R * 1.6, math.pi))
      inb[ix] = np.maximum(inb[ix], np.clip(1.5 - dist / (D / 2 / b.R), 0, 1))
    # basins flood first, then the lowlands joined to them: rank near-side ground by height minus a basin bonus
    relief = float(np.percentile(b.h, 95) - np.percentile(b.h, 5))
    # tidally locked: the crust is thinner on the side facing Veyra, so lava reaches the surface more easily there
    # (a smooth penalty with distance from the sub-Veyra point, never a hard hemisphere line)
    cosv = np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]
    score = b.h - 0.6 * inb * relief + (0.6 * relief * (1 - cosv) if p.get('tidally_locked') else 0)
    # space1: basin floors are flat, so the flood line hugged the rim circle (round seas, hard rims). Real shores follow
    # the buried, broken pre-mare ground: lobes, bays, islands. Fractal ground under the lava sets the shore.
    score = score + 0.3 * relief * fbm((H, W), 2.3, rng).astype(np.float32)
    # lava stays inside basins and spills only a little past their rims (round seas, not one continental flood)
    # owner gap sheet 12 Dec: one continent-sized dark blob; real seas are separate round basins joined by narrow straits,
    # so the lava stays well inside the basins (rim spill only where the ground outside is lower)
    pool = inb > 0.35
    hn = np.where(pool, score, np.inf); w = np.cos(b.lat)[:, None] * np.ones((1, W))
    from scipy import ndimage
    order = np.argsort(hn, axis=None); cw = np.cumsum(w.ravel()[order]); tot = (w * near).sum()
    lo_w, hi_w = 0.0, 1.0; want = target; dark_draw = rng.random(1 << 22); best = None
    # basins are deep, so the flood stopped at the rim circle (space1: round seas, hard rims); real shores are lobate
    # (lava ran into the broken ground round the rim, ejecta and later craters ate back into it): the sea outline is
    # warped by fractal offsets of tens of km at every scale, inside the share search so the share still holds
    amp = 70.0 / b.px_km
    dy = fbm((H, W), 2.6, rng).astype(np.float32) * amp; dx = fbm((H, W), 2.6, rng).astype(np.float32) * amp / np.maximum(np.cos(b.lat), 0.2)[:, None]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); wy, wx = np.clip(yy + dy, 0, H - 1), (xx + dx) % W; del yy, xx
    warp = lambda m_: ndimage.map_coordinates(m_.astype(np.uint8), [wy, wx], order=0, mode='wrap').astype(bool)
    for it in range(14):   # bisection on the flood level: merging lowlands can jump the share, so keep the closest
      k = min(int(np.searchsorted(cw, want * tot)), int(pool.sum()) - 1); level = hn.ravel()[order[k]]
      m = (hn <= level)
      # lava erupts through basin floors and spreads through the lowlands joined to them: keep only flooded regions
      # that touch a basin (isolated low crater floors stay highland grey, with an occasional dark floor)
      lab, nl = ndimage.label(m, structure=np.ones((3, 3)))
      keep = np.unique(lab[(inb > 0.5) & m]); keep = keep[keep > 0]
      size = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, nl + 1))
      dark_floor = np.arange(1, nl + 1)[(size > 40) & (dark_draw[:nl] < 0.25)]
      m = warp(np.isin(lab, np.concatenate([keep, dark_floor])))
      share = float((w * m * near).sum() / tot)
      if best is None or abs(share - target) < abs(best[0] - target): best = (share, m)
      if abs(share - target) < 0.01: break
      if share > target: hi_w = want
      else: lo_w = want
      want = (lo_w + hi_w) / 2
    m = best[1]
    # shores: highland ejecta thrown over the lava edge mixes the two over ~10-25 km, ragged, never a clean line
    mf = ndimage.gaussian_filter(m.astype(np.float32), max(1.0, 18.0 / b.px_km), mode=('nearest', 'wrap'))
    edge_n = fbm((H, W), 2.2, rng).astype(np.float32) + 0.8 * fbm((H, W), 3.0, rng).astype(np.float32)   # ragged at every scale
    lo_t, hi_t = 0.1, 0.9
    for _ in range(12):   # the ragged blend thins the seas: move the shore threshold so the blended share = the clock's
      t_ = (lo_t + hi_t) / 2; te = 0.5 + (t_ - 0.5) * np.clip(cosv * 3 + 0.5, 0, 1)   # far side keeps its own few dark floors
      b.mare = np.clip((mf - te + 0.18 * edge_n) / 0.5 + 0.5, 0, 1) ** 1.3
      if float((w * b.mare * near).sum() / tot) < target: hi_t = t_
      else: lo_t = t_
    b.fresh *= (1 - b.mare)   # lava buries the halos of the craters that came before it
    lvl = float(np.percentile(b.h[hn <= level], 70))   # lava pools level: the basalt surface sits near the fill height
    flat = lvl + 0.04 * fbm((H, W), 3.2, rng).astype(np.float32)           # basalt surface: smooth + wrinkle ridges
    ridges = np.abs(fbm((H, W), 2.6, rng)).astype(np.float32); ridges = np.clip(0.25 - ridges, 0, None) * 0.6
    # the lava surface laps against the old ground: where the old ground is higher it stays (shores follow relief)
    b.h = np.where(m, np.minimum(b.h, flat + ridges) * 0.3 + (flat + ridges) * 0.7, b.h)
    b.h = b.h * (1 - b.mare) + np.minimum(b.h, flat + ridges + 0.3) * b.mare
  # 5. younger population on top (a third of the density: maria show it, highlands are already saturated)
  # grooved resurfacing (icy moons, p.grooved = share of the surface): the ice shell cracked and spread in lanes; warm
  # ice welled up, erased the old craters and froze into sets of parallel ridges a few km apart. Left between the
  # lanes: dark polygons of the ancient dusty crust (space4: our dark moon was one even bright disc, every real photo
  # of such a moon shows two terrains)
  b.groove = np.zeros((H, W), np.float32)
  if p.get('grooved'):
    from scipy import ndimage
    g1 = sub(sph_noise(la4, lo4, rng, 2.4, 2, 9)); thr = float(np.percentile(g1, 100 * (1 - p['grooved'])))
    g2 = sub(sph_noise(la4, lo4, rng, 2.6, 3, 14))
    br = np.clip((g1 - thr + 0.08 * fbm((H, W), 2.3, rng).astype(np.float32)) / 0.15 + 0.5, 0, 1)   # ragged terrain boundary
    # lanes: the shell split along small circles (straight-ish swaths 120-350 km wide) that slice the old crust
    X = np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]; Y = np.cos(b.lat)[:, None] * np.sin(b.lon)[None, :]; Z = np.sin(b.lat)[:, None] * np.ones((1, W))
    fbm_l = [fbm((H, W), 2.2, rng).astype(np.float32)]   # ragged, multi-strand lane edges
    for k in range(int(p.get('groove_lanes', 6))):
      pv = rng.standard_normal(3); pv /= np.linalg.norm(pv); c0 = rng.uniform(-0.15, 0.15); wl = rng.uniform(120, 350) / b.R
      av = np.cross(pv, rng.standard_normal(3)); av /= np.linalg.norm(av); span = rng.uniform(0.3, 0.9) * math.pi
      along = np.arccos(np.clip(X * av[0] + Y * av[1] + Z * av[2], -1, 1))
      dd = X * pv[0] + Y * pv[1] + Z * pv[2] - c0 + wl * 0.3 * g2
      br = np.maximum(br, np.clip(1.2 - np.abs(dd) / wl * 1.4 + 0.3 * fbm_l[0], 0, 1) * np.clip((span - along) / 0.15, 0, 1) * (0.4 + 0.4 * np.clip(0.5 + 0.5 * g2, 0, 1)))   # lanes vary: part old dust left in them
    del X, Y, Z
    br = np.clip(br + 0.25 * fbm((H, W), 2.4, rng).astype(np.float32) * br * (1 - br) * 4, 0, 1)   # ragged lane edges
    g3 = sub(sph_noise(la4, lo4, rng, 4.0, 1, 6)); sp = p.get('groove_km', 8.0)
    ridges = np.sin(2 * math.pi * g3 * b.R * 0.35 / sp) * np.clip(sub(sph_noise(la4, lo4, rng, 3.0, 2, 20)), 0, 1)   # groove sets in swaths, smooth ice between
    sm = ndimage.gaussian_filter(b.h, max(1.0, 20.0 / b.px_km), mode=('nearest', 'wrap'))
    b.h = b.h * (1 - 0.85 * br) + sm * 0.85 * br + br * ridges * p.get('groove_relief_km', 0.4)
    b.groove = br; b.gridge = ridges
  n_young = b.population(0.3 * p.get('crater_density', 1.0), Dmin, b.R * 0.12)
  # tectonic cracks on young ice shells (tidal flexing): long arcs on small circles, double ridges with a dark
  # salt-stained band between (Europa's lineae), younger ones cutting older ones
  lin = np.zeros((H, W), np.float32)
  if p.get('lineae'):
    X = np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]; Y = np.cos(b.lat)[:, None] * np.sin(b.lon)[None, :]; Z = np.sin(b.lat)[:, None] * np.ones((1, W))
    wig = sub(sph_noise(la4, lo4, rng, 3.0, 4, 120)); wig2 = sub(sph_noise(la4, lo4, rng, 2.4, 6, 160))   # seamless at the poles
    chaos = np.clip(sub(sph_noise(la4, lo4, rng, 3.4, 2, 60)) - 1.2, 0, None)          # chaos terrain: broken, stained ice
    for k in range(int(p['lineae'])):
      pv = rng.standard_normal(3); pv /= np.linalg.norm(pv); c0 = rng.uniform(-0.25, 0.25)       # small circle dot(x, p) = c0
      av = np.cross(pv, rng.standard_normal(3)); av /= np.linalg.norm(av); span = rng.uniform(0.25, 1.0)  # arc: only within span of a start dir
      w_km = rng.uniform(2, 12) * (1 if k % 4 else 2.5); w = w_km / b.R
      along = np.arccos(np.clip(X * av[0] + Y * av[1] + Z * av[2], -1, 1))
      # cracks wander (stress field varies) and pinch and swell along their length
      dd = (X * pv[0] + Y * pv[1] + Z * pv[2]) - c0 + w * (2.5 * wig + 0.8 * np.sin(along * rng.uniform(15, 40) + rng.uniform(0, 6)))
      wl = w * (0.45 + 0.55 * np.clip(0.5 + 0.5 * np.sin(along * rng.uniform(6, 18) + rng.uniform(0, 6)) + 0.3 * wig2, 0.1, 1.2))
      m = (np.abs(dd) < 4 * wl) & (along < span * math.pi)
      band = np.exp(-(dd[m] / wl[m]) ** 2); ridge = np.exp(-((np.abs(dd[m]) - 1.2 * wl[m]) / (0.5 * wl[m])) ** 2)
      strength = min(1.0, rng.lognormal(-1.0, 0.6))                          # most cracks are faint, a few dominate
      fade = np.clip((span * math.pi - along[m]) / 0.1, 0, 1) * strength
      b.h[m] = b.h[m] * (1 - 0.7 * band * fade) + (0.25 * w_km / 10) * ridge * fade
      lin[m] = np.maximum(lin[m] * (1 - band * fade * 0.6), band * fade * (0.5 + 0.5 * (k / max(1, p['lineae']))))
  # 6. youngest: fresh bright ejecta + rays
  for i in range(p['young_rayed']):
    # rays only read on a crater at least 3 map cells wide. Clipping the draw to that floor stacked every small one on
    # exactly 3 x Dmin at coarse maps (great moon at 1024: 19 of 22 rayed craters all 118 km, a row of twins); spreading
    # them over the floor..cap window still left a 118-128 km band at 1024 (window under a factor 1.1). A rayed crater
    # smaller than the map can resolve is simply not drawn (the real map at that scale would not show its rays either);
    # draws above the cap are redrawn, so sizes keep the lognormal shape wherever the window allows
    lo_r, hi_r = Dmin * 3, b.R * 0.06; D = float(rng.lognormal(math.log(b.R * 0.02), 0.5))
    for _t in range(12):
      if D <= hi_r: break
      D = float(rng.lognormal(math.log(b.R * 0.02), 0.5))
    big_ = i < 3 and not p.get('atmosphere') and p.get('kind') == 'rocky_airless'
    if not big_ and not lo_r <= D <= hi_r: continue
    # big_: air and dust wipe rays fast, so only airless rock keeps great ray systems
    if big_: D = float(b.R * rng.uniform(0.035, 0.05))   # a few great young ray systems dominate every real full-moon photo (space1 p41)
    ll = (float(rng.uniform(-0.6, 0.6)), float(rng.uniform(-0.7, 0.7))) if big_ and i < 2 and p.get('tidally_locked') else (None, None)   # two of them on the face seen from Veyra
    b.crater(D, *ll, fresh=1.0 if big_ else float(rng.uniform(0.6, 1.0)), rays=True)
  # small fresh craters (bright halos, no long rays): the newest slice of the same impact flux, so their sizes follow
  # the production law N(>D) ~ D^-2 from Dmin up to the young cut-off. They were drawn evenly between 1.2 and 4 x Dmin:
  # a pile of mid-size craters with none above 4 x Dmin, a kink in the size curve that outnumbered the real population
  # on sparsely cratered bodies (ice moon at 1024: ~64 of the ~113 craters the slope gate reads; binned slope -3.2)
  hi_f = max(b.R * 0.12, 4 * Dmin)
  for i in range(p['young_rayed'] * 30):
    D = Dmin * (1 - rng.random() * (1 - (Dmin / hi_f) ** 2)) ** -0.5
    b.crater(float(D), fresh=float(rng.uniform(0.2, 0.6)))
  # albedo (normal albedo): highlands vary by composition; mare basalt about half; fresh material brighter
  # slopes expose fresher, brighter material (crater walls and rims read brighter than level ground)
  gy, gx = np.gradient(b.h, math.pi * b.R / H, 2 * math.pi * b.R / W)
  slope = np.hypot(gy, gx / np.maximum(np.cos(b.lat), 0.05)[:, None])
  hi = np.exp(0.18 * comp) * (1 + 0.35 * np.clip(slope / 0.25, 0, 1)); # mare basalt: separate lava flows of different iron/titanium content, sharp-edged patches of a few tens of km
  flows = fbm((H, W), 2.9, rng).astype(np.float32); flows = np.round(flows * 1.5) / 1.5   # flow units tens to hundreds of km
  # owner gap sheet 12 Dec: our seas were flat even blobs. Real ones vary 0.05-0.09 by titanium in visible patches,
  # and their later craters show as bright rims and walls (fresh basalt and highland rock dug up through the lava)
  ma = 0.32 * np.exp(0.32 * flows + 0.1 * fbm((H, W), 2.4, rng).astype(np.float32) + 0.16 * fbm((H, W), 1.7, rng).astype(np.float32))   # real maria: 0.05-0.09 by titanium (x1.8)
  ma = ma * (1 + 0.9 * np.clip(slope / 0.2, 0, 1))
  a = hi * (1 - b.mare) + ma * b.mare
  if p.get('grooved'): a = a * (0.5 + 1.0 * b.groove) * (1 + 0.06 * b.gridge * b.groove)   # ridge crests clean, troughs dusty   # clean ice lanes about twice the dusty old crust (real: 0.4 vs 0.2)
  if p.get('lineae'):
    lin = np.clip(lin + chaos * 0.8, 0, 1); a = a * (1 - 0.45 * lin)
  if p.get('kind') == 'rocky_dusty':   # dust bright, sand/rock dark (normal albedo ~ 0.3 vs 0.12)
    a = hi * (0.45 + 0.75 * b.dust) * (1 - 0.15 * b.low) * (1 - 0.35 * b.rift)   # canyon floors: dark sand and layered rock
  a = a * (1 + 1.3 * b.fresh)   # fresh ejecta ~2x mature ground (Tycho rays)
  a = a * np.exp(0.05 * fbm((H, W), 1.6, rng).astype(np.float32))    # regolith grain
  wgt = (np.cos(b.lat)[:, None] * near)
  a = a * (p['albedo'] / ((a * wgt).sum() / wgt.sum()))              # near-side mean = the clock's albedo
  for _ in range(6):   # bright ice (0.8+) clips at 1: rescale until the clipped mean holds the clock's albedo
    a = np.minimum(a, 1.0); a = a * (p['albedo'] / ((a * wgt).sum() / wgt.sum()))
  a = np.minimum(a, 1.0)
  tint = np.array(p['tint'], np.float32); tint = tint / tint.mean()
  rgb = a[..., None] * tint[None, None, :]
  # mare basalt is slightly bluer than highlands (titanium), fresh ejecta slightly bluer (immature)
  rgb = rgb * (1 + b.mare[..., None] * np.array([-0.04, 0.0, 0.05]) + b.fresh[..., None] * np.array([-0.02, 0, 0.03]))
  if p.get('kind') == 'rocky_dusty':   # dark ground is greyer, dust redder; ice caps white over everything
    dark_t = np.array(p.get('dark_tint', [1.0, 0.8, 0.66]), np.float32); dark_t = dark_t / dark_t.mean()
    rgb = rgb * (b.dust[..., None] + (1 - b.dust[..., None]) * (dark_t / tint)[None, None, :])
    rgb = rgb * (p['albedo'] / ((rgb.mean(-1) * wgt).sum() / wgt.sum()))
    capc = np.array(p.get('cap_rgb', [0.62, 0.6, 0.58]), np.float32)
    rgb = rgb * (1 - b.cap[..., None]) + capc[None, None, :] * b.cap[..., None] * np.exp(0.06 * fbm((H, W), 2.0, rng).astype(np.float32))[..., None]
  if p.get('kind') == 'volcanic':   # sulphur plains: yellow to orange by sulphur chain length; reddish-brown poles
    g4 = sph_grid(H // 4, W // 4); var = sub(sph_noise(g4[0], g4[1], rng, 2.6, 3, 160)) + 0.6 * sub(sph_noise(g4[0], g4[1], rng, 2.0, 20, 300))
    brn = np.clip(sub(sph_noise(g4[0], g4[1], rng, 2.4, 6, 200)) - 0.6, 0, 1)[..., None] * 0.6   # brown and greenish silicate-rich patches
    yel = np.array([0.80, 0.72, 0.36]); ora = np.array([0.78, 0.55, 0.30]); wht = np.array([0.86, 0.86, 0.80]); red = np.array([0.62, 0.32, 0.20])
    pol = np.clip((np.abs(np.degrees(b.lat)) - 40) / 30, 0, 1)[:, None, None]
    base = yel * np.clip(0.5 + 0.5 * var, 0, 1)[..., None] + ora * np.clip(0.5 - 0.5 * var, 0, 1)[..., None]
    base = base * (1 - 0.35 * pol) + np.array([0.5, 0.36, 0.26]) * 0.35 * pol
    base = base * (1 - brn) + np.array([0.52, 0.48, 0.30]) * brn
    w_ = np.clip(var - 0.9, 0, 1)[..., None]; base = base * (1 - w_) + wht * w_
    base = base * (1 - b.ring[..., None]) + red * b.ring[..., None]
    base = base * (1 - b.frost[..., None]) + wht * b.frost[..., None]
    lava = np.clip(np.maximum(b.pat, b.flow), 0, 1)[..., None]
    base = base * (1 - lava) + np.array([0.06, 0.055, 0.05]) * lava
    base = base * np.exp(0.05 * fbm((H, W), 1.8, rng).astype(np.float32))[..., None]
    rgb = base * (p['albedo'] / ((base.mean(-1) * wgt).sum() / wgt.sum()))
  if p.get('lineae'):
    rgb = rgb * (1 + lin[..., None] * (np.array(p.get('lineae_tint', [0.85, 0.55, 0.35])) - 1))
    rgb = rgb * (p['albedo'] / ((rgb.mean(-1) * wgt).sum() / wgt.sum()))   # keep the body's albedo after staining
  return b, np.clip(rgb, 0, 1), {'n_old': n_old, 'n_young': n_young, 'Dmin_km': Dmin, 'volcanoes_km': getattr(b, 'vol', []), 'paterae': getattr(b, 'n_pat', 0), 'cap_share': float((b.cap * np.cos(b.lat)[:, None]).sum() / (np.cos(b.lat)[:, None] * np.ones((1, W))).sum())}

def normal_map(h_km, R_km):
  H, W = h_km.shape; lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi
  dy = (np.roll(h_km, -1, 0) - np.roll(h_km, 1, 0)) / (2 * math.pi * R_km / H) * -1
  dy[0] = dy[-1] = 0
  dx = (np.roll(h_km, -1, 1) - np.roll(h_km, 1, 1)) / (2 * 2 * math.pi * R_km * np.maximum(np.cos(lat), 0.02)[:, None] / W)
  n = np.stack([-dx, -dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
  return (n * 0.5 + 0.5)

def srgb(x): return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.clip(x, 0, None), 1 / 2.4) - 0.055)

if __name__ == '__main__':
  name, OUT = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
  os.makedirs(OUT, exist_ok=True)
  b, rgb, info = build(name, W)
  # the polar rows are one point: where a row's whole circle is under ~8 pixels wide, pull it to its mean (space4 at
  # 4096: a small crater stamped at the pole left the top row varying, poles FAIL on two moons that pass at 2048)
  circ = 2 * np.pi * b.R * np.cos(b.lat) / b.px_km
  for i in np.where(circ < 8)[0]:
    k_ = 1.0 if i in (0, len(circ) - 1) else float(1 - circ[i] / 8)   # the edge rows ARE the pole: at 1024 the top row is ~3 px round and k 0.6 left a groove lane's spread in it (dark moon poles FAIL)
    b.h[i] = b.h[i] * (1 - k_) + b.h[i].mean() * k_; rgb[i] = rgb[i] * (1 - k_) + rgb[i].mean(0) * k_
  hm = b.h * 1000.0
  np.save(os.path.join(OUT, name + '_height.npy'), hm.astype(np.float32))
  lo, hi_ = float(hm.min()), float(hm.max())
  Image.fromarray(((hm - lo) / (hi_ - lo) * 65535).astype(np.uint16)).save(os.path.join(OUT, name + '_height16.png'))
  Image.fromarray((srgb(rgb) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + '_albedo.png'))
  Image.fromarray((normal_map(b.h, b.R) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + '_normal.png'))
  Image.fromarray((np.stack([b.mare, b.fresh, np.zeros_like(b.mare)], -1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + '_mask.png'))
  near = (np.cos(b.lat)[:, None] * np.cos(b.lon)[None, :]) > 0; w = np.cos(b.lat)[:, None] * np.ones((1, W))
  stats = dict(body=name, radius_km=b.R, g=b.p['g'], transition_km=b.p['transition_km'], height_min_m=lo, height_max_m=hi_,
               near_albedo=float((rgb.mean(-1) * w * near).sum() / (w * near).sum()),
               maria_near=float((b.mare * w * near).sum() / (w * near).sum()), maria_far=float((b.mare * w * ~near).sum() / (w * ~near).sum()),
               craters=[[round(c[0], 3), round(c[1], 4), round(c[2], 4), c[3]] for c in b.craters], **info)
  json.dump(stats, open(os.path.join(OUT, name + '_stats.json'), 'w'))
  print('BODY', name, 'R %.0f km, %d craters, albedo %.3f, maria near %.2f far %.2f, relief %.1f..%.1f km' % (
        b.R, len(b.craters), stats['near_albedo'], stats['maria_near'], stats['maria_far'], lo / 1000, hi_ / 1000))
