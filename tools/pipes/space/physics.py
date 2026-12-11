# Space physics shared by the space pipeline (plain Python). Laws and sources:
#   Kepler's third law  a^3 = G M T^2 / 4 pi^2 (orbit radius from period); angular size 2 atan(R / a).
#   Surface gravity g = G M / R^2, M = 4/3 pi R^3 rho.
#   Simple-to-complex crater transition scales as 1/g (Pike 1980; Moon ~15-20 km at g 1.62, Mars ~7 km at 3.7):
#     D_t = 18 km x 1.62 / g.
#   Crater shape (Pike 1977, lunar fresh craters; D, d, h in km):  simple: depth d = 0.196 D^1.010, rim h = 0.036 D^1.014;
#     complex: d = 1.044 D^0.301, h = 0.236 D^0.399. Depths scale with gravity through D/D_t (we keep the ratio at D_t).
#   Ejecta thickness falls off as (r / R)^-3 beyond the rim (McGetchin et al. 1973).
#   Crater size-frequency: cumulative N(>D) ~ D^-2 for D below ~60 km on saturated lunar highlands (Neukum 2001 slope
#     about -2 in this range), steeper (~ -3) for big craters.
#   Rocket: Tsiolkovsky dv = Isp g0 ln(m0 / m1); thrust F = mdot v_e + (p_e - p_a) A_e.
import math, json, os
G = 6.674e-11; G0 = 9.80665
HERE = os.path.dirname(os.path.abspath(__file__))
def bodies(): return json.load(open(os.path.join(HERE, 'bodies.json')))
def orbit_radius_km(period_days, M):
  T = period_days * 86400.0; return (G * M * T * T / (4 * math.pi ** 2)) ** (1 / 3) / 1000.0
def body_radius_km(ang_deg, a_km): return a_km * math.tan(math.radians(ang_deg) / 2)
def gravity(R_km, rho): R = R_km * 1000.0; return G * (4 / 3 * math.pi * R ** 3 * rho) / R ** 2
def transition_km(g): return 18.0 * 1.62 / g
def crater_shape(D, Dt):
  """depth below rim, rim height (km) and kind for a fresh crater of diameter D (km) on a body with transition Dt."""
  s = 18.0 / Dt   # lunar-equivalent diameter keeps d/D continuous across bodies
  De = D * s
  if De < 18.0: return 0.196 * De ** 1.010 / s, 0.036 * De ** 1.014 / s, 'simple'
  return 1.044 * De ** 0.301 / s, 0.236 * De ** 0.399 / s, 'complex'
ENGINE = {   # the engines' own numbers (agole veyra-engines-1128 engines/tide.bodies via engines/orbits.bodies, 11 Dec):
             # one world, so the moons' sizes, masses and orbits are the tide and orbits engines' values
  'great moon': {'diameter_km': 4272.35, 'a_km': 394819.0, 'density': 3340, 'sidereal_days': 28.542},
  'small moon': {'diameter_km': 523.83, 'a_km': 142920.0, 'density': 2000, 'sidereal_days': 6.288}}
def _engine_moons():
  p = os.environ.get('VEYRA_ENGINES')   # path to agole tools/veyra: read live values when available
  if not p: return ENGINE
  try:
    import sys; sys.path.insert(0, p); from engines import orbits as O
    _, B = O.bodies(); return {k: {'diameter_km': b['diameter_km'], 'a_km': b['a'] / 1000, 'density': b['density'], 'sidereal_days': b['sidereal_days']} for k, b in B.items() if 'diameter_km' in b}
  except Exception: return ENGINE
def moon_params(name):
  b = bodies(); s = b['bodies'][name]
  if s.get('clock_moon'):
    e = _engine_moons()[s['clock_moon']]; R = e['diameter_km'] / 2; a = e['a_km']; rho = e['density']; per = e['sidereal_days']
  else:   # bodies of other worlds (giants' moons, asteroids): their own radius / density / orbit in bodies.json
    R = s['radius_km']; a = s.get('orbit_km', 0.0); rho = s['density_kg_m3']; per = s.get('period_days', 0.0)
  g = gravity(R, rho)
  return dict(s, name=name, orbit_km=a, radius_km=R, g=g, density_kg_m3=rho, period_days=per, transition_km=transition_km(g))
def rocket_dv(isp, m0, m1): return isp * G0 * math.log(m0 / m1)
if __name__ == '__main__':
  for n in bodies()['bodies']:
    p = moon_params(n); print(n, 'orbit %.0f km  radius %.0f km  g %.2f  D_t %.1f km' % (p['orbit_km'], p['radius_km'], p['g'], p['transition_km']))
