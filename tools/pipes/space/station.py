# Orbital station generator: a crewed station sized from life support, power and heat physics, written as an
# invention assembly spec (invent/assembly.py) like rocket.py. Veyra's people design their own: the layout follows
# from the numbers and the launcher that carries the modules, not from any real station.
#   python3 station.py DESIGN.json OUT_SPEC.json
# Physics and rules (sources):
#   - pressurised volume per person: ~25 m^3 habitable minimum for long stays, 40-60 m^3 comfortable (NASA-STD-3001
#     habitable volume guidance); modules no wider than the launcher's fairing (the rocket design's diameter)
#   - power: ~12-15 kW per person for life support, work and heat (large stations' budgets); solar wing area
#     A = P / (S0 * cell efficiency * sunlit share * pointing/ageing), S0 = Veyra's sunlight (1361 W/m^2)
#   - heat: everything powered ends as heat; radiators, both faces at T, A = P / (2 eps sigma (T^4 - T_sink^4))
#   - orbit: circular speed and period at the design height from the orbits engine's laws (v = sqrt(mu / r))
#   - every module joins through a docking ring with a hatch; wings turn on rotary joints to follow the sun
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
SIGMA = 5.670374419e-8; MU = 3.904e14; RV = 6.340e6   # Veyra (engines/orbits.planet: mu, radius)

def spec(D):
  crew = D['crew']; Rm = D['module_diameter_m'] / 2; Lm = D['module_length_m']
  vol_need = crew * D.get('volume_per_person_m3', 45)
  vol_mod = math.pi * Rm ** 2 * Lm * 0.75                                        # 75 % of a module is free volume
  n_mod = max(2, math.ceil(vol_need / vol_mod))
  P = crew * D.get('kw_per_person', 13.0) * 1000
  S0 = 1361.0; eff = D.get('cell_efficiency', 0.22); sun = 0.62; derate = 0.8
  A_solar = P / sun / (S0 * eff * derate)                                        # wings charge batteries for the night side too
  T = D.get('radiator_K', 285.0); A_rad = P / (2 * 0.88 * SIGMA * (T ** 4 - 210.0 ** 4))
  r = RV + D['orbit_km'] * 1000; v = math.sqrt(MU / r); per = 2 * math.pi * r / v / 60
  parts, joints = [], []
  def Pt(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  Z0 = 12.0                                                                       # station centre height above the photo ground
  # node: a sphere-ish hub (lathe) with docking rings on +x, -x, +y, -y, +z
  nr = Rm * 0.95
  Pt(id='node', name='central node', shape='lathe', material='hull_white', p0=[0, 0, Z0 - nr], axis=[0, 0, 1],
     profile=[[0.002, 0.0]] + [[nr * math.sin(math.radians(a)), nr - nr * math.cos(math.radians(a))] for a in range(10, 171, 10)] + [[0.002, 2 * nr]], wall=0.01, sides=48)
  dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)][:min(4, n_mod)]
  for i, d in enumerate(dirs):
    dv = [d[0], d[1], d[2]]
    c0 = [d[0] * (nr - 0.1), d[1] * (nr - 0.1), Z0]; c1 = [d[0] * (nr + 0.35), d[1] * (nr + 0.35), Z0]
    ring = Pt(id='port%d' % (i + 1), name='docking ring %d' % (i + 1), shape='tube', material='steel', p0=c0, p1=c1, r=0.62, wall=0.06)
    xs_ = math.sqrt(nr ** 2 - 0.59 ** 2)
    J(id='port%d_weld' % (i + 1), a=ring, b='node', kind='weld', at=[d[0] * xs_, d[1] * xs_, Z0 + 0.59], axis=dv, d=0.04, material='steel')
    m0 = [d[0] * (nr + 0.3), d[1] * (nr + 0.3), Z0]; m1 = [d[0] * (nr + 0.3 + Lm), d[1] * (nr + 0.3 + Lm), Z0]
    mod = Pt(id='module%d' % (i + 1), name=['laboratory', 'living quarters', 'galley and stores', 'airlock and workshop'][i], shape='lathe', material='hull_white',
             p0=m0, axis=dv, profile=[[0.6, 0.0], [0.6, 0.25], [Rm * 0.8, 0.45], [Rm, 0.8], [Rm, Lm - 0.6], [Rm * 0.8, Lm - 0.25], [0.6, Lm]], wall=0.02, sides=48)
    for k in range(6):   # bolts round the docking ring (the berthing mechanism)
      a = 2 * math.pi * k / 6; u = [0, 0, 1]; w = [-d[1], d[0], 0]
      rad = [math.cos(a) * u[j] + math.sin(a) * w[j] for j in range(3)]
      at = [m0[j] + 0.62 * rad[j] + dv[j] * 0.03 for j in range(3)]      # radial bolts through the ring wall into the module's end collar
      J(id='berth%d_%d' % (i + 1, k + 1), a=mod, b=ring, kind='bolt', at=at, axis=rad, d=0.016)
    # hatch in the module's end neck, just past the berthing bolts, opening into the module
    hc = [d[0] * (nr + 0.45), d[1] * (nr + 0.45), Z0]
    Pt(id='hatch%d' % (i + 1), name='hatch %d' % (i + 1), shape='disc', material='steel', c=hc, r=0.565, t=0.05, axis=dv)
    J(id='hatch%d_hinge' % (i + 1), a=mod, b='hatch%d' % (i + 1), kind='hinge', at=[hc[0] + (0 if d[0] else 0), hc[1], Z0 + 0.56], axis=[-d[1], d[0], 0], d=0.03, moves={'range_deg': [-90, 0]})
    # micrometeoroid/thermal blanket band (gold-ish foil) and grab rails
    Pt(id='rail%d' % (i + 1), name='handrail %d' % (i + 1), shape='rod', material='rail_yellow', p0=[m0[0] + dv[0] * 1.0, m0[1] + dv[1] * 1.0, Z0 + Rm + 0.03],
       p1=[m0[0] + dv[0] * (Lm - 1.0), m0[1] + dv[1] * (Lm - 1.0), Z0 + Rm + 0.03], r=0.025)
    J(id='rail%d_weld' % (i + 1), a='rail%d' % (i + 1), b=mod, kind='weld', at=[m0[0] + dv[0] * Lm / 2, m0[1] + dv[1] * Lm / 2, Z0 + Rm + 0.01], axis=dv, d=0.04, material='steel')
    # debris blankets are sewn in panels: a darker strapped seam every ~1.3 m round the barrel (p48: plain white tubes)
    ns_ = max(2, int((Lm - 1.6) / 1.3))
    for q in range(ns_):
      sx_ = 0.8 + (Lm - 1.6) * (q + 0.5) / ns_
      sc0 = [m0[j] + dv[j] * (sx_ - 0.04) for j in range(3)]; sc1 = [m0[j] + dv[j] * (sx_ + 0.04) for j in range(3)]
      sid = Pt(id='seam%d_%d' % (i + 1, q + 1), name='blanket seam strap', shape='tube', material='blanket_seam', p0=sc0, p1=sc1, r=Rm + 0.012, wall=0.03)
      J(id=sid + '_glue', a=sid, b=mod, kind='glue', at=[m0[0] + dv[0] * sx_, m0[1] + dv[1] * sx_, Z0 + Rm - 0.005])
    # windows
    wc = [m0[0] + dv[0] * Lm * 0.5, m0[1] + dv[1] * Lm * 0.5, Z0 - Rm * 0.98]
    Pt(id='window%d' % (i + 1), name='window %d' % (i + 1), shape='disc', material='window_glass', c=wc, r=0.22, t=0.06, axis=[0, 0, 1])
    J(id='window%d_seal' % (i + 1), a='window%d' % (i + 1), b=mod, kind='glue', at=wc)
  # living fit-out (in module 2): bunks, galley table, water and food stores
  if n_mod >= 2:
    L2 = nr + 0.3
    for k in range(min(crew, 4)):
      x0 = -(L2 + 1.5 + k * 1.3)
      Pt(id='bunk%d' % (k + 1), name='sleep station %d' % (k + 1), shape='plank', material='fabric', c=[x0, Rm - 0.45, Z0], size=[0.9, 0.12, 2.0])
      J(id='bunk%d_mount' % (k + 1), a='bunk%d' % (k + 1), b='module2', kind='bolt', at=[x0, Rm - 0.4, Z0 + 0.9], axis=[0, 1, 0], d=0.012)
    Pt(id='table', name='galley table', shape='plate', material='panel', c=[-(L2 + Lm - 1.6), 0, Z0 - Rm + 0.85], size=[1.0, 0.8, 0.04])
    Pt(id='table_leg', name='table post', shape='rod', material='steel', p0=[-(L2 + Lm - 1.6), 0, Z0 - Rm + 0.05], p1=[-(L2 + Lm - 1.6), 0, Z0 - Rm + 0.84], r=0.04)
    J(id='table_top', a='table', b='table_leg', kind='bolt', at=[-(L2 + Lm - 1.6), 0, Z0 - Rm + 0.85], axis=[0, 0, 1], d=0.012)
    J(id='table_foot', a='table_leg', b='module2', kind='weld', at=[-(L2 + Lm - 1.6), 0, Z0 - Rm + 0.06], axis=[0, 0, 1], d=0.05, material='steel')
  # truss: along z above the node, wings and radiators on it
  tl = D.get('truss_m', 24.0); zt = Z0 + nr + 0.6
  Pt(id='truss_mast', name='truss mast', shape='rod', material='truss', p0=[0, 0, Z0 + nr - 0.2], p1=[0, 0, zt], r=0.35)
  J(id='mast_weld', a='truss_mast', b='node', kind='weld', at=[0.35, 0, Z0 + math.sqrt(nr ** 2 - 0.35 ** 2)], axis=[0, 0, 1], d=0.05, material='steel')
  Pt(id='truss', name='main truss', shape='plank', material='truss', c=[0, 0, zt + 0.4], size=[0.8, tl, 0.8], bevel=0.05)
  J(id='truss_weld', a='truss', b='truss_mast', kind='weld', at=[0.35, 0, zt], axis=[0, 0, 1], d=0.05, material='steel')
  # each wing: area split in two wings per side, each wing a blanket of cells on a mast, turning on a rotary joint
  n_w = 4; aw = A_solar / n_w; ww = D.get('wing_width_m', 4.5); wl = aw / ww
  for k, side in enumerate((1, -1)):   # one sun-tracking joint at each truss end, a mast carrying two wings, one each side of it
    y0 = side * (tl / 2 + 0.3)
    Pt(id='joint%d' % (k + 1), name='sun-tracking joint %d' % (k + 1), shape='rod', material='steel', p0=[0, y0 - side * 0.4, zt + 0.4], p1=[0, y0 + side * 0.25, zt + 0.4], r=0.32)
    J(id='joint%d_bolt' % (k + 1), a='joint%d' % (k + 1), b='truss', kind='weld', at=[0, side * tl / 2, zt + 0.4 + 0.33], axis=[0, 1, 0], d=0.04, material='steel')
    Pt(id='wing%d_mast' % (k + 1), name='wing mast %d' % (k + 1), shape='rod', material='steel', p0=[0, y0 + side * 0.25, zt + 0.4], p1=[0, y0 + side * (0.25 + wl), zt + 0.4], r=0.08)
    for h, xs in enumerate((1, -1)):
      wid = 'wing%d%s' % (k + 1, 'ab'[h]); xo = xs * (ww / 2 + 0.075)
      Pt(id=wid, name='solar wing', shape='plate', material='solar_cells', c=[xo, y0 + side * (0.25 + wl / 2), zt + 0.4], size=[ww, wl, 0.03])
      J(id=wid + '_root', a=wid, b='wing%d_mast' % (k + 1), kind='weld', at=[xs * 0.08, y0 + side * (0.25 + wl / 2), zt + 0.4], axis=[0, 1, 0], d=0.05, material='steel')
      # the blanket folds for launch: hinge battens split it into panels across its length (the light grid in photos)
      nb_ = max(2, int(wl / 2.5))
      for q in range(nb_):
        yb_ = y0 + side * (0.25 + wl * (q + 1) / (nb_ + 1))
        bid = Pt(id='%s_batten%d' % (wid, q + 1), name='panel hinge batten', shape='plank', material='cell_frame', c=[xo, yb_, zt + 0.4 + 0.02], size=[ww, 0.05, 0.02], bevel=0.05)
        J(id=bid + '_glue', a=bid, b=wid, kind='glue', at=[xo, yb_, zt + 0.4 + 0.012])
    J(id='wing%d_turn' % (k + 1), a='joint%d' % (k + 1), b='wing%d_mast' % (k + 1), kind='axle', at=[0, y0 + side * 0.1, zt + 0.4], axis=[0, 1, 0], d=0.12,
      material='steel', moves={'range_deg': [-90, 90]})
  # radiators: hang below the truss near its middle, edge-on to the sun
  rw = 3.0; rl = A_rad / 2 / rw
  for k, side in enumerate((1, -1)):
    yc = side * tl * 0.22
    Pt(id='radiator%d' % (k + 1), name='radiator %d' % (k + 1), shape='plate', material='radiator_white', c=[0, yc, zt + 0.8 + rl / 2], size=[0.04, rw, rl])
    J(id='radiator%d_mount' % (k + 1), a='radiator%d' % (k + 1), b='truss', kind='weld', at=[0, yc, zt + 0.8], axis=[0, 0, 1], d=0.05, material='steel')
    for q in range(4):   # coolant tubes run the length of each panel, both faces (ribs that catch the light)
      yq = yc + rw * (q - 1.5) / 4.5
      for f_, fx in enumerate((1, -1)):
        rid_ = Pt(id='radiator%d_tube%d%s' % (k + 1, q + 1, 'ab'[f_]), name='coolant tube', shape='rod', material='steel', p0=[fx * 0.03, yq, zt + 0.85], p1=[fx * 0.03, yq, zt + 0.75 + rl], r=0.015)
        J(id=rid_ + '_weld', a=rid_, b='radiator%d' % (k + 1), kind='weld', at=[fx * 0.018, yq, zt + 0.8 + rl / 2], axis=[0, 0, 1], d=0.01, material='steel')
  # p48 space5 photo: hull crops too bright (luma z +2) and plain (detail z -2.3). Real module skins in orbit are
  # quilted fabric debris blankets, off-white, a shade below the old 0.70 tint (a fabric scan tried 12 Dec baked too
  # bright for glb_audit albedo, so the plate scan stays with a dimmer tint).
  # Cell arrays read blue-grey with a white grid (~0.08-0.12 reflectance), not near-black.
  mats = {'hull_white': ['metal_plate', [0.58, 0.58, 0.56], 0.4, 0.0, 2700], 'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850],
          'rail_yellow': ['metal_plate', [0.55, 0.42, 0.08], 0.3, 0.0, 2700], 'window_glass': ['metal_plate', [0.03, 0.035, 0.04], 0.1, 0.0, 2500],
          'fabric': ['brown_leather', [0.30, 0.30, 0.32], 0.4, 0.0, 300], 'panel': ['metal_plate', [0.1, 0.1, 0.1], 0.4, 0.0, 2000],
          'truss': ['metal_plate', [0.45, 0.45, 0.44], 0.5, 1.0, 140],   # open lattice: ~5 % of the box is metal
          'solar_cells': ['metal_plate', [0.08, 0.10, 0.18], 0.5, 0.0, 2300],   # (13 Dec: was swallowed by the comment above; the wings fell back to a default)
          'blanket_seam': ['metal_plate', [0.40, 0.40, 0.39], 0.3, 0.0, 400],   # stitched blanket edges and straps: a shade darker than the skin
          'cell_frame': ['metal_plate', [0.62, 0.62, 0.60], 0.3, 1.0, 2700],     # wing hinge battens between cell panels
          'radiator_white': ['metal_plate', [0.50, 0.50, 0.49], 0.3, 0.0, 2700]}
  theory = {'principle': 'Nothing holds the station up: it falls round Veyra all the time, moving sideways fast enough that the ground curves away beneath it as quickly as it falls. Sunlight on cell blankets makes its power, and every watt ends as heat that only glowing panels can throw away into the dark.',
            'how': '%d modules of air at the pressure of Veyra\'s ground join at a node through docking rings and hatches. The wings turn on their joints to face the sun each orbit; the radiators stay edge-on to it.' % n_mod,
            'numbers': {'crew': crew, 'modules': n_mod, 'pressurised_m3': round(n_mod * vol_mod / 0.75, 1), 'habitable_m3': round(n_mod * vol_mod, 1), 'power_kw': round(P / 1000, 1),
                        'solar_m2': round(A_solar, 1), 'radiator_m2': round(A_rad, 1), 'orbit_km': D['orbit_km'], 'speed_m_s': round(v), 'period_min': round(per, 1)}}
  ext = 2 * (nr + 0.3 + Lm)
  out = {'id': D['id'], 'name': D['name'], 'size': round(max(ext, tl + 2 * (wl + 0.6)), 2), 'tris': 200000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'space station in orbit | nasa:International Space Station', 'control_query': 'industrial metal tank', 'control_scan': 'wooden_ladder', 'invention': True},
         'fit': {'form': 'assembly', 'item_type': 'space_station', 'world_kind': 'orbital', 'shape_bar': 'novel', 'bbox_m': [round(ext, 2), round(tl + 2 * (wl + 0.6), 2), round(zt + 1.2 + rl, 2)],
                 'density': 2700, 'mass_kg': D.get('mass_kg', 60000), 'payload_kg': crew * 100, 'tol': {'size': 0.2, 'mass': 0.8},
                 'uses': ['board', 'sleep', 'eat', 'drink', 'look_out', 'dock', 'open'], 'features': ['hatch', 'window', 'light', 'radio', 'air_supply', 'galley', 'toilet'],
                 'contents': [{'id': 'water_store', 'kind': 'drink', 'name': 'drinking water bags', 'uses': ['open', 'pour', 'drink']},
                              {'id': 'food_store', 'kind': 'food', 'name': 'meal packs', 'uses': ['open', 'heat', 'eat']},
                              {'id': 'oxygen', 'kind': 'supply', 'name': 'oxygen generator', 'uses': ['breathe']}],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'station', 'load_kg': crew * 100}, 'theory': theory}}}
  return out

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  n = out['fit']['assembly']['theory']['numbers']; print('STATION', D['id'], json.dumps(n))
