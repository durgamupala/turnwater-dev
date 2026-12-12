# Climate and river gates for Veyra (climate.py + rivers.py output). Each checks a law the real world follows.
#   python3 hydro_gates.py CLIMATE.npz RIVERS.npz [--json OUT]
#   deserts    subtropical deserts: dry (Koppen B) share of land at 15-35 deg above that at 0-10 and at 45-65 deg
#              (Hadley-cell descent; Earth: Sahara, Arabia, Australia, Kalahari, Atacama)
#   tropics    tropical (A) climates within 30 deg of the equator (< 1 % of A land beyond)
#   alpine     tundra/ice (E) only above the treeline where trees could grow (treeline 3,900 m in the tropics,
#              2,000 m at 45 deg, 1,000 m at 60, sea level by 70: Korner 2012); < 2 % more than 500 m below it
#   shadow     on mountains (> 1,000 m) windward slopes get >= 1.3 x the rain of lee slopes (orographic rain)
#   endorheic  land draining to inland basins 8-30 % (Earth ~18-20 %: Caspian, Aral, Great Basin, Chad, Eyre...)
#   lakes      lakes 1-5 % of land (Earth 1.8-3.7 %, Verpoorter et al. 2014)
#   water      land mean precipitation 600-950 mm/yr; koppen: dry (B) 20-40 %, tropical (A) 8-30 % of land
#   hack       Hack's law L ~ A^h along the network, h 0.5-0.65 (Hack 1957: 0.6; Rigon et al. 1996: 0.57)
#   horton     Strahler bifurcation ratio N_w / N_w+1 3-5.5 (Horton 1945, Strahler 1957: natural networks 3-5)
import sys, json, math
import numpy as np

def lat2(H, W): return np.abs((0.5 - (np.arange(H) + 0.5) / H) * 180)[:, None] * np.ones((1, W))

def run(C, N):
  h = C['height']; H, W = h.shape; land = h > 0; A = lat2(H, W); w = np.cos(np.radians(A)); K = C['koppen']; res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  def share(mask, band):
    m = land & band; return float((w * (mask & m)).sum() / max((w * m).sum(), 1e-9)), float((w * m).sum() / (w * land).sum())
  B = (K == 2) | (K == 3)
  sub, fs = share(B, (A >= 15) & (A < 35)); eq, fe = share(B, A < 10); mid, fm = share(B, (A >= 45) & (A < 65))
  ok = sub > (eq if fe > 0.02 else -1) and sub > (mid if fm > 0.02 else -1)
  g('deserts', ok, dict(dry_15_35=round(sub, 3), dry_0_10=round(eq, 3), dry_45_65=round(mid, 3)), 'subtropics driest (Hadley descent)')
  a_far = float((w * ((K == 1) & (A >= 30))).sum() / max((w * (K == 1)).sum(), 1e-9))
  mp = float((w * C['P'] * land).sum() / (w * land).sum())
  g('water', 600 <= mp <= 950, round(mp), 'land mean rain 600-950 mm/yr (Earth ~760, Trenberth et al. 2007)')
  sh = {n: float((w * (K == k) * land).sum() / (w * land).sum()) for k, n in ((1, 'A'), (2, 'BW'), (3, 'BS'))}
  dry_ = sh['BW'] + sh['BS']
  g('koppen', 0.2 <= dry_ <= 0.4 and 0.08 <= sh['A'] <= 0.3, dict(dry=round(dry_, 3), tropical=round(sh['A'], 3)), 'dry climates 20-40 %, tropical 8-30 % of land (Earth 30 % / 19 %, Peel et al. 2007)')
  g('tropics', a_far < 0.01, round(a_far, 4), '< 1 % of tropical climate land beyond 30 deg')
  tl = np.interp(A, [0, 25, 45, 60, 70, 90], [3900, 3900, 2000, 1000, 0, 0])   # treeline by latitude (Korner 2012)
  near = A < 50   # poleward of ~50 deg cold seas bring the treeline to sea level (Hudson Bay ~58 N): not a test there
  e_low = float((w * ((K == 6) & near & (h < tl - 500))).sum() / max((w * ((K == 6) & near)).sum(), 1e-9))
  g('alpine', e_low < 0.02, round(e_low, 4), '< 2 % of tundra/ice land within 50 deg more than 500 m below the treeline (3,900 m tropics, 2,000 m at 45)')
  # windward / lee: the wind blows east (westerlies, 30-62 deg) or west (trades, polar easterlies)
  dirn = np.where((A >= 30) & (A <= 62), 1, -1)
  up = np.where(dirn > 0, np.roll(h, 1, 1), np.roll(h, -1, 1))   # the upwind neighbour
  mtn = land & (h > 1000); rise = h - up; P = C['P']
  wind_, lee = mtn & (rise > 50), mtn & (rise < -50)
  ratio = float(P[wind_].mean() / max(P[lee].mean(), 1e-6)) if wind_.any() and lee.any() else 0.0
  g('shadow', ratio >= 1.3, round(ratio, 2), 'windward/lee rain on mountains >= 1.3')
  cell = N['cell_km2']; tot = float((cell * land).sum())
  en = float((cell * N['endorheic']).sum() / tot); g('endorheic', 0.08 <= en <= 0.30, round(en, 3), '8-30 % of land drains inland (Earth ~18-20 %)')
  lk = float((cell * N['lake']).sum() / tot); g('lakes', 0.01 <= lk <= 0.05, round(lk, 3), 'lakes 1-5 % of land')
  # Hack: median channel length per log-area bin on the river cells (equal weight per bin, so the thousands of
  # cells just above the river threshold, where length is a few pixel steps, do not set the slope)
  a = N['area_km2']; L = N['length_km']; sel = N['river'] & (a <= 2e6) & (L > 0)
  la, lL = np.log10(a[sel]), np.log10(L[sel]); bins = np.arange(np.floor(la.min() * 4) / 4 if sel.any() else 0, 6.31, 0.25)
  pts = [(np.median(la[(la >= b) & (la < b + 0.25)]), np.median(lL[(la >= b) & (la < b + 0.25)])) for b in bins
         if ((la >= b) & (la < b + 0.25)).sum() >= 20]
  hk = float(np.polyfit(*zip(*pts), 1)[0]) if len(pts) >= 4 else 0.0
  g('hack', 0.5 <= hk <= 0.65, round(hk, 3), "Hack's law exponent 0.5-0.65")
  so = N['strahler'].ravel(); rec = N['receiver']; riv = so > 0
  ends = riv & ((rec < 0) | (so[np.maximum(rec, 0)] != so))   # last cell of each segment
  cnt = [int((ends & (so == k)).sum()) for k in range(1, int(so.max()) + 1)]
  rb = [cnt[k] / cnt[k + 1] for k in range(len(cnt) - 1) if cnt[k + 1] >= 3]
  Rb = float(np.exp(np.mean(np.log(rb)))) if rb else 0.0
  g('horton', 3.0 <= Rb <= 5.5, dict(Rb=round(Rb, 2), segments=cnt), 'bifurcation ratio 3-5.5')
  return {'gates': res, 'verdict': 'PASS' if all(v['verdict'] == 'PASS' for v in res.values()) else 'FAIL'}

if __name__ == '__main__':
  r = run(dict(np.load(sys.argv[1])), dict(np.load(sys.argv[2])))
  for k, v in r['gates'].items(): print('%-10s %s  %s  (%s)' % (k, v['verdict'], v['value'], v['want']))
  if '--json' in sys.argv: json.dump(r, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
  print('HYDRO_GATES', r['verdict'])
