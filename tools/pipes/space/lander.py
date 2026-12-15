# Crewed moon lander generator: a two-stage lander for one of Veyra's moons, designed from that moon's gravity and the
# rocket equation, written as an invention assembly spec (invent/assembly.py) like rocket.py and station.py.
# Veyra's people design their own: the layout follows from the numbers, nothing copies a real lander.
#   python3 lander.py DESIGN.json OUT_SPEC.json
# Physics (sources):
#   - the moon's radius and gravity from the orbits engine (physics.moon_params); low-orbit speed v = sqrt(g R)
#   - descent dv ~ 1.12 v (braking from orbit plus gravity losses and ~60 s of hover to pick a spot), ascent dv ~ 1.08 v
#     (airless ascent: small gravity losses), each stage by Tsiolkovsky with its own dry fraction
#   - engine exhaust speed and nozzle from rocket.exhaust (vacuum, so a high area ratio), throttled hover:
#     descent thrust/weight 1.6-2.2 in the moon's gravity at full load
#   - legs: footprint wide enough that the lander cannot tip on a 15 deg slope (centre of mass inside the support
#     polygon: half-span >= h_cm tan(15 deg + margin)); crushable footpads take the touchdown speed
#   - cabin volume ~ 4-5 m^3 per person for a stay of days
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import physics as PH
from rocket import exhaust, bell
G0 = 9.80665

def spec(D):
  mp_ = PH.moon_params(D['moon']); g = mp_['g']; R = mp_['radius_km'] * 1000; v = math.sqrt(g * R)
  pp = json.load(open(os.path.join(HERE, 'propellants.json')))['propellants'][D['propellant']]
  ve, eps, cf = exhaust(pp, D.get('chamber_MPa', 5.0) * 1e6, D.get('exit_kPa', 4.0) * 1000)
  dv_up, dv_dn = 1.08 * v, 1.12 * v
  crew = D['crew']; cab_dry = D.get('cabin_dry_kg', 2400) + crew * 120
  f_up, f_dn = D.get('dry_fraction', [0.16, 0.12])
  Ra = math.exp(dv_up / ve); mp_up = cab_dry * (Ra - 1) / (1 + f_up - Ra * f_up); m_up = cab_dry + mp_up * (1 + f_up)
  Rd = math.exp(dv_dn / ve); mp_dn = m_up * (Rd - 1) / (1 + f_dn - Rd * f_dn); m0 = m_up + mp_dn * (1 + f_dn)
  F = D.get('twr', 1.9) * m0 * g; At = F / (D.get('chamber_MPa', 5.0) * 1e6 * cf); rt = math.sqrt(At / math.pi)
  # descent stage: an octagonal bay frame holding the tanks; size from propellant volume (both tanks, +8 % ullage, 55 % packing)
  vol = mp_dn / (1 + pp['OF']) * (pp['OF'] / pp['rho_ox'] + 1 / pp['rho_fuel']) * 1.08 / 0.55
  Hd = D.get('descent_height_m', 2.0); Rdes = math.sqrt(vol / Hd / (2 * math.sqrt(2)))           # octagon area 2 sqrt2 r^2
  prof_b, re, Lb = bell(rt, eps)
  zb = Lb + 0.35                                                       # bell exit clears the ground by 0.35 m with legs out
  z0 = zb + 0.05                                                       # bottom of the descent stage
  cab_vol = crew * D.get('cabin_m3_per_person', 4.5) + 2.0; Rc = D.get('cabin_r_m', 1.3); Hc = cab_vol / (math.pi * Rc ** 2) + 0.3
  z1 = z0 + Hd; hcm = z0 + Hd * 0.55                                   # centre of mass at full load (heavy tanks low)
  span = max(hcm * math.tan(math.radians(15 + 12)), Rdes * 1.45)       # foot radius: no tip on a 15 deg slope (+12 deg margin)
  parts, joints = [], []
  def Pt(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  Pt(id='descent', name='descent stage (tank bays)', shape='lathe', material='foil_gold', p0=[0, 0, z0], axis=[0, 0, 1], sides=8,
     profile=[[0.002, 0.0], [Rdes, 0.0], [Rdes, Hd], [0.002, Hd]], wall=0.004)   # a skinned frame round the tanks, not a solid block (p52 space8: 48 t)
  # descent engine under the stage: bell bolted through its mount plate into the stage floor
  Pt(id='descent_engine', name='descent engine bell', shape='lathe', material='nozzle_alloy', p0=[0, 0, zb], axis=[0, 0, 1], profile=prof_b, wall=0.006)
  Pt(id='engine_mount', name='engine mount plate', shape='disc', material='steel', c=[0, 0, z0 - 0.02], r=rt * 2.4, t=0.04, axis=[0, 0, 1])
  J(id='engine_weld', a='descent_engine', b='engine_mount', kind='weld', at=[rt * 1.7, 0, z0 - 0.04], axis=[0, 0, 1], d=0.03, material='steel')
  for k in range(4):
    a = math.pi / 4 + k * math.pi / 2; rr = rt * 2.0
    J(id='mount_bolt%d' % (k + 1), a='engine_mount', b='descent', kind='bolt', at=[rr * math.cos(a), rr * math.sin(a), z0], axis=[0, 0, 1], d=0.02, material='steel')
  # four legs: each hinged on an outrigger bracket at the stage's top corner, folding up against the side for launch
  # legs sit at the octagon's corners (k x 90 deg), hinged on outrigger brackets just past the corner; for launch they
  # fold up towards the stage until the footpads come within 5 cm of it (the fold range)
  for k in range(4):
    a = k * math.pi / 2; c, s_ = math.cos(a), math.sin(a); t_ = [-s_, c, 0]
    hr0 = Rdes + 0.2; hb = [hr0 * c, hr0 * s_, z1 - 0.15]
    br = Pt(id='bracket%d' % (k + 1), name='leg bracket %d' % (k + 1), shape='plank', material='steel', c=[(Rdes + 0.05) * c, (Rdes + 0.05) * s_, z1 - 0.15],
            size=[0.4 if c else 0.26, 0.26 if c else 0.4, 0.2])
    J(id='bracket%d_weld' % (k + 1), a=br, b='descent', kind='weld', at=[(Rdes - 0.01) * c, (Rdes - 0.01) * s_, z1 - 0.06], axis=[c, s_, 0], d=0.04, material='steel')
    foot = [span * c, span * s_, 0.1]
    dx, dz = span - hr0, hb[2] - 0.1; L = math.hypot(dx, dz); alpha = math.atan2(dx, dz)
    stow = math.asin(min(1.0, max(0.0, (Rdes + 0.47 - hr0) / L)))
    fold = max(5.0, math.degrees(alpha - stow))
    leg = Pt(id='leg%d' % (k + 1), name='landing leg %d' % (k + 1), shape='rod', material='alloy', p0=hb, p1=foot, r=0.07)
    J(id='leg%d_hinge' % (k + 1), a=br, b=leg, kind='hinge', at=hb, axis=t_, d=0.05, material='steel', moves={'range_deg': [0, round(fold, 1)]})
    pad = Pt(id='pad%d' % (k + 1), name='crushable footpad %d' % (k + 1), shape='disc', material='alloy', c=[span * c, span * s_, 0.06], r=0.42, t=0.1, axis=[0, 0, 1])
    J(id='pad%d_pin' % (k + 1), a=pad, b=leg, kind='weld', at=[span * c + 0.06 * c, span * s_ + 0.06 * s_, 0.11], axis=[0, 0, 1], d=0.04, material='steel')
  # ascent cabin on top: pressure shell + dome, held down by four separation bolts
  zc = z1
  Pt(id='cabin', name='ascent cabin', shape='lathe', material='hull_white', p0=[0, 0, zc], axis=[0, 0, 1], sides=48,
     profile=[[0.002, 0.0], [Rc, 0.0], [Rc, Hc], [Rc * 0.8, Hc + 0.35], [Rc * 0.4, Hc + 0.55], [0.002, Hc + 0.6]], wall=0.03)
  for q, f in enumerate((0.33, 0.66, 0.98)):   # cabin skin panel joins (13 Dec: one seamless can read as a toy)
    if abs(f * Hc - 0.75) < 0.45 + 0.08: continue   # never across the hatch (hz = zc + 0.75, hr 0.45 below): its swing hits it
    Pt(id='cjoin%d' % (q + 1), name='cabin panel join %d' % (q + 1), shape='tube', material='seam', p0=[0, 0, zc + f * Hc - 0.018], p1=[0, 0, zc + f * Hc + 0.018], r=Rc + 0.02, wall=0.02)
    J(id='cjoin%d_weld' % (q + 1), a='cjoin%d' % (q + 1), b='cabin', kind='weld', at=[Rc + 0.002, 0, zc + f * Hc], axis=[0, 0, 1], d=0.01, material='steel')
  for k in range(4):
    a = math.pi / 4 + k * math.pi / 2; rr = Rc * 0.7
    J(id='sep_bolt%d' % (k + 1), a='cabin', b='descent', kind='bolt', at=[rr * math.cos(a), rr * math.sin(a), zc], axis=[0, 0, 1], d=0.025, material='steel')
  # hatch facing leg 1 (+x), on the cabin's lower side, hinged on a vertical edge, opening outward
  hz = zc + 0.75; hr = 0.45
  Pt(id='hatch', name='hatch', shape='disc', material='steel', c=[Rc + 0.03, 0, hz], r=hr, t=0.05, axis=[1, 0, 0])
  J(id='hatch_hinge', a='cabin', b='hatch', kind='hinge', at=[Rc + 0.01, hr - 0.02, hz], axis=[0, 0, 1], d=0.03, material='steel', moves={'range_deg': [0, 100]})
  # porch + ladder down leg 1
  Pt(id='porch', name='porch', shape='plate', material='alloy', c=[Rdes + 0.3, 0, z1 - 0.026], size=[0.8, 0.9, 0.04])   # top 6 mm under the deck top: flush tops overlapping at the deck edge z-fight
  J(id='porch_weld', a='porch', b='descent', kind='weld', at=[Rdes - 0.05, 0, z1 - 0.02], axis=[1, 0, 0], d=0.04, material='steel')
  # ladder: two rails from the porch to the ground beside leg 1, rungs every 0.3 m (low gravity: long reach is fine)
  lx0, lx1 = Rdes + 0.68, Rdes + 0.68 + (z1 - 0.1) * 0.35
  for side, yy in (('l', 0.25), ('r', -0.25)):
    Pt(id='rail_' + side, name='ladder rail', shape='rod', material='alloy', p0=[lx0, yy, z1 - 0.02], p1=[lx1, yy, 0.12], r=0.025)
    J(id='rail_%s_weld' % side, a='rail_' + side, b='porch', kind='weld', at=[lx0 - 0.03, yy, z1 - 0.02], axis=[1, 0, 0], d=0.03, material='steel')
  nr_ = int((z1 - 0.3) / 0.3)
  for k in range(nr_):
    t = (k + 1) / (nr_ + 1); x = lx0 + (lx1 - lx0) * t; z = (z1 - 0.02) + (0.12 - (z1 - 0.02)) * t
    Pt(id='rung%d' % (k + 1), name='ladder rung', shape='rod', material='alloy', p0=[x, 0.25, z], p1=[x, -0.25, z], r=0.018)
    J(id='rung%d_weld' % (k + 1), a='rung%d' % (k + 1), b='rail_l', kind='weld', at=[x, 0.25, z], axis=[0, 1, 0], d=0.025, material='steel')
  # windows, antenna, thruster quads, lights
  for k, a in enumerate((math.radians(35), math.radians(-35))):
    wc = [Rc * math.cos(a), Rc * math.sin(a), zc + Hc - 0.5]
    Pt(id='window%d' % (k + 1), name='window %d' % (k + 1), shape='disc', material='window_glass', c=wc, r=0.22, t=0.05, axis=[math.cos(a), math.sin(a), 0])
    J(id='window%d_seal' % (k + 1), a='window%d' % (k + 1), b='cabin', kind='glue', at=wc)
  Pt(id='mast', name='antenna mast', shape='rod', material='alloy', p0=[0, 0, zc + Hc + 0.5], p1=[0, 0, zc + Hc + 1.4], r=0.04)
  J(id='mast_weld', a='mast', b='cabin', kind='weld', at=[0.04, 0, zc + Hc + 0.56], axis=[0, 0, 1], d=0.03, material='steel')
  Pt(id='dish', name='radio dish', shape='lathe', material='hull_white', p0=[0, 0, zc + Hc + 1.4], axis=[0, 0, 1], profile=[[0.002, 0.0], [0.3, 0.06], [0.55, 0.2]], wall=0.01)
  J(id='dish_weld', a='dish', b='mast', kind='weld', at=[0.03, 0, zc + Hc + 1.41], axis=[0, 0, 1], d=0.03, material='steel')
  for k in range(4):
    a = math.pi / 4 + k * math.pi / 2; c, s_ = math.cos(a), math.sin(a); zq = zc + Hc * 0.6
    Pt(id='rcs%d' % (k + 1), name='thruster quad %d' % (k + 1), shape='plank', material='steel', c=[(Rc + 0.12) * c, (Rc + 0.12) * s_, zq], size=[0.26, 0.26, 0.26])
    J(id='rcs%d_weld' % (k + 1), a='rcs%d' % (k + 1), b='cabin', kind='weld', at=[(Rc - 0.01) * c, (Rc - 0.01) * s_, zq], axis=[c, s_, 0], d=0.03, material='steel')
  # inside: two standing stations with restraints, control panel, water and food lockers
  for k, yy in enumerate((0.45, -0.45)):
    Pt(id='station%d' % (k + 1), name='crew station %d (standing restraint)' % (k + 1), shape='plank', material='fabric', c=[0.25, yy, zc + 0.08], size=[0.5, 0.5, 0.06])
    J(id='station%d_bolt' % (k + 1), a='station%d' % (k + 1), b='cabin', kind='bolt', at=[0.25, yy, zc + 0.05], axis=[0, 0, 1], d=0.012)
  Pt(id='panel', name='control panel', shape='plate', material='panel', c=[0.6, 0, zc + Hc - 0.9], size=[0.06, 1.2, 0.6])
  Pt(id='panel_post', name='panel post', shape='rod', material='steel', p0=[0.6, 0, zc + 0.02], p1=[0.6, 0, zc + Hc - 1.0], r=0.04)
  J(id='panel_bolt', a='panel', b='panel_post', kind='bolt', at=[0.6, 0, zc + Hc - 1.1], axis=[0, 0, 1], d=0.012)
  J(id='post_weld', a='panel_post', b='cabin', kind='weld', at=[0.64, 0, zc + 0.02], axis=[0, 0, 1], d=0.04, material='steel')
  # p52 space8 photo: metal crops luma z +2 and the whole object over-saturated (0.80 vs 0.47 in real photos): white
  # a shade down, foil the amber-brown of real aluminised polyimide blankets rather than bright gold
  mats = {'seam': ['metal_plate', [0.40, 0.40, 0.39], 0.2, 0.0, 2700], 'hull_white': ['metal_plate', [0.58, 0.58, 0.56], 0.35, 0.0, 2700], 'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850],
          'alloy': ['metal_plate', [0.55, 0.55, 0.56], 0.35, 1.0, 2700], 'foil_gold': ['metal_plate', [0.61, 0.56, 0.44], 0.25, 1.0, 2700],
          'nozzle_alloy': ['metal_plate', [0.22, 0.21, 0.2], 0.45, 1.0, 8500], 'window_glass': ['metal_plate', [0.03, 0.035, 0.04], 0.1, 0.0, 2500],
          'fabric': ['brown_leather', [0.30, 0.30, 0.32], 0.4, 0.0, 300], 'panel': ['metal_plate', [0.1, 0.1, 0.1], 0.4, 0.0, 2000]}
  isp = ve / G0
  theory = {'principle': 'There is no air on the moon to slow a fall, so the lander brakes on its engine all the way down, hovering on a throttled flame to choose its spot, and leaves its lower half behind as a launch pad when the cabin lifts off.',
            'how': 'The descent engine burns %.1f t of propellant to cancel the %d m/s orbital speed and set down on four legs; the cabin later fires off the descent stage on its own engine, back up to orbit.' % (mp_dn / 1000, round(v)),
            'numbers': {'moon': D['moon'], 'gravity_m_s2': round(g, 3), 'orbit_speed_m_s': round(v), 'descent_dv_m_s': round(dv_dn), 'ascent_dv_m_s': round(dv_up),
                        'isp_s': round(isp), 'area_ratio': round(eps, 1), 'mass_t': round(m0 / 1000, 2), 'ascent_t': round(m_up / 1000, 2), 'thrust_kN': round(F / 1000, 1),
                        'foot_span_m': round(2 * span, 2), 'tip_slope_deg': round(math.degrees(math.atan(span / hcm)), 1), 'cabin_m3': round(cab_vol, 1)}}
  H_all = zc + Hc + 1.6
  out = {'id': D['id'], 'name': D['name'], 'size': round(max(2 * span + 0.9, H_all), 2), 'tris': 120000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'gold insulation foil spacecraft close up', 'control_query': 'industrial metal tank', 'control_scan': 'wooden_ladder', 'invention': True},
         'fit': {'form': 'assembly', 'item_type': 'spacecraft_lander', 'shape_bar': 'novel', 'bbox_m': [round(2 * span + 0.9, 2), round(2 * span + 0.9, 2), round(H_all, 2)],
                 'density': 2700, 'mass_kg': round(m0 - mp_dn - mp_up), 'payload_kg': crew * 100, 'tol': {'size': 0.25, 'mass': 0.9},
                 'uses': ['board', 'stand', 'open', 'look_out', 'climb', 'drink', 'eat'], 'features': ['hatch', 'window', 'light', 'radio', 'landing_legs', 'ladder', 'air_supply'],
                 'contents': [{'id': 'water_store', 'kind': 'drink', 'name': 'drinking water bags', 'uses': ['open', 'pour', 'drink']},
                              {'id': 'food_store', 'kind': 'food', 'name': 'meal packs', 'uses': ['open', 'heat', 'eat']},
                              {'id': 'suits', 'kind': 'gear', 'name': 'surface suits', 'uses': ['wear']}],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'lander', 'load_kg': crew * 100}, 'theory': theory}}}
  return out

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('LANDER', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
