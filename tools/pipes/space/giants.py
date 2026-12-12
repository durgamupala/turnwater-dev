# Giant planets of Veyra's system (Beyond era): cloud maps from atmospheric physics, not painted stripes.
#   python3 giants.py BODY OUT_DIR [W]      BODY from giants.json; writes BODY_albedo.png, BODY_rings.json (if ringed),
#                                           BODY_stats.json
# Physics (sources):
#   - band count: jets are spaced by the Rhines scale L = 2 pi sqrt(U / beta), beta = 2 Omega cos(lat) / R
#     (Rhines 1975; Vasavada and Showman 2005 review): fast spin + big radius = many narrow bands (Jupiter ~6-7 jets per
#     hemisphere), slow spin = few broad ones (ice giants: one retrograde equatorial jet + one prograde per hemisphere).
#   - clouds by temperature (Lewis 1969 equilibrium condensation; Sanchez-Lavega 2004): zones = rising air, fresh
#     bright ammonia ice; belts = sinking air, clouds cleared to the darker NH4SH deck with orange-brown chromophores;
#     colder giants carry a thicker haze above the clouds (lower contrast, butterscotch); ice giants: methane absorbs
#     red light, so they read cyan-blue, with few bright methane-ice streaks.
#   - texture: tracers stretched by the jets' shear (each latitude drifts at its own wind speed), Kelvin-Helmholtz
#     curls on jet flanks, long-lived anticyclones (ovals) in anticyclonic shear, cyclone clusters at the poles
#     (Juno: polar cyclones replace the bands above ~65 degrees).
#   - oblateness f ~ 0.68 q, q = Omega^2 R^3 / G M (Jupiter q 0.089 -> f 0.065; Saturn 0.155 -> 0.098).
#   - rings: icy particles inside the Roche limit (2.44 R (rho_p / rho_r)^(1/3)), optical depth with sharp gaps at
#     moon resonances (a gap where a moon's 2:1 resonance falls).
import sys, os, json, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from body_maps import fbm, srgb

G = 6.674e-11
def params(name):
  p = json.load(open(os.path.join(HERE, 'giants.json')))['bodies'][name]
  R = p['radius_km'] * 1000; M = p['mass_kg']; Om = 2 * math.pi / (p['rotation_h'] * 3600)
  beta = 2 * Om / R; L = 2 * math.pi * math.sqrt(p['eddy_wind_ms'] / beta)
  q = Om ** 2 * R ** 3 / (G * M)
  return dict(p, name=name, jets_per_hemisphere=max(1, int(round((math.pi * R / 2) / L))), flattening=0.68 * q, q=q, omega=Om)

P_SUB = {'ammonia_warm': 0.6, 'ammonia_hazy': 0.25, 'methane_ice': 0.1}
PALETTES = {   # linear albedo of zones, belts and the deep chromophore, by temperature class
  # ammonia_warm: p40 space7 sheet vs real banded-giant photos: belts too orange and dark, zones too cream (rank 0.1); real
  # zones are near-neutral white, belts a pale tan-grey, the red-brown chromophore only in patches
  'ammonia_warm': dict(zone=(0.80, 0.77, 0.70), belt=(0.56, 0.47, 0.38), deep=(0.62, 0.42, 0.28), haze=0.15, contrast=1.0, polar_hood=0.45),
  'ammonia_hazy': dict(zone=(0.72, 0.64, 0.46), belt=(0.56, 0.46, 0.30), deep=(0.60, 0.44, 0.26), haze=0.55, contrast=0.55, polar_hood=0.3),
  'methane_ice': dict(zone=(0.30, 0.48, 0.72), belt=(0.24, 0.40, 0.66), deep=(0.12, 0.20, 0.42), haze=0.4, contrast=0.6, bright_clouds=True, streak=0.55)   # deep haze hides small eddies: broad smooth bands,
}

def afbm(shape, beta, rng, aspect=8.0):
  """anisotropic power-law noise: features stretched east-west by the jets' shear (aspect = length / width)."""
  H, W = shape; fy = np.fft.fftfreq(H)[:, None] * 2; fx = np.fft.rfftfreq(W)[None, :]   # x spans 2x the angle of y
  f = np.sqrt((fx * aspect) ** 2 + fy ** 2); f[0, 0] = 1; amp = f ** (-beta / 2); amp[0, 0] = 0
  ph = rng.standard_normal((H, W // 2 + 1)) + 1j * rng.standard_normal((H, W // 2 + 1))
  n = np.fft.irfft2(amp * ph, s=(H, W)); return ((n - n.mean()) / (n.std() + 1e-9)).astype(np.float32)

def warp(img, dx, dy):
  """bilinear resample img at (x + dx, y + dy), wrapping in x."""
  H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
  x = xx + dx; y = np.clip(yy + dy, 0, H - 1.001); x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
  x0 %= W; x1 = (x0 + 1) % W; y1 = np.minimum(y0 + 1, H - 1)
  if img.ndim == 3: fx, fy = fx[..., None], fy[..., None]
  return img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy) + img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy

def build(name, W=4096):
  p = params(name); rng = np.random.default_rng(p['seed']); H = W // 2
  lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi; lon = ((np.arange(W) + 0.5) / W) * 2 * math.pi - math.pi
  nj = p['jets_per_hemisphere']
  # zonal wind (m/s): alternating jets, equatorial jet super- (gas giants) or sub-rotating (ice giants)
  phase = rng.uniform(-0.3, 0.3)
  jl = np.sin(lat * (nj * 2) + phase * np.sin(lat * 3))   # +1 prograde jet core ... belt/zone boundaries between
  u = p['jet_ms'] * jl * np.cos(lat) ** 0.5
  eq = p['equator_jet_ms'] * np.exp(-(np.degrees(lat) / 14) ** 2); u = u + eq
  # zones vs belts: zones sit where the wind shear is anticyclonic (du/dy < 0 north, > 0 south)
  dudy = np.gradient(u, lat); anti = -dudy * np.tanh(lat / 0.06)
  # p51 space7 sheet (rank 0.0, realness z -4.8): our belts were cut-out slabs with hard edges; real belt/zone edges
  # are soft gradients over a few degrees with thin bands inside, so the shear maps softly (0.6, not 0.25)
  zb = np.tanh(anti / (np.abs(anti).max() * 0.6))           # +1 zone, -1 belt
  zb = zb + 0.35 * fbm((1, H), 2.0, rng)[0] * 0.5            # bands vary in width and strength
  # sub-belts: each broad band carries thinner bands inside it (secondary jets and cloud-height steps, as in close
  # spacecraft views), strongest near the jets' flanks and weaker in the haze-covered ice giants
  zb = zb + P_SUB.get(p['palette'], 0.25) * np.sin(lat * nj * 5.3 + rng.uniform(0, 6)) * (0.6 + 0.4 * fbm((1, H), 1.6, rng)[0])
  # tracers: streaks stretched by the shear at every scale, shear-aligned filaments strongest on jet flanks
  shear = np.abs(dudy) / (np.abs(dudy).max() + 1e-9)
  streak = (afbm((H, W), 2.4, rng, 10.0) * (0.5 + shear[:, None]) + 0.5 * afbm((H, W), 2.0, rng, 4.0)) / 1.6
  # Rossby waves: band edges meander (zonal wavenumbers 8-20) and turbulence curls them (domain warp)
  k_ = rng.integers(8, 20); wave = np.sin(np.linspace(0, 2 * math.pi * k_, W, endpoint=False)[None, :] + rng.uniform(0, 6, (H, 1)) * 0 + 3 * fbm((1, W), 2.0, rng))
  dyw = (H / 180) * 1.2 * wave * shear[:, None] + (H / 180) * 1.5 * fbm((H, W), 3.4, rng)
  dxw = (W / 360) * 3.0 * fbm((H, W), 3.4, rng)
  # vortices: smooth swirls (rotation falls off as a Gaussian; no cut edge) in anticyclonic zones and storms on flanks
  yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); DX = np.zeros((H, W), np.float32); DY = np.zeros((H, W), np.float32)
  nv = int(p['vortices']); cand = np.where((np.abs(np.degrees(lat)) < 60))[0]; big = []
  for v in range(nv):
    i0 = int(rng.choice(cand)); j0 = int(rng.integers(0, W))
    size = (W / 360) * (rng.uniform(1.5, 5) if v else rng.uniform(9, 14))
    a_ = size * (1.9 if v == 0 else rng.uniform(1.3, 2.2)); b_ = size
    win = int(3 * a_) + 2; rs = slice(max(0, i0 - int(3 * b_) - 2), min(H, i0 + int(3 * b_) + 3)); cs = np.arange(j0 - win, j0 + win + 1) % W
    dx = ((xx[rs][:, cs] - j0 + W / 2) % W) - W / 2; dy = yy[rs][:, cs] - i0
    r2 = (dx / a_) ** 2 + (dy / b_) ** 2
    ang = (2.2 if v == 0 else rng.uniform(1.2, 2.6)) * np.exp(-r2 * 0.8) * (1 if lat[i0] > 0 else -1)
    c, s_ = np.cos(ang), np.sin(ang)
    DX[rs, :][:, cs] = DX[rs, :][:, cs] + (dx * c - dy * s_ * a_ / b_) - dx
    DY[rs, :][:, cs] = DY[rs, :][:, cs] + (dx * s_ * b_ / a_ + dy * c) - dy
    if v == 0: big.append((i0, j0, a_, b_))
  zbf = np.broadcast_to(zb[:, None], (H, W)).astype(np.float32)
  field = np.stack([zbf, streak], -1)
  field = warp(field, dxw + DX, dyw + DY)
  zbs, streak = field[..., 0], field[..., 1]
  # polar cyclone region: bands fade, small round storms
  polar = np.clip((np.abs(np.degrees(lat)) - 58) / 12, 0, 1)[:, None]
  # polar caps are made in a flat polar grid (no pole singularity): turbulent haze plus a cluster of cyclones, one at
  # the pole and a ring of 5-8 round it (Juno, 2017-), then laid back onto the map
  def polar_cap(sign):
    n = 1024; ext = 34.0                                    # degrees from the pole covered by the cap grid
    P = fbm((n, n), 2.8, rng); yy_, xx_ = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 * ext - ext
    DXp = np.zeros((n, n), np.float32); DYp = np.zeros((n, n), np.float32)
    ring = int(rng.integers(5, 9)); rr0 = rng.uniform(8, 11)
    cents = [(0.0, 0.0, rng.uniform(3.5, 5))] + [(rr0 * math.cos(2 * math.pi * k / ring + 0.3), rr0 * math.sin(2 * math.pi * k / ring + 0.3), rng.uniform(2.5, 4)) for k in range(ring)]
    cyc = np.zeros((n, n), np.float32)
    for cx, cy, rad in cents:
      dx = xx_ - cx; dy = yy_ - cy; r2 = (dx ** 2 + dy ** 2) / rad ** 2
      ang = 3.2 * np.exp(-r2 * 0.7) * sign * np.sqrt(np.clip(r2, 0, None) + 0.15)   # spiral arms: rotation grows then falls
      c, s_ = np.cos(ang), np.sin(ang); DXp += (dx * c - dy * s_) - dx; DYp += (dx * s_ + dy * c) - dy
      cyc = np.maximum(cyc, np.exp(-r2 * 1.5))
    px_ = n / (2 * ext)
    P = warp(P, DXp * px_, DYp * px_)
    return P, cyc, ext, n
  pc = np.zeros((H, W), np.float32); pcy = np.zeros((H, W), np.float32)
  for sign, rows in ((1, np.where(np.degrees(lat) > 52)[0]), (-1, np.where(np.degrees(lat) < -52)[0])):
    Pc, cyc, ext, n = polar_cap(sign)
    co = 90 - np.abs(np.degrees(lat[rows]))[:, None]
    gx = ((co * np.cos(lon)[None, :] + ext) / (2 * ext) * n).astype(int).clip(0, n - 1); gy = ((co * np.sin(lon)[None, :] + ext) / (2 * ext) * n).astype(int).clip(0, n - 1)
    pc[rows] = Pc[gy, gx]; pcy[rows] = cyc[gy, gx]
  fine = afbm((H, W), 1.6, rng, 16.0)                       # thin shear filaments at the smallest scales
  belt_t = 1 + 0.7 * np.clip(-zbs, 0, 1) * min(P_SUB.get(p['palette'], 0.25), 0.32) / 0.32                    # belts are turbulent (sinking, convective storms); zones smoother
  zone_w = np.clip(0.5 + 0.5 * (zbs * (1 - 0.7 * polar) + (0.45 * streak + 0.18 * fine) * belt_t * PALETTES[p['palette']].get('streak', 1.0) * (1 - polar) + (0.55 * pc + 0.5 * pcy) * polar), 0, 1) ** 1.2
  P = PALETTES[p['palette']]; zc, bc, dc = (np.array(P[k], np.float32) for k in ('zone', 'belt', 'deep'))
  chrom = np.clip(fbm((H, W), 3.0, rng) * 0.5 + 0.2, 0, 1) * (1 - zone_w)           # chromophore patches in belts
  rgb = zone_w[..., None] * zc + (1 - zone_w[..., None]) * (bc * (1 - chrom[..., None]) + dc * chrom[..., None])
  # haze above the clouds lowers contrast towards the mean
  mean = rgb.reshape(-1, 3).mean(0); rgb = mean + (rgb - mean) * P['contrast']
  if big:   # the big oval: a high red-tinted cloud top (deep chromophore), bright collar
    i0, j0, a, b_ = big[0]; dx = ((xx - j0 + W / 2) % W) - W / 2; dy = yy - i0; r2 = (dx / a) ** 2 + (dy / b_) ** 2
    core = np.exp(-(r2 / 0.6) ** 2)[..., None]; rgb = rgb * (1 - core * 0.6) + dc * 1.15 * core * 0.6
  if P.get('bright_clouds'):   # methane-ice clouds high above the haze: sparse bright streaks drawn out by the jets
    bc = np.clip(afbm((H, W), 3.2, rng, 7.0) - 1.7, 0, None); bc = np.clip(bc * 1.2, 0, 0.9) ** 0.8
    rgb = rgb * (1 - bc[..., None]) + np.array([0.85, 0.88, 0.9]) * bc[..., None]
  rgb = rgb * np.exp(0.015 * fbm((H, W), 1.4, rng))[..., None]   # isotropic grain made a crumpled-paper look (p51): keep it faint
  # polar hoods: above ~60 deg the clouds sit under more stratospheric haze (aerosols from auroral chemistry), so the
  # poles read darker and greyer than the banded tropics (Cassini/Juno global views)
  hood = np.clip((np.abs(np.degrees(lat)) - 55) / 20, 0, 1)[:, None, None] * P.get('polar_hood', 0.0)
  rgb = rgb * (1 - hood) + rgb.mean(-1, keepdims=True) * np.array([0.82, 0.84, 0.9]) * 0.7 * hood
  # the very last rows (inside 1 degree of the pole) collapse to one point on the sphere: average them along longitude
  for i in list(range(0, max(1, H // 180))) + list(range(H - max(1, H // 180), H)): rgb[i] = rgb[i].mean(0)
  rings = None
  if p.get('rings'):
    rr = p['rings']; n = 2048; r = np.linspace(rr['inner'], rr['outer'], n)
    if rr.get('zones'):
      # ring zones (r0, r1, tau, particle brightness): a faint inner ring of dark, dust-coated particles drifting
      # inwards, the dense main ring of clean ice (most of the mass, tau 1-2.5), resonance gaps, an outer ring with a
      # sharp edge held by a moon's resonance. Dense rings break into fine radial striations (viscous overstability)
      tau = np.zeros(n); bright = np.ones(n) * 0.6
      for r0, r1, t0, b0 in rr['zones']:
        w_ = np.clip((r - r0) / 0.01, 0, 1) * np.clip((r1 - r) / 0.01, 0, 1)
        tau = np.maximum(tau, t0 * w_); bright = np.where(w_ > 0.5, b0, bright)
      tau = tau * np.exp(0.35 * fbm((1, n), 1.6, rng)[0]) * (1 + 0.25 * np.tanh(tau) * fbm((1, n), 0.8, rng)[0])
      bright = bright * np.exp(0.08 * fbm((1, n), 1.8, rng)[0])
    else:
      tau = np.exp(0.9 * fbm((1, n), 2.4, rng)[0]) * rr['tau']; bright = np.ones(n)
    tau *= np.clip((r - rr['inner']) / 0.08, 0, 1) * np.clip((rr['outer'] - r) / 0.003, 0, 1)
    for g_ in rr['gaps']: tau *= 1 - 0.97 * np.exp(-((r - g_[0]) / g_[1]) ** 2)
    ring_ripples = 1 + 0.2 * np.sin(r * 900 + fbm((1, n), 1.0, rng)[0] * 6)
    rings = {'r': r.round(5).tolist(), 'tau': np.clip(tau * ring_ripples, 0, None).round(4).tolist(), 'bright': bright.round(3).tolist(), 'colour': rr['colour']}
  return p, np.clip(rgb, 0, 1), rings

if __name__ == '__main__':
  name, OUT = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 4096; os.makedirs(OUT, exist_ok=True)
  p, rgb, rings = build(name, W)
  Image.fromarray((srgb(rgb) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + '_albedo.png'))
  if rings: json.dump(rings, open(os.path.join(OUT, name + '_rings.json'), 'w'))
  json.dump({k: v for k, v in p.items() if not isinstance(v, dict)} | {'rings': bool(rings), 'albedo_mean': float(rgb.mean())},
            open(os.path.join(OUT, name + '_stats.json'), 'w'), indent=1)
  print('GIANT', name, 'jets/hemisphere %d, flattening %.3f, mean albedo %.2f' % (p['jets_per_hemisphere'], p['flattening'], rgb.mean()))
