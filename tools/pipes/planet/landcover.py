# Veyra land cover from its own climate (climate.py): what grows where, for the world builder (scatter densities,
# tree species bands, ground biomes) and the orbit maps. Classes follow Whittaker's temperature-rain biome chart
# with the Koppen dryness threshold (thr = 20 (T + 7) mm):
#   1 ice sheet      warmest month < 0 C                    5 savanna / tropical dry forest   A, P < 1700 mm
#   2 tundra         warmest month < 10 C                   6 grassland / steppe / shrub      BS, or C/D with aridity < 1.6
#   3 desert         BW (P < thr / 2)                       7 temperate forest                C, aridity >= 1.6
#   4 rainforest     A, P >= 1700 mm                        8 boreal forest                   D, aridity >= 1.6
# Wetter-than-threshold grass (aridity 1-1.6) is the prairie/steppe belt real temperate continents have between
# forest and desert. Gates (landcover_gates in this file) hold the shares to Earth's land cover (MODIS MCD12Q1
# IGBP, Friedl et al. 2010; FAO FRA 2020 forest 31 % of land incl. open woodland), with tolerance for a different
# continent layout.
#   python3 landcover.py CLIMATE.npz OUT_DIR [--json gates.json]
import sys, os, json
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import climate as CL
NAMES = ['ocean', 'ice', 'tundra', 'desert', 'rainforest', 'savanna', 'grassland', 'temperate_forest', 'boreal_forest']
FOREST_AR = 1.6; RAIN_P = 1700.0
# Earth (fraction of all land, Antarctica included): ranges wide enough for another continent layout
EARTH = {'forest': (0.20, 0.38, 'closed forest 26-31 % (FAO 2020, MODIS)'), 'open': (0.30, 0.52, 'savanna + shrub + grass ~40-50 % (MODIS IGBP, croplands counted as the grass they replaced)'),
         'desert': (0.05, 0.24, 'barren / desert ~15-19 % on Earth, half of it the one Sahara-Arabia block; per continent 3 % (Europe) to 40 % (Australia)'), 'ice': (0.03, 0.15, 'ice sheets ~10.5 %'),
         'tundra': (0.02, 0.14, 'tundra ~5-8 %'), 'rainforest': (0.03, 0.14, 'tropical moist forest ~8-9 %')}

def classify(C):
  K, P, Tw, ar = C['koppen'], C['P'], C['T_warm'], C['aridity']; land = C['height'] > 0
  L = np.zeros(K.shape, np.uint8)
  L[land & (K == 1)] = np.where(P[land & (K == 1)] >= RAIN_P, 4, 5)
  L[land & (K == 2)] = 3; L[land & (K == 3)] = 6
  for k, cl in ((4, 7), (5, 8)):
    m = land & (K == k); L[m] = np.where(ar[m] >= FOREST_AR, cl, 6)
  L[land & (K == 6)] = 2; L[land & (Tw < 0)] = 1
  # ragged single cells come from noise in the rain field, not from the land: a 3x3 majority keeps class edges
  # where real ones are (along rain and temperature gradients)
  out = L.copy()
  for c in range(1, 9):
    f = ndimage.uniform_filter((L == c).astype(np.float32), 3, mode=('nearest', 'wrap'))
    if c == 1: cnt = np.stack([f]); continue
    cnt = np.concatenate([cnt, f[None]])
  best = cnt.argmax(0).astype(np.uint8) + 1; out[land] = best[land]
  return out

def shares(L):
  H, W = L.shape; w = np.cos(np.radians(CL.lat_of(H)))[:, None] * np.ones((1, W)); land = L > 0; tot = (w * land).sum()
  s = {NAMES[c]: float((w * (L == c)).sum() / tot) for c in range(1, 9)}
  s['forest'] = s['rainforest'] + s['temperate_forest'] + s['boreal_forest']; s['open'] = s['savanna'] + s['grassland']
  return s

def gates(C, L):
  s = shares(L); g = {}
  for k, (lo, hi, src) in EARTH.items(): g[k] = {'verdict': 'PASS' if lo <= s[k] <= hi else 'FAIL', 'value': round(s[k], 3), 'want': '%.2f-%.2f (%s)' % (lo, hi, src)}
  # forest follows rain: in the temperate belt (C/D), the wettest third of land is mostly forest, the driest third not
  m = (C['height'] > 0) & np.isin(C['koppen'], (4, 5))
  if m.sum() > 100:
    ar = C['aridity'][m]; fo = np.isin(L[m], (7, 8)); q1, q2 = np.quantile(ar, [1 / 3, 2 / 3])
    wet, dry = float(fo[ar >= q2].mean()), float(fo[ar <= q1].mean())
    g['follows_rain'] = {'verdict': 'PASS' if wet >= 0.6 and dry <= 0.4 and wet > dry + 0.3 else 'FAIL', 'value': [round(wet, 2), round(dry, 2)],
                         'want': 'forest share >= 0.6 in the wettest third of temperate land, <= 0.4 in the driest'}
  # coherent regions: a forest cell's 5x5 neighbourhood is mostly forest (real biome maps are patches, not salt)
  fo = np.isin(L, (4, 7, 8)); nb = ndimage.uniform_filter(fo.astype(np.float32), 5, mode=('nearest', 'wrap'))
  coh = float(nb[fo].mean()) if fo.any() else 0.0
  g['coherent'] = {'verdict': 'PASS' if coh >= 0.75 else 'FAIL', 'value': round(coh, 3), 'want': '>= 0.75 forest neighbours around forest'}
  return {'shares': {k: round(v, 3) for k, v in s.items()}, 'gates': g, 'verdict': 'PASS' if all(v['verdict'] == 'PASS' for v in g.values()) else 'FAIL'}

if __name__ == '__main__':
  a = sys.argv[1:]; C = dict(np.load(a[0])); od = a[1]; os.makedirs(od, exist_ok=True)
  L = classify(C); from PIL import Image
  H, W = L.shape; Image.fromarray(L).save(os.path.join(od, 'veyra_landcover_%d.png' % W))
  # tree cover 0-1, smooth, for scatter densities (forest 0.8, savanna 0.25, grass 0.05, tundra shrub 0.02)
  tc = np.array([0, 0, 0.02, 0.0, 0.9, 0.25, 0.05, 0.75, 0.6], np.float32)[L]
  tc = ndimage.gaussian_filter(tc, 1.0, mode=('nearest', 'wrap'))
  Image.fromarray((np.clip(tc, 0, 1) * 255).astype(np.uint8)).save(os.path.join(od, 'veyra_treecover_%d.png' % W))
  r = gates(C, L); json.dump({'classes': NAMES, **r}, open(os.path.join(od, 'landcover.json'), 'w'), indent=1)
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
  print('LANDCOVER', r['verdict'], json.dumps(r['shares']), ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items()))
