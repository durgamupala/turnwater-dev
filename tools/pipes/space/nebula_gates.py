# Physics gates for emission nebulae (nebula.py stats), measured from the 3D emission, not from the parameters.
#   python3 nebula_gates.py DIR NAME [--json OUT]
#   size        H-alpha half-light radius (projected, round the cluster) within 0.5..1.1 Stromgren radii (a uniform sphere projects to ~0.6): the glowing
#               region must be the size the cluster's photons can keep ionised
#   layers      ionisation stratification: [O III] (hard photons) sits inside H-alpha, [S II] (low ionisation) outside
#               (emission-weighted mean radius: O3 >= 5% inside Ha, S2 >= 2% outside)
#   dust        median dust optical depth through the cloud 1..10 (A_V ~ 1-11 mag round real H II regions)
import sys, os, json
import numpy as np

def run(D, name):
  st = json.load(open(os.path.join(D, name + '_stats.json'))); b = np.array(st['bins_rs']); rc = (b[1:] + b[:-1]) / 2
  area = np.pi * (b[1:] ** 2 - b[:-1] ** 2); res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  w = lambda p: np.array(p) * area
  ha = w(st['ha_profile']); cum = np.cumsum(ha) / max(ha.sum(), 1e-12); r_half = float(np.interp(0.5, cum, b[1:]))
  g('size', 0.5 <= r_half <= 1.1, round(r_half, 2), '0.5..1.1 Stromgren radii (%.1f pc)' % st['stromgren_pc'])
  mr = lambda p: float((w(p) * rc).sum() / max(w(p).sum(), 1e-12))
  o3, h, s2 = mr(st['o3_profile']), mr(st['ha_profile']), mr(st['s2_profile'])
  g('layers', o3 < h * 0.95 and h * 1.02 < s2, [round(o3, 2), round(h, 2), round(s2, 2)], 'mean radius O3 < Ha (5%) < S2 (2%; S II lives in the thin skin at the front, so it sits only just outside)')
  g('dust', 1.0 <= st['tau_median'] <= 10.0, round(st['tau_median'], 2), '1..10 median optical depth')
  ok = all(v['verdict'] == 'PASS' for v in res.values())
  return {'body': name, 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}

if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0], a[1])
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
  print('NEBULA_GATES', r['body'], r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items()))
  sys.exit(0 if r['verdict'] == 'PASS' else 1)
