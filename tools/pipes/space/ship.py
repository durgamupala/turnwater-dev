# Interplanetary transfer ship generator: carries a crew from orbit round Veyra to orbit round its red sister world,
# designed from orbital mechanics, propulsion, life support, radiation and heat physics, written as an invention
# assembly spec (invent/assembly.py) like station.py / lander.py. Veyra's people design their own; the layout follows
# from the numbers, not from any real or fictional ship.
#   python3 ship.py DESIGN.json OUT_SPEC.json
# Physics (sources: Curtis, Orbital Mechanics for Engineering Students, 2014, ch. 8; Sutton and Biblarz 9th ed.;
# NASA-STD-3001; NCRP 132 for shielding):
#   - Hohmann transfer between the two worlds' (circular) orbits round their sun: v_inf at each end; departure burn
#     from a low parking orbit dv1 = sqrt(v_inf^2 + 2 mu/r) - sqrt(mu/r) (Oberth effect), capture into a long ellipse
#     at the sister world dv2 = sqrt(v_inf^2 + 2 mu/rp) - sqrt(mu (1 + e) / rp); transfer time = half the ellipse's period
#   - rocket equation with the propellant's exhaust speed (rocket.exhaust: equilibrium flow, vacuum bell); tanks 3 %
#     ullage, tank mass 8 % of the propellant they hold; engines for an initial thrust/weight of ~0.2 (short burns)
#   - life support: closed-loop air/water, ~2.5 kg per person per day of stores over the transfer plus 30 days reserve;
#     pressurised volume ~45 m^3 per person for long stays
#   - radiation: a storm shelter (the sleep cylinder) walled with the drinking water, >= 20 g/cm^2 (200 kg/m^2) against
#     solar particle events
#   - power from sunlight that falls as 1/a^2 on the way out: wings sized at the far end; heat by radiators (both faces)
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rocket import exhaust, bell
SIGMA = 5.670374419e-8; G0 = 9.80665; AU = 1.496e11; GM_SUN = 1.327e20; G = 6.674e-11
MU_V = 3.904e14; RV = 6.340e6


def mission(D):
  b = json.load(open(os.path.join(HERE, 'bodies.json')))['bodies'][D['to']]
  Rt = b['radius_km'] * 1000; mu_t = G * 4 / 3 * math.pi * Rt ** 3 * b['density_kg_m3']
  r1, r2 = D['from_au'] * AU, D['to_au'] * AU; at = (r1 + r2) / 2
  v1, v2 = math.sqrt(GM_SUN / r1), math.sqrt(GM_SUN / r2)
  vi1 = math.sqrt(GM_SUN * (2 / r1 - 1 / at)) - v1; vi2 = v2 - math.sqrt(GM_SUN * (2 / r2 - 1 / at))
  rp1 = RV + D['park_km'] * 1000; rp2 = Rt + D['capture_peri_km'] * 1000; e = D.get('capture_e', 0.85)
  dv1 = math.sqrt(vi1 ** 2 + 2 * MU_V / rp1) - math.sqrt(MU_V / rp1)
  dv2 = math.sqrt(vi2 ** 2 + 2 * mu_t / rp2) - math.sqrt(mu_t * (1 + e) / rp2)
  t_days = math.pi * math.sqrt(at ** 3 / GM_SUN) / 86400
  return dict(dv1=dv1, dv2=dv2, dv=(dv1 + dv2) * (1 + D.get('margin', 0.1)), days=t_days, vinf1=vi1, vinf2=vi2, mu_t=mu_t)


def tank_volume(prof):
  """volume of a lathe profile [[r, z]...] (frustum sum), for the gates and the designer alike"""
  return sum(math.pi * (z1 - z0) * (r0 * r0 + r0 * r1 + r1 * r1) / 3 for (r0, z0), (r1, z1) in zip(prof, prof[1:]))


def capsule_profile(R, L):
  """tank: cylinder with 2:1 ellipsoidal domes, total length L (>= R)"""
  h = R / 2; pr = [[0.002, 0.0]]
  for k in range(1, 7): a = math.radians(90 * k / 6); pr.append([R * math.sin(a), h * (1 - math.cos(a))])
  for k in range(0, 7): a = math.radians(90 - 90 * k / 6); pr.append([max(0.002, R * math.sin(a)), L - h * (1 - math.cos(a))])
  return pr


def spec(D):
  M = mission(D); pp = json.load(open(os.path.join(HERE, 'propellants.json')))['propellants'][D['propellant']]
  pc = D.get('chamber_MPa', 7.0) * 1e6; ve, eps, cf = exhaust(pp, pc, D.get('exit_kPa', 2.0) * 1000)
  crew = D['crew']; days = M['days'] + 30
  Rh = D['hab_diameter_m'] / 2; vol = crew * D.get('volume_per_person_m3', 45); Lh = max(4.0, vol / (math.pi * Rh ** 2 * 0.75))
  stores = crew * 2.5 * days
  # storm shelter: the sleep cylinder in the hab, walled with water (drinking reserve) to 200 kg/m^2
  Rs_, Ls_ = min(1.1, Rh * 0.55), 2.4; wall_w = D.get('shelter_kg_m2', 220) / 1000.0
  shelter_kg = (2 * math.pi * (Rs_ + wall_w / 2) * Ls_ + 2 * math.pi * Rs_ ** 2) * wall_w * 1000
  S_far = 1361.0 / D['to_au'] ** 2; P = crew * D.get('kw_per_person', 5.0) * 1000
  A_sol = P / (S_far * D.get('cell_efficiency', 0.24) * 0.8)
  T = D.get('radiator_K', 290.0); A_rad = P / (2 * 0.88 * SIGMA * (T ** 4 - 200.0 ** 4))
  hab_kg = D.get('hab_dry_kg_per_m3', 110) * math.pi * Rh ** 2 * Lh + stores + shelter_kg + A_sol * 3.0 + A_rad * 6.0
  R_ = math.exp(M['dv'] / ve); f = 0.08
  eng_frac = 0.02   # engines + thrust structure, of the loaded mass
  # m0 = hab + mp (1 + f) + eng m0  and  m0 / (m0 - mp) = R  -> solve for mp
  mp = hab_kg * (R_ - 1) / (1 - eng_frac * R_ - f * (R_ - 1))
  if mp <= 0: raise ValueError('ship cannot reach %.0f m/s with %s' % (M['dv'], D['propellant']))
  m0 = (hab_kg + mp * (1 + f)) / (1 - eng_frac); dry = m0 - mp
  OF = pp['OF']; Vo = mp * OF / (1 + OF) / pp['rho_ox'] * 1.03; Vf = mp / (1 + OF) / pp['rho_fuel'] * 1.03
  Rt = D.get('tank_diameter_m', Rh * 2) / 2; dome = 2 / 3 * math.pi * Rt ** 2 * (Rt / 2)
  Lo = max(Rt, (Vo - 2 * dome) / (math.pi * Rt ** 2) + Rt); Lf = max(Rt, (Vf - 2 * dome) / (math.pi * Rt ** 2) + Rt)
  # the faceted dome holds less than the smooth ellipsoid formula: lengthen each tank until the BUILT shell holds it
  # (craft_gates measured 4632 of 4641 m/s before this)
  for _ in range(60):
    if tank_volume(capsule_profile(Rt, Lo)) >= Vo: break
    Lo += 0.02
  for _ in range(60):
    if tank_volume(capsule_profile(Rt, Lf)) >= Vf: break
    Lf += 0.02
  F = D.get('thrust_weight', 0.2) * m0 * G0; n = D.get('engines', 4); Fe = F / n
  rt = math.sqrt(Fe / (pc * cf) / math.pi); prof_b, re, Lb = bell(rt, min(eps, 80))
  parts, joints = [], []
  def Pt(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  Z0 = 10.0; x = 0.0   # the ship lies along +x (bow at x = 0), centre line at Z0 above the photo ground
  # docking ring + hatch at the bow
  Pt(id='port', name='docking ring', shape='tube', material='steel', p0=[-0.35, 0, Z0], p1=[0.25, 0, Z0], r=0.62, wall=0.06)
  hp = [[0.6, 0.0], [0.6, 0.25], [Rh * 0.8, 0.45], [Rh, 0.8], [Rh, Lh - 0.6], [Rh * 0.8, Lh - 0.25], [0.6, Lh]]
  Pt(id='hab', name='crew habitat', shape='lathe', material='hull_white', p0=[0.0, 0, Z0], axis=[1, 0, 0], profile=hp, wall=0.02, sides=48)
  for k in range(6):
    a = 2 * math.pi * k / 6; rad = [0, math.cos(a), math.sin(a)]
    J(id='berth%d' % (k + 1), a='hab', b='port', kind='bolt', at=[0.03, 0.62 * rad[1], Z0 + 0.62 * rad[2]], axis=rad, d=0.016)
  Pt(id='hatch', name='bow hatch', shape='disc', material='steel', c=[0.32, 0, Z0], r=0.565, t=0.05, axis=[1, 0, 0])
  J(id='hatch_hinge', a='hab', b='hatch', kind='hinge', at=[0.32, 0, Z0 + 0.56], axis=[0, 1, 0], d=0.03, moves={'range_deg': [-90, 0]})
  # storm shelter: water-walled sleep cylinder in the middle of the hab, bunks inside it
  xs0 = Lh / 2 - Ls_ / 2
  Pt(id='shelter', name='storm shelter (water wall)', shape='tube', material='water_tank_white', p0=[xs0, 0, Z0], p1=[xs0 + Ls_, 0, Z0], r=Rs_ + wall_w, wall=wall_w)   # white-painted water wall, named white for glb_audit (15 Dec)
  for k in range(3):
    a = 2 * math.pi * k / 3 + math.pi / 2; c_ = [xs0 + Ls_ / 2, (Rs_ + wall_w) * math.cos(a), Z0 + (Rs_ + wall_w) * math.sin(a)]
    st_ = [xs0 + Ls_ / 2, Rh * 0.97 * math.cos(a), Z0 + Rh * 0.97 * math.sin(a)]
    Pt(id='shelter_strut%d' % (k + 1), name='shelter strut %d' % (k + 1), shape='rod', material='steel', p0=c_, p1=st_, r=0.04)
    J(id='strut%d_in' % (k + 1), a='shelter_strut%d' % (k + 1), b='shelter', kind='weld', at=c_, axis=[0, math.cos(a), math.sin(a)], d=0.04, material='steel')
    J(id='strut%d_out' % (k + 1), a='shelter_strut%d' % (k + 1), b='hab', kind='bolt', at=st_, axis=[0, math.cos(a), math.sin(a)], d=0.016)
  for k in range(min(crew, 4)):   # bunks span to the shelter wall, bolted through it at their outer edge
    sg = -1 if k % 2 == 0 else 1; dz = -Rs_ * 0.45 + (k // 2) * Rs_ * 0.8; zz = Z0 + dz
    outer = math.sqrt(Rs_ ** 2 - dz ** 2) - 0.005; yy = sg * (outer - 0.35)
    Pt(id='bunk%d' % (k + 1), name='sleep station %d' % (k + 1), shape='plank', material='fabric', c=[xs0 + Ls_ / 2, yy, zz], size=[2.0, 0.7, 0.1])
    J(id='bunk%d_mount' % (k + 1), a='bunk%d' % (k + 1), b='shelter', kind='bolt', at=[xs0 + Ls_ / 2, sg * (outer + 0.01), zz], axis=[0, sg, 0], d=0.012)
  # galley table near the bow, windows along the hab
  xt = 1.4
  Pt(id='table', name='galley table', shape='plate', material='panel', c=[xt, 0, Z0 - Rh + 0.85], size=[0.8, 1.0, 0.04])
  Pt(id='table_leg', name='table post', shape='rod', material='steel', p0=[xt, 0, Z0 - Rh + 0.05], p1=[xt, 0, Z0 - Rh + 0.84], r=0.04)
  J(id='table_top', a='table', b='table_leg', kind='bolt', at=[xt, 0, Z0 - Rh + 0.85], axis=[0, 0, 1], d=0.012)
  J(id='table_foot', a='table_leg', b='hab', kind='weld', at=[xt, 0, Z0 - Rh + 0.06], axis=[0, 0, 1], d=0.05, material='steel')
  for k, xw in enumerate((1.2, Lh - 1.2)):
    wc = [xw, Rh * 0.985, Z0]
    Pt(id='window%d' % (k + 1), name='window %d' % (k + 1), shape='disc', material='window_glass', c=wc, r=0.22, t=0.06, axis=[0, 1, 0])
    J(id='window%d_seal' % (k + 1), a='window%d' % (k + 1), b='hab', kind='glue', at=wc)
  # spine: hab -> tanks -> engines, wings and radiators on it
  x = Lh; sp_l = 3.0
  Pt(id='spine1', name='forward spine', shape='plank', material='truss', c=[x + sp_l / 2, 0, Z0], size=[sp_l, 1.4, 1.4], bevel=0.05)   # wider than the hab's 1.2 m aft neck: it seats on the end ring
  J(id='spine1_hab', a='spine1', b='hab', kind='weld', at=[x, 0, Z0 + 0.6], axis=[1, 0, 0], d=0.05, material='steel')
  x += sp_l
  for k, (tid, nm, L_) in enumerate((('ox_tank', 'oxidiser tank', Lo), ('fuel_tank', 'fuel tank', Lf))):
    Pt(id=tid, name=nm, shape='lathe', material='tank_foil' if k == 0 else 'hull_white', p0=[x, 0, Z0], axis=[1, 0, 0], profile=capsule_profile(Rt, L_), wall=0.004, sides=48)
    J(id=tid + '_fwd', a=tid, b='spine1' if k == 0 else 'spine2', kind='weld', at=[x + 0.02, 0, Z0], axis=[1, 0, 0], d=0.06, material='steel')
    x += L_
    if k == 0:
      Pt(id='spine2', name='inter-tank spine', shape='plank', material='truss', c=[x + 0.8, 0, Z0], size=[1.6, 0.9, 0.9], bevel=0.05)
      J(id='spine2_ox', a='spine2', b='ox_tank', kind='weld', at=[x, 0, Z0], axis=[1, 0, 0], d=0.06, material='steel'); x += 1.6
  # thrust plate + engines (ring of n, each in a gimbal yoke)
  Pt(id='thrust_plate', name='thrust structure', shape='disc', material='steel', c=[x + 0.05, 0, Z0], r=Rt * 1.02, t=0.1, axis=[1, 0, 0])
  J(id='thrust_fuel', a='thrust_plate', b='fuel_tank', kind='weld', at=[x - 0.0, 0, Z0], axis=[1, 0, 0], d=0.06, material='steel')
  # each bell hangs on a gimbal mount clear of the plate (rocket.py layout turned to point aft along +x): a mount post
  # from the plate into the chamber head, two lugs welded to the chamber, the axle pin between them
  xp = x + 0.1; Lc = rt * 3.2; xc = xp + rt * 1.2; ring = max(0.0, min(Rt * 0.62, Rt - re - 0.05))
  for k in range(n):
    a = 2 * math.pi * k / n; yy, zz = ring * math.cos(a), Z0 + ring * math.sin(a); eid = 'engine%d' % (k + 1)
    Pt(id=eid, name='engine %d bell' % (k + 1), shape='lathe', material='nozzle_alloy', p0=[xc + Lc, yy, zz], axis=[-1, 0, 0],
       profile=[[r_, z_] for r_, z_ in prof_b], wall=max(0.004, rt * 0.06), sides=32)
    Pt(id=eid + '_mount', name='gimbal mount', shape='rod', material='steel', p0=[xc + rt * 0.6, yy, zz], p1=[xp - 0.03, yy, zz], r=rt * 0.7)
    J(id=eid + '_mount_bolt', a=eid + '_mount', b='thrust_plate', kind='bolt', at=[xp, yy, zz + rt * 0.25], axis=[1, 0, 0], d=0.02, material='steel')
    xl = xc + rt * 0.35
    for sg, nm in ((1, 'yoke'), (-1, 'yoke_b')):
      Pt(id=eid + '_' + nm, name='gimbal lug', shape='plank', material='steel', c=[xl, yy + sg * rt * 0.95, zz], size=[rt * 0.5, rt * 0.3, rt * 3.5])
      J(id=eid + '_' + nm + '_weld', a=eid + '_' + nm, b=eid, kind='weld', at=[xl, yy + sg * rt * 0.95, zz + math.sqrt(max((rt * 1.7) ** 2 - (rt * 0.95) ** 2, 0))], axis=[1, 0, 0], d=0.03, material='steel')
    J(id=eid + '_gimbal', a=eid + '_mount', b=eid + '_yoke', kind='axle', at=[xl, yy, zz], axis=[0, 1, 0], d=max(0.02, rt * 0.3), material='steel', moves={'range_deg': [-5, 5]})
  # wings and radiators on a cross beam at the forward spine
  xb = Lh + sp_l / 2; ww = D.get('wing_width_m', 4.0); wl = A_sol / 2 / ww
  yb = max(Rh, Rt) + 0.3   # wings start outside the hab and tank radius so they can turn a full half circle
  Pt(id='cross_beam', name='wing beam', shape='rod', material='truss', p0=[xb, -yb, Z0], p1=[xb, yb, Z0], r=0.15)
  J(id='beam_weld', a='cross_beam', b='spine1', kind='weld', at=[xb, 0.7, Z0 + 0.15], axis=[0, 1, 0], d=0.05, material='steel')
  for k, side in enumerate((1, -1)):
    y0 = side * yb
    Pt(id='wing%d_mast' % (k + 1), name='wing mast %d' % (k + 1), shape='rod', material='steel', p0=[xb, y0, Z0], p1=[xb, y0 + side * (wl + 0.2), Z0], r=0.06)
    J(id='wing%d_turn' % (k + 1), a='cross_beam', b='wing%d_mast' % (k + 1), kind='axle', at=[xb, y0 - side * 0.05, Z0], axis=[0, 1, 0], d=0.1, material='steel', moves={'range_deg': [-90, 90]})
    Pt(id='wing%d' % (k + 1), name='solar wing %d' % (k + 1), shape='plate', material='solar_cells', c=[xb, y0 + side * (0.2 + wl / 2), Z0 + 0.06 + 0.015], size=[ww, wl, 0.03])
    J(id='wing%d_root' % (k + 1), a='wing%d' % (k + 1), b='wing%d_mast' % (k + 1), kind='weld', at=[xb, y0 + side * (0.2 + wl / 2), Z0 + 0.06], axis=[0, 0, 1], d=0.04, material='steel')
  rw = 2.0; rl = A_rad / 2 / rw
  for k, side in enumerate((1, -1)):
    Pt(id='radiator%d' % (k + 1), name='radiator %d' % (k + 1), shape='plate', material='radiator_white', c=[Lh + 0.6 + rw / 2, 0, Z0 + side * (0.7 + rl / 2)], size=[rw, 0.04, rl])
    J(id='radiator%d_mount' % (k + 1), a='radiator%d' % (k + 1), b='spine1', kind='weld', at=[Lh + 0.6 + rw / 2, 0, Z0 + side * 0.7], axis=[0, 0, side], d=0.05, material='steel')
  # ground: the ship is shown (and placed) on a pair of steel handling stands under the hab and the fuel tank, the cradles
  # its parts ride in before launch; without them it stood on its lower radiator's edge and fell 103 deg in the rest
  # settle. ground=True: finish_specs adds them to the fit mass, the ship's own numbers leave them out
  xf = [p for p in parts if p['id'] == 'fuel_tank'][0]['p0'][0] + Lf / 2
  for k, (xs, R_) in enumerate(((Lh / 2, Rh), (xf, Rt))):
    hz = Z0 - R_ + 0.02
    Pt(id='stand%d' % (k + 1), name='handling stand %d' % (k + 1), shape='block', material='stand', c=[xs, 0, hz / 2], size=[0.8, 1.8 * R_, hz], ground=True)
    J(id='stand%d_bolt' % (k + 1), a='stand%d' % (k + 1), b='hab' if k == 0 else 'fuel_tank', kind='bolt', at=[xs, 0, Z0 - R_ + 0.01], axis=[0, 0, 1], d=0.03)
  mats = {'stand': ['metal_plate', [0.30, 0.31, 0.32], 0.5, 1.0, 400],   # welded steel lattice: mean density
          'hull_white': ['metal_plate', [0.58, 0.58, 0.56], 0.35, 0.0, 2700], 'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850],
          'tank_foil': ['metal_plate', [0.62, 0.48, 0.2], 0.25, 1.0, 2700], 'nozzle_alloy': ['metal_plate', [0.22, 0.21, 0.2], 0.45, 1.0, 8500],
          'window_glass': ['metal_plate', [0.03, 0.035, 0.04], 0.1, 0.0, 2500], 'fabric': ['brown_leather', [0.30, 0.30, 0.32], 0.4, 0.0, 300],
          'panel': ['metal_plate', [0.1, 0.1, 0.1], 0.4, 0.0, 2000], 'truss': ['metal_plate', [0.45, 0.45, 0.44], 0.5, 1.0, 2700],
          'solar_cells': ['metal_plate', [0.03, 0.04, 0.09], 0.6, 0.0, 2300], 'radiator_white': ['metal_plate', [0.78, 0.78, 0.77], 0.2, 0.0, 2700],
          'water_tank_white': ['metal_plate', [0.6, 0.6, 0.62], 0.35, 0.0, 1000]}
  theory = {'principle': 'Both worlds already circle their sun. A short burn near Veyra stretches the ship\'s own path round the sun into an ellipse that just touches the sister world\'s path, so it coasts most of the way for free; a second burn there lets the sister world\'s gravity catch it.',
            'how': '%d engines burn %.0f t of %s; the crew sleep inside a wall of their own drinking water when the sun storms; wings sized for the dimmer sunlight at the far end.' % (n, mp / 1000, D['propellant'].replace('_', ' and ')),
            'numbers': {'crew': crew, 'transfer_days': round(M['days']), 'dv_depart_m_s': round(M['dv1']), 'dv_capture_m_s': round(M['dv2']), 'dv_total_m_s': round(M['dv']),
                        'exhaust_m_s': round(ve), 'propellant_kg': round(mp), 'dry_kg': round(dry), 'loaded_kg': round(m0), 'engines': n, 'thrust_kN': round(F / 1000),
                        'hab_m3': round(math.pi * Rh ** 2 * Lh * 0.75, 1), 'stores_kg': round(stores), 'shelter_kg_m2': round(wall_w * 1000), 'power_kw': round(P / 1000, 1),
                        'solar_m2': round(A_sol, 1), 'sun_far_W_m2': round(S_far), 'radiator_m2': round(A_rad, 1), 'from_au': D['from_au'], 'to_au': D['to_au'],
                        'rho_ox': pp['rho_ox'], 'rho_fuel': pp['rho_fuel'], 'OF': OF}}
  span = 2 * (yb + 0.2 + wl); ext = xc + Lc + Lb + 0.3
  out = {'id': D['id'], 'name': D['name'], 'size': round(max(ext, span), 2), 'tris': 200000, 'engine': {}, 'era': D.get('era', 'B'),
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'invention': True, 'material_query': 'solar panel array | nasa:spacecraft solar array | oil:Solar panel'},
         'fit': {'form': 'assembly', 'item_type': 'spacecraft_transfer', 'world_kind': 'orbital', 'shape_bar': 'novel', 'bbox_m': [round(ext, 2), round(span, 2), round(2 * max(Rh, Rt, rl + 0.45), 2)],
                 'density': 600, 'mass_kg': round(dry), 'payload_kg': crew * 100, 'tol': {'size': 0.2, 'mass': 0.9},
                 'uses': ['board', 'sleep', 'eat', 'drink', 'look_out', 'dock', 'open', 'shelter'], 'features': ['hatch', 'window', 'light', 'radio', 'air_supply', 'galley', 'toilet', 'storm_shelter'],
                 'contents': [{'id': 'water_store', 'kind': 'drink', 'name': 'drinking water (the shelter wall)', 'uses': ['open', 'pour', 'drink']},
                              {'id': 'food_store', 'kind': 'food', 'name': 'meal packs for %d days' % days, 'uses': ['open', 'heat', 'eat']},
                              {'id': 'oxygen', 'kind': 'supply', 'name': 'oxygen generator', 'uses': ['breathe']}],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 15.0, 'function': {'kind': 'transfer', 'load_kg': crew * 100}, 'theory': theory}}}
  return out


if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); from finish_specs import finish; out = finish(spec(D)); json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('SHIP', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
