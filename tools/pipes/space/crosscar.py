# Crossing car generator: the sealed car that drives through the dimension door gate (doorgate.py), written as an
# invention assembly spec (invent/assembly.py). Veyra's people design their own; this is one working answer.
#   python3 crosscar.py DESIGN.json OUT_SPEC.json
# Physics (sources):
#   - NO IRON anywhere: the gate holds >= 2 T with a steep gradient at its faces; saturated iron feels F = Ms V dB/dx
#     (Ms ~ 1.7 MA/m: 1 kg of iron in a 2 T/m gradient is pulled with ~430 N), and an electric motor is mostly iron. So
#     the frame is aluminium alloy, the fittings bronze or austenitic (non-magnetic) stainless steel, and the car runs on
#     compressed air: bronze piston air motors in the four hubs, fed from fibre-wound air bottles.
#   - air for driving: isothermal work in the bottles W = p V ln(p / p0), of which an expanding piston motor turns
#     about a quarter into shaft work; rolling resistance Crr m g on hard ground, plus climbing the gate's ramp
#   - air for the crew: the other side's air is unknown, so the cabin is sealed: oxygen bottles (0.84 kg O2 per person
#     per day, NASA BVAD) and a lithium hydroxide CO2 absorber (1.09 kg LiOH per kg CO2, ~1.0 kg CO2 per person per day)
#   - it must fit the gate's car envelope (width, height, length) and cross at the gate's speed
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

FERRO = {'steel', 'iron', 'hematite', 'lodestone', 'pyrite'}   # (invent MATS) magnetic or iron-bearing stuff

def numbers(D, gate):
  car = gate['fit']['door']['car']; g = 9.81
  m = D['empty_kg'] + D['crew'] * 90 + D.get('cargo_kg', 100)
  # air bottles: n x (r, len) at p
  nb, rb, lb, p = D['bottles'], D['bottle_r_m'], D['bottle_len_m'], D['bottle_bar'] * 1e5
  Vin = nb * math.pi * (rb - 0.012) ** 2 * (lb - 2 * 0.012)       # fibre wall ~12 mm
  W = p * Vin * math.log(p / 1e5); shaft = 0.25 * W
  crr = D.get('rolling_coeff', 0.02); ramp = math.radians(gate['fit']['door'].get('ramp_deg', 8.0))
  climb = m * g * gate['fit']['door']['deck_m']                    # up onto the deck (each way)
  range_km = (shaft - 2 * climb) / (crr * m * g) / 1000
  P_ramp = m * g * (math.sin(ramp) + crr) * car['speed_m_s']        # power to climb the ramp at crossing speed
  # crew air
  o2 = D['o2_bottles'] * math.pi * D['o2_r_m'] ** 2 * D['o2_len_m'] * 0.9 * D['o2_bar'] * 1.43   # kg O2 (1.43 kg/m3 at 1 bar)
  lioh = D['lioh_kg']; hours = min(o2 / (D['crew'] * 0.84 / 24), lioh / 1.09 / (D['crew'] * 1.0 / 24))
  return dict(m=m, Vin=Vin, W=W, shaft=shaft, range_km=range_km, P_ramp=P_ramp, o2_kg=o2, hours=hours, car=car, ramp_deg=math.degrees(ramp))

def spec(D):
  gate = json.load(open(os.path.join(HERE, 'specs', D['gate'] + '.json'))); N = numbers(D, gate); car = N['car']
  W_, H_, L_ = car['car_w_m'], car['car_h_m'], car['car_len_m']
  Dw = D['wheel_d_m']; bw = 0.24; zax = Dw / 2; wb = L_ - Dw - 0.2; track = W_ - bw
  zf = zax + 0.12; Rc = (H_ - zf - 0.1 - 0.03) / 2; zc = zf + 0.1 + Rc   # cabin: a sealed shell on the chassis, its panel joins (+20 mm) reach the car height
  Lc = L_ - 0.3
  parts, joints = [], []
  def Pt(**k): parts.append(k); return k['id']
  def J(**k): k.setdefault('material', 'bronze'); joints.append(k)   # every fastener bronze unless said: no iron
  Pt(id='chassis', name='chassis floor (aluminium honeycomb sandwich)', shape='plank', material='honeycomb', c=[0, 0, zf], size=[wb + 0.5, track - 2 * (bw / 2 + 0.1), 0.1])
  for i, (x, y) in enumerate(((wb / 2, 1), (wb / 2, -1), (-wb / 2, 1), (-wb / 2, -1))):
    yo = y * (track / 2); ys = y * (track / 2 - bw / 2 - 0.05); n = i + 1
    hub = Pt(id='hub%d' % n, name='hub air motor %d (bronze)' % n, shape='rod', material='bronze', p0=[x, ys - y * 0.2, zax], p1=[x, yo, zax], r=0.075)
    arm = Pt(id='arm%d' % n, name='suspension arm %d' % n, shape='rod', material='alloy', p0=[x, ys - y * 0.2, zax + 0.02], p1=[x, ys - y * 0.2, zf - 0.04], r=0.045)
    J(id='arm%d_weld' % n, a=arm, b='chassis', kind='weld', at=[x, ys - y * 0.2, zf - 0.05], axis=[0, 0, 1], d=0.03, material='alloy')
    J(id='hub%d_braze' % n, a=hub, b=arm, kind='weld', at=[x, ys - y * 0.2, zax + 0.06], axis=[0, 0, 1], d=0.03, material='bronze')
    wid = Pt(id='wheel%d' % n, name='wheel %d' % n, shape='lathe', material='tyre', p0=[x, yo - y * bw / 2, zax], axis=[0, y, 0], sides=40,
             profile=[[0.022, 0.0], [Dw / 2 - 0.05, 0.0], [Dw / 2, 0.05], [Dw / 2, bw - 0.05], [Dw / 2 - 0.05, bw], [0.022, bw]], wall=0.03)
    J(id='wheel%d_axle' % n, a=hub, b=wid, kind='axle', at=[x, yo - y * 0.06, zax], axis=[0, 1, 0], d=0.05, material='stainless', moves={'range_deg': [0, 360]})
  # sealed cabin: aluminium pressure shell (domed ends), front window, rear hatch on a bronze hinge
  prof = [[0.05, 0.0], [Rc * 0.75, 0.05], [Rc, 0.3], [Rc, Lc - 0.3], [Rc * 0.75, Lc - 0.05], [0.05, Lc]]
  Pt(id='cabin', name='sealed cabin', shape='lathe', material='hull_white', p0=[-Lc / 2, 0, zc], axis=[1, 0, 0], sides=48, profile=prof, wall=0.006)
  for k, y in enumerate((0.35, -0.35)):
    cid = Pt(id='cradle%d' % (k + 1), name='cabin saddle %d (glass fibre: no eddies in the gate)' % (k + 1), shape='plank', material='gfrp', c=[(k - 0.5) * 1.4, 0, zf + 0.05 + 0.05], size=[0.12, 2 * Rc * 0.7, 0.1])
    J(id=cid + '_weld', a=cid, b='chassis', kind='bolt', at=[(k - 0.5) * 1.4, 0.2, zf + 0.05], axis=[0, 0, 1], d=0.016, material='bronze')
    J(id=cid + '_cabin', a=cid, b='cabin', kind='glue', at=[(k - 0.5) * 1.4, 0, zc - Rc])
  Pt(id='window', name='front window', shape='disc', material='glass', c=[Lc / 2 + 0.012, 0, zc + 0.05], r=0.32, t=0.03, axis=[1, 0, 0])
  J(id='window_seal', a='window', b='cabin', kind='glue', at=[Lc / 2 - 0.003, 0, zc + 0.05])
  Pt(id='hatch', name='rear hatch', shape='disc', material='alloy', c=[-Lc / 2 - 0.012, 0, zc], r=0.36, t=0.03, axis=[1, 0, 0])
  J(id='hatch_hinge', a='cabin', b='hatch', kind='hinge', at=[-Lc / 2 - 0.012, -0.36, zc], axis=[0, 0, 1], d=0.025, material='bronze', moves={'range_deg': [0, 100]})
  # shell panel joins (rolled sheet sections) and side portholes so the crew can see the ground beside the wheels
  # (13 Dec, by eye: one seamless blank cylinder read as a toy)
  for q, x in enumerate((-Lc / 6, Lc / 6)):
    Pt(id='cjoin%d' % (q + 1), name='cabin panel join %d' % (q + 1), shape='tube', material='seam', p0=[x - 0.02, 0, zc], p1=[x + 0.02, 0, zc], r=Rc + 0.02, wall=0.02)
    J(id='cjoin%d_weld' % (q + 1), a='cjoin%d' % (q + 1), b='cabin', kind='weld', at=[x, 0, zc + Rc + 0.002], axis=[0, 0, 1], d=0.01, material='stainless')
  for q, y in enumerate((1, -1)):
    Pt(id='port%d' % (q + 1), name='side porthole %d' % (q + 1), shape='disc', material='glass', c=[Lc / 6 + 0.45, y * (Rc + 0.01), zc + 0.12], r=0.14, t=0.025, axis=[0, 1, 0])
    J(id='port%d_seal' % (q + 1), a='port%d' % (q + 1), b='cabin', kind='glue', at=[Lc / 6 + 0.45, y * (Rc - 0.002), zc + 0.12])
  # inside: two seats, controls, oxygen bottles and the CO2 absorber
  for k, y in enumerate((0.33, -0.33)):
    s_ = Pt(id='seat%d' % (k + 1), name='seat %d' % (k + 1), shape='plank', material='seat_fabric', c=[0.2, y, zc - Rc + 0.45], size=[0.5, 0.48, 0.08])
    Pt(id='back%d' % (k + 1), name='seat back %d' % (k + 1), shape='plank', material='seat_fabric', c=[-0.06, y, zc - Rc + 0.78], size=[0.08, 0.48, 0.6])
    l_ = Pt(id='seatpost%d' % (k + 1), name='seat post %d' % (k + 1), shape='rod', material='gfrp', p0=[0.2, y, zc - Rc + 0.1], p1=[0.2, y, zc - Rc + 0.41], r=0.04)
    J(id='seatpost%d_floor' % (k + 1), a=l_, b='cabin', kind='glue', at=[0.2, y, zc - Rc + 0.1])
    J(id='seat%d_bolt' % (k + 1), a=s_, b=l_, kind='bolt', at=[0.2, y, zc - Rc + 0.43], axis=[0, 0, 1], d=0.01)
    J(id='back%d_glue' % (k + 1), a='back%d' % (k + 1), b=s_, kind='glue', at=[-0.06, y, zc - Rc + 0.49])
  Pt(id='console', name='controls and air gauges', shape='plank', material='console', c=[Lc / 2 - 0.55, 0, zc - 0.15], size=[0.25, 0.7, 0.3])
  Pt(id='console_post', name='console post', shape='rod', material='gfrp', p0=[Lc / 2 - 0.55, 0, zc - Rc + 0.004], p1=[Lc / 2 - 0.55, 0, zc - 0.3], r=0.04)
  J(id='cpost_floor', a='console_post', b='cabin', kind='glue', at=[Lc / 2 - 0.55, 0, zc - Rc + 0.006])
  J(id='cpost_top', a='console_post', b='console', kind='glue', at=[Lc / 2 - 0.55, 0, zc - 0.3])
  for k, y in enumerate((0.45, -0.45)):
    oid = Pt(id='o2_%d' % (k + 1), name='oxygen bottle %d' % (k + 1), shape='rod', material='air_bottle', p0=[-Lc / 2 + 0.5, y, zc - Rc + 0.25], p1=[-Lc / 2 + 0.5 + D['o2_len_m'], y, zc - Rc + 0.25], r=D['o2_r_m'])
    J(id=oid + '_strap', a=oid, b='cabin', kind='glue', at=[-Lc / 2 + 0.7, y, zc - Rc + 0.25 - D['o2_r_m']])
  lb = D['lioh_kg'] / 450.0; Pt(id='lioh', name='CO2 absorber (lithium hydroxide %.0f kg)' % D['lioh_kg'], shape='plank', material='lioh_can', c=[-Lc / 2 + 0.7, 0, zc - Rc + 0.008 + max(lb / 0.09, 0.2) / 2], size=[0.3, 0.3, max(lb / 0.09, 0.2)])
  J(id='lioh_glue', a='lioh', b='cabin', kind='glue', at=[-Lc / 2 + 0.7, 0, zc - Rc + 0.008])
  # driving air: fibre-wound bottles along the chassis sides, between the wheels, piped to the hub motors
  for k in range(D['bottles']):
    y = (1 if k % 2 == 0 else -1) * (D['bottle_r_m'] + 0.04 + (k // 2) * (2 * D['bottle_r_m'] + 0.06))   # side by side across the floor
    bid = Pt(id='air%d' % (k + 1), name='air bottle %d (%d bar)' % (k + 1, D['bottle_bar']), shape='rod', material='air_bottle',
             p0=[-D['bottle_len_m'] / 2, y, zf - 0.05 - D['bottle_r_m']], p1=[D['bottle_len_m'] / 2, y, zf - 0.05 - D['bottle_r_m']], r=D['bottle_r_m'])
    J(id=bid + '_strap', a=bid, b='chassis', kind='glue', at=[0, y, zf - 0.05])
  # lamps (the far side may be dark), a mast with a radio aerial back to the gate
  for k, y in enumerate((0.55, -0.55)):
    lid = Pt(id='lamp%d' % (k + 1), name='head lamp %d' % (k + 1), shape='lathe', material='lamp_glass', p0=[wb / 2 + 0.25, y, zf + 0.05], axis=[1, 0, 0], profile=[[0.002, 0.0], [0.1, 0.0], [0.1, 0.1], [0.002, 0.14]], wall=0.01)
    J(id=lid + '_bolt', a=lid, b='chassis', kind='glue', at=[wb / 2 + 0.25, y, zf + 0.05])
  mats = {'seam': ['metal_plate', [0.40, 0.40, 0.39], 0.2, 0.0, 2700], 'alloy': ['metal_plate', [0.55, 0.55, 0.56], 0.35, 1.0, 2700], 'stainless': ['metal_plate', [0.5, 0.5, 0.49], 0.25, 1.0, 7900],
          'tyre': ['brown_leather', [0.035, 0.035, 0.035], 0.5, 0.0, 1150], 'composite': ['metal_plate', [0.12, 0.12, 0.13], 0.4, 0.0, 1600], 'gfrp': ['metal_plate', [0.30, 0.31, 0.28], 0.45, 0.0, 1850],
          'hull_white': ['metal_plate', [0.30, 0.33, 0.36], 0.35, 0.0, 2700], 'seat_fabric': ['brown_leather', [0.35, 0.34, 0.30], 0.5, 0.0, 300],
          'panel': ['metal_plate', [0.08, 0.08, 0.08], 0.4, 0.0, 2000], 'console': ['metal_plate', [0.08, 0.08, 0.08], 0.4, 0.0, 450],
          'honeycomb': ['metal_plate', [0.55, 0.55, 0.56], 0.35, 1.0, 250], 'lioh_can': ['metal_plate', [0.62, 0.6, 0.55], 0.4, 1.0, 520],
          'air_bottle': ['metal_plate', [0.12, 0.12, 0.13], 0.4, 0.0, 850], 'lamp_glass': ['metal_plate', [0.85, 0.83, 0.75], 0.1, 0.0, 2500]}
  theory = {'principle': 'The gate\'s field is strong enough to tear iron out of a car, so this car has none: aluminium frame and cabin, bronze and non-magnetic steel fittings, and it runs on compressed air through bronze piston motors in its wheels. The cabin is sealed because nobody knows what air is on the other side.',
            'how': '%d fibre bottles hold %.2f m3 of air at %d bar (%.0f MJ, about a quarter of it reaching the wheels): %.0f km on hard ground after climbing the gate ramp both ways. Oxygen and a lithium hydroxide absorber keep %d people for %.0f hours.' % (D['bottles'], N['Vin'], D['bottle_bar'], N['W'] / 1e6, N['range_km'], D['crew'], N['hours']),
            'numbers': {'gate': D['gate'], 'loaded_kg': N['m'], 'width_m': W_, 'height_m': H_, 'length_m': L_, 'air_m3': round(N['Vin'], 3), 'air_bar': D['bottle_bar'],
                        'air_MJ': round(N['W'] / 1e6, 1), 'shaft_MJ': round(N['shaft'] / 1e6, 1), 'range_km': round(N['range_km'], 1), 'ramp_power_kW': round(N['P_ramp'] / 1000, 1),
                        'push_N': D['push_N'], 'o2_kg': round(N['o2_kg'], 1), 'lioh_kg': D['lioh_kg'], 'crew_hours': round(N['hours'], 1), 'crossing_speed_m_s': car['speed_m_s']}}
  out = {'id': D['id'], 'name': D['name'], 'size': round(L_, 2), 'tris': 80000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'aluminium vehicle body panel', 'control_query': 'industrial metal tank', 'control_scan': 'propane_tank', 'invention': True},
         'fit': {'form': 'assembly', 'item_type': 'crossing_car', 'shape_bar': 'novel', 'bbox_m': [L_, W_, H_], 'density': 600, 'mass_kg': D['empty_kg'],
                 'payload_kg': D['crew'] * 90, 'tol': {'size': 0.25, 'mass': 0.9}, 'uses': ['board', 'sit', 'drive', 'open', 'breathe'],
                 'features': ['seat_belt', 'radio', 'light', 'sealed_cabin'],
                 'contents': [{'id': 'water_store', 'kind': 'drink', 'name': 'water bottles', 'uses': ['open', 'drink']},
                              {'id': 'sample_box', 'kind': 'tool', 'name': 'sealed sample box and tongs', 'uses': ['open', 'store', 'grab']}],
                 'crossing': {'gate': D['gate'], 'ferro': sorted(FERRO), 'design': D},
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'vehicle', 'load_kg': D['crew'] * 90}, 'theory': theory}}}
  return out

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('CROSSCAR', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
