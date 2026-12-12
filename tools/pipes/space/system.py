# Veyra's star system from physics (plain Python + numpy + PIL). Reads system.json, bodies.json, giants.json; writes
# system_out.json (every derived number) and the system map (inner + outer, top down, no text).
#   Veyra's orbit from its year:  a^3 = G (M_sun + m) T^2 / 4 pi^2  (Kepler III).
#   Sun: luminosity L = S0 4 pi a_V^2 from sunlight at Veyra; radius from its angular size; T_eff = (L / 4 pi R^2 sigma)^1/4.
#   Each world: period by Kepler III; sunlight S = L / 4 pi a^2; S_eff = S / 1361; equilibrium temperature
#     T_eq = (S (1 - A) / 4 sigma)^1/4 (fast rotator, whole-sphere average).
#   Hill radius r_H = a (1 - e) (m / 3 M)^1/3; mutual Hill radius ((m1 + m2) / 3 M)^1/3 (a1 + a2) / 2 (Chambers 1996).
#   Moons: Kepler period round the parent; Roche limit for a fluid moon 2.44 R_p (rho_p / rho_m)^1/3; prograde moons
#     bound inside 0.49 r_H (Domingos 2006).
#   Belt: mean-motion resonances with the giant at a = a_g (q/p)^2/3 clear Kirkwood gaps; the belt ends at the 2:1;
#     a planet's chaotic zone reaches 1.3 mu^2/7 a (Wisdom 1980) past its orbit.
#   Brightness from Veyra at opposition: m = m_sun(1 au) - 2.5 log10(p R^2 / (r^2 D^2)) with R, r, D in au.
#   Positions on a day: mean anomaly -> Kepler's equation E - e sin E = M (Newton) -> true anomaly.
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G = 6.674e-11; AU = 1.495978707e11; SIGMA = 5.670374419e-8; S_EARTH = 1361.0; L_SUN = 3.828e26; M_SUN_1AU = -26.74
def load(n): return json.load(open(os.path.join(HERE, n)))
def kepler_period_days(a_m, mu): return 2 * math.pi * math.sqrt(a_m ** 3 / mu) / 86400.0
def resonance_au(a_p, p, q): return a_p * (q / p) ** (2 / 3)   # interior p:q (the body goes round p times per q of the planet)
def chaotic_au(a, mu): return 1.3 * mu ** (2 / 7) * a

def derive(S=None, B=None, GI=None):
  S = S or load('system.json'); B = B or load('bodies.json')['bodies']; GI = GI or load('giants.json')['bodies']
  sun = S['sun']; Ms = sun['mass_kg']; mu_s = G * Ms
  out = {'sun': {}, 'planets': {}, 'moons': {}, 'belt': {}, 'neighbours': []}
  vy = next(p for p in S['planets'] if p['id'] == 'veyra')
  T = sun['year_days'] * sun['day_hours'] * 3600.0
  aV = (G * (Ms + vy['mass_kg']) * T * T / (4 * math.pi ** 2)) ** (1 / 3)
  L = sun['solar_constant_at_veyra'] * 4 * math.pi * aV ** 2
  Rs = aV * math.tan(math.radians(sun['diameter_deg_at_veyra']) / 2)
  out['sun'] = dict(mass_kg=Ms, L_W=L, L_sun=L / L_SUN, radius_km=Rs / 1e3, T_eff_K=(L / (4 * math.pi * Rs * Rs * SIGMA)) ** 0.25,
                    snow_line_au=2.7 * math.sqrt(L / L_SUN),
                    hz_au=[math.sqrt(L / L_SUN / 1.06), math.sqrt(L / L_SUN / 0.356)])
  for p in S['planets']:
    if p['id'] == 'veyra': a = aV; R = p['radius_km'] * 1e3; m = p['mass_kg']
    elif 'giant' in p: g = GI[p['giant']]; a = p['a_au'] * AU; R = g['radius_km'] * 1e3; m = g['mass_kg']
    else: b = B[p['body']]; a = p['a_au'] * AU; R = b['radius_km'] * 1e3; m = 4 / 3 * math.pi * R ** 3 * b['density_kg_m3']
    Sw = L / (4 * math.pi * a * a)
    out['planets'][p['id']] = dict(a_au=a / AU, e=p['e'], incl_deg=p['incl_deg'], lon0_deg=p['lon0_deg'], peri_deg=p.get('peri_deg', 0),
        radius_km=R / 1e3, mass_kg=m, density=m / (4 / 3 * math.pi * R ** 3), period_days=kepler_period_days(a, G * (Ms + m)),
        S_W_m2=Sw, S_eff=Sw / S_EARTH, T_eq_K=(Sw * (1 - p['albedo']) / (4 * SIGMA)) ** 0.25, albedo=p['albedo'],
        hill_km=a * (1 - p['e']) * (m / (3 * Ms)) ** (1 / 3) / 1e3, palette=GI[p['giant']]['palette'] if 'giant' in p else None,
        moons=p['moons'])
  P = out['planets']; order = sorted(P, key=lambda k: P[k]['a_au'])
  for i, j in zip(order, order[1:]):
    pi, pj = P[i], P[j]
    rh = ((pi['mass_kg'] + pj['mass_kg']) / (3 * Ms)) ** (1 / 3) * (pi['a_au'] + pj['a_au']) / 2
    gap = pj['a_au'] * (1 - pj['e']) - pi['a_au'] * (1 + pi['e'])       # closest approach of the two paths
    out['neighbours'].append(dict(inner=i, outer=j, mutual_hill_au=rh, delta=(pj['a_au'] - pi['a_au']) / rh, min_gap_au=gap))
  for pid in order:
    pp = P[pid]
    for mid in pp['moons']:
      if mid in ('great_moon', 'small_moon'):
        sys.path.insert(0, HERE); import physics
        q = physics.moon_params(mid); a_m = q['orbit_km'] * 1e3; rm = q['radius_km'] * 1e3; rho = q['density_kg_m3']; per_in = q['period_days']
      else:
        b = B[mid]; a_m = b['orbit_km'] * 1e3; rm = b['radius_km'] * 1e3; rho = b['density_kg_m3']; per_in = b.get('period_days')
      mm = 4 / 3 * math.pi * rm ** 3 * rho
      per = kepler_period_days(a_m, G * (pp['mass_kg'] + mm))
      out['moons'][mid] = dict(parent=pid, orbit_km=a_m / 1e3, radius_km=rm / 1e3, period_days=per, period_listed=per_in,
                               hill_share=a_m / 1e3 / pp['hill_km'], roche_km=2.44 * pp['radius_km'] * (pp['density'] / rho) ** (1 / 3),
                               parent_listed=(B.get(mid) or {}).get('parent', pid if mid in ('great_moon', 'small_moon') else None))
  bl = S['belt']; g = P[bl['perturber']]
  res = {'%d:%d' % (p_, q_): resonance_au(g['a_au'], p_, q_) for p_, q_ in bl['gaps']}
  outer = resonance_au(g['a_au'], *bl['outer'])
  rng = np.random.default_rng(bl['seed']); n = bl['count']
  a = rng.uniform(bl['inner_au'], max(outer, bl['inner_au']), n * 2 if outer > bl['inner_au'] else 0)   # no room: empty belt
  keep = np.ones(a.size, bool)
  for r in res.values(): keep &= np.abs(a - r) > bl['gap_half_width_au'] * (r / 2.5) ** 1.5   # resonances widen outward
  a = a[keep][:n]
  e = rng.uniform(0, bl['e_max'], a.size) ** 1.5 * bl['e_max'] ** -0.5
  inc = np.abs(rng.normal(0, bl['incl_max_deg'] / 2.5, a.size)).clip(0, bl['incl_max_deg'])
  out['belt'] = dict(inner_au=bl['inner_au'], outer_au=outer, resonances_au=res, count=int(a.size),
                     min_perihelion_au=float((a * (1 - e)).min()) if a.size else 0.0, max_aphelion_au=float((a * (1 + e)).max()) if a.size else 0.0,
                     a=a.tolist(), e=e.tolist(), incl_deg=inc.tolist(), lon_deg=rng.uniform(0, 360, a.size).tolist(),
                     peri_deg=rng.uniform(0, 360, a.size).tolist())
  for pid in order:
    pp = P[pid]
    pp['chaotic_au'] = chaotic_au(pp['a_au'], pp['mass_kg'] / Ms)
    if pid != 'veyra':
      r = pp['a_au']; D = abs(r - P['veyra']['a_au']); Rau = pp['radius_km'] * 1e3 / AU
      pp['mag_opposition'] = M_SUN_1AU - 2.5 * math.log10(pp['albedo'] * Rau * Rau / (r * r * D * D) * (L / L_SUN))
      pp['diameter_arcsec_opposition'] = 2 * math.degrees(math.atan(Rau / D)) * 3600
  return out

def position_au(el, day, mu_days):
  """x, y (au) on 'day' for elements a, e, lon0 (mean longitude at day 0), peri (longitude of perihelion)."""
  a, e = el['a_au'], el['e']; n = 360.0 / el['period_days']
  M = math.radians((el['lon0_deg'] - el['peri_deg'] + n * day) % 360)
  E = M
  for _ in range(30): E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
  nu = 2 * math.atan2(math.sqrt(1 + e) * math.sin(E / 2), math.sqrt(1 - e) * math.cos(E / 2))
  r = a * (1 - e * math.cos(E)); th = nu + math.radians(el['peri_deg'])
  return r * math.cos(th), r * math.sin(th)

COL = {'veyra': (90, 150, 255), 'ember_sister': (215, 110, 70), 'giant_warm': (225, 190, 140), 'giant_ringed': (235, 215, 160), 'giant_ice': (140, 200, 230)}
def draw_map(out, size, span_au, day, path, belt=True):
  from PIL import Image, ImageDraw
  im = Image.new('RGB', (size, size), (6, 8, 14)); d = ImageDraw.Draw(im); c = size / 2; k = (size / 2 - 20) / span_au
  P = out['planets']
  def px(x, y): return c + x * k, c - y * k
  if belt:
    B = out['belt']
    for a, e, lon, peri in zip(B['a'], B['e'], B['lon_deg'], B['peri_deg']):
      x, y = position_au(dict(a_au=a, e=e, lon0_deg=lon, peri_deg=peri, period_days=360 * a ** 1.5), day, None)
      X, Y = px(x, y); w = 1 if span_au > 8 else size // 1024; d.rectangle((X, Y, X + w, Y + w), fill=(165, 155, 138))
  for pid, el in P.items():
    if el['a_au'] * (1 - el['e']) > span_au: continue
    pts = [px(*position_au(dict(el, lon0_deg=el['peri_deg'] + t), 0, None)) for t in range(0, 361, 2)]   # path: sweep M
    d.line(pts, fill=tuple(int(v * 0.45) for v in COL[pid]), width=max(1, size // 1024))
    X, Y = px(*position_au(el, day, None)); r = max(4, size // 170) * (1.6 if el['radius_km'] > 20000 else 1)
    d.ellipse((X - r, Y - r, X + r, Y + r), fill=COL[pid])
  rs = max(6, size // 110); d.ellipse((c - rs, c - rs, c + rs, c + rs), fill=(255, 236, 190))
  im.save(path)

if __name__ == '__main__':
  od = sys.argv[1] if len(sys.argv) > 1 else '/tmp/system'
  os.makedirs(od, exist_ok=True)
  S = load('system.json'); out = derive(S)
  m = S['map']
  draw_map(out, m['size'], m['inner_au'], m['day'], os.path.join(od, 'map_inner.png'))
  draw_map(out, m['size'], m['outer_au'], m['day'], os.path.join(od, 'map_outer.png'), belt=True)
  slim = dict(out, belt={k: v for k, v in out['belt'].items() if k not in ('a', 'e', 'incl_deg', 'lon_deg', 'peri_deg')})
  json.dump(slim, open(os.path.join(od, 'system_out.json'), 'w'), indent=1)
  s = out['sun']; print('SUN L %.3f Lsun  R %.0f km  T_eff %.0f K  snow %.2f au  HZ %.2f-%.2f au' % (s['L_sun'], s['radius_km'], s['T_eff_K'], s['snow_line_au'], *s['hz_au']))
  for k, p in out['planets'].items():
    print('%-13s a %.3f au  P %.1f d  S_eff %.3f  T_eq %.0f K  hill %.3g km  mag %s' % (k, p['a_au'], p['period_days'], p['S_eff'], p['T_eq_K'], p['hill_km'], '%.1f' % p['mag_opposition'] if 'mag_opposition' in p else '-'))
  for n in out['neighbours']: print('  %s-%s  %.1f mutual Hill radii, gap %.2f au' % (n['inner'], n['outer'], n['delta'], n['min_gap_au']))
  for k, q in out['moons'].items(): print('  moon %-22s %s  P %.2f d (listed %s)  hill %.2f  roche %.0f km' % (k, q['parent'], q['period_days'], q['period_listed'], q['hill_share'], q['roche_km']))
  print('belt %.2f-%.2f au, gaps' % (out['belt']['inner_au'], out['belt']['outer_au']), {k: round(v, 3) for k, v in out['belt']['resonances_au'].items()})
  print('SYSTEM_DONE', od)
