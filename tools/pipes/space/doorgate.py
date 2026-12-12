# Dimension door gate generator: a ground gate a sealed crossing car drives through into another dimension, sized from
# Veyra's ONE invented rule (minds/dimensions.json 'door', chosen by the owner 12 Dec: a way opens over an aperture while
# the magnetic field energy density everywhere in it is >= 1.6 MJ/m3, i.e. 2.0 T) and real physics for everything
# else. Written as an invention assembly spec (invent/assembly.py) and checked by the minds physics gate itself
# (minds/physics_gate.py door(): face field, current from the supply, rise time 3L/R, I^2 R heating while held, hoop
# stress, volts per turn). Veyra's people design their own; this is one working answer, not a look.
#   python3 doorgate.py DESIGN.json OUT_SPEC.json
# Sizing:
#   - bore: the car's cross-section (width x height) fits inside the clear circle with a margin all round
#   - the weakest field is on the axis at the two faces: B = mu0 N I / (2 sqrt(Ld^2 + a^2)), so the ampere-turns needed
#     grow with the bore; the copper's current density sets the heating: dT = J^2 t / (sigma rho c), t = rise + hold
#   - a winding pack is searched (bar size, turns per layer, layers, supply volts) for the lightest copper that passes
#     every door check; a steel band round it takes the magnetic pressure
#   - the energy a crossing takes (I^2 R over rise + hold, plus the field's 0.5 L I^2 dumped into a resistor after)
#     comes from a flywheel set charged slowly from the grid (sized here: steel rotor, rim speed <= 200 m/s)
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MINDS = os.path.join(os.path.dirname(HERE), 'minds'); sys.path.insert(0, MINDS)
import physics_gate as PG

MU0 = 4e-7 * math.pi
COVER = 0.001   # m of fibre cover on each bar (holds ~3 kV per mm)

def minds_design(a_bore, rw, tpl, layers, volts, feeder_ohm, length_m, speed, cz):
  """The door as the minds pipeline describes it (coil + band + cradles + supply), for its physics gate."""
  re = rw + COVER; pitch = 2.2 * re; Ld = pitch * tpl; r_coil = a_bore + re   # covered bar: copper + 1 mm fibre cover
  ro = r_coil + (2 * layers - 1) * re; Rb = ro + 0.06; xc = 0.6 * Rb; zt = cz - math.sqrt(Rb ** 2 - xc ** 2)   # cradle tops on the band
  return {'id': 'door_gate_check', 'era': 'B', 'name': '(engine names it)', 'mount': 'ground',
          'parts': [{'id': 'winding', 'material': 'copper', 'shape': {'kind': 'coil', 'r_coil': r_coil, 'r_wire': rw, 'pitch': pitch, 'turns': tpl, 'layers': layers},
                     'at': [0, 0, cz], 'rot': [90, 0, 0], 'covered': {'material': 'bast_fibre', 't_m': COVER}},
                    {'id': 'band', 'material': 'stainless_steel', 'shape': {'kind': 'tube', 'r_out': Rb, 'r_in': ro, 'h': Ld}, 'at': [0, 0, cz], 'rot': [90, 0, 0]},
                    {'id': 'cradle_0', 'material': 'granite', 'shape': {'kind': 'box', 'x': 0.5, 'y': Ld + 0.2, 'z': zt}, 'at': [-xc, 0, zt / 2]},
                    {'id': 'cradle_1', 'material': 'granite', 'shape': {'kind': 'box', 'x': 0.5, 'y': Ld + 0.2, 'z': zt}, 'at': [xc, 0, zt / 2]}],
          'joints': [{'id': 'glue_band', 'kind': 'glue', 'a': 'winding', 'b': 'band', 'at': [0, 0, cz - ro], 'fastener': {'material': 'resin'}},
                     {'id': 'seat_0', 'kind': 'mortar', 'a': 'band', 'b': 'cradle_0', 'at': [-xc, 0, zt], 'fastener': {'material': 'lime_mortar'}},
                     {'id': 'seat_1', 'kind': 'mortar', 'a': 'band', 'b': 'cradle_1', 'at': [xc, 0, zt], 'fastener': {'material': 'lime_mortar'}}],
          'moves': [], 'nets': [{'id': 'door', 'kind': 'door', 'coil': 'winding', 'band': 'band', 'supply': {'kind': 'line', 'volts': volts, 'ohm': feeder_ohm},
                                 'crossing': {'length_m': length_m, 'speed_m_s': speed}}],
          'uses': [{'use': 'pass', 'at': [0, -2.0, cz]}], 'claims': {}}

def size_door(D):
  w, h, L, v = D['car_w_m'], D['car_h_m'], D['car_len_m'], D['speed_m_s']
  # the car's box rides centred on the bore; its corners set the clear radius
  a = math.sqrt((w / 2) ** 2 + (h / 2) ** 2) + D.get('margin_m', 0.15)
  # analytic screen with the gate's own formulas (fast), lightest first; then the minds gate itself must pass
  cands = []; cz = D['deck_m'] + h / 2; Rf = D.get('feeder_ohm', 0.0005); MCU = {'sigma': 5.8e7, 'rho': 8960.0, 'c': 385.0}
  for rw in (0.010, 0.012, 0.015, 0.018, 0.022, 0.026, 0.030):
    for tpl in range(6, 61, 2):
      for layers in range(4, 61, 2):
        re = rw + COVER; pitch = 2.2 * re; Ld = pitch * tpl; N = tpl * layers; Aw = math.pi * rw ** 2
        NI = 2 * 2.03 * math.sqrt(Ld ** 2 + a ** 2) / MU0; I = NI / N
        ri, ro = a, a + 2 * layers * re; Lw = 2 * math.pi * (ri + ro) / 2 * N; R = Lw / (MCU['sigma'] * Aw)
        V = I * (R + Rf); cu = MCU['rho'] * Lw * Aw
        if V / N > 2900: continue
        Lind = MU0 * N ** 2 * math.pi * a ** 2 / (Ld + 0.9 * a); t = 3 * Lind / (R + Rf) + (L + Ld) / v
        if I ** 2 * R * t / (cu * MCU['c']) > 140: continue
        if I ** 2 * R * t / (cu * MCU['c']) > 130: continue
        cands.append((cu, rw, tpl, layers, round(V * 1.01, 1)))
  cands.sort(); best = None
  for cu, rw, tpl, layers, V in cands[:60]:
    ro = a + 2 * layers * (rw + COVER); cz = max(D['deck_m'] + h / 2, ro + 0.06 + 0.35)   # the band clears the slab: the deck rises to the axis
    md = minds_design(a, rw, tpl, layers, V, Rf, L, v, cz); r = PG.check(md)
    if r['verdict'] != 'PASS': continue
    pitch = 2.2 * (rw + COVER); Ld = pitch * tpl; N = tpl * layers
    Lw = 2 * math.pi * (a + ro) / 2 * N; R = Lw / (5.8e7 * math.pi * rw ** 2)
    best = (cu, dict(a=a, rw=rw, tpl=tpl, layers=layers, V=V, N=N, I=V / (R + Rf), R=R, Ld=Ld, cz=cz, md=md, gate=r)); break
  if best is None: raise SystemExit('DOORGATE: no winding passes the door checks for this car')
  return best[1]

def spec(D):
  S = size_door(D); a, rw, tpl, layers, Ld, cz = S['a'], S['rw'], S['tpl'], S['layers'], S['Ld'], S['cz']
  comp = S['gate']['computed']; ri = a; ro = a + 2 * layers * (rw + COVER); band_t = 0.06; Rb = ro + band_t
  P_W = comp['door.power_MW'] * 1e6; hold = comp['door.hold_s']; Lind = MU0 * S['N'] ** 2 * math.pi * a ** 2 / (Ld + 0.9 * a)
  rise = 3 * Lind / (S['R'] + D.get('feeder_ohm', 0.0005)); E_J = P_W * (rise + hold) + 0.5 * Lind * S['I'] ** 2
  # flywheel store: solid steel disc, rim speed <= 200 m/s, energy 0.25 m v^2 (solid disc), charged over a quarter hour
  vrim = 200.0; m_fw = E_J * 1.3 / (0.25 * vrim ** 2); R_fw = math.sqrt(m_fw / (7850 * math.pi * 0.6)) if m_fw > 0 else 0.5; R_fw = max(R_fw, 0.6)
  h_fw = m_fw / (7850 * math.pi * R_fw ** 2)
  deck = cz - D['car_h_m'] / 2; Y0 = -Ld / 2
  parts, joints = [], []
  def Pt(**k): parts.append(k); return k['id']
  def J(**k): k.setdefault('material', 'stainless'); joints.append(k)   # non-magnetic fastenings: the field yanks iron bolts
  # foundation slab under the whole gate, the approach deck the car drives along (through the bore), ramps at each end
  deck_len = Ld + 2 * D.get('approach_m', 6.0); th = math.radians(D.get('ramp_deg', 8.0)); rise_ = deck - 0.3; Lr = rise_ / math.tan(th)
  slab_len = deck_len + 2 * Lr * math.cos(th) + 1.0
  hw = max(3.6, 2 * R_fw + 1.2); hx = Rb + 0.8 + hw / 2; x_lo, x_hi = -(Rb + 3.3), hx + hw / 2 + 0.6; slab_w = x_hi - x_lo
  Pt(id='slab', name='foundation slab', shape='plate', material='concrete', c=[(x_lo + x_hi) / 2, 0, 0.15], size=[slab_w, slab_len, 0.3], bevel=0.02)
  Pt(id='deck', name='crossing deck (aluminium: no iron near a 2 T field)', shape='plate', material='alloy_deck', c=[0, 0, deck - 0.05], size=[D['car_w_m'], deck_len, 0.1], bevel=0.05)
  for s_ in (-1, 1):
    for q, yq in enumerate((Ld / 2 + 1.0, Ld / 2 + 3.2, deck_len / 2 - 0.4)):
      pid = Pt(id='deck_pier_%s%d' % ('n' if s_ > 0 else 's', q), name='deck pier', shape='plate', material='concrete', c=[0, s_ * yq, (0.3 + deck - 0.1) / 2], size=[D['car_w_m'] - 0.2, 0.5, deck - 0.1 - 0.3], bevel=0.02)
      J(id=pid + '_seat', a=pid, b='slab', kind='glue', at=[0, s_ * yq, 0.3])
      J(id=pid + '_bolt', a='deck', b=pid, kind='bolt', at=[0.3, s_ * yq, deck - 0.1], axis=[0, 0, 1], d=0.03)
    # approach ramp down to the slab at %.0f deg (a loaded car climbs it on its own motors)
    ye = s_ * deck_len / 2; ym = ye + s_ * Lr * math.cos(th) / 2
    rid = Pt(id='ramp_%s' % ('n' if s_ > 0 else 's'), name='approach ramp', shape='plate', material='alloy_deck', c=[0, ym, (deck + 0.3) / 2 - 0.05 / math.cos(th)],
             size=[Lr, D['car_w_m'], 0.1], pitch=s_ * math.degrees(th), yaw=90.0, bevel=0.05)
    J(id=rid + '_deck', a=rid, b='deck', kind='glue', at=[0, ye, deck - 0.05])
    J(id=rid + '_foot', a=rid, b='slab', kind='glue', at=[0, ye + s_ * Lr * math.cos(th), 0.3])
  # the winding: covered copper bar, wound into a short thick coil round the bore, resin-faced, inside a steel band
  Pt(id='winding', name='door winding (%d turns, %.0f mm covered copper bar)' % (S['N'], 2 * rw * 1000), shape='tube', material='winding',
     p0=[0, Y0, cz], p1=[0, Y0 + Ld, cz], r=ro, wall=ro - ri)
  Pt(id='band', name='stainless steel band', shape='tube', material='stainless', p0=[0, Y0 - 0.03, cz], p1=[0, Y0 + Ld + 0.03, cz], r=Rb, wall=band_t)
  J(id='band_glue', a='winding', b='band', kind='glue', at=[0, 0, cz + ro])
  Pt(id='liner', name='bore liner', shape='tube', material='liner', p0=[0, Y0 - 0.02, cz], p1=[0, Y0 + Ld + 0.02, cz], r=ri, wall=0.012)
  J(id='liner_glue', a='liner', b='winding', kind='glue', at=[0, 0, cz - ri])
  # cradles: two stone saddles under the band, on the slab
  for k, x in enumerate((-0.62 * Rb, 0.62 * Rb)):
    ztop = cz - math.sqrt(Rb ** 2 - x ** 2)
    pid = Pt(id='cradle_%d' % k, name='cradle %d' % k, shape='block', material='concrete', c=[x, 0, (0.3 + ztop) / 2 + 0.02], size=[0.8, Ld + 0.4, ztop - 0.3 + 0.04], bevel=0.03)
    J(id=pid + '_seat', a=pid, b='slab', kind='glue', at=[x, 0, 0.3])
    J(id=pid + '_band', a=pid, b='band', kind='glue', at=[x, 0, ztop])
  # feeder: two copper bus bars from lugs on the winding's two faces across to the switch house beside the gate
  Pt(id='switch_house', name='switch and flywheel house', shape='block', material='house', c=[hx, 0, 0.3 + 1.6], size=[hw, hw, 3.2], bevel=0.02)
  J(id='house_seat', a='switch_house', b='slab', kind='glue', at=[hx, 0, 0.3])
  # a steel door on the house's far side (switchgear and flywheel are serviced from there, away from the field)
  Pt(id='house_door', name='house door', shape='plate', material='steel', c=[hx + hw / 2 + 0.03, 0.0, 0.3 + 1.05], size=[0.05, 1.0, 2.0], bevel=0.05)
  J(id='house_door_hinge', a='switch_house', b='house_door', kind='hinge', at=[hx + hw / 2 + 0.03, -0.5, 0.3 + 1.05], axis=[0, 0, 1], d=0.03, material='steel', moves={'range_deg': [0, 100]})
  xm = (ri + ro) / 2
  for k, s_ in enumerate((-1, 1)):
    yf = s_ * Ld / 2; yb = yf + s_ * 0.12
    lid = Pt(id='lug_%d' % k, name='winding lug %d' % k, shape='block', material='copper', c=[xm, yf + s_ * 0.06, cz], size=[0.22, 0.12, 0.22])
    J(id=lid + '_braze', a=lid, b='winding', kind='glue', at=[xm, yf, cz])
    bid = Pt(id='busbar_%d' % k, name='bus bar %d' % k, shape='rod', material='copper', p0=[xm - 0.08, yb, cz], p1=[hx - hw / 2, yb, cz], r=0.05)
    J(id=bid + '_lug', a=bid, b=lid, kind='bolt', at=[xm + 0.04, yb, cz], axis=[0, 0, 1], d=0.03)
    J(id=bid + '_entry', a=bid, b='switch_house', kind='glue', at=[hx - hw / 2, yb, cz])
    xp = (xm + hx - hw / 2) / 2 + 0.3                     # an insulator post carries the bar's weight half way
    sid = Pt(id='bus_post_%d' % k, name='bus bar post %d' % k, shape='rod', material='insulator', p0=[xp, yb, 0.3], p1=[xp, yb, cz - 0.05], r=0.08)
    J(id=sid + '_seat', a=sid, b='slab', kind='glue', at=[xp, yb, 0.3])
    J(id=sid + '_clamp', a=sid, b=bid, kind='glue', at=[xp, yb, cz - 0.05])
  # cooling: the winding stores each crossing's heat; a water loop carries it to a cooler between crossings
  for k, y in enumerate((Y0 + Ld * 0.3, Y0 + Ld * 0.7)):
    pid = Pt(id='coolant_%d' % k, name='coolant pipe %d' % k, shape='rod', material='stainless', p0=[-Rb + 0.02, y, cz + 0.3], p1=[-Rb - 1.6, y, cz + 0.3], r=0.05)
    J(id=pid + '_weld', a=pid, b='band', kind='weld', at=[-Rb + 0.01, y, cz + 0.3], axis=[1, 0, 0], d=0.03, material='stainless')
  Pt(id='cooler', name='water cooler', shape='block', material='steel_deck', c=[-Rb - 2.3, 0, 0.3 + 1.3], size=[1.4, Ld + 1.2, 2.6], bevel=0.03)
  J(id='cooler_seat', a='cooler', b='slab', kind='glue', at=[-Rb - 2.3, 0, 0.3])
  for k in range(2): J(id='coolant_%d_in' % k, a='coolant_%d' % k, b='cooler', kind='weld', at=[-Rb - 1.6, Y0 + Ld * (0.3 + 0.4 * k), cz + 0.3], axis=[1, 0, 0], d=0.03, material='stainless')
  # warning lamps on posts at both ends: the field (2 T) pulls loose iron; nobody on the deck unless crossing
  for k, s_ in enumerate((-1, 1)):
    y = s_ * (Ld / 2 + 3.4)
    pid = Pt(id='lamp_post_%d' % k, name='lamp post %d' % k, shape='rod', material='steel', p0=[D['car_w_m'] / 2 + 0.5, y, 0.3], p1=[D['car_w_m'] / 2 + 0.5, y, 3.2], r=0.06)
    J(id=pid + '_seat', a=pid, b='slab', kind='glue', at=[D['car_w_m'] / 2 + 0.5, y, 0.3])
    lid = Pt(id='lamp_%d' % k, name='warning lamp %d' % k, shape='lathe', material='lamp_amber', p0=[D['car_w_m'] / 2 + 0.5, y, 3.2], axis=[0, 0, 1], profile=[[0.002, 0.0], [0.14, 0.0], [0.14, 0.18], [0.002, 0.24]], wall=0.01)
    J(id=lid + '_weld', a=lid, b=pid, kind='weld', at=[D['car_w_m'] / 2 + 0.5, y, 3.2], axis=[0, 0, 1], d=0.03, material='steel')
  mats = {'winding': ['metal_plate', [0.30, 0.16, 0.08], 0.4, 0.0, 8000],     # resin-faced copper pack (amber varnish over copper)
          'copper': ['metal_plate', [0.72, 0.42, 0.28], 0.3, 1.0, 8960], 'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850], 'stainless': ['metal_plate', [0.46, 0.46, 0.45], 0.25, 1.0, 7900],
          'steel_deck': ['metal_plate', [0.32, 0.32, 0.31], 0.5, 1.0, 7850], 'alloy_deck': ['metal_plate', [0.5, 0.5, 0.5], 0.5, 1.0, 2700], 'concrete': ['rock_face', [0.33, 0.32, 0.30], 0.4, 0.0, 2400],
          'liner': ['metal_plate', [0.40, 0.39, 0.35], 0.3, 0.0, 1800], 'insulator': ['rock_face', [0.55, 0.32, 0.22], 0.3, 0.0, 2400],
          'lamp_amber': ['metal_plate', [0.75, 0.45, 0.08], 0.2, 0.0, 2500],
          'house': ['rock_face', [0.33, 0.32, 0.30], 0.4, 0.0, 450]}   # a walled house is mostly air: mean density of walls + roof + floor
  # winding density: copper share of the pack (round bar in a square-ish pitch) x copper density
  fill = math.pi * rw ** 2 / ((2.2 * (rw + COVER)) * (2 * (rw + COVER))); mats['winding'][4] = round(8960 * fill + 1200 * (1 - fill))
  cu_kg = S['gate']['mass_kg']
  theory = {'principle': 'A way to the other dimension opens over a hole while the magnetic field everywhere in it is at least 2.0 tesla (the one rule Veyra\'s people found by experiment). So the gate is a short, thick coil of covered copper bar round a hole the car fits through: the field is weakest on the axis at the two faces, and the copper must carry enough current there without overheating while the car passes.',
            'how': 'Close the switch: %.0f V drives %.1f kA through %d turns; the field rises in %.1f s, holds %.1f s while the %.1f m car crosses at %.1f m/s, then the switch dumps the stored field into a resistor. A %.0f t steel flywheel stores the %.0f MJ each crossing takes and recharges from the grid.' % (S['V'], S['I'] / 1000, S['N'], rise, hold, D['car_len_m'], D['speed_m_s'], m_fw / 1000, E_J / 1e6),
            'numbers': {'rule_T': 2.0, 'B_faces_T': round(comp['door.B_T'], 3), 'bore_m': round(2 * a, 3), 'turns': S['N'], 'bar_mm': round(2 * rw * 1000, 1),
                        'turns_per_layer': tpl, 'layers': layers, 'winding_length_m': round(Ld, 3), 'volts': S['V'], 'current_kA': round(S['I'] / 1000, 2),
                        'power_MW': round(comp['door.power_MW'], 1), 'rise_s': round(rise, 2), 'hold_s': round(hold, 2), 'energy_MJ': round(E_J / 1e6, 1),
                        'field_energy_MJ': round(comp['door.energy_MJ'], 1), 'flywheel_t': round(m_fw / 1000, 1), 'flywheel_d_m': round(2 * R_fw, 2),
                        'flywheel_h_m': round(h_fw, 2), 'gate_mass_t': round(cu_kg / 1000, 2), 'car_w_m': D['car_w_m'], 'car_h_m': D['car_h_m'],
                        'car_len_m': D['car_len_m'], 'speed_m_s': D['speed_m_s'], 'deck_m': deck},
            'physics_gate': {'verdict': S['gate']['verdict'], 'notes': [n for n in S['gate'].get('notes', []) if 'door' in n][:8]}}
  def vol(p):
    if p['shape'] in ('plate', 'block', 'plank'): return p['size'][0] * p['size'][1] * p['size'][2]
    if p['shape'] == 'rod': return math.pi * p['r'] ** 2 * math.dist(p['p0'], p['p1'])
    if p['shape'] == 'tube': return math.pi * (p['r'] ** 2 - (p['r'] - p['wall']) ** 2) * math.dist(p['p0'], p['p1'])
    return 0.0   # lamp shells: grams
  bom_kg = sum(vol(p) * mats[p['material']][4] for p in parts)
  bx = slab_w; by = slab_len; bz = max(cz + Rb, 3.4)
  out = {'id': D['id'], 'name': D['name'], 'size': round(max(bx, by, bz), 2), 'tris': 90000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'large electromagnet coil copper winding', 'control_query': 'industrial metal tank', 'control_scan': 'propane_tank', 'invention': True},
         'fit': {'form': 'assembly', 'item_type': 'dimension_door', 'shape_bar': 'novel', 'bbox_m': [round(bx, 2), round(by, 2), round(bz, 2)],
                 'density': 3000, 'mass_kg': round(bom_kg), 'tol': {'size': 0.25, 'mass': 0.9},
                 'uses': ['pass', 'open', 'close', 'drive'], 'features': ['warning_lamp', 'switch', 'cooling'],
                 'contents': [{'id': 'log_book', 'kind': 'record', 'name': 'crossing log and field charts', 'uses': ['open', 'read', 'write']}],
                 'door': {'minds_design': S['md'], 'flywheel': {'kg': round(m_fw), 'r_m': round(R_fw, 3), 'h_m': round(h_fw, 3), 'rim_m_s': vrim}, 'ramp_deg': D.get('ramp_deg', 8.0), 'house_w_m': hw, 'car': {k: D[k] for k in ('car_w_m', 'car_h_m', 'car_len_m', 'speed_m_s')}, 'bore_r_m': a, 'axis_z_m': cz, 'deck_m': deck},
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'structure'}, 'theory': theory}}}
  return out

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('DOORGATE', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
