# Crewed moon rover generator: an open two-seat surface car for an airless moon, sized from the moon's gravity and its
# dust soil, written as an invention assembly spec (invent/assembly.py). Veyra's people design their own.
#   python3 rover.py DESIGN.json OUT_SPEC.json
# Physics (sources):
#   - weight on the moon W = m g (physics.moon_params); wheels sized so ground pressure stays under the loose dust's
#     safe bearing ~ 7 kPa (Bekker terramechanics; lunar regolith bearing ~ 5-10 kPa near the surface):
#     contact patch per wheel A = W / (4 p), patch ~ 0.25 D x width for a soft mesh tyre
#   - top speed held where a bump of height h does not throw the car: v_max ~ sqrt(g D) x 1.6 (Froude limit on low
#     gravity, so speeds stay slow)
#   - battery for a day's drive: energy = rolling resistance (coefficient ~0.1-0.15 in dust) x W x range / motor efficiency
#   - wheel track wide enough not to roll on a 20 deg side slope: track/2 >= h_cm tan(20 deg + margin)
#   - fenders: dust thrown by the wheels on an airless moon flies far on ballistic arcs and coats everything
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import physics as PH

def spec(D):
  mp_ = PH.moon_params(D['moon']); g = mp_['g']
  m = D.get('empty_kg', 210) + D['crew'] * D.get('suited_person_kg', 160) + D.get('cargo_kg', 60); W = m * g
  p_ok = D.get('soil_kPa', 7.0) * 1000; A = W / 4 / p_ok
  Dw = D.get('wheel_d_m', 0.82); bw = A / (0.25 * Dw); bw = min(max(bw, 0.18), 0.4)
  vmax = 1.6 * math.sqrt(g * Dw); crr = D.get('rolling_coeff', 0.13); rng = D.get('range_km', 60) * 1000
  E = crr * W * rng / 0.8; Wh = E / 3600
  hcm = Dw / 2 + 0.35; track = max(2 * hcm * math.tan(math.radians(20 + 12)), 1.6)
  wb = D.get('wheelbase_m', 2.3); zax = Dw / 2
  parts, joints = [], []
  def Pt(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  zf = zax + 0.12                                                     # chassis frame height
  Pt(id='chassis', name='chassis floor (aluminium honeycomb)', shape='plank', material='honeycomb', c=[0, 0, zf], size=[wb + 0.5, track - 2 * (bw + 0.12), 0.08])
  for i, (x, y) in enumerate(((wb / 2, 1), (wb / 2, -1), (-wb / 2, 1), (-wb / 2, -1))):
    yo = y * (track / 2); ys = y * (track / 2 - bw / 2 - 0.06)
    # stub axle housing (hub motor) welded to the chassis edge, the wheel turns on it
    hub = Pt(id='hub%d' % (i + 1), name='hub motor %d' % (i + 1), shape='rod', material='hub', p0=[x, ys - y * 0.25, zax], p1=[x, yo, zax], r=0.09)
    arm = Pt(id='arm%d' % (i + 1), name='suspension arm %d' % (i + 1), shape='rod', material='alloy', p0=[x, ys - y * 0.25, zax + 0.02], p1=[x, ys - y * 0.25, zf], r=0.04)
    J(id='arm%d_weld' % (i + 1), a=arm, b='chassis', kind='weld', at=[x, ys - y * 0.25, zf - 0.04], axis=[0, 0, 1], d=0.03, material='steel')
    J(id='hub%d_weld' % (i + 1), a=hub, b=arm, kind='weld', at=[x, ys - y * 0.25, zax + 0.06], axis=[0, 0, 1], d=0.03, material='steel')
    # wheel: a woven-wire tyre with chevron treads (lathe ring) on a rim; it turns on the hub
    wid = Pt(id='wheel%d' % (i + 1), name='mesh wheel %d' % (i + 1), shape='lathe', material='wire_mesh', p0=[x, yo - y * bw / 2, zax], axis=[0, y, 0], sides=40,
             profile=[[0.022, 0.0], [Dw / 2 - 0.03, 0.0], [Dw / 2, 0.04], [Dw / 2, bw - 0.04], [Dw / 2 - 0.03, bw], [0.022, bw]], wall=0.012)
    J(id='wheel%d_axle' % (i + 1), a=hub, b=wid, kind='axle', at=[x, yo - y * 0.06, zax], axis=[0, 1, 0], d=0.045, material='steel', moves={'range_deg': [0, 360]})
    # fender over each wheel (curved plate approximated by a thin plank arc segment) on a strut
    fz = zax + Dw / 2 + 0.07
    fd = Pt(id='fender%d' % (i + 1), name='dust fender %d' % (i + 1), shape='plate', material='fender_blue', c=[x, yo, fz], size=[Dw * 0.8, bw + 0.08, 0.02])
    st = Pt(id='fstrut%d' % (i + 1), name='fender strut %d' % (i + 1), shape='rod', material='alloy', p0=[x, ys - y * 0.25, zf + 0.04], p1=[x, yo - y * (bw / 2 + 0.03), fz - 0.01], r=0.02)
    J(id='fstrut%d_weld' % (i + 1), a=st, b='chassis', kind='weld', at=[x, ys - y * 0.25, zf + 0.04], axis=[0, 0, 1], d=0.02, material='steel')
    J(id='fender%d_weld' % (i + 1), a=fd, b=st, kind='weld', at=[x, yo - y * (bw / 2 + 0.03), fz - 0.01], axis=[0, 0, 1], d=0.02, material='steel')
  # two seats (folding frame seats with lap belts), control stick + display on a centre console, battery box, antenna
  for k, y in enumerate((0.38, -0.38)):
    s_ = Pt(id='seat%d' % (k + 1), name='seat %d' % (k + 1), shape='plank', material='seat_fabric', c=[-0.2, y, zf + 0.34], size=[0.5, 0.5, 0.06])
    b_ = Pt(id='back%d' % (k + 1), name='seat back %d' % (k + 1), shape='plank', material='seat_fabric', c=[-0.47, y, zf + 0.65], size=[0.06, 0.5, 0.6])
    l_ = Pt(id='seatpost%d' % (k + 1), name='seat post %d' % (k + 1), shape='rod', material='alloy', p0=[-0.2, y, zf + 0.04], p1=[-0.2, y, zf + 0.31], r=0.04)
    J(id='seatpost%d_weld' % (k + 1), a=l_, b='chassis', kind='weld', at=[-0.2, y + 0.04, zf + 0.04], axis=[0, 0, 1], d=0.03, material='steel')
    J(id='seat%d_bolt' % (k + 1), a=s_, b=l_, kind='bolt', at=[-0.2, y, zf + 0.33], axis=[0, 0, 1], d=0.01)
    J(id='back%d_hinge' % (k + 1), a=s_, b=b_, kind='hinge', at=[-0.47, y, zf + 0.37], axis=[0, 1, 0], d=0.02, material='steel', moves={'range_deg': [0, 70]})
    Pt(id='belt%d' % (k + 1), name='lap belt %d' % (k + 1), shape='plank', material='strap', c=[-0.2, y, zf + 0.375], size=[0.05, 0.52, 0.01])
    J(id='belt%d_sew' % (k + 1), a='belt%d' % (k + 1), b=s_, kind='glue', at=[-0.2, y, zf + 0.37])
  Pt(id='console', name='control console', shape='plank', material='panel', c=[0.35, 0, zf + 0.5], size=[0.3, 0.3, 0.12])
  Pt(id='console_post', name='console post', shape='rod', material='alloy', p0=[0.35, 0, zf + 0.04], p1=[0.35, 0, zf + 0.45], r=0.04)
  J(id='console_bolt', a='console', b='console_post', kind='bolt', at=[0.35, 0.025, zf + 0.47], axis=[0, 0, 1], d=0.01)
  J(id='cpost_weld', a='console_post', b='chassis', kind='weld', at=[0.35, 0.04, zf + 0.04], axis=[0, 0, 1], d=0.03, material='steel')
  Pt(id='stick', name='drive stick', shape='rod', material='steel', p0=[0.42, 0, zf + 0.56], p1=[0.42, 0, zf + 0.72], r=0.015)
  J(id='stick_pivot', a='console', b='stick', kind='hinge', at=[0.42, 0, zf + 0.56], axis=[0, 1, 0], d=0.012, material='steel', moves={'range_deg': [-20, 20]})
  bl = max(0.4, Wh / 150.0 / (0.5 * 0.25))                            # ~150 Wh per litre packs
  Pt(id='battery', name='battery pack %.0f Wh' % Wh, shape='plank', material='battery', c=[wb / 2 - 0.1, 0, zf + 0.04 + 0.13], size=[min(bl, 0.6), 0.6, 0.25])
  J(id='battery_bolt', a='battery', b='chassis', kind='bolt', at=[wb / 2 - 0.1, 0.2, zf + 0.06], axis=[0, 0, 1], d=0.01)
  Pt(id='mast', name='antenna mast', shape='rod', material='alloy', p0=[wb / 2 + 0.05, 0.2, zf + 0.29], p1=[wb / 2 + 0.05, 0.2, zf + 1.3], r=0.02)
  J(id='mast_weld', a='mast', b='battery', kind='weld', at=[wb / 2 + 0.05, 0.2, zf + 0.29], axis=[0, 0, 1], d=0.02, material='steel')
  Pt(id='dish', name='radio dish', shape='lathe', material='hull_white', p0=[wb / 2 + 0.05, 0.2, zf + 1.3], axis=[0, 0, 1], profile=[[0.002, 0.0], [0.2, 0.04], [0.4, 0.14]], wall=0.008)
  J(id='dish_weld', a='dish', b='mast', kind='weld', at=[wb / 2 + 0.07, 0.2, zf + 1.31], axis=[0, 0, 1], d=0.02, material='steel')
  # mean densities, not solid metal (p52 space8 lesson: solid blocks weighed 13x the design): honeycomb floor, a hub
  # motor is a hollow aluminium can round its windings
  mats = {'alloy': ['metal_plate', [0.55, 0.55, 0.56], 0.35, 1.0, 2700], 'honeycomb': ['metal_plate', [0.55, 0.55, 0.56], 0.35, 1.0, 250],
          'hub': ['metal_plate', [0.42, 0.41, 0.39], 0.3, 1.0, 1300], 'battery': ['metal_plate', [0.58, 0.50, 0.34], 0.25, 1.0, 1000], 'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850],   # battery: foil-wrapped pack (cells + case + air gaps); steel had been swallowed by this comment
          'wire_mesh': ['metal_plate', [0.45, 0.44, 0.42], 0.6, 1.0, 900], 'fender_blue': ['metal_plate', [0.12, 0.2, 0.35], 0.3, 0.0, 1600],
          'seat_fabric': ['brown_leather', [0.35, 0.34, 0.30], 0.5, 0.0, 300], 'strap': ['brown_leather', [0.2, 0.18, 0.14], 0.4, 0.0, 600],
          'panel': ['metal_plate', [0.08, 0.08, 0.08], 0.4, 0.0, 2000], 'foil_gold': ['metal_plate', [0.58, 0.50, 0.34], 0.25, 1.0, 1800],
          'hull_white': ['metal_plate', [0.58, 0.58, 0.56], 0.35, 0.0, 1600]}
  theory = {'principle': 'On the moon everything weighs a sixth or less, so a light open frame carries two suited people; the danger is soft dust, so the wheels are wide woven tyres that spread the load, and speed stays low because a small bump throws a car far in weak gravity.',
            'how': 'Four hub motors fed by a %.0f Wh battery; ground pressure %.1f kPa on dust that bears about %.0f kPa.' % (Wh, W / 4 / (0.25 * Dw * bw) / 1000, p_ok / 1000),
            'numbers': {'moon': D['moon'], 'gravity_m_s2': round(g, 3), 'loaded_kg': m, 'weight_N': round(W), 'wheel_d_m': Dw, 'wheel_width_m': round(bw, 3),
                        'top_speed_kmh': round(vmax * 3.6, 1), 'battery_Wh': round(Wh), 'range_km': rng / 1000, 'track_m': round(track, 2), 'rollover_slope_deg': round(math.degrees(math.atan(track / 2 / hcm)), 1)}}
  out = {'id': D['id'], 'name': D['name'], 'size': round(max(wb + Dw + 0.2, track + 0.2), 2), 'tris': 80000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'aluminium frame tubes close up', 'control_query': 'industrial metal tank', 'control_scan': 'wooden_ladder', 'invention': True},
         'fit': {'form': 'assembly', 'item_type': 'vehicle_rover', 'shape_bar': 'novel', 'bbox_m': [round(wb + Dw + 0.2, 2), round(track + 0.2, 2), round(zf + 1.45, 2)],
                 'density': 1200, 'mass_kg': D.get('empty_kg', 210), 'payload_kg': D['crew'] * 160, 'tol': {'size': 0.25, 'mass': 0.9},
                 'uses': ['sit', 'drive', 'carry', 'steer'], 'features': ['seat_belt', 'radio', 'light', 'fenders'],
                 'contents': [{'id': 'water_store', 'kind': 'drink', 'name': 'suit water bags', 'uses': ['open', 'drink']},
                              {'id': 'sample_box', 'kind': 'tool', 'name': 'rock sample box and tongs', 'uses': ['open', 'store', 'grab']}],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'vehicle', 'load_kg': D['crew'] * 160}, 'theory': theory}}}
  return out

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('ROVER', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
