# Relay satellite generator: a radio relay that hangs over one spot of Veyra's equator, designed from orbital and
# radio physics, written as an invention assembly spec (invent/assembly.py) like rocket.py / station.py / lander.py.
# Veyra's people design their own: the layout follows from the numbers, nothing copies a real satellite.
#   python3 satellite.py DESIGN.json OUT_SPEC.json
# Physics (sources):
#   - fixed-spot orbit: period = one Veyra day, a = (mu T^2 / 4 pi^2)^(1/3) (Kepler's third law; mu from engines/orbits)
#   - link budget (free-space path loss, Friis): P_t = (Eb/N0) k T_sys R (4 pi d / lambda)^2 / (G_t G_r), dish gain
#     G = eta (pi D / lambda)^2, beamwidth ~ 70 lambda / D degrees; the dish is sized so its beam covers the service
#     region, the transmitter power then follows from the data rate and the small ground dishes
#   - power: transmitters at ~40 % efficiency plus ~35 % for the rest of the bus; solar area from sunlight with end-of-life
#     ageing; batteries for the longest eclipse (~72 min at equinox)
#   - every watt ends as heat: radiator area by Stefan-Boltzmann on the shaded faces
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
SIGMA = 5.670374419e-8; MU = 3.904e14; RV = 6.340e6; KB = 1.380649e-23; C = 2.998e8

def spec(D):
  T = D.get('day_s', 86400.0); a = (MU * T ** 2 / (4 * math.pi ** 2)) ** (1 / 3); h = a - RV
  f = D.get('freq_GHz', 12.0) * 1e9; lam = C / f
  cover = D.get('cover_deg', 3.0)                                       # beam width that covers the service region
  Dd = 70 * lam / cover; Gt = 0.6 * (math.pi * Dd / lam) ** 2; Gr = 0.6 * (math.pi * D.get('ground_dish_m', 0.6) / lam) ** 2
  d = h * 1.03; R = D['channels'] * D.get('mbit_per_channel', 40) * 1e6
  Pt = 10 ** (D.get('ebn0_dB', 9.0) / 10) * KB * D.get('tsys_K', 150) * R * (4 * math.pi * d / lam) ** 2 / (Gt * Gr) * 10 ** (D.get('margin_dB', 6) / 10)
  P = Pt / 0.4 * 1.35; A_sol = P / (1361 * D.get('cell_efficiency', 0.24) * 0.8); A_rad = P * 0.85 / (0.85 * SIGMA * 300.0 ** 4)
  bw, bh = D.get('bus_m', [1.8, 1.8, 2.4])[0], D.get('bus_m', [1.8, 1.8, 2.4])[2]; ww = D.get('wing_width_m', 2.2)
  wl = A_sol / 2 / ww
  parts, joints = [], []
  def Pt_(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  z0 = 3.0; zc = z0 + bh / 2
  Pt_(id='bus', name='satellite body', shape='plank', material='foil_gold', c=[0, 0, zc], size=[bw, bw, bh], bevel=0.02)   # foil-wrapped box: a few cm round its edges (default 0.15 x 1.8 m read as a soap bar)
  # radiators on the two faces that never see the sun (+-x in this frame), bolted at their corners
  rh = min(bh * 0.9, max(0.5, A_rad / 2 / (bw * 0.9)))              # radiator height: just the area the heat needs
  for k, sx in enumerate((1, -1)):
    rid = Pt_(id='radiator%d' % (k + 1), name='radiator panel %d' % (k + 1), shape='plate', material='radiator_white', c=[sx * (bw / 2 + 0.015), 0, zc], size=[0.03, bw * 0.9, rh])
    for m, (yy, zz) in enumerate(((0.35, 0.5), (-0.35, 0.5), (0.35, -0.5), (-0.35, -0.5))):
      J(id='%s_bolt%d' % (rid, m + 1), a=rid, b='bus', kind='bolt', at=[sx * (bw / 2 + 0.01), yy * bw, zc + zz * rh * 0.8], axis=[sx, 0, 0], d=0.008)
  # solar wings on +-y: a drive shaft (bearing in the body wall) turns each wing once per orbit to face the sun
  for k, sy in enumerate((1, -1)):
    yb = sy * bw / 2
    sh = Pt_(id='drive%d' % (k + 1), name='solar drive %d' % (k + 1), shape='rod', material='steel', p0=[0, yb - sy * 0.2, zc], p1=[0, yb + sy * 0.25, zc], r=0.1)
    J(id='drive%d_weld' % (k + 1), a=sh, b='bus', kind='weld', at=[0.1, yb, zc], axis=[0, 1, 0], d=0.03, material='steel')
    yk = yb + sy * 0.25
    yo = Pt_(id='yoke%d' % (k + 1), name='wing yoke %d' % (k + 1), shape='rod', material='alloy', p0=[0, yk, zc], p1=[0, yk + sy * 0.9, zc], r=0.05)
    J(id='wing%d_turn' % (k + 1), a=sh, b=yo, kind='axle', at=[0, yk - sy * 0.12, zc], axis=[0, 1, 0], d=0.06, material='steel', moves={'range_deg': [-180, 180]})
    yw = yk + sy * (0.9 + wl / 2)
    wg = Pt_(id='wing%d' % (k + 1), name='solar wing %d' % (k + 1), shape='plate', material='solar_cells', c=[0, yw, zc], size=[ww, wl, 0.03])
    J(id='wing%d_root' % (k + 1), a=wg, b=yo, kind='weld', at=[0, yk + sy * 0.9, zc], axis=[0, 1, 0], d=0.04, material='steel')
  # dish on top: a reflector on a deploy boom hinged at the body's top edge (folded flat for launch), feed horn at its focus
  zt = z0 + bh
  boom = Pt_(id='boom', name='dish boom', shape='rod', material='alloy', p0=[bw / 2 - 0.15, 0, zt + 0.08], p1=[bw / 2 - 0.15, 0, zt + 1.0], r=0.05)
  hinge_br = Pt_(id='boom_mount', name='boom mount', shape='plank', material='steel', c=[bw / 2 - 0.15, 0, zt + 0.04], size=[0.2, 0.2, 0.08])
  J(id='mount_weld', a=hinge_br, b='bus', kind='weld', at=[bw / 2 - 0.15, 0.09, zt], axis=[0, 0, 1], d=0.03, material='steel')
  J(id='boom_hinge', a=hinge_br, b=boom, kind='hinge', at=[bw / 2 - 0.15, 0, zt + 0.1], axis=[0, 1, 0], d=0.03, material='steel', moves={'range_deg': [0, 75]})
  fz = zt + 1.0; fl = Dd * 0.4
  dish = Pt_(id='dish', name='reflector dish %.1f m' % Dd, shape='lathe', material='hull_white', p0=[bw / 2 - 0.15 + 0.05, 0, fz], axis=[-1, 0, 0],
             profile=[[0.002, 0.0]] + [[Dd / 2 * t, (Dd / 2 * t) ** 2 / (4 * fl)] for t in (0.2, 0.4, 0.6, 0.8, 1.0)], wall=0.02)
  J(id='dish_weld', a='dish', b='boom', kind='weld', at=[bw / 2 - 0.15 + 0.05, 0, fz - 0.03], axis=[1, 0, 0], d=0.03, material='steel')
  # feed horn: a small cone pointing back into the dish at its focus, held on three struts (one modelled as the feed arm)
  fx = bw / 2 - 0.15 + 0.05 - fl
  xs = bw / 2 - 0.15 + 0.05 - (Dd * 0.42) ** 2 / (4 * fl)          # dish surface where the arm meets it
  arm = Pt_(id='feed_arm', name='feed arm', shape='rod', material='alloy', p0=[xs, 0, fz - Dd * 0.42], p1=[fx, 0.06, fz], r=0.025)
  J(id='arm_weld', a='feed_arm', b='dish', kind='weld', at=[xs, 0, fz - Dd * 0.42], axis=[1, 0, 0], d=0.03, material='steel')
  Pt_(id='feed', name='feed horn', shape='lathe', material='steel', p0=[fx - 0.12, 0, fz], axis=[1, 0, 0], profile=[[0.04, 0.0], [0.09, 0.15]], wall=0.005)
  J(id='feed_weld', a='feed', b='feed_arm', kind='weld', at=[fx, 0.078, fz], axis=[1, 0, 0], d=0.03, material='steel')
  # launch adapter ring under the body: the clamp band holds it on the launcher's cone, it stays with the relay after
  # separation and rings the thruster bell, so the relay stands on it on the ground (it stood on the bell tip and fell
  # 98 deg in the rest settle: p56 space9 shot lying on its side)
  ar = 0.6; Pt_(id='adapter_ring', name='launch adapter ring', shape='lathe', material='alloy', p0=[0, 0, z0 - 0.4], axis=[0, 0, 1],
                profile=[[ar, 0.0], [ar, 0.404], [ar + 0.08, 0.404]], wall=0.008)
  for m in range(8):
    an = 2 * math.pi * (m + 0.5) / 8
    J(id='ring_bolt%d' % (m + 1), a='adapter_ring', b='bus', kind='bolt', at=[(ar + 0.04) * math.cos(an), (ar + 0.04) * math.sin(an), z0], axis=[0, 0, 1], d=0.01)
  # station-keeping thruster under the body
  Pt_(id='thruster', name='station-keeping thruster', shape='lathe', material='nozzle_alloy', p0=[0, 0, z0 - 0.3], axis=[0, 0, 1], profile=[[0.12, 0.0], [0.05, 0.22], [0.06, 0.3]], wall=0.004)
  Pt_(id='thruster_plate', name='thruster mount', shape='disc', material='steel', c=[0, 0, z0 - 0.0], r=0.18, t=0.03, axis=[0, 0, 1])
  J(id='thruster_weld', a='thruster', b='thruster_plate', kind='weld', at=[0.06, 0, z0 - 0.015], axis=[0, 0, 1], d=0.02, material='steel')
  for m in range(3):
    an = 2 * math.pi * m / 3
    J(id='thr_bolt%d' % (m + 1), a='thruster_plate', b='bus', kind='bolt', at=[0.12 * math.cos(an), 0.12 * math.sin(an), z0], axis=[0, 0, 1], d=0.01)
  mats = {'hull_white': ['metal_plate', [0.58, 0.58, 0.56], 0.35, 0.0, 1600], 'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850],
          'alloy': ['metal_plate', [0.55, 0.55, 0.56], 0.35, 1.0, 2700], 'foil_gold': ['metal_plate', [0.58, 0.50, 0.34], 0.25, 1.0, 220],   # foil over a hollow bus box: mean density of frame + tanks + boxes
          'nozzle_alloy': ['metal_plate', [0.22, 0.21, 0.2], 0.45, 1.0, 8500], 'solar_cells': ['metal_plate', [0.03, 0.04, 0.09], 0.6, 0.0, 2300],
          'radiator_white': ['metal_plate', [0.78, 0.78, 0.77], 0.2, 0.0, 2700]}
  theory = {'principle': 'Far enough out, an orbit takes exactly one day, so the relay seems to hang still over one place and ground dishes never need to turn. Its dish gathers the faint signals from below and its transmitters send them back to a whole region at once.',
            'how': 'A %.1f m dish makes a %.0f degree beam over the service region; %d channels need %.0f W of radio power, paid for by %.1f m2 of solar wings that turn to the sun once a day.' % (Dd, cover, D['channels'], Pt, A_sol),
            'numbers': {'orbit_radius_km': round(a / 1000), 'height_km': round(h / 1000), 'period_h': round(T / 3600, 2), 'freq_GHz': f / 1e9, 'dish_m': round(Dd, 2),
                        'tx_power_W': round(Pt, 1), 'bus_power_kW': round(P / 1000, 2), 'solar_m2': round(A_sol, 1), 'radiator_m2': round(A_rad, 2), 'channels': D['channels']}}
  span = bw + 2 * (0.25 + 0.9 + wl)
  out = {'id': D['id'], 'name': D['name'], 'size': round(span, 2), 'tris': 60000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'gold insulation foil spacecraft close up | nasa:multi-layer insulation blanket', 'control_query': 'industrial metal tank', 'control_scan': 'wooden_ladder', 'invention': True},
         'fit': {'form': 'assembly', 'item_type': 'satellite', 'world_kind': 'orbital', 'shape_bar': 'novel', 'bbox_m': [round(bw + Dd, 2), round(span, 2), round(bh + 1.2 + Dd / 2, 2)],
                 'density': 1200, 'mass_kg': D.get('mass_kg', 2500), 'payload_kg': 0, 'tol': {'size': 0.25, 'mass': 0.9},
                 'uses': ['send', 'receive', 'turn'], 'features': ['radio', 'solar_power', 'antenna'], 'contents': [],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'relay', 'load_kg': 0}, 'theory': theory}}}
  return out

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('SATELLITE', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
