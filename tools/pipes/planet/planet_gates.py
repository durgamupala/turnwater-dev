# Planet gates: Veyra's shape and surface measured against Earth (numbers from the literature, and Earth's own maps
# when EARTH_DIR holds the NASA downloads, as on the pod). Pure numpy + PIL + scipy.
#   python3 planet_gates.py HEIGHT.npy [MAPS_DIR] [EARTH_DIR] [--json OUT]
# MAPS_DIR: surface.py output (veyra_albedo_*.webp/jpg, veyra_mask_4096.webp, veyra_clouds_4096.webp) or the game's
# export (albedo.webp, mask.webp, clouds.webp); gates that need a missing map are skipped and say so.
#   land       land share by area = the engines' continental crust share less drowned shelves (0.31 +- 0.03)
#   hypsometry Earth's two-level surface (Sverdrup et al. 1942): land median 400..1000 m, 3-9 % of land above 3 km;
#              ocean median depth 3.5..4.8 km, shelves (< 200 m) 4-12 % of the ocean; mean depth within 15 % of the
#              engines' ocean (Earth's volume per unit area: 1.335e9 km3 on 510e6 km2, earth.json ocean_volume_ratio)
#   spectrum   height power spectrum along parallels ~ k^-beta, beta 1.6..2.6 at 60..2000 km (Earth ~2: Huang &
#              Turcotte 1989, Rexer & Hirt 2015)
#   coast      coastline box-counting dimension 1.1..1.4 (Earth's coasts 1.2-1.3: Mandelbrot 1967, Jiang & Plotnick 1998)
#   ice        ice/snow on land only poleward of 50 deg or above the snow line (5,600 - 55 |lat| m, the pipeline's own
#              rule): < 1 % of the tropical (|lat| < 35) lowland is white
#   clouds     zonal cloud bands as Earth's circulation makes them: an equatorial band above both subtropical minima,
#              storm-track bands (40-65 deg) above them too; the Earth->Veyra cloud move keeps storms turning the right
#              way in each hemisphere (cloudsrc.turn_ok)
#   ocean      open-ocean colour: blue-dominant and dark (sRGB mean 0.01..0.15, B > G > R); with Earth's Blue Marble
#              present, Veyra's open-ocean mean colour per 15-deg latitude band within 0.04 of Earth's
import sys, os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CONT_SHARE = 0.36; SHELF_SURF = 0.05; RV, RE = 6340.0, 6371.0

def lat_of(H): return (0.5 - (np.arange(H) + 0.5) / H) * 180
def wq(v, w, q): o = np.argsort(v); c = np.cumsum(w[o]); return float(v[o][min(np.searchsorted(c, q * c[-1]), v.size - 1)])

def g_land(h):
  H, W = h.shape; w = np.cos(np.radians(lat_of(H)))[:, None] * np.ones((1, W)); s = float((w * (h > 0)).sum() / w.sum())
  t = CONT_SHARE - SHELF_SURF
  return abs(s - t) <= 0.03, round(s, 3), '%.2f +- 0.03 by area (continental crust %.2f less shelves)' % (t, CONT_SHARE)

def g_hypso(h):
  H, W = h.shape; w = np.cos(np.radians(lat_of(H)))[:, None] * np.ones((1, W)); L = h > 0
  lv, lw, sv, sw = h[L], w[L], -h[~L], w[~L]
  med_l = wq(lv, lw, 0.5); hi = float((lw * (lv > 3000)).sum() / lw.sum()); med_s = wq(sv, sw, 0.5); shelf = float((sw * (sv < 200)).sum() / sw.sum())
  mean_s = float((sv * sw).sum() / sw.sum()); ocean_area = 4 * math.pi * RV ** 2 * (1 - float((w * L).sum() / w.sum()))
  want = 1.335e9 * (RV / RE) ** 2 / ocean_area * 1000   # m
  ok = 400 <= med_l <= 1000 and 0.03 <= hi <= 0.09 and 3500 <= med_s <= 4800 and 0.04 <= shelf <= 0.12 and abs(mean_s / want - 1) <= 0.15
  return ok, dict(land_median=round(med_l), land_above_3km=round(hi, 3), ocean_median=round(med_s), shelf=round(shelf, 3), mean_depth=round(mean_s), ocean_volume_depth=round(want)), \
         'land median 400..1000 m, 3-9 % above 3 km; ocean median 3.5..4.8 km, shelves 4-12 %, mean depth within 15 % of the engines\' ocean'

def g_spectrum(h):
  H, W = h.shape; lat = lat_of(H); rows = np.where(np.abs(lat) < 60)[0][::max(1, H // 256)]
  km = 2 * math.pi * RV / W; P = 0; n = 0
  for i in rows:
    r = h[i] - h[i].mean(); f = np.abs(np.fft.rfft(r * np.hanning(W))) ** 2; P = P + f; n += 1
  k = np.fft.rfftfreq(W, d=km)[1:]; P = (P / n)[1:]   # cycles per km
  lam = 1 / k; sel = (lam >= 60) & (lam <= 2000)
  beta = -float(np.polyfit(np.log(k[sel]), np.log(P[sel]), 1)[0])
  return 1.6 <= beta <= 2.6, round(beta, 2), 'beta 1.6..2.6 at 60-2000 km (Earth ~2)'

def g_coast(h):
  H, W = h.shape; lat = lat_of(H); band = np.abs(lat) < 50; L = h > 0
  edge = (L ^ ndimage.binary_erosion(L)) & band[:, None]
  sizes = [2, 4, 8, 16, 32]; counts = []
  for s in sizes:
    Hh, Ww = (H // s) * s, (W // s) * s; e = edge[:Hh, :Ww].reshape(Hh // s, s, Ww // s, s).any((1, 3)); counts.append(max(int(e.sum()), 1))
  D = -float(np.polyfit(np.log(sizes), np.log(counts), 1)[0])
  return 1.1 <= D <= 1.4, round(D, 3), 'box-counting dimension 1.1..1.4 (Earth 1.2-1.3)'

def _load(M, names, mode):
  for n in names:
    p = os.path.join(M, n)
    if os.path.exists(p): return np.asarray(Image.open(p).convert(mode), np.float32) / 255
  return None

def g_ice(h, M):
  mk = _load(M, ['veyra_mask_4096.webp', 'mask.webp'], 'RGB')
  if mk is None: return None
  H, W = mk.shape[:2]; hh = np.asarray(Image.fromarray(h).resize((W, H), Image.BILINEAR)); lat = np.abs(lat_of(H))[:, None] * np.ones((1, W))
  ice = (mk[..., 1] > 0.5) & (mk[..., 0] < 0.5); trop = (lat < 35) & (hh > 0) & (hh < 5600 - 55 * lat)
  share = float(ice[trop].mean()) if trop.any() else 0.0
  return share < 0.01, round(share, 4), '< 1 % of tropical lowland white (ice only poleward or above the snow line)'

def g_clouds(M):
  import cloudsrc
  cl = _load(M, ['veyra_clouds_4096.webp', 'clouds.webp'], 'L'); turn = cloudsrc.turn_ok()
  if cl is None: return turn, dict(turn_ok=turn, maps='missing'), 'storms keep their turn (maps missing: bands not checked)'
  z = cl.mean(1); lat = lat_of(cl.shape[0])
  def band(a, b): s = (lat >= a) & (lat < b); return float(z[s].mean())
  eq = band(-8, 8); sn = band(15, 32); ss = band(-32, -15); tn = band(40, 65); ts = band(-65, -40)
  ok = turn and eq > max(sn, ss) and tn > sn and ts > ss
  return ok, dict(equator=round(eq, 3), subtrop_n=round(sn, 3), subtrop_s=round(ss, 3), storms_n=round(tn, 3), storms_s=round(ts, 3), turn_ok=turn), \
         'equator band and storm tracks cloudier than the subtropics in both hemispheres; storms keep their turn'

def g_ocean(M, h, E=None):
  al = _load(M, ['veyra_albedo_4096.webp', 'albedo.webp', 'veyra_albedo_8192.jpg'], 'RGB')
  if al is None: return None
  H, W = al.shape[:2]; hh = np.asarray(Image.fromarray(h).resize((W, H), Image.BILINEAR)); open_ = hh < -2500
  c = al[open_].mean(0); ok = 0.01 <= c.mean() <= 0.15 and c[2] > c[1] > c[0]; out = dict(veyra_rgb=[round(float(x), 3) for x in c])
  if E and os.path.exists(os.path.join(E, 'bm.jpg')) and os.path.exists(os.path.join(E, 'elev.jpg')):
    bm = np.asarray(Image.open(os.path.join(E, 'bm.jpg')).convert('RGB').resize((W, H), Image.BILINEAR), np.float32) / 255
    el = np.asarray(Image.open(os.path.join(E, 'elev.jpg')).convert('L').resize((W, H), Image.BILINEAR), np.float32)
    sea_e = el < 0.5; deep_e = sea_e & (ndimage.distance_transform_edt(sea_e) > W / 130)   # open ocean: > ~300 km from any coast
    lat = lat_of(H); worst = 0.0; rows = []
    for a in range(-60, 60, 15):
      s = ((lat >= a) & (lat < a + 15))[:, None]
      mv, me = open_ & s, deep_e & s
      if mv.sum() > 500 and me.sum() > 500:
        d = float(np.abs(al[mv].mean(0) - bm[me].mean(0)).max()); worst = max(worst, d); rows.append([a, round(d, 3)])
    out.update(earth_band_diff=rows, worst=round(worst, 3)); ok = ok and worst <= 0.04
  return ok, out, 'open ocean dark and blue (B > G > R, mean 0.01..0.15); with Earth maps: within 0.04 of Earth per latitude band'

def run(hp, M=None, E=None):
  h = np.load(hp).astype(np.float32); res = {}
  def g(k, r):
    if r is None: res[k] = {'verdict': 'SKIP', 'value': 'map missing', 'want': ''}
    else: res[k] = {'verdict': 'PASS' if r[0] else 'FAIL', 'value': r[1], 'want': r[2]}
  g('land', g_land(h)); g('hypsometry', g_hypso(h)); g('spectrum', g_spectrum(h)); g('coast', g_coast(h))
  if M: g('ice', g_ice(h, M)); g('clouds', g_clouds(M)); g('ocean', g_ocean(M, h, E))
  else: g('clouds', g_clouds(HERE + '/__none__'))
  ok = all(v['verdict'] != 'FAIL' for v in res.values())
  return {'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}

if __name__ == '__main__':
  a = [x for x in sys.argv[1:] if not x.startswith('--')]; js = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
  if js in a: a.remove(js)
  r = run(a[0], a[1] if len(a) > 1 else None, a[2] if len(a) > 2 else None)
  for k, v in r['gates'].items(): print('%-11s %s  %s  (%s)' % (k, v['verdict'], v['value'], v['want']))
  if js: json.dump(r, open(js, 'w'), indent=1)
  print('PLANET_GATES', r['verdict'])
