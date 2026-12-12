# One material table for the minds pipeline, read from the engines' own data (vendored copies in engine_data/, see
# SOURCE.txt): open_invention.json (the World Clock's stuff, with what people made from it) first, then the engines'
# matter.json, then engine_data/extra.json for values neither carries yet (each with a source). Returns plain SI.
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'engine_data')
_OI = json.load(open(os.path.join(D, 'open_invention.json')))
OI = dict(_OI['materials'], **_OI['made'])
MATTER = json.load(open(os.path.join(D, 'matter.json')))['substances']
EXTRA = json.load(open(os.path.join(D, 'extra.json')))['materials']
PLANET = json.load(open(os.path.join(D, 'veyra_planet.json')))['veyra']
G_NEWTON = 6.6743e-11
R_VEYRA = PLANET['radius_km'] * 1e3
FIRE_SETUPS = {k: v for k, v in _OI.get('fire_setups', {}).items() if k != 'about'}   # Rehder 2000, engine's table
G_VEYRA = G_NEWTON * 4 / 3 * 3.141592653589793 * R_VEYRA ** 3 * PLANET['mean_density'] / R_VEYRA ** 2   # 9.71 m/s2
ALIAS = {'glass': 'soda_lime_glass', 'sand': 'quartz_sand', 'salt': 'salt', 'beeswax': 'paraffin_wax'}


def _v(x):
  return x.get('value') if isinstance(x, dict) else x


def _matter(name):
  for n in (name, ALIAS.get(name)):
    if n and n in MATTER: return MATTER[n]
  low = name.lower()
  for v in MATTER.values():
    if low in [s.lower() for s in v.get('names', [])]: return v
  return {}


def get(name):
  """Material record: kind, density (kg/m3), E (Pa), strength (Pa, tensile or yield), shear (Pa), sigma (S/m),
  n (refractive index), potential_V (electrode, vs hydrogen), f0_rgb (metals), known (False if nobody has it)."""
  oi = OI.get(name, {}); mt = _matter(name); ex = EXTRA.get(name, {})
  def pick(*keys, scale=1.0):
    for src in (oi, mt, ex):
      for k in keys:
        if k in src and _v(src[k]) is not None: return float(_v(src[k])) * (1e6 if k.endswith('_MPa') else 1.0) * scale
    return None
  r = dict(name=name, known=bool(oi or mt or ex), kind=oi.get('kind') or ex.get('kind') or mt.get('phase'),
           density=pick('density'), E=pick('youngs_modulus'), sigma=pick('electrical_conductivity'),
           n=pick('refractive_index'), potential_V=pick('potential_V'), melts_C=pick('melts_C'),
           k=pick('k', 'thermal_conductivity'))
  st = pick('tensile_MPa'); y = pick('yield_strength'); r['strength'] = min(x for x in (st, y) if x) if (st or y) else None
  r['shear'] = pick('shear_Pa') or (0.6 * r['strength'] if r['strength'] else None)
  f0 = mt.get('f0_rgb') or ex.get('f0_rgb'); r['f0_rgb'] = _v(f0) if f0 else None
  if mt.get('melting_point') and not r['melts_C']:
    mp = _v(mt['melting_point']); r['melts_C'] = mp - 273.15 if mp else None   # matter.json is in kelvin
  r['conducts'] = bool(oi.get('conducts')) or (r['sigma'] or 0) > 1e3
  r['metal'] = r['kind'] == 'metal' or r['conducts'] and (r['sigma'] or 0) > 1e5
  r['binds'] = bool(oi.get('binds') or oi.get('seals'))
  r['fuel_MJ'] = pick('fuel_MJ')
  r['heatproof'] = oi.get('heatproof')   # True: stands a fire against it; False: burns, melts or cracks; None: not known
  r['hollow'] = bool(oi.get('hollow'))   # grows as a tube (bone, reed): a tube of it is the grown thing, so it is only as big as one grows
  r['grown_max_d_m'] = pick('grown_max_d_m'); r['grown_max_bore'] = pick('grown_max_bore')
  r['rectifies'] = bool(ex.get('rectifies') or oi.get('rectifies'))   # a point contact on it passes current one way
  r['poisson'] = pick('poisson')   # elastic waves in rock need it (P, S and surface wave speeds)
  r['diode'] = ex.get('diode')   # its point contact as a circuit part: Shockley Is, n, reverse leakage, burn-out current
  return r
