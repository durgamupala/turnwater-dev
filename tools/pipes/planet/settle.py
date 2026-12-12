# Where Veyra's people live, and so where its night lights shine (late eras), from its climate and rivers.
#   python3 settle.py CLIMATE.npz RIVERS.npz MAPS_DIR [N_CITIES]
# Writes MAPS_DIR/settlements.npz (population per river-grid cell, city list) and MAPS_DIR/veyra_lights_4096.png
# (R light intensity, G when it first appears 0 early .. 1 late); patches the night-light (B) channel of
# veyra_mask_4096.webp when present (render.py reads it there).
# Model:
#   - food: net primary productivity by the Miami model (Lieth 1975): NPP = min(3000 / (1 + e^(1.315 - 0.119 T)),
#     3000 (1 - e^(-0.000664 P))) g/m2/yr; irrigation lifts the rain limit beside big rivers (Nile, Indus, Tigris).
#   - water and trade: rivers (by discharge) and sea coasts draw people (Small & Cohen 2004: ~40 % of people live
#     within 100 km of a coast; Kummu et al. 2011: half within 3 km of surface fresh water).
#   - height: thin air and cold (Cohen & Small 1998: a third of people below 100 m, few above 2,500 m).
#   - none on ice caps, closed-basin salt pans stay sparse.
#   - towns: sites drawn by carrying capacity (squared: people gather where others are); sizes by rank follow Zipf's law
#     (Auerbach 1913; Gabaix 1999: exponent ~1), the best sites hold the largest cities and were settled first.
#   - satellites: 45 % of towns grow within ~60 km (lognormal) of a larger one, on the best ground there (central
#     places, Christaller 1933), so lights come in regional clusters, not even dust.
#   - light: each city a glow of radius ~ population^0.4 (urban area grows slower than population), faint rural light
#     from farm density, faint corridors between the 600 largest towns; stored log-compressed (no core clipping).
import sys, os, json, math
import numpy as np
from scipy import ndimage
from PIL import Image

ROAD = 0.005   # corridor light scale: faint lines between towns (brighter ones merge regions into one cluster: Zipf 1.33)
def lat_of(H): return (0.5 - (np.arange(H) + 0.5) / H) * 180

def capacity(C, N):
  h = C['height']; H, W = h.shape; land = h > 0; lat = lat_of(H)
  km = 40075.0 / W; T, P = C['T_mean'], C['P']
  Q = N['discharge_m3s'] * N['river']
  big = Q >= 100.0                                           # rivers big enough to irrigate a valley
  # distances (km) to a big river and to the sea, on the river grid (east-west spacing shrinks with latitude: use
  # the row's spacing as a mean scale; good to a few cells, enough for 20-100 km reach)
  sx = np.cos(np.radians(lat))[:, None]
  d_riv = ndimage.distance_transform_edt(~big) * km * np.clip(sx, 0.2, 1)
  d_sea = ndimage.distance_transform_edt(land) * km * np.clip(sx, 0.2, 1)
  food_t = 3000.0 / (1 + np.exp(1.315 - 0.119 * T)); food_p = 3000.0 * (1 - np.exp(-0.000664 * P))
  irrig = 3000.0 * np.exp(-d_riv / 25.0) * np.clip(np.log10(np.maximum(Q.max(), 1)) / 4, 0.3, 1)
  food = np.minimum(food_t, np.maximum(food_p, irrig))
  access = 1.0 + 1.5 * np.exp(-d_riv / 40.0) + 1.0 * np.exp(-d_sea / 60.0)
  height = np.exp(-np.maximum(h, 0) / 700.0)                  # density falls ~exponentially with height (Cohen & Small 1998)
  K = food / 1000.0 * access * height * land
  K[N['icecap'] | (C['T_warm'] < 5)] = 0.0                   # ice and polar desert
  K[N['lake']] = 0.0
  return K, d_riv, d_sea

def settle(C, N, n_cities=20000, seed=1209, satellite=0.45):
  h = C['height']; H, W = h.shape; rng = np.random.default_rng(seed)
  K, d_riv, d_sea = capacity(C, N)
  cell = N['cell_km2']; Kf = K.ravel(); km = 40075.0 / W; k_ok = 0.5 * float(np.median(K[K > 0]))   # ground a town can live on
  # towns in rank order, largest first (Zipf sizes). A large city takes a good site anywhere (carrying capacity
  # squared: people gather where others are); most smaller towns grow within a day's travel or two of a bigger one
  # (central places, Christaller 1933), on the best ground nearby: so lights come in regional clusters, not dust.
  rank = np.arange(1, n_cities + 1); pop = 2.5e7 * rank ** -1.0           # Zipf, largest city 25 million
  w = (K ** 2) * cell; p = w.ravel() / w.sum()
  free = rng.choice(p.size, size=n_cities, p=p)
  site = np.empty(n_cities, np.int64); taken = np.zeros(H * W, bool)
  for k in range(n_cities):
    c = free[k]
    if k >= 8 and rng.random() < satellite:
      par = site[rng.integers(0, k)] if rng.random() < 0.5 else site[min(int(rng.pareto(1.0) * 3), k - 1)]
      pi, pj = divmod(int(par), W); r = rng.lognormal(math.log(60.0), 0.6) / km; a = rng.random() * 2 * math.pi
      best = -1.0
      for _ in range(6):   # look at a few spots that far away and pick the best ground
        ii = int(np.clip(pi + r * math.sin(a) * rng.uniform(0.7, 1.3), 0, H - 1))
        sx = max(math.cos(math.radians(90 - (ii + 0.5) * 180.0 / H)), 0.15)
        jj = int(pj + r * math.cos(a) / sx * rng.uniform(0.7, 1.3)) % W; q = Kf[ii * W + jj]
        if q > best: best, c = q, ii * W + jj
        a += rng.normal(0, 0.8)
      if best < k_ok: c = free[k]                       # nothing good nearby (desert, ice, sea): settle elsewhere
    site[k] = c; taken[c] = True
  rural = K * cell; rural = rural / rural.sum() * pop.sum() * 0.8        # ~45 % of everyone outside cities
  popg = rural.ravel().copy(); np.add.at(popg, site, pop); popg = popg.reshape(H, W)
  i, j = np.divmod(site, W)
  lat = 90 - (i + rng.random(n_cities)) * 180.0 / H; lon = (j + rng.random(n_cities)) * 360.0 / W - 180
  # settling time: best sites first (river valleys and coasts), 0 .. 1
  t = (np.argsort(np.argsort(-Kf[site])) / max(n_cities - 1, 1)).astype(np.float32)
  return dict(pop=popg.astype(np.float32), rural=(rural / cell).astype(np.float32), K=K.astype(np.float32), city_lat=lat, city_lon=lon, city_pop=pop, city_t=t,
              d_riv=d_riv.astype(np.float32), d_sea=d_sea.astype(np.float32))

def roads(S, land, outW, outH, n_top=600, reach_km=700.0):
  # lit corridors: each of the larger towns links to its two nearest larger towns within reach over land; corridor
  # light ~ (pop_a pop_b)^0.25 (gravity-model traffic), faint next to the cities themselves
  la, lo, pp = S['city_lat'][:n_top], S['city_lon'][:n_top], S['city_pop'][:n_top]
  v = np.stack([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))], -1)
  R = np.zeros((outH, outW), np.float32)
  for k in range(1, len(pp)):
    d = 6371.0 * np.arccos(np.clip(v[:k] @ v[k], -1, 1))
    for m in np.argsort(d)[:2]:
      if d[m] > reach_km: continue
      n = max(int(d[m] / (40075.0 / outW)), 2); f = np.linspace(0, 1, n)[:, None]
      pts = v[k] * (1 - f) + v[m] * f; pts /= np.linalg.norm(pts, axis=1, keepdims=True)
      yy = ((90 - np.degrees(np.arcsin(pts[:, 2]))) / 180 * outH).astype(int).clip(0, outH - 1)
      xx = ((np.degrees(np.arctan2(pts[:, 1], pts[:, 0])) + 180) / 360 * outW).astype(int) % outW
      if land[yy, xx].mean() < 0.9: continue                 # no road across the sea
      np.maximum.at(R, (yy, xx), float((pp[k] * pp[m]) ** 0.25))
  return R

def lights(S, H, W, outW=4096):
  outH = outW // 2; L = np.zeros((outH, outW), np.float32); T = np.ones((outH, outW), np.float32)
  y = ((90 - S['city_lat']) / 180 * outH).astype(int).clip(0, outH - 1); x = ((S['city_lon'] + 180) / 360 * outW).astype(int) % outW
  kmpx = 40075.0 / outW
  # radius of the lit area grows slower than population (urban area ~ pop^0.8, radius ~ pop^0.4)
  sig = np.clip(4.0 * (S['city_pop'] / 1e6) ** 0.4 / kmpx, 0.6, 12)
  for s in np.unique(np.round(sig * 2) / 2):
    m = np.abs(sig - s) < 0.25
    if not m.any(): continue
    a = np.zeros((outH, outW), np.float32); np.add.at(a, (y[m], x[m]), S['city_pop'][m].astype(np.float32))
    L += ndimage.gaussian_filter(a, s, mode=('nearest', 'wrap')) / (2 * math.pi * s * s)
    tt = np.ones((outH, outW), np.float32); np.minimum.at(tt, (y[m], x[m]), S['city_t'][m])
    T = np.minimum(T, ndimage.grey_erosion(tt, size=int(2 * s + 1), mode='wrap'))
  rural = np.asarray(Image.fromarray(S['rural']).resize((outW, outH), Image.BILINEAR), np.float32)   # villages: people/km2
  rural = rural / max(float(np.quantile(rural[rural > 0], 0.99)), 1e-9)
  land = np.asarray(Image.fromarray(S['K'] > 0).resize((outW, outH), Image.NEAREST))
  L += ndimage.gaussian_filter(roads(S, land, outW, outH), 0.6, mode=('nearest', 'wrap')) * ROAD
  # radiance spans orders of magnitude (city core to village): store it log-compressed, as eyes and cameras see it
  r0 = np.quantile(L[L > 0], 0.5); L = L / r0 + 0.5 * rural
  top = float(np.log1p(L.max())); L = np.clip(np.log1p(L) / top, 0, 1)   # no clipping: a saturated core would flatten the city-size law
  S['light_log_top'] = np.float32(top)                     # radiance = expm1(L * top) (lights_gates inverts it)
  T = np.where(T < 1, T, np.clip(1 - np.asarray(Image.fromarray(S['K']).resize((outW, outH), Image.BILINEAR)) / max(S['K'].max(), 1e-9), 0, 1))
  return L, T

if __name__ == '__main__':
  C, N = dict(np.load(sys.argv[1])), dict(np.load(sys.argv[2])); OUT = sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 20000
  os.makedirs(OUT, exist_ok=True); H, W = C['height'].shape
  S = settle(C, N, n)
  L, T = lights(S, H, W)
  np.savez_compressed(os.path.join(OUT, 'settlements.npz'), **S)
  Image.fromarray((np.stack([L, T * (L > 0.01), np.zeros_like(L)], -1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'veyra_lights_4096.png'))
  mp = os.path.join(OUT, 'veyra_mask_4096.webp')
  if os.path.exists(mp):
    mk = np.asarray(Image.open(mp).convert('RGB')).copy(); mk[..., 2] = (L * 255).astype(np.uint8)
    Image.fromarray(mk).save(mp, quality=92)
  print('SETTLE_DONE', OUT, 'people %.2e' % S['pop'].sum(), 'cities', n)
