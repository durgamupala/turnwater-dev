# Physics and map gates for airless bodies (run after body_maps.py). Pure numpy.
#   python3 gates.py MAPS_DIR BODY [--json OUT]
# Checks (each PASS/FAIL with the number it read):
#   albedo      near-side mean normal albedo within 0.01 of the clock's value (what the sky engine assumes); read from
#               BODY_albedo.png itself (the map the renderer uses), stats only when the map is missing
#   maria       near-side lava-sea share within 0.05 of the clock's value; read from BODY_mask.png (red = mare) likewise
#   sfd         crater size-frequency slope (cumulative, truncated MLE from the smallest crater to 0.12 R) within -1.6..-2.4
#               (lunar highlands, Neukum 2001), and the sizes follow that one power law (KS distance <= 1.63 / sqrt(n))
#   depth       measured rim-to-floor depth of the 24 biggest fully resolved simple craters / Pike's fresh-crater
#               depth: median 0.45..1.15 (later impacts soften old craters, never deepen them)
#   seam        the maps join at the date line (col 0 vs col W-1 step no bigger than 3 x a normal neighbour step)
#   poles       the polar rows are one point on the sphere: their spread must be tiny next to the map's relief
#   relief      highest to lowest point under 1.2% of the radius for big round bodies (gravity flattens them;
#               Moon 20 km / 1737 km), under 18% for small bodies (Vesta ~ 40 km / 263 km)
import sys, os, json, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import physics as PH

def near_mean(img, H, W):
  """area-weighted mean over the near side (longitude 0 faces the planet) of an equirectangular map"""
  lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi; lon = ((np.arange(W) + 0.5) / W) * 2 * math.pi - math.pi
  w = np.cos(lat)[:, None] * ((np.cos(lat)[:, None] * np.cos(lon)[None, :]) > 0); return float((img * w).sum() / w.sum())

def map_stats(D, name, st):
  """near-side albedo and mare share measured on the maps (a changed map with untouched stats used to pass)"""
  out = dict(st); ap, mp = (os.path.join(D, name + k) for k in ('_albedo.png', '_mask.png'))
  if os.path.exists(ap):
    a = np.asarray(Image.open(ap).convert('RGB'), np.float32) / 255.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean(-1); out['near_albedo'] = near_mean(lin, *lin.shape)
  if os.path.exists(mp):
    m = np.asarray(Image.open(mp).convert('RGB'), np.float32)[..., 0] / 255.0; out['maria_near'] = near_mean(m, *m.shape)
  return out

def sfd_fit(Ds, Dm, R_km):
  """cumulative crater size-frequency slope and fit distance: (slope, KS distance, KS limit, craters used)"""
  Ds = np.asarray(Ds, float)
  # slope by truncated power-law maximum likelihood over every crater from the smallest stamped (Dmin) up to the young
  # population's cut-off (0.12 R): a binned fit over 2..10 x Dmin ran into that cut-off at coarse maps (1024: great moon
  # -2.5) and wobbled on small bins (ice moon -2.52 at 2048 while MLE gives -2.23); MLE uses each crater once, no bins.
  # The window starts at Dmin, not 2 x Dmin: the list holds every stamped size, so dropping the smallest three quarters
  # of it only threw away sample (ice moon at 1024: 113 craters, slope spread +-0.23 over seeds, 12% of seeds red)
  lo_D = Dm; hi_D = max(0.12 * R_km, 8 * Dm); d_ = np.sort(Ds[(Ds >= lo_D * 0.999) & (Ds <= hi_D)])
  a_ = np.linspace(0.3, 4.5, 841)
  ll_ = len(d_) * np.log(a_ * lo_D ** a_ / (1 - (lo_D / hi_D) ** a_)) - (a_ + 1) * np.log(np.maximum(d_, 1e-9)).sum()
  slope = float(-a_[int(np.argmax(ll_))]) if len(d_) >= 20 else 0.0   # under 20 craters: no slope, gate fails
  # shape: a slope in range is not enough. A pile of craters at one size (small fresh craters drawn evenly between 1.2
  # and 4 x Dmin) or a missing size band still averages out to a plausible slope; the sizes must follow ONE power law.
  # Kolmogorov-Smirnov distance between the sorted sizes and the fitted truncated law, against 1.63 / sqrt(n)
  # (the 1% line for a known law; a fitted slope only makes a true law sit closer)
  ks = 9.9
  if len(d_) >= 20:
    al = -slope; F = (1 - (lo_D / d_) ** al) / (1 - (lo_D / hi_D) ** al); n_ = len(d_)
    ks = float(max((np.arange(1, n_ + 1) / n_ - F).max(), (F - np.arange(n_) / n_).max()))
  ks_lim = 1.63 / math.sqrt(max(len(d_), 1))
  return slope, ks, ks_lim, len(d_)

def run(D, name):
  st = json.load(open(os.path.join(D, name + '_stats.json'))); p = PH.moon_params(name); st = map_stats(D, name, st)
  h = np.load(os.path.join(D, name + '_height.npy')); H, W = h.shape
  res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  g('albedo', abs(st['near_albedo'] - p['albedo']) <= 0.01 + 0.03 * p['albedo'], round(st['near_albedo'], 4), p['albedo'])
  g('maria', abs(st['maria_near'] - p['maria']) <= 0.05, round(st['maria_near'], 3), p['maria'])
  Dm = st['Dmin_km']; Ds = np.array([c[0] for c in st['craters']])
  slope, ks, ks_lim, n_sfd = sfd_fit(Ds, Dm, st['radius_km'])
  volc = p.get('kind') == 'volcanic'
  if volc:   # resurfaced by eruptions: no impact crater survives; calderas at a tidally heated moon's density instead
    g('resurfaced', len(st['craters']) == 0, len(st['craters']), '0 impact craters')
    dens = st.get('paterae', 0) / (4 * math.pi * st['radius_km'] ** 2 / 1e6)
    g('paterae', 5 <= dens <= 20, round(dens, 1), '5..20 per million km2 (Io ~10)')
  else:
    g('sfd', -2.4 <= slope <= -1.6 and ks <= ks_lim, round(slope, 2),
      '-1.6..-2.4, one power law (KS %.3f <= %.3f, %d craters)' % (ks, ks_lim, n_sfd))
  # measured depths
  R = st['radius_km']; px = 2 * math.pi * R / W; ratios = []
  big = sorted([c for c in st['craters'] if c[0] / px >= 8 and abs(c[1]) < 1.1], key=lambda c: -c[0])
  big = [c for c in big if c[0] < 0.1 * R][:24]   # basins are judged by eye: their floors are lava-filled
  for Dk, la, lo, _ in big:
    r = int((0.5 - la / math.pi) * H); c = int((lo + math.pi) / (2 * math.pi) * W)
    rad = Dk / 2 / px; kk = int(rad * 1.3) + 2; sx = 1 / max(math.cos(la), 0.2)
    if r - kk < 0 or r + kk >= H: continue
    cols = np.arange(c - int(kk * sx), c + int(kk * sx) + 1)
    win = h[r - kk:r + kk + 1][:, cols % W] / 1000.0
    yy, xx = np.mgrid[-kk:kk + 1, 0:len(cols)]; rr = np.hypot(yy, (xx - int(kk * sx)) / sx) / rad
    if not ((rr < 0.3).any() and ((rr > 0.85) & (rr < 1.15)).any()): continue
    d_pred, hr, _ = PH.crater_shape(Dk, p['transition_km'])
    ratios.append((np.median(win[(rr > 0.85) & (rr < 1.15)]) - win[rr < 0.3].min()) / d_pred)
  med = float(np.median(ratios)) if ratios else 0.0
  lo_, hi_ = (0.25, 1.0) if (p.get('ice') or p.get('eroded')) else (0.45, 1.15)   # wind and dust soften craters on worlds with air   # ice: relaxed craters must come out shallower than fresh rock ones
  if not volc: g('depth', lo_ <= med <= hi_ and len(ratios) >= 8, round(med, 2), '%.2f..%.2f of fresh Pike depth (%d craters)' % (lo_, hi_, len(ratios)))
  nb = np.abs(np.diff(h, axis=1)); step = np.abs(h[:, 0] - h[:, -1])
  # p99 alone let a 3 km date-line cliff through on a cratered body (crater walls make the neighbour p99 huge): the
  # TYPICAL step at the date line must also match a typical neighbour step (a cliff moves the median, craters don't)
  ok_ = float(np.percentile(step, 99)) <= 3 * float(np.percentile(nb, 99)) + 1 and float(np.median(step)) <= 3 * float(np.median(nb)) + 1
  g('seam', ok_, round(float(np.percentile(step, 99)), 1), '<= 3 x neighbour step (p99 and median; median %.1f vs %.1f)' % (float(np.median(step)), float(np.median(nb))))
  relief = float(h.max() - h.min()); pole = max(float(h[0].std()), float(h[-1].std()))
  g('poles', pole <= 0.02 * relief, round(pole, 1), '<= 2%% of relief %.0f m' % relief)
  lim = 0.012 if R > 800 else (0.18 if R > 120 else 1.2)   # rubble piles hold any shape (Eros 34 x 11 km: relief ~1.3 of its mean radius)
  g('relief', relief / 1000 / R <= lim, round(relief / 1000 / R, 4), '<= %.3f of radius' % lim)
  if st.get('volcanoes_km'):   # the tallest volcano gravity allows: ~78 km / g (Mars 21.9 km at 3.71 m/s2, Earth ~10 km)
    hv = max(v[0] for v in st['volcanoes_km']); gmax = 78.0 / p['g']
    g('volcano', hv <= gmax * 1.05, round(hv, 1), '<= %.1f km (78 km / g)' % gmax)
  if p.get('cap_lat'):          # polar ice where the year-round cold traps it: a few % of the surface, not a snowball
    g('caps', 0.005 <= st.get('cap_share', 0) <= 0.08, round(st.get('cap_share', 0), 4), '0.005..0.08 of surface')
  ok = all(v['verdict'] == 'PASS' for v in res.values())
  return {'body': name, 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}

if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0], a[1])
  print('SPACE_GATES', r['body'], r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items()))
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
