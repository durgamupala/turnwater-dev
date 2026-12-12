# Veyra's climate and biomes from its own relief (plain numpy/scipy): where it is hot, cold, wet and dry, as Earth's
# circulation would make it on Veyra's continents. Feeds the surface (which Earth places to borrow looks from), rivers
# and settlements. Writes climate_W.npz: T_mean, T_warm, T_cold (deg C), P (mm/yr), koppen (class code), aridity.
#   python3 climate.py HEIGHT.npy OUT.npz [W]
# Physics (simplified, annual):
#   - sea-level mean temperature by latitude: Earth's zonal annual means (NCEP/NCAR reanalysis climatology, read off
#     the zonal profile: 27 C at the equator, ~20 at 30, ~6 at 50, -10 at 70, -25 at the pole)
#   - surface lapse 5.5 K/km over land (station lapse rates 4-6 K/km, below the 6.5 free-air: Minder et al. 2010;
#     Quito 2,850 m averages ~14 C)
#   - seasons: the swing grows with latitude (insolation contrast) and, mostly in WINTER, with distance from the sea
#     (continentality, Conrad 1946): base = 1.5 + 0.32 |lat|, f = min(d / 1000 km, 1);
#     T_warm = T + base (0.6 + 0.4 f), T_cold = T - base (0.2 + 1.2 f)
#     (checks: Nantes 47 N maritime 19.3 / 6.1 C vs real 19.6 / 6.4; Yakutsk 62 N 18.8 / -34.7 vs 19.5 / -38.6)
#   - rain: zonal base of the three-cell circulation (ITCZ wet, subtropical highs dry ~25-30 deg, storm tracks
#     wet ~45-60, polar dry: GPCP zonal means); moisture carried by the prevailing wind (easterly trades < 30 deg,
#     westerlies 30-60, polar easterlies > 60) falls off inland as exp(-d / 1500 km) and is wrung out by rising ground
#     (windward slopes rain, lee sides lie in rain shadow)
#   - Koppen-Geiger classes (Kottek et al. 2006 rules, annual form): E if T_warm < 10; B if P < 20 (T + 7) (BW below
#     half of it); A if T_cold >= 18; C if T_cold > -3; else D
import sys, os, math
import numpy as np
from scipy import ndimage
CLASSES = ['ocean', 'A', 'BW', 'BS', 'C', 'D', 'E']
T_LAT = ([0, 10, 20, 30, 40, 50, 60, 70, 80, 90], [27, 26.5, 25, 20, 14, 7, 1, -8, -18, -25])
# over LAND (GPCP land-only zonal means: monsoons make tropical land wetter than the zonal mean with the dry oceans)
P_LAT = ([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 70, 80, 90], [2400, 2200, 1900, 1400, 950, 600, 550, 700, 850, 900, 900, 850, 700, 400, 220, 150])

def lat_of(H): return (0.5 - (np.arange(H) + 0.5) / H) * 180

def coast_km(land, W):
  H = land.shape[0]; pad = W // 8; L = np.concatenate([land[:, -pad:], land, land[:, :pad]], 1)
  d = ndimage.distance_transform_edt(L)[:, pad:-pad]; lat = np.abs(lat_of(H))[:, None]
  return d * (40075.0 / W) * np.maximum(np.cos(np.radians(lat)), 0.15)

def wind_dir(lat):   # +1 = blowing towards the east (westerlies), -1 towards the west (trades, polar easterlies)
  a = abs(lat); return -1 if a < 30 or a > 62 else 1

# P0 = P_LAT x COAST is the rain at an upwind coast by latitude; moisture then decays inland (DECAY, e-fold km) and on
# rising ground. COAST and DECAY are calibrated so land mean rain and the climate shares come out Earth's
# (hydro_gates 'water' + 'koppen': land mean 760 mm/yr, Trenberth et al. 2007; dry climates 30 %, tropical 19 %,
# Peel et al. 2007): 1.0 / 1500 km gave 557 mm and 44 % dry land.
COAST = 1.3; DECAY = 2500.0; RECYC = 1200.0
def rain(h, land):
  H, W = h.shape; lat = lat_of(H); km = 40075.0 / W; P0 = np.interp(np.abs(lat), *P_LAT) * COAST
  P = np.zeros((H, W), np.float32)
  for i in range(H):
    dx = km * max(math.cos(math.radians(lat[i])), 0.15); dirn = wind_dir(lat[i]); row = land[i]; hr = np.maximum(h[i], 0)
    if row.all(): start = 0
    elif not row.any(): P[i] = P0[i]; continue
    else: start = int(np.argmin(row))   # an ocean pixel: moisture is full there
    idx = (start + dirn * np.arange(W)) % W
    q = 1.0; prev = hr[idx[0]]; out = np.empty(W, np.float32)
    for n, j in enumerate(idx):
      if not row[j]: q = min(1.0, q + dx / 400.0); out[n] = P0[i] * (0.85 + 0.15 * q); prev = 0.0; continue
      up = max(hr[j] - prev, 0.0)
      oro = 1.0 + min(up / 150.0, 2.5)                      # windward lift squeezes rain out here ...
      q *= math.exp(-dx / (DECAY + 1500.0 * q * (P0[i] > RECYC))) * math.exp(-up / 1800.0)  # ... drier beyond; wet tropical land recycles its rain (Amazon: half by evapotranspiration)
      out[n] = P0[i] * (0.2 + 0.8 * q) * oro; prev = hr[j]
    P[i, idx] = out
  return ndimage.gaussian_filter(P, (2.5 * P.shape[0] / 512, 1.0 * P.shape[0] / 512), mode=('nearest', 'wrap'))   # air mixes north-south too: no row stripes

def climate(h):
  H, W = h.shape; land = h > 0; lat = lat_of(H); A = np.abs(lat)[:, None] * np.ones((1, W))
  T = np.interp(A, *T_LAT) - 0.0055 * np.maximum(h, 0)
  base = 1.5 + 0.32 * A; f = np.minimum(coast_km(land, W) / 1000.0, 1.0)
  Tw, Tc = T + base * (0.6 + 0.4 * f), T - base * (0.2 + 1.2 * f)   # inland mostly deepens WINTER
  P = rain(h, land)
  thr = 20 * (T + 7); K = np.zeros((H, W), np.uint8)
  K[land & (Tc >= 18)] = 1; K[land & (Tc < 18) & (Tc > -3)] = 4; K[land & (Tc <= -3)] = 5
  dry = land & (P < thr); K[dry] = 3; K[dry & (P < thr / 2)] = 2
  K[land & (Tw < 10)] = 6
  return dict(T_mean=T.astype(np.float32), T_warm=Tw.astype(np.float32), T_cold=Tc.astype(np.float32), P=P.astype(np.float32),
              koppen=K, aridity=(P / np.maximum(thr, 1)).astype(np.float32))

if __name__ == '__main__':
  hp, out = sys.argv[1], sys.argv[2]; W = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
  h = np.load(hp).astype(np.float32)
  if h.shape[1] != W:
    from PIL import Image; h = np.asarray(Image.fromarray(h).resize((W, W // 2), Image.BILINEAR), np.float32)
  C = climate(h); np.savez_compressed(out, height=h, **C)
  H = h.shape[0]; w = np.cos(np.radians(lat_of(H)))[:, None] * np.ones((1, W)); land = h > 0
  sh = {CLASSES[k]: round(float((w * (C['koppen'] == k)).sum() / (w * land).sum()), 3) for k in range(1, 7)}
  print('CLIMATE_DONE', out, sh)
