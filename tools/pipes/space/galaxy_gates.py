# Gates for galaxy.py: the galaxy's measured structure must follow the laws it was built from.
#   python3 galaxy_gates.py DIR NAME [--json OUT]
#   disk   : the old-star disk profile is exponential with the input scale length (fit 1-3.5 Rd, within 12 %), and
#            the scale length fits the disk size range of real spirals (1.5-7 kpc, Fathi et al. 2010)
#   bulge  : measured bulge-to-total light of the old stars (as near-IR bulge/disk fits measure it) within 0.04 of the input B/T
#   pitch  : arm pitch measured from the phase of the m-armed Fourier component of the young stars against ln R
#            (tan p = m / d phase / d ln R) within 2.5 deg of the input, and the input within 4 deg of the pitch that
#            the bulge sets (tighter arms in bulgier galaxies)
#   hii    : at least 80 % of the H II light sits on the arm crests
#   colour : the core (old bulge stars) is redder than the arms (young stars): R/B core > 1.3 x R/B arms
#   dust   : an inclined disk (inc > 45 deg) shows its dust lanes on the near side (near/far light < 0.97); the median
#            V-band optical depth across the inner disk lies in 0.2-3 (real spirals' disks, Holwerda 2005)
import sys, json, math
import numpy as np


def check(st):
  g = {}
  r = np.array(st['r_kpc']); p = np.array(st['old_profile']); Rd = st['Rd_kpc']
  m = (r > 1.0 * Rd) & (r < 3.5 * Rd) & (p > 0)
  sl = np.polyfit(r[m], np.log(p[m]), 1)[0]; Rfit = -1 / sl
  g['disk'] = (abs(Rfit / Rd - 1) < 0.12 and 1.5 <= Rd <= 7.0, round(Rfit, 2))
  L = st['light']; bt = L['bulge'] / (L['bulge'] + L['old'])   # B/T of the old stars (near-IR bulge/disk fits), young arms excluded
  g['bulge'] = (abs(bt - st['bt_in']) < 0.04, round(bt, 3))
  ph = np.unwrap(np.array(st['young_phase_m'])); mm = (r > 0.9 * Rd) & (r < 3.2 * Rd)
  slope = np.polyfit(np.log(r[mm]), ph[mm], 1)[0]
  pm = math.degrees(math.atan(st['arms'] / abs(slope))) if slope else 90.0
  g['pitch'] = (abs(pm - st['pitch_in_deg']) < 2.5 and abs(st['pitch_in_deg'] - st['pitch_bt_deg']) < 4.0, round(pm, 1))
  g['hii'] = (st['hii_on_arms'] >= 0.8, round(st['hii_on_arms'], 3))
  g['colour'] = (st['core_red_blue'] > 1.3 * st['arm_red_blue'], [round(st['core_red_blue'], 2), round(st['arm_red_blue'], 2)])
  ok_d = 0.2 <= st['tau_V_median_disk'] <= 3.0 and (st['inc_deg'] <= 45 or st['near_far_ratio'] < 0.97)
  g['dust'] = (ok_d, [round(st['tau_V_median_disk'], 2), round(st['near_far_ratio'], 3)])
  return g


if __name__ == '__main__':
  d, name = sys.argv[1], sys.argv[2]; st = json.load(open('%s/%s_stats.json' % (d, name))); g = check(st)
  ok = all(v[0] for v in g.values())
  print('GALAXY_GATES', name, 'PASS' if ok else 'FAIL', ' '.join('%s=%s(%s)' % (k, 'PASS' if v[0] else 'FAIL', v[1]) for k, v in g.items()))
  if '--json' in sys.argv: json.dump({'name': name, 'verdict': 'PASS' if ok else 'FAIL', 'gates': {k: {'pass': v[0], 'value': v[1]} for k, v in g.items()}}, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
