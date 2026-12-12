# Highward rules that need no Blender (imported by physics.py inside fit_vehicle, by cross_check.py and by the tests).
#   real limits   - every engineering coefficient a spec claims must lie inside what real hardware reaches; an
#                   out-of-range number is an unbacked claim (a 0.95-efficient rotor, a 900 Wh/kg battery), not a design
#   altitude      - anything that flies or floats is judged at Highward's height (2,000 m) or higher: lower air is
#                   denser and flatters lift, hover power and stall speed
#   lift mineral  - the one invented thing. Lift = ISA air density x vacuum-cell volume, nothing else: cells cannot
#                   fill more of an envelope than its frames leave, and every lifted mass needs its cell volume
#   weighed       - what a spec counts for performance (battery energy) must also be weighed
import math

G0 = 9.80665
HIGHWARD_ALT_M = 2000.0   # the city's height (README: 2 km above the clouds); every flying/floating check uses >= this

def isa_rho(h):
  """ISA troposphere density (kg/m3) at height h (m), ICAO Doc 7488: T = 288.15 - 0.0065 h, p = p0 (T/T0)^(g/RL)"""
  T = 288.15 - 0.0065 * h; p = 101325.0 * (T / 288.15) ** (G0 / (287.053 * 0.0065)); return p / (287.053 * T)

def vacuum_lift_kg(rho, volume_m3, cell_share):
  """lift-mineral lift: air density x the volume the vacuum cells displace (the cell walls are the item's own mass)"""
  return rho * volume_m3 * cell_share

# key: (lowest, highest, why). Only keys a spec sets are judged (physics.py's defaults lie inside these).
REAL_LIMITS = {
  'cell_share': (0.0, 0.95, 'vacuum cells fill at most 95 % of an envelope: frames, walkways and fan ducts take the rest'),
  'keel_r_share': (0.0, 1.0, 'a keel cannot be wider than the deck it carries'),
  'figure_of_merit': (0.0, 0.80, 'the best real rotors and ducted fans reach a figure of merit of about 0.8'),
  'duct_gain': (1.0, 1.41, 'an ideal duct with no wake contraction saves at most sqrt(2) of the open-rotor hover power'),
  'wh_per_kg': (0.0, 500.0, 'the best lithium cells shipping today hold about 500 Wh/kg'),
  'cl_max': (0.0, 1.5, 'flex-wing hang gliders reach a maximum lift coefficient of about 1.0-1.4'),
  'oswald': (0.0, 1.0, 'span efficiency cannot exceed 1 (elliptic lift)'),
  'cd0': (0.025, float('inf'), 'a flex wing with a prone pilot, harness and control bar has a zero-lift drag of 0.03-0.05'),
  'gsm': (35.0, 300.0, 'paper is 35-300 g/m2 (heavier is card)'),
  'crowd_kpa': (5.0, float('inf'), 'a public footbridge is designed for a 5 kPa crowd (EN 1991-1-1 C5, Setra)'),
}

def limit_issues(F):
  out = []
  for k, (a, b, why) in REAL_LIMITS.items():
    if k in F and not (a < F[k] <= b if a == 0.0 else a <= F[k] <= b):
      out.append('%s %s outside real limits (%s-%s): %s' % (k, F[k], a, b if b != float('inf') else 'up', why))
  return out

# where each form reads the height it is judged at (physics.py), and its default
FLIES = {'lifthull': ('engine', 2000), 'skytram': ('engine', 2000), 'skyplaza': ('fit', 2000), 'skyskiff': ('fit', 2000), 'hangglider': ('fit', 2000)}

def altitude_m(F, E):
  src, dflt = FLIES.get(F.get('form'), (None, None))
  if src == 'engine': return (E or {}).get('lift', {}).get('altitude_m', dflt)
  if src == 'fit': return F.get('altitude_m', dflt)
  return None

def altitude_issues(F, E):
  h = altitude_m(F, E)
  if h is not None and h < HIGHWARD_ALT_M:
    return ['judged at %.0f m, below Highward (%.0f m): denser air flatters lift, hover and stall' % (h, HIGHWARD_ALT_M)]
  return []

def weighed_issues(F):
  out = []
  if 'battery_kg' in F:
    w = sum(x['kg'] for x in F.get('extra_kg', []) if 'battery' in x.get('what', '').lower())
    if abs(w - F['battery_kg']) > 0.5: out.append('battery %.0f kg counted for endurance but %.0f kg weighed (extra_kg)' % (F['battery_kg'], w))
  return out

def spec_issues(F, E):
  """every Blender-free rule on one spec's fit/engine blocks"""
  return limit_issues(F) + altitude_issues(F, E) + weighed_issues(F)
