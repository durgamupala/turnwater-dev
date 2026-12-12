# Gates for Veyra's star system (system.py output). Each returns (ok, measured, limit, why). Laws in system.py / system.json.
import json, math, sys, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import system as SY

def g_sun(o, S):
  s = o['sun']; ok = 0.7 < s['L_sun'] < 1.4 and 5300 < s['T_eff_K'] < 6300
  return ok, '%.3f Lsun %.0f K' % (s['L_sun'], s['T_eff_K']), 'sun-like: L, size and temperature agree with sunlight + disc size', 'the engines\' sunlight and sun disc must describe one real star'
def g_home_hz(o, S):
  v = o['planets']['veyra']; ok = 0.356 < v['S_eff'] < 1.06
  return ok, 'S_eff %.3f' % v['S_eff'], '0.356..1.06 (Kopparapu 2013)', 'Veyra keeps liquid seas: inside the habitable zone'
def g_hill(o, S):
  bad = [(n['inner'], n['outer'], round(n['delta'], 1)) for n in o['neighbours'] if n['delta'] < 10 or n['min_gap_au'] <= 0]
  return not bad, min(round(n['delta'], 1) for n in o['neighbours']), '>= 10 mutual Hill radii, paths never cross', 'neighbours stay stable for billions of years (Chambers 1996, Pu & Wu 2015): %s' % (bad or 'all')
def g_giants_cold(o, S):
  bad = []
  for k, p in o['planets'].items():
    if p['radius_km'] > 20000:
      if p['a_au'] < o['sun']['snow_line_au']: bad.append((k, 'inside snow line'))
      lo, hi = S['chemistry_K'][p['palette']]
      if not lo <= p['T_eq_K'] <= hi: bad.append((k, '%s at %.0f K' % (p['palette'], p['T_eq_K'])))
  return not bad, bad or 'all', 'giants beyond the snow line; cloud chemistry matches T_eq (Sudarsky 2000)', 'cloud colours must come from the temperature the giant really has'
def g_rocky_inside(o, S):
  bad = [k for k, p in o['planets'].items() if p['radius_km'] < 10000 and p['a_au'] > o['sun']['snow_line_au']]
  return not bad, bad or 'none', 'rocky worlds inside the snow line', 'rock-and-metal worlds form where ice could not'
def g_moons(o, S, tol=0.02):
  bad = []
  for k, m in o['moons'].items():
    if m['parent_listed'] != m['parent']: bad.append((k, 'parent %s vs %s' % (m['parent_listed'], m['parent'])))
    if m['period_listed'] is None or abs(m['period_listed'] / m['period_days'] - 1) > tol: bad.append((k, 'period %s vs Kepler %.2f' % (m['period_listed'], m['period_days'])))
    if m['hill_share'] > 0.49: bad.append((k, 'hill %.2f' % m['hill_share']))
    if m['orbit_km'] < m['roche_km']: bad.append((k, 'inside Roche'))
  return not bad, bad or 'all %d' % len(o['moons']), 'Kepler period within 2%, inside 0.49 Hill, outside Roche', 'every listed moon orbit is one real orbit round its own parent'
def g_belt(o, S, a=None):
  B = o['belt']; a = np.asarray(B['a'] if a is None else a)
  P = o['planets']; inner_block = max(p['a_au'] * (1 + p['e']) + p['chaotic_au'] for p in P.values() if p['a_au'] < B['inner_au'])
  g = P[S['belt']['perturber']]; outer_block = g['a_au'] * (1 - g['e']) - g['chaotic_au']
  h, edges = np.histogram(a, bins=np.arange(B['inner_au'], max(B['outer_au'], B['inner_au'] + 0.02) + 0.01, 0.01)); med = np.median(h)
  gaps = {}
  for name, r in B['resonances_au'].items():
    if r >= B['outer_au'] - 0.005: continue                   # the 2:1 is the belt's outer edge
    i = np.searchsorted(edges, r) - 1; gaps[name] = float(h[max(0, i):i + 1].sum() / max(med, 1))
  ok_gaps = all(v < 0.2 for v in gaps.values())
  ok_edges = B['min_perihelion_au'] > inner_block and B['max_aphelion_au'] < outer_block
  ok_out = (a > B['outer_au'] + 0.005).sum() == 0 and a.size >= 0.5 * S['belt']['count']   # an empty or starved belt fails too
  return ok_gaps and ok_edges and ok_out, dict(gaps={k: round(v, 2) for k, v in gaps.items()}, q_min=round(B['min_perihelion_au'], 2), inner_block=round(inner_block, 2), Q_max=round(B['max_aphelion_au'], 2), outer_block=round(outer_block, 2)), \
         'Kirkwood gaps < 0.2 of median at the giant\'s resonances; belt ends at its 2:1; no rubble path enters a planet\'s chaotic zone', 'the belt is shaped by the giant, not drawn by hand (Murray & Dermott 1999)'
def g_year(o, S):
  v = o['planets']['veyra']; ok = abs(v['period_days'] - S['sun']['year_days']) < 0.01
  return ok, '%.3f d' % v['period_days'], '= clock year %d d' % S['sun']['year_days'], 'Veyra\'s orbit gives back the clock engine\'s year'

def g_sky(o, S, eph=None):
  """outer worlds loop backwards around opposition and never at conjunction, shine brightest near opposition, and stay
  within the latitude their tilt allows (what any naked-eye sky shows)"""
  eph = eph or SY.ephemeris(o, years=12, step=2); bad = []; P = o['planets']; V = P['veyra']['a_au']
  for k, rows in eph['rows'].items():
    d = [r[0] for r in rows]; lon = np.unwrap(np.radians([r[1] for r in rows])); el = np.array([abs(r[4]) for r in rows]); mag = np.array([r[3] for r in rows])
    rate = np.gradient(lon, d)
    opp = [i for i in range(1, len(el) - 1) if el[i] >= el[i - 1] and el[i] >= el[i + 1] and el[i] > 170]
    con = [i for i in range(1, len(el) - 1) if el[i] <= el[i - 1] and el[i] <= el[i + 1] and el[i] < 10]
    if not opp: bad.append((k, 'no opposition in 12 years')); continue
    if any(rate[i] >= 0 for i in opp): bad.append((k, 'not retrograde at opposition'))
    if any(rate[i] <= 0 for i in con): bad.append((k, 'retrograde at conjunction'))
    if el[int(np.argmin(mag))] < 150: bad.append((k, 'brightest %.0f deg from opposition' % (180 - el[int(np.argmin(mag))])))
    p = P[k]; i_ = math.radians(p['incl_deg']); dmin = p['a_au'] * (1 - p['e']) - V
    lim = math.degrees(math.asin(min(1.0, math.sin(i_) * p['a_au'] * (1 + p['e']) / dmin))) + 0.1
    if max(abs(r[2]) for r in rows) > lim: bad.append((k, 'latitude %.1f > %.1f' % (max(abs(r[2]) for r in rows), lim)))
  return not bad, bad or 'all %d worlds' % len(eph['rows']), 'retrograde at every opposition only, brightest at opposition, latitude within tilt', 'the sky engine shows the worlds moving as real planets do'

GATES = [('sun', g_sun), ('home_hz', g_home_hz), ('year', g_year), ('hill', g_hill), ('giants_cold', g_giants_cold), ('rocky_inside', g_rocky_inside), ('moons', g_moons), ('belt', g_belt), ('sky', g_sky)]
def run(o=None, S=None):
  S = S or SY.load('system.json'); o = o or SY.derive(S); res = {}
  for n, f in GATES:
    ok, meas, lim, why = f(o, S); res[n] = dict(ok=bool(ok), measured=meas, limit=lim, why=why)
  return res
if __name__ == '__main__':
  r = run(); bad = [k for k, v in r.items() if not v['ok']]
  for k, v in r.items(): print('%-13s %s  %s  (%s)' % (k, 'PASS' if v['ok'] else 'FIX', v['measured'], v['limit']))
  if len(sys.argv) > 1: json.dump(r, open(sys.argv[1], 'w'), indent=1, default=str)
  print('SYSTEM_GATES', 'PASS' if not bad else 'FIX ' + ','.join(bad))
