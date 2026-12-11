# The laws of Veyra (25 November 2026): the fixed base every other engine stands on. Veyra's physics and chemistry
# are our world's: real constants, real substances (tools/veyra/data/matter.json, every number with its source) and
# the behaviours that follow from them, written as plain functions. Plain Python with no Blender, so the tests, the
# game server and any engine can use it; numpy is used only where a field of many points is asked for.
#
# What the other engines read from here:
#   air.py   : air_density(), pressure_at(), isa(), speed_of_sound(), dew_point(), humidity_ratio(), drag/terminal
#              velocity for what the wind carries (dust, leaves, spray), and the AirField contract (velocity(points, t)).
#   water.py : substance('water' | 'seawater'), wave_dispersion() (deep, shallow and capillary waves), phase speed and
#              group speed, buoyancy() and float_depth() for floating things, absorption_rgb for the colour of depth,
#              fresnel() and refract() for the surface, evaporation_rate() for wet sand drying and salt pans.
#   fire.py  : combustion() (oxygen used, heat, CO2 and H2O made), flame_light() (soot glow by Planck's law plus blue
#              chemiluminescence), blackbody_rgb() for embers and hot metal, ignition and flash points in the data.
#   sky.py   : isa() for the air column, dew_point() and frost_point() for where clouds form (the lifting condensation
#              level, lcl_height()), rayleigh_rgb() for why the sky is blue, rainbow_angle() from water's dispersion,
#              terminal_velocity() for rain and hail, and the snow habit table (snow_habit()).
#   people / creatures / fabric: buoyancy and drag (swimming, falling), heat_balance() (a body cooling in wind and
#              sun), evaporation for sweat and wet cloth drying.
#   later materials / buildings / machines / electrics: every substance's density, strength, conductivity and
#              permeability; resistance(), joule_heating(), wire_temperature(), coil and magnet fields, oxidation().
# Chemistry (combustion, corrosion, dissolving, pH) lives in engines/chemistry.py; the same names are reachable from
# here too (physics.combustion and so on), so engines may use either.
#
# How to use (units are SI throughout: metres, kilograms, seconds, kelvin, pascals; K() and C() convert Celsius):
#   import sys; sys.path.insert(0, 'tools/veyra'); from engines import physics as P
#   P.boiling_point_at_altitude(3000)            # 363.1 K: water boils at about 90 C on a 3000 m mountain
#   P.phase_of_water(P.K(-30), 10)               # 'gas': at 10 Pa ice sublimes (freeze-drying)
#   P.submerged_fraction('ice')                  # 0.918: the tip of the iceberg
#   P.float_depth(916.7, 0.03, [('olive_oil', 0.02), ('water', 0.1)])   # how deep a cube rides in layered liquids
#   P.terminal_velocity(80, 0.7, cd=0.6)         # 55.7 m/s, a skydiver; raindrop_terminal(0.002) is 6.5 m/s
#   P.drop(1.0, 0.0027, 0.04)                    # a table-tennis ball falling 1 m: list of (t, height, speed)
#   P.melt_ice_in_water(0.0143, 0.25)            # an ice cube in a glass, second by second
#   P.dew_point(P.K(25), 0.6); P.frost_kind(P.K(-5), P.K(0), 0.9)   # when glass mists, when frost forms
#   P.mist_content(0.3)                          # how white steam is where 30% of the air came from the pot
#   P.snow_habit(P.K(-15), 0.2)                  # 'stellar dendrites'
#   P.refractive_index('crown_glass', 450); P.fresnel(1.0, 1.0, 1.33); P.blackbody_rgb(1850)
#   P.wind_at([(0, 0, 1.0)])                     # the shared wind (engines/air.py when present)
#   P.bar_magnet_field(points); P.compass_heading(B)
# Every substance (P.substance('cork'), P.prop('iron', 'density')) comes from data/matter.json with its source; add
# a substance there, not here. Chemistry (combustion, rusting, dissolving, pH colours) is engines/chemistry.py and is
# also reachable as P.combustion(...) and so on. tests/server/test_veyra_physics.py checks every public function.
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'matter.json')   # vendored: engine_data/matter.json
_M = None


def matter():
  global _M
  if _M is None: _M = json.load(open(DATA))
  return _M


def const(name):
  return matter()['constants'][name]['value']


def substance(name):
  """A substance by its id or one of its names ('glass', 'mild steel', 'alcohol')."""
  S = matter()['substances']
  if name in S: return S[name]
  low = name.lower()
  for k, v in S.items():
    if low in [n.lower() for n in v.get('names', [])]: return v
  raise KeyError(name)


def prop(name, key, default=None):
  return substance(name).get(key, default)


g0 = 9.80665                 # m/s2, CGPM 1901 (also in matter.json)
C_LIGHT = 299792458.0        # m/s, SI 2019
R_GAS = 8.314462618          # J/(mol K), CODATA 2018
SIGMA = 5.670374419e-8       # W/(m2 K4), CODATA 2018
MU0 = 1.25663706212e-6       # N/A2, CODATA 2018
EPS0 = 8.8541878128e-12      # F/m, CODATA 2018
K_COULOMB = 1 / (4 * math.pi * EPS0)
K_B = 1.380649e-23; H_PLANCK = 6.62607015e-34
T_ZERO = 273.15
P_ATM = 101325.0


def C(k): return k - T_ZERO
def K(c): return c + T_ZERO


# ---------------------------------------------------------------- the atmosphere (ISO 2533 standard atmosphere)
_ISA_LAYERS = [(0, 288.15, -0.0065), (11000, 216.65, 0.0), (20000, 216.65, 0.001), (32000, 228.65, 0.0028), (47000, 270.65, 0.0), (51000, 270.65, -0.0028), (71000, 214.65, -0.002)]


def isa(h):
  """Temperature (K), pressure (Pa) and density (kg/m3) of the standard atmosphere at geopotential height h (m), to
  84 km. Each layer has a fixed lapse rate; in a layer with lapse L the pressure follows p = pb (T/Tb)^(-g M / R L),
  in an isothermal layer p = pb exp(-g M (h - hb) / R T)."""
  gMR = g0 * 0.0289644 / R_GAS
  p = P_ATM
  for i, (hb, Tb, L) in enumerate(_ISA_LAYERS):
    top = _ISA_LAYERS[i + 1][0] if i + 1 < len(_ISA_LAYERS) else 84852
    dh = min(h, top) - hb
    T = Tb + L * dh
    p = p * ((T / Tb) ** (-gMR / L) if L else math.exp(-gMR * dh / Tb))
    if h <= top: break
  return {'T': T, 'p': p, 'rho': p / (287.05287 * T)}


def pressure_at(h, T_ground=None):
  """Air pressure at height h (m). With a ground temperature other than 15 C the column is shifted, as the
  hypsometric equation does for a warm or cold day."""
  if T_ground is None: return isa(h)['p']
  T_mean = T_ground - 0.0065 * h / 2
  return P_ATM * math.exp(-g0 * 0.0289644 * h / (R_GAS * T_mean))


def sat_vapour_pressure(T, over='water'):
  """Saturation vapour pressure (Pa) at T (K): IAPWS-IF97 over liquid water (273.15 to 647 K), IAPWS 2011 over ice
  below the triple point; below 273.15 K over water the supercooled value comes from the Magnus formula."""
  if over == 'ice' or (over == 'auto' and T < 273.16):
    return sublimation_pressure(T)
  if T < 273.15:
    t = C(T); return 611.2 * math.exp(17.62 * t / (243.12 + t))
  return water_psat(T)


def air_density(T=288.15, p=P_ATM, rh=0.0):
  """Moist air density (kg/m3): dry part p_d / (R_d T) plus vapour part p_v / (R_v T). Humid air is lighter."""
  pv = rh * sat_vapour_pressure(T) if rh else 0.0
  return (p - pv) / (287.05287 * T) + pv / (461.523 * T)


def air_viscosity(T):
  """Dynamic viscosity of air (Pa s) by Sutherland's law (mu0 1.716e-5 at 273.15 K, S = 110.4 K; White, Viscous
  Fluid Flow)."""
  return 1.716e-5 * (T / 273.15) ** 1.5 * (273.15 + 110.4) / (T + 110.4)


def speed_of_sound(medium='air', T=None, rh=0.0):
  """Speed of sound (m/s). In a gas c = sqrt(gamma R T / M), so it depends on temperature, not on pressure; in
  liquids and solids it is the measured value from matter.json."""
  if medium == 'air':
    T = 293.15 if T is None else T
    c = math.sqrt(1.4 * R_GAS * T / 0.0289644)
    return c * (1 + 0.0016 * rh)   # moist air is a touch faster (lighter molecules), about 0.16% at saturation
  if medium in ('steam', 'water vapour'):
    T = 373.15 if T is None else T; return math.sqrt(1.33 * R_GAS * T / 0.0180153)
  if medium == 'water' and T is not None:
    t = C(T)   # Marczak 1997 fit for pure water, 0 to 95 C
    return 1402.385 + 5.038813 * t - 5.799136e-2 * t ** 2 + 3.287156e-4 * t ** 3 - 1.398845e-6 * t ** 4 + 2.787860e-9 * t ** 5
  return substance(medium)['speed_of_sound']


def dew_point(T, rh):
  """Dew point (K) of air at T (K) and relative humidity rh (0-1), Magnus formula (Sonntag 1990): a glass colder than
  this mists over."""
  t = C(T); gm = math.log(max(rh, 1e-6)) + 17.62 * t / (243.12 + t)
  return K(243.12 * gm / (17.62 - gm))


def frost_point(T, rh):
  """Frost point (K): below freezing, vapour deposits straight to ice (frost) when a surface is colder than this."""
  t = C(T); pv = rh * sat_vapour_pressure(T)
  gm = math.log(pv / 611.2)
  return K(272.62 * gm / (22.46 - gm))


def humidity_ratio(p_v, p=P_ATM):
  """kg of water vapour per kg of dry air: 0.622 p_v / (p - p_v)."""
  return 0.62198 * p_v / (p - p_v)


def lcl_height(T, Td):
  """Cloud base (m) for air rising from the ground: the lifting condensation level, about 125 m per kelvin of spread
  between temperature and dew point (Espy's rule; sky.py reads this)."""
  return 125.0 * (T - Td)


# ---------------------------------------------------------------- water's phases (IAPWS)
_N = [None, 0.11670521452767e4, -0.72421316703206e6, -0.17073846940092e2, 0.12020824702470e5, -0.32325550322333e7,
      0.14915108613530e2, -0.48232657361591e4, 0.40511340542057e6, -0.23855557567849, 0.65017534844798e3]
T_TRIPLE, P_TRIPLE = 273.16, 611.657
T_CRIT, P_CRIT = 647.096, 22.064e6


def water_psat(T):
  """Saturation (boiling) pressure of water (Pa) at T (K), IAPWS-IF97 region 4, 273.15 to 647.096 K."""
  n = _N; th = T + n[9] / (T - n[10])
  A = th * th + n[1] * th + n[2]; B = n[3] * th * th + n[4] * th + n[5]; Cc = n[6] * th * th + n[7] * th + n[8]
  return (2 * Cc / (-B + math.sqrt(B * B - 4 * A * Cc))) ** 4 * 1e6


def water_tsat(p):
  """Boiling temperature of water (K) at pressure p (Pa), IAPWS-IF97 region 4 (611.213 Pa to 22.064 MPa)."""
  n = _N; be = (p / 1e6) ** 0.25
  E = be * be + n[3] * be + n[6]; F = n[1] * be * be + n[4] * be + n[7]; G = n[2] * be * be + n[5] * be + n[8]
  D = 2 * G / (-F - math.sqrt(F * F - 4 * E * G))
  return (n[10] + D - math.sqrt((n[10] + D) ** 2 - 4 * (n[9] + n[10] * D))) / 2


def sublimation_pressure(T):
  """Vapour pressure over ice (Pa), IAPWS 2011, 50 to 273.16 K: frost forms and ice cubes in a freezer shrink by it."""
  th = T / T_TRIPLE
  s = -0.212144006e2 * th ** 0.333333333e-2 + 0.273203819e2 * th ** 0.120666667e1 - 0.610598130e1 * th ** 0.170333333e1
  return P_TRIPLE * math.exp(s / th)


def melting_pressure(T):
  """Pressure (Pa) at which ice Ih melts at T (K), IAPWS 2011, 251.165 to 273.16 K: squeezing ice lowers its melting
  point, by about 0.0074 K per atmosphere."""
  th = T / T_TRIPLE
  return P_TRIPLE * (1 + 0.119539337e7 * (1 - th ** 3.0) + 0.808183159e5 * (1 - th ** 25.75) + 0.333826860e4 * (1 - th ** 103.75))


def melting_point(p=P_ATM):
  """Melting temperature of ice Ih (K) at pressure p (Pa), by bisection on the IAPWS melting curve."""
  if p <= P_TRIPLE: return T_TRIPLE
  lo, hi = 251.165, T_TRIPLE
  for _ in range(60):
    mid = (lo + hi) / 2
    if melting_pressure(mid) > p: lo = mid
    else: hi = mid
  return (lo + hi) / 2


def boiling_point(p=P_ATM, name='water'):
  """Boiling temperature (K) of a liquid at pressure p (Pa). Water uses IAPWS-IF97; others use their Antoine
  coefficients if known, else Clausius-Clapeyron from the normal boiling point and latent heat."""
  if name == 'water':
    if p < P_TRIPLE: return None   # below the triple point water does not boil, ice sublimes
    return water_tsat(min(p, P_CRIT))
  s = substance(name)
  if 'antoine_mmHg_C' in s:
    A, B, Cc = s['antoine_mmHg_C']; return K(B / (A - math.log10(p / 133.322)) - Cc)
  L, M, Tb = s['latent_vaporisation'], s['molar_mass'], s['boiling_point']
  return 1 / (1 / Tb - R_GAS * math.log(p / P_ATM) / (L * M))


def boiling_point_at_altitude(h, name='water'):
  """Boiling temperature (K) at height h (m) in the standard atmosphere: 100 C at sea level, about 90 C at 3000 m,
  about 70 C on the highest mountains, which is why food takes longer to cook up there."""
  return boiling_point(isa(h)['p'], name)


def phase_of_water(T, p=P_ATM):
  """'solid', 'liquid', 'gas' or 'supercritical' for water at T (K) and p (Pa), from the IAPWS triple point,
  saturation, sublimation and melting lines. Pressures above 209.9 MPa make high-pressure ices, not modelled here."""
  if T >= T_CRIT and p >= P_CRIT: return 'supercritical'
  if T >= T_CRIT: return 'gas'
  if T < T_TRIPLE:
    if p < sublimation_pressure(T): return 'gas'
    if T >= 251.165 and p > melting_pressure(T): return 'liquid'
    return 'solid'
  if p < water_psat(T): return 'gas'
  if p > P_CRIT: return 'liquid'
  return 'liquid'


def phase(name, T, p=P_ATM):
  """Phase of any substance in matter.json at T (K) and p (Pa). Water uses phase_of_water(); others a simple diagram:
  the melting point (taken as pressure-independent) and the boiling line by Clausius-Clapeyron or Antoine."""
  if name in ('water', 'ice', 'steam'): return phase_of_water(T, p)
  s = substance(name)
  if s.get('amorphous'):
    return 'solid' if T < s.get('transition_point', 800) else ('soft' if T < s.get('softening_point', 1000) else 'liquid')
  mp = s.get('melting_point'); bp = s.get('boiling_point')
  if mp and T < mp: return 'solid'
  if 'critical_point' in s and T >= s['critical_point'][0]: return 'gas'
  if bp:
    try:
      if T >= boiling_point(p, name): return 'gas'
    except (KeyError, ValueError, ZeroDivisionError): pass
  if s.get('ignition_point') and T >= s['ignition_point']: return 'burns'
  return 'liquid' if mp else s.get('phase', 'solid')


def water_density(T):
  """Density of liquid water (kg/m3) at T (K), 0 to 100 C (Kell 1975 fit): highest at 4 C, which is why lakes freeze
  from the top and the deep water stays at 4 C."""
  t = C(T)
  return (999.83952 + 16.945176 * t - 7.9870401e-3 * t ** 2 - 46.170461e-6 * t ** 3 + 105.56302e-9 * t ** 4 - 280.54253e-12 * t ** 5) / (1 + 16.879850e-3 * t)


def water_refractive_index(T, wl_nm=589.3):
  """Refractive index of liquid water at T (K): the Sellmeier value at 20 C shifted by temperature with a quadratic
  fitted to the IAPWS 1997 refractive-index release (dn/dT about -1e-4 per kelvin at 20 C, smaller near 0 C). Cold
  meltwater bends light a little more than the warm drink around it: the wavy 'schlieren' under a melting cube."""
  def f(t): return -1.2e-5 * t - 1.8e-6 * t * t
  return refractive_index('water', wl_nm) + f(C(T)) - f(20.0)


def water_viscosity(T):
  """Dynamic viscosity of liquid water (Pa s) at 101.325 kPa: the IAPWS 2008 values from the NIST WebBook
  (matter.json water_tables, 0 to 100 C every 10 K: 1.791 mPa s at 0 C, 1.0014 at 20 C, 0.2817 at boiling),
  interpolated in ln(mu) against 1/T, which is nearly straight for a liquid (Andrade). Outside 0 to 100 C the end
  segments are carried on: supercooled water and hot water under pressure, both rough. Within 0.5% of IAPWS between
  the rows (0.2% at 25 C)."""
  rows = matter()['water_tables']['rows']
  xs = [1.0 / K(r[0]) for r in rows]; ys = [math.log(r[4]) for r in rows]
  x = 1.0 / T
  i = 0
  while i < len(xs) - 2 and x < xs[i + 1]: i += 1
  f = (x - xs[i]) / (xs[i + 1] - xs[i])
  return math.exp(ys[i] + f * (ys[i + 1] - ys[i]))


def water_surface_tension(T):
  """Surface tension of water (N/m), IAPWS 2014: 75.6 mN/m at 0 C, 72.75 at 20 C, 58.9 at 100 C."""
  tau = 1 - T / T_CRIT
  return 0.2358 * tau ** 1.256 * (1 - 0.625 * tau)


def latent_vaporisation_water(T):
  """Latent heat of vaporisation of water (J/kg) at T (K): 2500.9 kJ/kg at 0 C, 2441.7 at 25 C (what sweat and a
  drying towel take), 2256.4 at 100 C, zero at the critical point. Between the IAPWS-95 table points
  (matter.json water_tables) Watson's form L = L_i ((Tc - T) / (Tc - T_i))^n is used with n chosen so the curve passes
  through both ends of the step; above 300 C, Watson's exponent 0.38 to the critical point. Within 0.2% to 150 C,
  0.5% to 300 C, and a few percent in the last 70 K before the critical point."""
  rows = matter()['water_tables']['latent_vaporisation']['rows']
  if T >= T_CRIT: return 0.0
  pts = [(K(t), L * 1e3) for t, L in rows]
  if T >= pts[-1][0]:
    return pts[-1][1] * ((T_CRIT - T) / (T_CRIT - pts[-1][0])) ** 0.38
  i = 0
  while i < len(pts) - 2 and T > pts[i + 1][0]: i += 1
  (T1, L1), (T2, L2) = pts[i], pts[i + 1]
  n = math.log(L1 / L2) / math.log((T_CRIT - T1) / (T_CRIT - T2))
  return L1 * ((T_CRIT - T) / (T_CRIT - T1)) ** n


# ---------------------------------------------------------------- mechanics: buoyancy, drag, falling, throwing
def buoyancy(volume, fluid='water', rho_fluid=None, g=g0):
  """Archimedes: the upward force (N) on a body of the given submerged volume (m3)."""
  return (rho_fluid or substance(fluid)['density']) * volume * g


def floats(obj, fluid='water'):
  """True if the object floats: its mean density is less than the fluid's."""
  ro = obj if isinstance(obj, (int, float)) else substance(obj)['density']
  rf = fluid if isinstance(fluid, (int, float)) else substance(fluid)['density']
  return ro < rf


def submerged_fraction(obj, fluid='water'):
  """Share of a floating body's volume below the surface: rho_body / rho_fluid (1.0 if it sinks). Ice in fresh water
  floats 91.8% under (the tip of the iceberg is 8%); in seawater about 89.5%."""
  ro = obj if isinstance(obj, (int, float)) else substance(obj)['density']
  rf = fluid if isinstance(fluid, (int, float)) else substance(fluid)['density']
  return min(1.0, ro / rf)


def float_depth(rho_body, height, layers):
  """Where an upright prism of uniform density and the given height settles in layered liquids (oil on water on
  syrup...). layers: [(name_or_density, thickness_m), ...] from the top down; the top of the first layer is at 0.
  Returns the depth of the body's bottom below the top surface (m), or None if it sinks through every layer. Each
  layer holds it up by its density times the length of the body inside it."""
  dens = [(l if isinstance(l, (int, float)) else substance(l)['density'], t) for l, t in layers]
  need = rho_body * height
  def lift(d):   # buoyant 'density-length' when the bottom is at depth d (the body's top is at d - height)
    top = d - height; tot = 0.0; z = 0.0
    for rho, t in dens:
      a, b = max(z, top, 0.0), min(z + t, d)
      if b > a: tot += rho * (b - a)
      z += t
    return tot
  total = sum(t for _, t in dens)
  if lift(total) < need: return None
  lo, hi = 0.0, total
  for _ in range(80):
    mid = (lo + hi) / 2
    if lift(mid) < need: lo = mid
    else: hi = mid
  return (lo + hi) / 2


def sphere_cd(re):
  """Drag coefficient of a smooth sphere by Reynolds number: Stokes below 0.1, Schiller-Naumann to 1000, Newton's
  0.44 to the drag crisis near 2e5, then about 0.1 (the dimples of a golf ball bring the crisis forward)."""
  if re < 1e-9: return 1e9
  if re < 0.1: return 24 / re
  if re < 1000: return 24 / re * (1 + 0.15 * re ** 0.687)
  if re < 2e5: return 0.44
  if re < 4e5: return 0.44 - (re - 2e5) / 2e5 * 0.34
  return 0.1


SHAPE_CD = {'sphere': 0.47, 'cube': 1.05, 'cube_edge': 0.8, 'cylinder_side': 1.0, 'flat_plate': 1.28, 'streamlined': 0.04,
            'person_upright': 1.0, 'skydiver_belly': 0.6, 'skydiver_head_down': 0.7, 'leaf': 1.5, 'raindrop': 0.5}
# Typical drag coefficients at high Reynolds number (Hoerner, Fluid-Dynamic Drag, 1965). The skydiver values with
# frontal areas of about 0.7 m2 (belly to earth) and 0.25 m2 (head down) give the measured 55 and about 85 m/s for
# 80 kg.


def drag(v, area, cd, rho=1.2041):
  """Drag force (N) at speed v (m/s): F = 1/2 rho v^2 Cd A, against the motion."""
  return 0.5 * rho * v * v * cd * area


def terminal_velocity(mass, area, cd=None, rho_fluid=1.2041, volume=0.0, diameter=None, mu=None, g=g0):
  """Terminal speed (m/s) where drag balances weight less buoyancy. With a diameter and no cd, it iterates the
  sphere's drag curve by Reynolds number (a raindrop, a hailstone, a grain of sand settling in water)."""
  w = (mass - rho_fluid * volume) * g
  if w <= 0: return 0.0
  if cd is not None: return math.sqrt(2 * w / (rho_fluid * cd * area))
  mu = mu or (1.825e-5 if rho_fluid < 10 else 1.0e-3)
  v = math.sqrt(2 * w / (rho_fluid * 0.44 * area))
  for _ in range(200):
    re = rho_fluid * v * diameter / mu
    vn = math.sqrt(2 * w / (rho_fluid * sphere_cd(re) * area))
    if abs(vn - v) < 1e-9: break
    v = 0.5 * (v + vn)
  return v


def raindrop_terminal(d):
  """Fall speed (m/s) of a raindrop of diameter d (m). Large drops flatten, so this follows the measured curve of
  Gunn and Kinzer (1949) in the fit of Atlas et al. (1973): v = 9.65 - 10.3 exp(-600 d)."""
  return max(0.0, 9.65 - 10.3 * math.exp(-600 * d))


def free_fall(h, g=g0):
  """Time (s) and impact speed (m/s) of a fall from height h (m) without air: t = sqrt(2h/g), v = g t."""
  t = math.sqrt(2 * h / g); return t, g * t


def trajectory(v0, angle_deg, mass=None, area=0.0, cd=0.47, rho=1.2041, h0=0.0, dt=0.002, wind=(0.0, 0.0), g=g0):
  """Flight of a thrown or fired body in 2D (x along the ground, z up), with quadratic drag relative to the wind if a
  mass and area are given. Returns the list of (t, x, z) until it lands at z = 0. RK4 steps."""
  a = math.radians(angle_deg); s = [0.0, h0, v0 * math.cos(a), v0 * math.sin(a)]
  k = 0.0 if not mass or not area else 0.5 * rho * cd * area / mass
  def f(s_):
    rx, rz = s_[2] - wind[0], s_[3] - wind[1]; sp = math.hypot(rx, rz)
    return [s_[2], s_[3], -k * sp * rx, -g - k * sp * rz]
  out = [(0.0, s[0], s[1])]; t = 0.0
  while s[1] >= 0 and t < 600:
    k1 = f(s); k2 = f([s[i] + dt / 2 * k1[i] for i in range(4)]); k3 = f([s[i] + dt / 2 * k2[i] for i in range(4)]); k4 = f([s[i] + dt * k3[i] for i in range(4)])
    s = [s[i] + dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(4)]; t += dt
    out.append((t, s[0], s[1]))
  return out


def pendulum_period(length, amplitude_deg=0.0, g=g0):
  """Period (s) of a simple pendulum: 2 pi sqrt(L/g), lengthened at larger swings by the series of the complete
  elliptic integral (1 + t^2/16 + 11 t^4/3072 + ...). A 1 m pendulum ticks about 2.006 s."""
  t = math.radians(amplitude_deg)
  return 2 * math.pi * math.sqrt(length / g) * (1 + t * t / 16 + 11 * t ** 4 / 3072 + 173 * t ** 6 / 737280)


def pendulum_swing(length, amplitude_deg, t_end, dt=0.0005, bob_mass=0.25, bob_radius=0.02, rho_air=1.2041, cd=0.47, g=g0):
  """The swing itself, angle (rad) over time: theta'' = -(g/L) sin(theta) minus air drag on the bob. RK4 steps.
  Returns a list of (t, theta)."""
  A = math.pi * bob_radius ** 2; k = 0.5 * rho_air * cd * A / bob_mass
  th, om, t = math.radians(amplitude_deg), 0.0, 0.0; out = [(0.0, th)]
  def f(th_, om_): return om_, -(g / length) * math.sin(th_) - k * length * om_ * abs(om_)
  while t < t_end:
    k1 = f(th, om); k2 = f(th + dt / 2 * k1[0], om + dt / 2 * k1[1]); k3 = f(th + dt / 2 * k2[0], om + dt / 2 * k2[1]); k4 = f(th + dt * k3[0], om + dt * k3[1])
    th += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]); om += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]); t += dt
    out.append((t, th))
  return out


def drop(height, mass, diameter, rho_air=1.2041, dt=0.0005, g=g0):
  """A ball dropped from rest: height (m) above the floor over time, with quadratic drag by the sphere's drag curve.
  Returns a list of (t, z, v) until it lands. A steel ball and a table-tennis ball part company within a metre."""
  A = math.pi * diameter ** 2 / 4; z, v, t = height, 0.0, 0.0; out = [(0.0, z, 0.0)]
  while z > 0:
    re = rho_air * abs(v) * diameter / 1.825e-5; cdv = sphere_cd(re) if re > 0 else 0.0
    a_ = -g + 0.5 * rho_air * cdv * A * v * v / mass
    v += a_ * dt; z += v * dt; t += dt; out.append((t, z, v))
  return out


def sink_settle(rho_body, d, fluid='water'):
  """How fast a small sphere sinks (m/s, negative) or rises (positive) in a still fluid: grains of sand, bubbles,
  droplets of oil. Uses the sphere drag curve."""
  rf = substance(fluid)['density']; mu = substance(fluid).get('viscosity', 1e-3)
  V = math.pi * d ** 3 / 6; A = math.pi * d * d / 4
  w = abs(rho_body - rf) * V * g0
  v = math.sqrt(2 * w / (rf * 0.44 * A))
  for _ in range(200):
    re = rf * v * d / mu; vn = math.sqrt(2 * w / (rf * sphere_cd(re) * A))
    if abs(vn - v) < 1e-10: break
    v = 0.5 * (v + vn)
  return v if rho_body < rf else -v


def bubble_rise(d, fluid='water'):
  """Rise speed (m/s) of an air or steam bubble of diameter d (m). Small bubbles are spheres (Stokes, with a clean
  surface faster); from about 2 mm they wobble and rise near 0.23 m/s whatever their size, larger caps follow
  0.71 sqrt(g d) (Clift, Grace and Weber, Bubbles, Drops and Particles, 1978)."""
  s = substance(fluid); rho = s['density']; mu = s.get('viscosity', 1e-3); sig = s.get('surface_tension', 0.072)
  if d < 1e-3: return g0 * d * d * rho / (18 * mu) * 1.5
  v_wobble = math.sqrt(2.14 * sig / (rho * d) + 0.505 * g0 * d)   # Mendelson 1967
  return min(v_wobble, max(0.23, 0.71 * math.sqrt(g0 * d))) if d < 0.02 else 0.71 * math.sqrt(g0 * d)


# ---------------------------------------------------------------- heat
def conduction(k, area, dT, thickness):
  """Heat flow (W) through a slab: Fourier's law, q = k A dT / L."""
  return k * area * dT / thickness


def radiation(T, T_env, area, emissivity=0.9):
  """Net radiant heat loss (W): sigma eps A (T^4 - T_env^4)."""
  return SIGMA * emissivity * area * (T ** 4 - T_env ** 4)


def h_natural(T_surface, T_fluid, length, fluid='air', orientation='vertical'):
  """Heat transfer coefficient (W/m2 K) of natural convection, Churchill and Chu (vertical) or the horizontal plate
  and sphere correlations (Incropera, Fundamentals of Heat and Mass Transfer, 7th ed.). Film properties of air are
  taken at the mean temperature; water uses its own values."""
  Tf = (T_surface + T_fluid) / 2; dT = abs(T_surface - T_fluid) + 1e-9
  if fluid == 'air':
    rho = air_density(Tf); mu = air_viscosity(Tf); k = 0.0241 * (Tf / 273.15) ** 0.81; cp = 1006; beta = 1 / Tf
  else:
    s = substance(fluid); rho = s['density']; mu = water_viscosity(Tf) if fluid == 'water' else s['viscosity']
    k = s['thermal_conductivity']; cp = s['specific_heat']
    beta = abs(water_density(Tf + 0.5) - water_density(Tf - 0.5)) / rho if fluid == 'water' and 274 < Tf < 372 else 2.1e-4
    beta = max(beta, 2e-5)   # near 4 C water's expansion vanishes; a little mixing always remains
  nu = mu / rho; alpha = k / (rho * cp); Pr = nu / alpha
  Ra = g0 * beta * dT * length ** 3 / (nu * alpha)
  if orientation == 'vertical':
    Nu = (0.825 + 0.387 * Ra ** (1 / 6) / (1 + (0.492 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
  elif orientation == 'sphere':
    Nu = 2 + 0.589 * Ra ** 0.25 / (1 + (0.469 / Pr) ** (9 / 16)) ** (4 / 9)
  elif orientation == 'cylinder':   # horizontal cylinder, Churchill and Chu 1975, any Ra
    Nu = (0.60 + 0.387 * Ra ** (1 / 6) / (1 + (0.559 / Pr) ** (9 / 16)) ** (8 / 27)) ** 2
  elif orientation == 'up':   # hot surface facing up, or cold facing down
    Nu = 0.54 * Ra ** 0.25 if Ra < 1e7 else 0.15 * Ra ** (1 / 3)
  else:
    Nu = 0.52 * Ra ** 0.2
  return Nu * k / length


def h_forced_air(v, length):
  """Heat transfer coefficient (W/m2 K) in wind of speed v over a surface of the given length (flat plate, laminar to
  turbulent, Incropera). A rule of thumb it agrees with: about 10 + 10 sqrt(v)."""
  nu = 1.516e-5; k = 0.0257; Pr = 0.71; Re = max(v, 1e-6) * length / nu
  Nu = 0.664 * Re ** 0.5 * Pr ** (1 / 3) if Re < 5e5 else (0.037 * Re ** 0.8 - 871) * Pr ** (1 / 3)
  return Nu * k / length


def cooling_curve(T0, T_env, mass, cp, area, h=10.0, emissivity=0.9, t_end=3600.0, dt=1.0):
  """Temperature over time (list of (t, T)) of a lumped body cooling (or warming) by convection and radiation:
  m cp dT/dt = -h A (T - Te) - sigma eps A (T^4 - Te^4). Newton's law is the convective part alone."""
  T = T0; t = 0.0; out = [(0.0, T0)]
  while t < t_end:
    q = h * area * (T - T_env) + radiation(T, T_env, area, emissivity)
    T -= q * dt / (mass * cp); t += dt; out.append((t, T))
  return out


def time_to_heat(mass, cp, dT, power):
  """Seconds to warm a mass by dT with the given power and no losses: m cp dT / P."""
  return mass * cp * dT / power


def melt_ice_in_water(ice_mass, water_mass, T_water=K(20), T_ice=K(-18), side=None, dt=1.0, t_end=3600.0, T_room=K(21), glass_area=0.03, stirred=False):
  """An ice cube melting in a glass of water, second by second, by real heat transfer. The ice warms to 0 C, then
  melts: the heat reaching its surface is h A (T_water - 0 C), with h from natural convection in water (cold
  meltwater sinks off the cube; stirring roughly triples it). The water loses that heat, gains a little from the room
  through the glass (and from the meltwater mixing in at 0 C), so it cools. The cube's area shrinks with its volume
  (A ~ V^(2/3)), and its edges round first because corners take heat from three sides.
  Returns a list of dicts: t, ice mass, water temperature, the side of an equal-volume cube and a 'roundness' 0..1
  (0 a sharp cube, 1 a smooth pebble)."""
  rho_i = 916.7; cp_i = 2050; cp_w = 4181.8; L = 333550.0
  s0 = side or (ice_mass / rho_i) ** (1 / 3)
  m_i = ice_mass; T_i = T_ice; m_w = water_mass; T_w = T_water; t = 0.0; out = []
  h_glass = 8.0   # room air to the glass and through it (natural convection on the outside dominates)
  while t <= t_end and m_i > 1e-6:
    s = (m_i / rho_i) ** (1 / 3); A = 6 * s * s * (0.92 if t > 0 else 1.0)
    h = h_natural(T_FREEZE, max(T_w, T_FREEZE + 0.05), s, 'water', 'vertical') * (3.0 if stirred else 1.0)
    h = max(h, 60.0)   # a floating cube also feels the water rising and falling along it; measured values are 60 to 300
    q = h * A * max(T_w - T_FREEZE, 0.0)
    if T_i < T_FREEZE:   # first the cube warms through (its centre lags; lumped here)
      T_i += q * dt / (m_i * cp_i); T_i = min(T_i, T_FREEZE)
    else:
      dm = min(m_i, q * dt / L); m_i -= dm
      T_w = (T_w * m_w + T_FREEZE * dm) / (m_w + dm); m_w += dm   # meltwater at 0 C mixes into the drink
    T_w -= q * dt / (m_w * cp_w)
    T_w += h_glass * glass_area * (T_room - T_w) * dt / (m_w * cp_w)
    out.append({'t': t, 'ice_mass': m_i, 'T_water': T_w, 'T_ice': T_i, 'side': s, 'side0': s0,
                'roundness': min(1.0, (1 - s / s0) * 1.3 + 0.08)})
    t += dt
  return out


T_FREEZE = 273.15


def evaporation_rate(area, T_water, T_air, rh, wind=0.0, p=P_ATM):
  """Evaporation (kg/s) from a water surface: gs = (25 + 19 v) A (x_s - x) / 3600, x the humidity ratio at the water
  surface (saturated at the water's temperature) and in the air (ASHRAE, via the Engineering ToolBox). Dry, windy air
  evaporates fast; at 100% humidity and equal temperatures it stops."""
  xs = humidity_ratio(sat_vapour_pressure(T_water), p)
  x = humidity_ratio(rh * sat_vapour_pressure(T_air), p)
  return max(0.0, (25 + 19 * wind) * area * (xs - x) / 3600.0)


def wind_at(points, t=0.0):
  """Wind (m/s) at the given points: the shared AirField of engines/air.py if that engine is present, otherwise a
  small fallback of a light steady breeze with gusts. points is a list of (x, y, z); returns a list of (u, v, w)."""
  try:
    from . import air as _air   # the air engine, built by its own helper
    if hasattr(_air, 'AirField'): return _air.AirField().velocity(points, t)
  except Exception: pass
  return FallbackAir().velocity(points, t)


class FallbackAir:
  """Used only when engines/air.py is absent: a breeze along +x that grows with height (log profile, roughness
  3 cm) and gusts every few seconds. Same contract as AirField: velocity(points, t) -> list of (u, v, w)."""
  def __init__(self, speed_10m=1.5, direction_deg=0.0, gust=0.3):
    self.s = speed_10m; self.d = math.radians(direction_deg); self.g = gust
  def velocity(self, points, t=0.0):
    out = []
    for (x, y, z) in points:
      prof = math.log(max(z, 0.05) / 0.03) / math.log(10 / 0.03)
      gust = 1 + self.g * math.sin(0.7 * t + 0.3 * x) * math.sin(0.23 * t + 0.11 * y)
      v = self.s * max(prof, 0) * gust
      out.append((v * math.cos(self.d), v * math.sin(self.d), 0.0))
    return out


def heat_balance(T_body, T_air, area, wind=0.0, sun_w_m2=0.0, absorptance=0.6, emissivity=0.95, sweat_kg_s=0.0, length=0.3):
  """Net heat (W) into a body outdoors: sunlight absorbed minus convection (natural or forced, whichever is larger),
  minus radiation, minus the latent heat of evaporating sweat. People, creatures and clothes engines can use it."""
  hc = max(h_natural(T_body, T_air, length), h_forced_air(wind, length))
  return absorptance * sun_w_m2 * area / 2 - hc * area * (T_body - T_air) - radiation(T_body, T_air, area, emissivity) - sweat_kg_s * 2.43e6


# ---------------------------------------------------------------- glow and colour
def blackbody_spectrum(T, wl_nm):
  """Planck's law: spectral radiance (W/(m2 sr m)) at wavelength wl_nm and temperature T."""
  l = wl_nm * 1e-9; x = H_PLANCK * C_LIGHT / (l * K_B * T)
  if x > 700: return 0.0
  return 2 * H_PLANCK * C_LIGHT ** 2 / l ** 5 / (math.exp(x) - 1)


def cie_xyz(wl):
  """CIE 1931 2-degree colour matching functions, the multi-lobe fit of Wyman, Sloan and Shirley (2013)."""
  def g(x, mu, s1, s2): return math.exp(-0.5 * ((x - mu) / (s1 if x < mu else s2)) ** 2)
  X = 1.056 * g(wl, 599.8, 37.9, 31.0) + 0.362 * g(wl, 442.0, 16.0, 26.7) - 0.065 * g(wl, 501.1, 20.4, 26.2)
  Y = 0.821 * g(wl, 568.8, 46.9, 40.5) + 0.286 * g(wl, 530.9, 16.3, 31.1)
  Z = 1.217 * g(wl, 437.0, 11.8, 36.0) + 0.681 * g(wl, 459.0, 26.0, 13.8)
  return X, Y, Z


def xyz_to_linear_srgb(X, Y, Z):
  """IEC 61966-2-1, D65."""
  return (3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.2040 * Y + 1.0570 * Z)


def spectrum_rgb(fn, normalise=True):
  """Linear sRGB of a spectrum fn(wl_nm) over 380-780 nm. Normalised to the brightest channel unless told not to."""
  X = Y = Z = 0.0
  for wl in range(380, 781, 5):
    p = fn(wl); x, y, z = cie_xyz(wl); X += p * x; Y += p * y; Z += p * z
  r, g, b = xyz_to_linear_srgb(X, Y, Z)
  r, g, b = max(r, 0), max(g, 0), max(b, 0)
  if normalise:
    m = max(r, g, b) or 1; return (r / m, g / m, b / m)
  return (r, g, b)


def blackbody_rgb(T):
  """Colour (linear sRGB, brightest channel 1) of something glowing at T (K): dull red near 800 K (the Draper point,
  where hot iron first glows), orange at 1300 K, yellow-white at 2500 K, white near 6500 K."""
  return spectrum_rgb(lambda wl: blackbody_spectrum(T, wl))


def wavelength_rgb(wl):
  """Linear sRGB of pure light of one wavelength (nm), brightest channel 1 and out-of-gamut clipped: for rainbows and
  the spectrum from a prism."""
  x, y, z = cie_xyz(wl); r, g, b = xyz_to_linear_srgb(x, y, z)
  r, g, b = max(r, 0), max(g, 0), max(b, 0); m = max(r, g, b) or 1
  return (r / m, g / m, b / m), y


# ---------------------------------------------------------------- waves and sound
def wave_dispersion(k, depth=None, rho=998.2, sigma=0.0728, g=g0):
  """Angular frequency (rad/s) of a water wave of wavenumber k (rad/m): w^2 = (g k + sigma k^3 / rho) tanh(k h). The
  water engine shares this: deep water when depth is None, capillary ripples when k is large."""
  t = 1.0 if depth is None else math.tanh(k * depth)
  return math.sqrt((g * k + sigma * k ** 3 / rho) * t)


def phase_speed(wavelength, depth=None):
  k = 2 * math.pi / wavelength; return wave_dispersion(k, depth) / k


def group_speed(wavelength, depth=None):
  k = 2 * math.pi / wavelength; dk = k * 1e-5
  return (wave_dispersion(k + dk, depth) - wave_dispersion(k - dk, depth)) / (2 * dk)


def sound_level(L0, r0, r, f=1000.0, T=293.15, rh=0.5, p=P_ATM):
  """Sound pressure level (dB) at distance r of a point source that measures L0 at r0: spherical spreading (-6 dB per
  doubling) and air absorption (ISO 9613-1), which takes the high notes out of distant thunder."""
  return L0 - 20 * math.log10(r / r0) - air_absorption(f, T, rh, p) * (r - r0)


def air_absorption(f, T=293.15, rh=0.5, p=P_ATM):
  """Atmospheric absorption coefficient (dB/m) at frequency f (Hz), ISO 9613-1. About 0.005 dB/m at 1 kHz and
  0.03 dB/m at 4 kHz on a mild day."""
  pr = p / P_ATM; T0 = 293.15; T01 = 273.16
  Csat = -6.8346 * (T01 / T) ** 1.261 + 4.6151; h = rh * 100 * 10 ** Csat / pr
  frO = pr * (24 + 4.04e4 * h * (0.02 + h) / (0.391 + h))
  frN = pr * (T / T0) ** -0.5 * (9 + 280 * h * math.exp(-4.170 * ((T / T0) ** (-1 / 3) - 1)))
  return 8.686 * f * f * (1.84e-11 / pr * (T / T0) ** 0.5 + (T / T0) ** -2.5 * (0.01275 * math.exp(-2239.1 / T) / (frO + f * f / frO) + 0.1068 * math.exp(-3352.0 / T) / (frN + f * f / frN)))


def doppler(f, source_pos, source_vel, listener_pos, listener_vel=(0, 0, 0), c=343.2):
  """Frequency heard (Hz) from a moving source by a moving listener: f' = f (c + v_l) / (c - v_s), with each speed
  the component along the line between them (positive when moving towards the other). The pitch of a passing cart
  drops as it goes by."""
  d = [l - s for l, s in zip(listener_pos, source_pos)]; n = math.sqrt(sum(x * x for x in d)) or 1; u = [x / n for x in d]
  vs = sum(a * b for a, b in zip(source_vel, u)); vl = -sum(a * b for a, b in zip(listener_vel, u))
  return f * (c + vl) / (c - vs)


def wave_step(u, u_prev, c, dx, dt, damping=0.0):
  """One step of the wave equation d2u/dt2 = c^2 lap(u) on a 1D or 2D numpy grid (fixed edges), leapfrog in time.
  Stable while c dt / dx < 1/sqrt(dims). Strings, drum skins, ripples in a tank, sound in a room in miniature."""
  import numpy as np
  lap = np.zeros_like(u)
  if u.ndim == 1: lap[1:-1] = u[2:] - 2 * u[1:-1] + u[:-2]
  else: lap[1:-1, 1:-1] = u[2:, 1:-1] + u[:-2, 1:-1] + u[1:-1, 2:] + u[1:-1, :-2] - 4 * u[1:-1, 1:-1]
  un = (2 - damping * dt) * u - (1 - damping * dt) * u_prev + (c * dt / dx) ** 2 * lap
  return un, u


def string_frequency(length, tension, mass_per_length, n=1):
  """Natural frequency of a stretched string (Hz): f = n / (2L) sqrt(T / mu)."""
  return n / (2 * length) * math.sqrt(tension / mass_per_length)


# ---------------------------------------------------------------- light
def refractive_index(name, wl_nm=589.3):
  """Refractive index at a wavelength: the Sellmeier equation where the data has it (crown and flint glass, water),
  otherwise Cauchy's n = A + B / l^2 fitted to the index n_d and the Abbe number V = (n_d - 1) / (n_F - n_C)."""
  s = substance(name); l2 = (wl_nm / 1000) ** 2
  if 'sellmeier' in s:
    B, Cc = s['sellmeier']['B'], s['sellmeier']['C']
    return math.sqrt(1 + sum(b * l2 / (l2 - c) for b, c in zip(B, Cc)))
  n_d = s['refractive_index']; V = s.get('abbe')
  if not V: return n_d
  lF, lC, ld = 0.4861, 0.6563, 0.5876
  Bc = (n_d - 1) / V / (1 / lF ** 2 - 1 / lC ** 2); A = n_d - Bc / ld ** 2
  return A + Bc / l2


def snell(theta_deg, n1, n2):
  """Refraction angle (degrees) going from index n1 to n2, or None for total internal reflection."""
  s = n1 / n2 * math.sin(math.radians(theta_deg))
  return None if abs(s) > 1 else math.degrees(math.asin(s))


def critical_angle(n_inside, n_outside=1.000273):
  """The angle (degrees) beyond which light inside a denser medium cannot leave: 48.6 for water, 49.8 for ice,
  41 for glass. Why the far side of a glass of water can look silver."""
  return math.degrees(math.asin(n_outside / n_inside))


def fresnel(cos_i, n1, n2):
  """Unpolarised Fresnel reflectance at an interface: 2% at normal incidence for glass, rising to 100% at grazing."""
  s = n1 / n2 * math.sqrt(max(0.0, 1 - cos_i * cos_i))
  if s >= 1: return 1.0
  cos_t = math.sqrt(1 - s * s)
  rs = (n1 * cos_i - n2 * cos_t) / (n1 * cos_i + n2 * cos_t); rp = (n1 * cos_t - n2 * cos_i) / (n1 * cos_t + n2 * cos_i)
  return 0.5 * (rs * rs + rp * rp)


def refract(d, n, eta):
  """Refract unit direction d at a surface of unit normal n (facing the incoming ray) with eta = n1/n2. Returns the
  new direction, or the reflected one under total internal reflection, and whether it was reflected."""
  c = -sum(a * b for a, b in zip(d, n)); k = 1 - eta * eta * (1 - c * c)
  if k < 0: return [a + 2 * c * b for a, b in zip(d, n)], True
  return [eta * a + (eta * c - math.sqrt(k)) * b for a, b in zip(d, n)], False


def prism_deviation(apex_deg, n, incidence_deg):
  """Total deviation (degrees) of a ray through a prism of apex angle A: d = i1 + e2 - A, or None if it is trapped
  by total internal reflection at the second face."""
  r1 = snell(incidence_deg, 1.000273, n)
  if r1 is None: return None
  r2 = apex_deg - r1
  e2 = snell(r2, n, 1.000273)
  if e2 is None: return None
  return incidence_deg + e2 - apex_deg


def min_deviation(apex_deg, n):
  """Angle of minimum deviation (degrees) of a prism: n sin(A/2) = sin((A + D)/2)."""
  s = n * math.sin(math.radians(apex_deg) / 2)
  return None if s > 1 else 2 * math.degrees(math.asin(s)) - apex_deg


def rainbow_angle(wl_nm=589.3, order=1):
  """Angle (degrees) of the rainbow from the antisolar point: the minimum deviation of light inside a water drop
  after 'order' internal reflections (Descartes). About 42 for red and 40.6 for violet; the second bow near 51."""
  n = refractive_index('water', wl_nm); k = order
  ci = math.sqrt((n * n - 1) / (k * (k + 2)))
  i = math.acos(ci); r = math.asin(math.sin(i) / n)
  D = 2 * (i - r) + k * (math.pi - 2 * r)
  return 180 - math.degrees(D) if k == 1 else math.degrees(D) - 180


def beer_lambert(absorption_rgb, distance):
  """Transmitted colour (0-1 per channel) after light travels the distance (m) through a medium with these absorption
  coefficients (1/m): T = exp(-a d)."""
  return [math.exp(-a * distance) for a in absorption_rgb]


def rayleigh_rgb():
  """Relative strength of sky scattering in red, green and blue (Rayleigh's 1/l^4 at 650, 550, 450 nm): blue
  scatters about 4.4 times more than red."""
  return [(450 / l) ** 4 for l in (650, 550, 450)]


# ---------------------------------------------------------------- electricity and magnetism
def coulomb(q1, q2, r):
  """Force (N) between two charges r metres apart: k q1 q2 / r^2 (positive pushes apart)."""
  return K_COULOMB * q1 * q2 / (r * r)


def resistance(material, length, area, T=293.15):
  """Resistance (ohm) of a conductor: R = L / (sigma A), corrected for temperature where the data has a coefficient
  (copper +0.393% per kelvin)."""
  s = substance(material); a = s.get('temperature_coefficient', 0.0)
  return length / (s['electrical_conductivity'] * area) * (1 + a * (T - 293.15))


def ohm(V=None, I=None, R=None):
  """Ohm's law: give any two of voltage, current and resistance, get the third."""
  if V is None: return I * R
  if I is None: return V / R
  return V / I


def joule_heating(I, R, seconds=1.0):
  """Heat (J) a current makes in a resistance: I^2 R t."""
  return I * I * R * seconds


def wire_temperature(I, diameter, material='copper', T_air=293.15, length=1.0):
  """Steady temperature (K) of a bare wire in still air carrying current I: Joule heat per metre balanced by
  convection and radiation from its surface. A thin wire glows when this passes about 800 K."""
  A = math.pi * diameter ** 2 / 4; T = T_air + 1
  for _ in range(200):
    P = I * I * resistance(material, length, A, T)
    area = math.pi * diameter * length
    h = h_natural(T, T_air, max(diameter, 1e-4), 'air', 'cylinder')
    loss_per_K = h * area + SIGMA * 0.5 * area * (T ** 2 + T_air ** 2) * (T + T_air)
    Tn = T_air + P / loss_per_K
    if abs(Tn - T) < 0.01: break
    T = 0.5 * (T + Tn)
  return T


def loop_field_axis(I, radius, z):
  """Magnetic flux density (T) on the axis of a circular loop: B = mu0 I R^2 / (2 (R^2 + z^2)^(3/2))."""
  return MU0 * I * radius ** 2 / (2 * (radius ** 2 + z ** 2) ** 1.5)


def solenoid_field(I, turns, length):
  """Flux density (T) inside a long coil: B = mu0 n I. An iron core multiplies it by its relative permeability
  until the iron saturates near 2 T."""
  return MU0 * turns / length * I


def coil_segments(radius, length, turns, centre=(0, 0, 0), axis='x', per_turn=24):
  """The wire of a coil as straight segments (start, end), for biot_savart()."""
  segs = []; n = turns * per_turn
  for i in range(n):
    a0, a1 = 2 * math.pi * i / per_turn, 2 * math.pi * (i + 1) / per_turn
    s0, s1 = -length / 2 + length * i / n, -length / 2 + length * (i + 1) / n
    p0 = (s0, radius * math.cos(a0), radius * math.sin(a0)); p1 = (s1, radius * math.cos(a1), radius * math.sin(a1))
    if axis == 'z': p0 = (p0[1], p0[2], p0[0]); p1 = (p1[1], p1[2], p1[0])
    segs.append((tuple(c + p for c, p in zip(centre, p0)), tuple(c + p for c, p in zip(centre, p1))))
  return segs


def biot_savart(points, segments, I):
  """Magnetic flux density (T) at many points from a current I in straight wire segments: the exact field of a finite
  straight segment (from the Biot-Savart law) summed over the wire. points: (N, 3) numpy array."""
  import numpy as np
  P = np.asarray(points, float); B = np.zeros_like(P)
  for a, b in segments:
    a = np.array(a); b = np.array(b); L = b - a; ln = np.linalg.norm(L); u = L / ln
    ra = P - a; rb = P - b
    cr = np.cross(u, ra); d2 = np.einsum('ij,ij->i', cr, cr) + 1e-14
    ca = np.einsum('ij,j->i', ra, u) / (np.linalg.norm(ra, axis=1) + 1e-12)
    cb = np.einsum('ij,j->i', rb, u) / (np.linalg.norm(rb, axis=1) + 1e-12)
    B += (MU0 * I / (4 * math.pi)) * ((ca - cb) / d2)[:, None] * cr
  return B


def bar_magnet_field(points, length=0.1, width=0.02, remanence=0.39, centre=(0, 0, 0), sheets=12):
  """Flux density (T) around a bar magnet magnetised along +x (north pole at +x). A uniformly magnetised bar is
  exactly equivalent to a current sheet K = M = Br / mu0 around its sides, so it is computed as a short square coil
  of that total current with Biot-Savart. Inside, the field runs south to north; outside, north to south: the
  pattern iron filings draw."""
  import numpy as np
  M = remanence / MU0; I_total = M * length; I = I_total / sheets
  segs = []; h = width / 2
  for i in range(sheets):
    x = -length / 2 + length * (i + 0.5) / sheets
    sq = [(x, -h, -h), (x, h, -h), (x, h, h), (x, -h, h)]
    for k in range(4):
      p0, p1 = sq[k], sq[(k + 1) % 4]
      segs.append((tuple(c + p for c, p in zip(centre, p0)), tuple(c + p for c, p in zip(centre, p1))))
  return biot_savart(points, segs, I)


def field_line(start, field, step=0.001, n=400, stop=None):
  """Trace a field line from a point with RK2 steps along the unit field direction. field(points) -> (N, 3)."""
  import numpy as np
  p = np.array(start, float); out = [p.copy()]
  for _ in range(n):
    b = field(p[None])[0]; nb = np.linalg.norm(b)
    if nb < 1e-15: break
    mid = p + 0.5 * step * b / nb; b2 = field(mid[None])[0]; nb2 = np.linalg.norm(b2)
    if nb2 < 1e-15: break
    p = p + step * b2 / nb2; out.append(p.copy())
    if stop and stop(p): break
  return np.array(out)


def compass_heading(B):
  """Which way a compass needle points (radians in the x-y plane, 0 along +x) in a field B (with the Earth's field
  added by the caller)."""
  return math.atan2(B[1], B[0])


# ---------------------------------------------------------------- snow and frost habits
def snow_habit(T, supersaturation=0.1):
  """Shape of growing snow crystals by temperature (K) and supersaturation over ice (the Nakaya diagram; Libbrecht
  2005): plates near -2 C, columns and needles -4 to -10, plates again -10 to -22 with stellar dendrites and fern-
  like branches around -15 C when the air is very moist, columns below -22 C."""
  t = C(T); wet = supersaturation > 0.12
  if t > -3: return 'thin plates'
  if t > -10: return 'needles' if (wet and t < -4.5 and t > -6) else 'columns'
  if t > -22:
    if wet and -17 < t < -12: return 'stellar dendrites'
    return 'sectored plates' if wet else 'plates'
  return 'columns'


def frost_kind(T_surface, T_air, rh):
  """What forms on a surface: nothing, dew (droplets, above freezing), frost (ice crystals deposited straight from
  vapour) or frozen dew, from the surface temperature against the dew and frost points."""
  td = dew_point(T_air, rh)
  if T_surface >= td and (T_surface >= T_FREEZE or T_surface >= frost_point(T_air, rh)): return 'none'
  if T_surface >= T_FREEZE: return 'dew'
  if T_surface < frost_point(T_air, rh): return 'frost'
  return 'frozen dew'


def mist_content(f, T_room=K(22), rh=0.5, T_source=None, p=P_ATM):
  """Visible mist (kg of liquid droplets per m3) where steam from a boiling pot (or a kettle, a hot spring, a
  breath) has mixed with room air: f is the share of the mixture that came from the source (1 at the water, 0 in the
  room). Both ends are clear: pure steam is invisible vapour and room air is dry; in between the mixture is cooled
  below its own dew point and droplets form, which warms it again by their latent heat (solved for equilibrium).
  This is why the white 'steam' starts a little above the water and fades away higher up."""
  Tb = T_source or water_tsat(p)
  T0 = T_room + f * (Tb - T_room)
  pv0 = f * (water_psat(Tb) if T_source else p) + (1 - f) * rh * water_psat(T_room)
  rv0 = pv0 / (461.523 * T0)
  if rv0 <= water_psat(T0) / (461.523 * T0): return 0.0
  Cv = air_density(T0, p) * 1006.0; Lv = latent_vaporisation_water(T0)
  lo, hi = T0, T0 + 80
  for _ in range(60):
    T = (lo + hi) / 2; L = rv0 - water_psat(T) / (461.523 * T)
    if (T - T0) * Cv < L * Lv: lo = T
    else: hi = T
  return max(0.0, rv0 - water_psat(lo) / (461.523 * lo))


def condensation_rate(area, T_surface, T_air, rh, wind=0.0):
  """Water (kg/s) condensing on a surface colder than the dew point: the same mass-transfer law as evaporation, run
  the other way. A glass of iced water in humid air gathers a few milligrams per minute."""
  return max(0.0, -((25 + 19 * wind) * area * (humidity_ratio(sat_vapour_pressure(T_surface)) - humidity_ratio(rh * sat_vapour_pressure(T_air))) / 3600.0))


# ---------------------------------------------------------------- chemistry, kept in its own module
def __getattr__(name):
  """physics.combustion, physics.oxidation, physics.dissolve ... resolve to engines/chemistry.py."""
  from . import chemistry
  if name in chemistry.__all__: return getattr(chemistry, name)
  raise AttributeError(name)
