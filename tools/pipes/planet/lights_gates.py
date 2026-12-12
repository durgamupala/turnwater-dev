# Night-light / settlement gates for Veyra (settle.py output). Each checks where real people live.
#   python3 lights_gates.py CLIMATE.npz RIVERS.npz MAPS_DIR [--json OUT]
#   zipf      lit clusters (light > 0.1, 8-connected) ranked by total light follow Zipf: exponent 0.8-1.3
#             (Auerbach 1913, Gabaix 1999; night-light clusters too: Small et al. 2011)
#   coast     share of people within 100 km of the sea 25-60 % (Earth ~40 %, Small & Cohen 2004)
#   rivers    people per km2 within 20 km of a big river (>= 100 m3/s) >= 1.5 x the land mean (Kummu et al. 2011)
#   lowland   >= 20 % of people below 100 m and <= 5 % above 2,500 m (Earth 1/3 below 100 m, Cohen & Small 1998)
#   sparse    deserts (BW) more than 50 km from a big river, and tundra (E), hold people at < 0.3 x the land mean
#             density (desert people live at oases and river valleys: Nile, Indus); nobody on ice caps
#   dark      lit land (light > 0.1) 0.5-10 % of land: cities are points, not a glowing blanket
import sys, os, json
import numpy as np
from scipy import ndimage
from PIL import Image

def run(C, N, S, L):
  h = C['height']; H, W = h.shape; land = h > 0; cell = N['cell_km2']; pop = S['pop']; K = C['koppen']; res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  tot = float(pop.sum()); area = float((cell * land).sum()); dens = tot / area
  lab, n = ndimage.label(L > 0.1, structure=np.ones((3, 3)))
  if n >= 20:
    rad = np.expm1(L * float(S['light_log_top']))   # back to linear radiance
    s = np.sort(np.asarray(ndimage.sum(rad, lab, np.arange(1, n + 1))))[::-1][:min(n, 300)]; r = np.arange(1, s.size + 1)
    q = float(-np.polyfit(np.log(r[1:]), np.log(s[1:]), 1)[0])
  else: q = 0.0
  g('zipf', 0.8 <= q <= 1.3, dict(exponent=round(q, 2), clusters=int(n)), 'lit clusters rank-size exponent 0.8-1.3')
  cs = float(pop[S['d_sea'] <= 100].sum() / tot); g('coast', 0.25 <= cs <= 0.6, round(cs, 3), '25-60 % of people within 100 km of the sea (Earth ~40 %)')
  near = land & (S['d_riv'] <= 20)
  rr = float((pop[near].sum() / max((cell * near).sum(), 1e-9)) / dens) if near.any() else 0.0
  g('rivers', rr >= 1.5, round(rr, 2), 'density within 20 km of big rivers >= 1.5 x land mean')
  lo, hi = float(pop[land & (h < 100)].sum() / tot), float(pop[h > 2500].sum() / tot)
  g('lowland', lo >= 0.2 and hi <= 0.05, dict(below_100m=round(lo, 3), above_2500m=round(hi, 3)), '>= 20 % below 100 m, <= 5 % above 2,500 m')
  def rel(m): return float((pop[m].sum() / max((cell * m).sum(), 1e-9)) / dens) if m.any() else 0.0
  bw, e = rel(land & (K == 2) & (S['d_riv'] > 50)), rel(land & (K == 6)); ice = float(pop[N['icecap']].sum())
  g('sparse', bw < 0.3 and e < 0.3 and ice == 0, dict(desert=round(bw, 2), tundra=round(e, 2), ice=ice), 'deserts away from rivers and tundra < 0.3 x mean density, none on ice')
  Hh, Wl = L.shape; lat = np.radians((0.5 - (np.arange(Hh) + 0.5) / Hh) * 180)[:, None] * np.ones((1, Wl))
  lm = np.asarray(Image.fromarray(land.astype(np.uint8) * 255).resize((Wl, Hh), Image.NEAREST)) > 127
  lit = float((np.cos(lat) * (lm & (L > 0.1))).sum() / (np.cos(lat) * lm).sum())
  g('dark', 0.005 <= lit <= 0.10, round(lit, 4), 'lit land 0.5-10 %')
  return {'gates': res, 'verdict': 'PASS' if all(v['verdict'] == 'PASS' for v in res.values()) else 'FAIL'}

if __name__ == '__main__':
  a = [x for x in sys.argv[1:] if not x.startswith('--')]; js = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
  if js in a: a.remove(js)
  C, N = dict(np.load(a[0])), dict(np.load(a[1])); S = dict(np.load(os.path.join(a[2], 'settlements.npz')))
  L = np.asarray(Image.open(os.path.join(a[2], 'veyra_lights_4096.png')).convert('RGB'), np.float32)[..., 0] / 255
  r = run(C, N, S, L)
  for k, v in r['gates'].items(): print('%-8s %s  %s  (%s)' % (k, v['verdict'], v['value'], v['want']))
  if js: json.dump(r, open(js, 'w'), indent=1)
  print('LIGHTS_GATES', r['verdict'])
