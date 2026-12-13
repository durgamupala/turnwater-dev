#!/usr/bin/env python3
"""Measured gates for space craft, from the BUILT assembly (invent/assembly.py record: per-part mass + bounds), never
from the numbers the designer reported (duet space-gate-faults 12 Dec: lander tip slope, rover rollover and the
station's fit in its launcher were claimed but never checked).
   python3 craft_gates.py SPEC.json ASSEMBLY.json [--json OUT]        exit 1 on FAIL

  tip       lander: the slope it can stand on before the centre of mass leaves the footprint >= 27 deg
            (a 15 deg landing slope + 12 deg margin, the design rule in lander.py)
  rollover  rover: static rollover slope >= 30 deg (sideways or fore-aft, the smaller; crewed rovers are driven on
            slopes up to ~20-25 deg, and the margin covers bumps and turning)
  stand     launch vehicles: tip angle on the pad >= 4 deg (as qa/world_rules 'stable')
  fits      station: every module's widest ring fits inside the launcher it rides up on (launcher spec diameter,
            less 0.2 m of fairing wall and clearance)
Footprint = convex hull of the ground-touching surface points of each part touching the ground (z < 3 cm); a part
with no surface sample down there counts by the centre of its bottom face (wheels touch under their axle)."""
import numpy as np
import json, math, os, re, sys


def hull(pts):
  pts = sorted(set(pts))
  if len(pts) < 3: return pts
  def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in pts:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(pts):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]


def edge_dists(h, c):
  """signed distance from c to each hull edge (positive inside, counter-clockwise hull) and the edge directions"""
  out = []
  for i in range(len(h)):
    a, b = h[i], h[(i + 1) % len(h)]; ex, ey = b[0] - a[0], b[1] - a[1]; L = math.hypot(ex, ey) or 1e-9
    out.append(((ex * (c[1] - a[1]) - ey * (c[0] - a[0])) / L, (ex / L, ey / L)))
  return out


def measure(asm, payload_kg=0.0, seats=()):
  P = [p for p in asm['parts'] if p.get('bbox_rel')]
  # crew (fit.payload_kg) sit on the seats: their mass rides 0.45 m above the seat pans and raises the centre of mass
  st_ = [p for p in P if p['id'] in seats]
  if payload_kg and st_:
    for p in st_:
      lo, hi = p['bbox_rel']; c = [(lo[k] + hi[k]) / 2 for k in range(2)] + [hi[2] + 0.45]
      P = P + [{'id': 'crew_on_' + p['id'], 'mass_kg': payload_kg / len(st_), 'bbox_rel': [[c[0], c[1], c[2]], [c[0], c[1], c[2]]]}]
  M = sum(p['mass_kg'] for p in P)
  cg = [sum(p['mass_kg'] * (p['bbox_rel'][0][k] + p['bbox_rel'][1][k]) / 2 for p in P) / M for k in range(3)]
  z0 = min(p['bbox_rel'][0][2] for p in P); pts = []
  for p in P:
    lo, hi = p['bbox_rel']
    if lo[2] - z0 > 0.03: continue
    s = [(q[0], q[1]) for q in (p.get('samples_rel') or []) if q[2] - z0 < 0.03]
    flat = (hi[2] - lo[2]) < 0.5 * min(hi[0] - lo[0], hi[1] - lo[1])   # a slab or pad stands on its whole base (a wheel only on a line)
    pts += s + ([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])] if flat else []) or [((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)]
  h = hull(pts); hz = cg[2] - z0
  if len(h) < 3: return {'cg': cg, 'footprint': h, 'tip_deg': 0.0, 'dirs': []}
  ed = edge_dists(h, cg)
  tips = [(math.degrees(math.atan2(max(d, 0.0), hz)), dr) for d, dr in ed]
  return {'cg': [round(x, 3) for x in cg], 'cg_height_m': round(hz, 3), 'footprint': [[round(x, 3) for x in q] for q in h],
          'tip_deg': round(min(t for t, _ in tips), 1), 'tips': tips, 'mass_kg': round(M, 1)}


SIGMA = 5.670374419e-8; KB = 1.380649e-23; C = 2.998e8; MU_V = 3.904e14   # Veyra GM (engines/orbits, as satellite.py)


def satellite(S, design_p):
  # re-derive what the relay needs from its BUILT parts (dish, wings, radiators), not from its theory page: a wing or
  # radiator cut by a size cap, or a dish too small for the link, fails here even if the numbers page claims enough
  D = json.load(open(design_p)) if os.path.exists(design_p) else {}
  P_ = S['fit']['assembly']['parts']; th = S['fit']['assembly']['theory']['numbers']; out = {}
  a = th['orbit_radius_km'] * 1000.0; T = 2 * math.pi * math.sqrt(a ** 3 / MU_V); day = D.get('day_s', 86400.0)
  out['orbit'] = (abs(T - day) <= 0.005 * day, round(T / 3600, 3), 'Kepler period %.2f h = one day (+-0.5%%)' % (day / 3600))
  dish = [p for p in P_ if p['id'] == 'dish']; Dd = 2 * max(x for x, _ in dish[0]['profile']) if dish else 0.0
  lam = C / (th['freq_GHz'] * 1e9); h = a - 6.340e6
  Gt = 0.6 * (math.pi * Dd / lam) ** 2; Gr = 0.6 * (math.pi * D.get('ground_dish_m', 0.6) / lam) ** 2
  R = th['channels'] * D.get('mbit_per_channel', 40) * 1e6
  Pt = 10 ** (D.get('ebn0_dB', 9.0) / 10) * KB * D.get('tsys_K', 150) * R * (4 * math.pi * h * 1.03 / lam) ** 2 / max(Gt * Gr, 1e-9) * 10 ** (D.get('margin_dB', 6) / 10)
  beam = 70 * lam / max(Dd, 1e-6); cover = D.get('cover_deg', 3.0)
  out['beam'] = (beam <= cover * 1.05, round(beam, 2), '<= %.1f deg: the measured dish must focus the beam onto the service region' % cover)
  P = Pt / 0.4 * 1.35
  sol = sum(p['size'][0] * p['size'][1] for p in P_ if p.get('material') == 'solar_cells' and p['shape'] == 'plate')
  gen = sol * 1361 * D.get('cell_efficiency', 0.24) * 0.8
  out['power'] = (gen >= P * 0.98, round(gen), '>= %.0f W bus need (link from the measured %.2f m dish: %.0f W radio)' % (P, Dd, Pt))
  rad = sum(p['size'][1] * p['size'][2] for p in P_ if p.get('material') == 'radiator_white' and p['shape'] == 'plate')
  need = P * 0.85 / (0.85 * SIGMA * 300.0 ** 4)
  out['heat'] = (rad >= need * 0.98, round(rad, 2), '>= %.2f m2 radiator to shed %.0f W at 300 K' % (need, P * 0.85))
  return out


def transfer(S, design_p):
  # the transfer ship, re-derived from its BUILT tanks, shelter, wings and radiators: the mission dv comes from the
  # orbits (ship.mission), the propellant from the tank shells actually built, so a short tank fails here
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ship as SH
  D = json.load(open(design_p)); P_ = {p['id']: p for p in S['fit']['assembly']['parts']}; th = S['fit']['assembly']['theory']['numbers']; out = {}
  M = SH.mission(D); V = {k: SH.tank_volume(P_[k]['profile']) for k in ('ox_tank', 'fuel_tank') if k in P_}
  OF = th['OF']; mp = min(V.get('ox_tank', 0) * th['rho_ox'] * (1 + 1 / OF), V.get('fuel_tank', 0) * th['rho_fuel'] * (1 + OF)) / 1.03
  dv = th['exhaust_m_s'] * math.log((th['dry_kg'] + mp) / th['dry_kg'])
  out['dv'] = (dv >= M['dv'], round(dv), '>= %.0f m/s (Hohmann depart %.0f + capture %.0f, +%d%% margin)' % (M['dv'], M['dv1'], M['dv2'], round(100 * D.get('margin', 0.1))))
  sh = P_.get('shelter'); kgm2 = sh['wall'] * 1000.0 if sh else 0.0
  out['shelter'] = (kgm2 >= 200, round(kgm2), '>= 200 kg/m2 water wall round the sleep shelter (solar storms)')
  sol = sum(p['size'][0] * p['size'][1] for p in P_.values() if p.get('material') == 'solar_cells' and p['shape'] == 'plate')
  need = D['crew'] * D.get('kw_per_person', 5.0) * 1000; S_far = 1361.0 / D['to_au'] ** 2
  gen = sol * S_far * D.get('cell_efficiency', 0.24) * 0.8
  out['power'] = (gen >= need * 0.98, round(gen), '>= %.0f W at the far end (%.0f W/m2 of sunlight at %.2f)' % (need, S_far, D['to_au']))
  rad = sum(p['size'][0] * p['size'][2] for p in P_.values() if p.get('material') == 'radiator_white' and p['shape'] == 'plate')
  T = D.get('radiator_K', 290.0); rn = need / (2 * 0.88 * SIGMA * (T ** 4 - 200.0 ** 4))
  out['heat'] = (rad >= rn * 0.98, round(rad, 1), '>= %.1f m2 (both faces at %.0f K)' % (rn, T))
  return out


def sounder(S, design_p):
  # the rail-launched sounding rocket, re-flown from its BUILT fins, grain, case, nose and rail (railcraft.measured)
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import railcraft as RC
  D = json.load(open(design_p)); m = RC.measured(S, D); out = {}
  out['apogee'] = (m['apogee_km'] >= 0.95 * D['apogee_km'], round(m['apogee_km'], 1), '>= %.0f km with the propellant the built grain holds (%.1f kg)' % (0.95 * D['apogee_km'], m['mp']))
  out['stability'] = (D['margin_min'] <= m['margin_liftoff'] <= 3.0 and m['margin_burnout'] >= D['margin_min'], [round(m['margin_liftoff'], 2), round(m['margin_burnout'], 2)],
                      'Barrowman static margin %.1f..3 calibers at lift-off, >= %.1f at burn-out' % (D['margin_min'], D['margin_min']))
  out['flutter'] = (m['flutter_ratio'] <= 1 / 1.5, round(m['flutter_ratio'], 2), '<= 0.67 of the fins\' flutter speed all the way up (NACA TN 4197)')
  out['rail_exit'] = (m['v_exit'] >= m['v_need'], round(m['v_exit'], 1), '>= %.1f m/s off the rail (5 m/s gust, 10 deg)' % m['v_need'])
  out['case'] = (m['hoop_MPa'] <= m['hoop_allow'], round(m['hoop_MPa'], 1), '<= %.0f MPa hoop stress in the built case wall' % m['hoop_allow'])
  out['max_q'] = (m['qmax_kPa'] <= 250, round(m['qmax_kPa']), '<= 250 kPa dynamic pressure (fins, nose heating)')
  return out


def capsule(S, design_p):
  # the return capsule, re-flown from its BUILT shield (radius, thickness), canopy pack and retro motors (capsule.measured)
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import capsule as CP
  D = json.load(open(design_p)); m = CP.measured(S, D); out = {}
  out['entry_g'] = (m['gmax'] <= 10.0, round(m['gmax'], 1), '<= 10 g peak, crew lying back in couches (ballistic entry from orbit)')
  out['shield'] = (m['shield'] >= m['shield_need'] * 0.98, round(m['shield'] * 1000, 1), '>= %.1f mm (1.5 x recession %.1f mm + heat soak)' % (m['shield_need'] * 1000, m['recession'] * 1000))
  out['chutes'] = (m['v_descent'] <= 8.5, round(m['v_descent'], 2), '<= 8.5 m/s under the canopies the built pack holds')
  out['touchdown'] = (m['v_touch'] <= 3.0, round(m['v_touch'], 2), '<= 3 m/s after the built retro motors fire')
  return out


MU0 = 4e-7 * math.pi
FERRO_MATS = ('iron', 'steel', 'magnetite', 'lodestone', 'hematite', 'steel_deck')


def door_iron(S, A):
  """iron in the BUILT gate: the winding's field (Biot-Savart, 8 loops x 64 segments, N I from the gate's numbers)
  pulls soft iron with F = V M |grad B| (M = 3B/mu0 up to saturation 1.7e6 A/m; minds physics_gate.door). Every
  iron/steel part and fastener of the build, taken at its worst sampled point, must be held: a part by half its weight
  plus half the shear of the bolts/welds/pins holding it, a fastener by half its own shear section (200 MPa).
  Returns (ok, worst F/held, worst id, list of failures)"""
  P = {p['id']: p for p in S['fit']['assembly']['parts']}; nb = S['fit']['assembly']['theory']['numbers']
  NI = nb['turns'] * nb['current_kA'] * 1e3; ln = P['liner']; cz = ln['p0'][2]; y0, y1 = ln['p0'][1] + 0.02, ln['p1'][1] - 0.02
  w = S['fit']['door']['minds_design']['parts'][0]['shape']; re = w['r_wire'] + 0.001
  rm = w['r_coil'] + (w['layers'] - 1) * re; th = np.linspace(0, 2 * math.pi, 65)[:-1]; K = 8
  segs = []
  for yk in np.linspace(y0 + 0.02, y1 - 0.02, K):
    pts = np.stack([rm * np.cos(th), np.full_like(th, yk), cz + rm * np.sin(th)], 1); segs.append((pts, np.roll(pts, -1, 0)))
  def B(p):
    b = np.zeros(3)
    for a_, b_ in segs:
      dl = b_ - a_; rv = p - (a_ + b_) / 2; rr = np.linalg.norm(rv, axis=1)[:, None]
      b += MU0 * NI / K / (4 * math.pi) * np.sum(np.cross(dl, rv) / np.maximum(rr, 0.02) ** 3, 0)
    return b
  def pull(p, vol):
    h = 0.01; Bm = float(np.linalg.norm(B(p))); g = [(np.linalg.norm(B(p + h * e)) - np.linalg.norm(B(p - h * e))) / (2 * h) for e in np.eye(3)]
    return vol * min(1.7e6, 3 * Bm / MU0) * float(np.linalg.norm(g))
  def samples(p):
    if 'p0' in p:
      a_, b_ = np.array(p['p0'], float), np.array(p['p1'], float); return [a_ + (b_ - a_) * t for t in np.linspace(0, 1, 7)]
    c = np.array(p['c'], float); sz = np.array(p.get('size', [2 * p.get('r', 0.1)] * 3), float) / 2 * 0.9
    return [c] + [c + sz * np.array([sx, sy, sz_]) for sx in (-1, 1) for sy in (-1, 1) for sz_ in (-1, 1)]
  mats = S['fit']['assembly']['materials']; dens = lambda m: (mats.get(m) or [0, 0, 0, 0, 7870])[4]
  Am = {p['id']: p for p in A['parts']}; Af = {f['joint']: f for f in A['fasteners']}; G = 9.81; fails = []; worst = (0.0, None)
  shear = lambda d: math.pi * d * d / 4 * 200e6
  for pid, p in P.items():
    if p['material'] not in FERRO_MATS or pid not in Am: continue
    kg = Am[pid]['mass_kg']; F = max(pull(q, kg / dens(p['material'])) for q in samples(p))
    held = 0.5 * kg * G + sum(shear(j.get('d', 0.0)) / 2 for j in S['fit']['assembly']['joints'] if pid in (j.get('a'), j.get('b')) and j['kind'] in ('bolt', 'pin', 'weld', 'hinge', 'axle', 'rivet'))
    if F / max(held, 1e-9) > worst[0]: worst = (F / max(held, 1e-9), pid)
    if F > held: fails.append('%s pulled %.0f N, held %.0f N' % (pid, F, held))
  for j in S['fit']['assembly']['joints']:
    f = Af.get(j['id'])
    if not f or f.get('mass_kg', 0) <= 0 or f.get('material', 'iron') not in FERRO_MATS or 'at' not in j: continue
    F = pull(np.array(j['at'], float), f['mass_kg'] / 7870.0); held = shear(f.get('d_m', 0.01)) / 2
    if F / max(held, 1e-9) > worst[0]: worst = (F / max(held, 1e-9), j['id'])
    if F > held: fails.append('fastener %s pulled %.0f N, held %.0f N' % (j['id'], F, held))
  return not fails, round(worst[0], 3), worst[1], fails


def door(S, A):
  # the dimension door gate, re-checked from its BUILT parts: the minds physics gate on the built winding (field at the
  # faces >= the door rule, heating while held, hoop stress, volts per turn), the car clearing the bore as built, the
  # ramp a car can climb, the flywheel holding its own spin, the house holding the flywheel
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'minds')); import physics_gate as PG
  P = {p['id']: p for p in S['fit']['assembly']['parts']}; dr = S['fit']['door']; car = dr['car']; out = {}
  r = PG.check(dr['minds_design']); B = r['computed'].get('door.B_T', 0.0)
  out['door_physics'] = (r['verdict'] == 'PASS', dict(B_T=round(B, 3), fails=r['fails'][:3]), 'minds physics gate: field >= 2.0 T at the faces, heating, hoop stress, volts per turn')
  ln = P['liner']; a = ln['r'] - ln['wall']; cz = ln['p0'][2]; dk = P['deck']; top = dk['c'][2] + dk['size'][2] / 2
  # the car's top corners and its floor corners, measured from the bore axis (the built liner is the clear opening)
  far = max(math.hypot(car['car_w_m'] / 2, z - cz) for z in (top, top + car['car_h_m']))
  out['clear'] = (far <= a - 0.05, round(a - far, 3), 'car corners >= 5 cm inside the built bore (%.2f m radius)' % a)
  ramps = [p for p in P.values() if p['id'].startswith('ramp')]
  steep = max(abs(p.get('pitch', 0.0)) for p in ramps) if ramps else 90.0
  out['ramp'] = (steep <= 10.0, round(steep, 1), '<= 10 deg ramp (a loaded car climbs it)')
  fw = dr['flywheel']; sig = (3 + 0.3) / 8 * 7850 * fw['rim_m_s'] ** 2   # solid disc, peak stress at the centre
  out['flywheel'] = (sig <= 0.5 * 550e6, round(sig / 1e6), 'MPa <= half of 550 MPa (forged steel disc, peak at the centre)')
  hw = P['switch_house']['size'][0]
  out['house'] = (hw >= 2 * fw['r_m'] + 0.6, round(hw - 2 * fw['r_m'], 2), 'm spare round the %.1f m flywheel in the house' % (2 * fw['r_m']))
  if A.get('parts'):
    ok, r, wid, fl = door_iron(S, A)
    out['iron_pull'] = (ok, {'worst_ratio': r, 'part': wid, 'fails': fl[:4]}, 'every iron/steel part and fastener held against the field pull (F = V M grad B)')
  if 'rest_turn_deg' in A: out['upright'] = (A['rest_turn_deg'] <= 2.0, A['rest_turn_deg'], '<= 2 deg turned by the rest settle')
  return out


def crossing(S, A, spec_p):
  # the crossing car, re-checked from its BUILT parts: nothing iron-bearing anywhere (parts or fasteners: the door's
  # 2 T field gradient tears iron out), it fits the gate's car envelope and clears the gate's BUILT bore, the air in its
  # built bottles drives it far enough after climbing the ramp both ways, its built oxygen + absorber keep the crew a day,
  # and it does not roll over with the crew aboard
  cr = S['fit']['crossing']; ferro = set(cr['ferro']); D = cr['design']; out = {}
  bad = [p['id'] for p in A['parts'] if p['material'] in ferro] + [f['joint'] for f in A['fasteners'] if f.get('material', 'iron') in ferro]
  out['no_iron'] = (not bad, bad[:5] or 0, 'no iron-bearing part or fastener (a 2 T gradient pulls ~430 N per kg of iron)')
  lo = [min(p['bbox_rel'][0][k] for p in A['parts']) for k in range(3)]; hi = [max(p['bbox_rel'][1][k] for p in A['parts']) for k in range(3)]
  L, W, H = [hi[k] - lo[k] for k in range(3)]
  G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(spec_p)), cr['gate'] + '.json'))); car = G['fit']['door']['car']
  fit = L <= car['car_len_m'] + 0.01 and W <= car['car_w_m'] + 0.01 and H <= car['car_h_m'] + 0.01
  out['fits'] = (fit, [round(L, 2), round(W, 2), round(H, 2)], '<= the gate\'s car %.1f x %.1f x %.1f m' % (car['car_len_m'], car['car_w_m'], car['car_h_m']))
  GP = {p['id']: p for p in G['fit']['assembly']['parts']}; ln = GP['liner']; a = ln['r'] - ln['wall']; cz = ln['p0'][2]
  dk = GP['deck']; top = dk['c'][2] + dk['size'][2] / 2; far = max(math.hypot(W / 2, z - cz) for z in (top, top + H))
  out['bore'] = (far <= a - 0.05, round(a - far, 3), 'built car corners >= 5 cm inside the gate\'s built bore')
  P = {p['id']: p for p in A['parts']}; g = 9.81
  m = A['mass_kg'] + D['crew'] * 90 + D.get('cargo_kg', 100)
  Vin = sum(P[k]['volume_l'] for k in P if re.fullmatch(r'air\d+', k)) / 1000 * ((D['bottle_r_m'] - 0.012) / D['bottle_r_m']) ** 2
  p = D['bottle_bar'] * 1e5; shaft = 0.25 * p * Vin * math.log(p / 1e5)
  rng = (shaft - 2 * m * g * G['fit']['door']['deck_m']) / (D.get('rolling_coeff', 0.02) * m * g) / 1000
  out['range'] = (rng >= 5.0, round(rng, 1), 'km >= 5 on its built air after the ramp both ways (a quarter of isothermal p V ln p/p0)')
  o2 = sum(P[k]['volume_l'] for k in P if re.fullmatch(r'o2_\d+', k)) / 1000 * 0.9 * D['o2_bar'] * 1.43
  lioh = min(D['lioh_kg'], P['lioh']['volume_l'] / 1000 * 450) if 'lioh' in P else 0.0
  hrs = min(o2 / (D['crew'] * 0.84 / 24), lioh / 1.09 / (D['crew'] * 1.0 / 24))
  out['crew_air'] = (hrs >= 24, round(hrs, 1), 'h >= 24 of oxygen and CO2 absorber for the crew (0.84 kg O2, 1.0 kg CO2 per person-day)')
  seats = [q['id'] for q in S['fit']['assembly']['parts'] if re.fullmatch(r'seat\d*', q['id'])]
  mm = measure(A, S['fit'].get('payload_kg', 0.0), seats)
  out['rollover'] = (mm['tip_deg'] >= 30, mm['tip_deg'], '>= 30 deg static rollover with the crew aboard')
  # eddy currents (minds physics_gate.door, PR 159): the car's BUILT metal crossing the face gradient heats and drags;
  # run the gate's own minds design with the car's metal listed and the push its air motors give
  MM = {'alloy': 'aluminium', 'honeycomb': 'aluminium', 'hull_white': 'aluminium', 'bronze': 'bronze', 'stainless': 'stainless_steel'}
  RHO = {'aluminium': 2700.0, 'bronze': 8800.0, 'stainless_steel': 8000.0}; SP = {q['id']: q for q in S['fit']['assembly']['parts']}
  metal = []
  for q in A['parts']:
    mn = MM.get(q['material']); sp = SP.get(q['id'], {})
    if not mn: continue
    t = sp.get('wall') or sp.get('t') or (min(sp['size']) if 'size' in sp else 2 * sp.get('r', 0.05))
    if q['material'] == 'honeycomb': t = 0.001   # sandwich floor: two 1 mm skins carry the metal
    metal.append({'material': mn, 't_m': float(t), 'm3': q['mass_kg'] / RHO[mn]})
  for f in A['fasteners']:
    mn = MM.get(f.get('material', 'iron'))
    if mn and f.get('mass_kg', 0) > 0: metal.append({'material': mn, 't_m': f.get('d_m', 0.01), 'm3': f['mass_kg'] / RHO[mn]})
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'minds')); import physics_gate as PG, copy
  md = copy.deepcopy(G['fit']['door']['minds_design']); md['nets'][0]['crossing'].update({'metal': metal, 'push_N': D['push_N'], 'iron_kg': 0.0})
  r = PG.check(md); fd = r['computed'].get('door.eddy_drag_N', 0.0)
  out['traction'] = (D['push_N'] <= 0.6 * m * g, round(D['push_N'] / (m * g), 2), 'push <= 0.6 of the loaded weight (tyre grip on dry ground)')
  out['eddy'] = (r['verdict'] == 'PASS', dict(drag_N=round(fd), push_N=D['push_N'], fails=r['fails'][:3]), 'minds door gate with the built metal: plates <= 100 K, eddy drag <= the motors\' push')
  if 'rest_turn_deg' in A: out['upright'] = (A['rest_turn_deg'] <= 2.0, A['rest_turn_deg'], '<= 2 deg turned by the rest settle')
  return out


def run(spec_p, asm_p):
  S = json.load(open(spec_p)); A = json.load(open(asm_p)); typ = S['fit'].get('item_type'); res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  if typ in ('spacecraft_lander', 'vehicle_rover', 'spacecraft_crewed', 'spacecraft_capsule'):
    seats = [p['id'] for p in S['fit']['assembly']['parts'] if re.fullmatch(r'seat\d*', p['id'])]
    m = measure(A, S['fit'].get('payload_kg', 0.0) if typ == 'vehicle_rover' else 0.0, seats)
    if typ == 'spacecraft_lander': g('tip', m['tip_deg'] >= 27, m['tip_deg'], '>= 27 deg (15 deg slope + 12 deg margin)')
    elif typ == 'spacecraft_capsule': g('tip', m['tip_deg'] >= 20, m['tip_deg'], '>= 20 deg: stays upright landing on a slope with some drift')
    elif typ == 'vehicle_rover': g('rollover', m['tip_deg'] >= 30, m['tip_deg'], '>= 30 deg static rollover, any direction')
    else: g('stand', m['tip_deg'] >= 4, m['tip_deg'], '>= 4 deg on the pad')
    res['_measured'] = {k: v for k, v in m.items() if k != 'tips'}
    # the build's own rest settle (assembly.py) tips a craft that cannot stand: then every number above was measured on
    # it lying down (p46 space3: launcher toppled 92 deg, stand still read 35 deg). It must rest as designed.
    if 'rest_turn_deg' in A: g('upright', A['rest_turn_deg'] <= 5.0, A['rest_turn_deg'], '<= 5 deg turned by the rest settle (stands as built)')
  if typ == 'space_station':
    lp = os.path.join(os.path.dirname(os.path.abspath(spec_p)), S['fit']['assembly']['theory'].get('launcher', 'era7_crew_launcher') + '.json')
    Dl = json.load(open(lp))['fit']['assembly']['theory']['numbers']['diameter_m']
    mods = [p for p in S['fit']['assembly']['parts'] if p['shape'] == 'lathe' and p['id'].startswith('module')]
    wid = max(2 * max(x for x, _ in p['profile']) for p in mods) if mods else 0.0
    g('fits', 0 < wid <= Dl - 0.2, round(wid, 2), '<= %.2f m (launcher %.2f m less fairing wall)' % (Dl - 0.2, Dl))
  if typ == 'satellite':
    g_ = satellite(S, os.path.join(os.path.dirname(os.path.abspath(spec_p)), '..', 'designs', S['id'] + '.json'))
    for k, v in g_.items(): g(k, *v)
  if typ == 'spacecraft_capsule':
    for k, v in capsule(S, os.path.join(os.path.dirname(os.path.abspath(spec_p)), '..', 'designs', S['id'] + '.json')).items(): g(k, *v)
  if typ == 'sounding_rocket':
    for k, v in sounder(S, os.path.join(os.path.dirname(os.path.abspath(spec_p)), '..', 'designs', S['id'] + '.json')).items(): g(k, *v)
    if 'rest_turn_deg' in A: g('upright', A['rest_turn_deg'] <= 5.0, A['rest_turn_deg'], '<= 5 deg turned by the rest settle (stands as built)')
  if typ == 'dimension_door':
    for k, v in door(S, A).items(): g(k, *v)
  if typ == 'crossing_car':
    for k, v in crossing(S, A, spec_p).items(): g(k, *v)
  if typ == 'spacecraft_transfer':
    for k, v in transfer(S, os.path.join(os.path.dirname(os.path.abspath(spec_p)), '..', 'designs', S['id'] + '.json')).items(): g(k, *v)
  # built mass vs the design's (p52 space8: a solid descent block made the lander 13x its design): every part is
  # massed as solid volume x density, so hollow or lattice things must carry a mean density
  ms = S['fit'].get('mass_kg')
  if ms and A.get('mass_kg'): r_ = A['mass_kg'] / ms; g('mass', 0.4 <= r_ <= 2.0, round(r_, 2), 'built mass 0.4-2x the design mass (%.0f kg)' % ms)
  # every craft is photographed and placed as it rests after the build's settle: one that falls over is shot lying on its
  # side (p56 space9: the relay stood on its thruster bell tip, turned 98 deg) and every other number was measured on it
  if 'rest_turn_deg' in A and 'upright' not in res: g('upright', A['rest_turn_deg'] <= 5.0, A['rest_turn_deg'], '<= 5 deg turned by the rest settle (stands as built)')
  ok = all(v['verdict'] == 'PASS' for k, v in res.items() if not k.startswith('_'))
  return {'item': S['id'], 'type': typ, 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}


if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0], a[1])
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
  print('CRAFT_GATES', r['item'], r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items() if not k.startswith('_')))
  sys.exit(0 if r['verdict'] == 'PASS' else 1)
