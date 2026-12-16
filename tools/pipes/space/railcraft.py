# Launch-rail sounding rocket: a solid-motor rocket that carries instruments up through the air and drops them back
# under a parachute, fired from a steel launch rail on a braced tower. Designed from physics and written as an
# invention assembly spec (invent/assembly.py), judged by build/motion checks, flight physics and real-looking
# materials, never by likeness to a real rocket.
#   python3 railcraft.py DESIGN.json OUT_SPEC.json
# Physics (sources):
#   - exhaust speed / nozzle area ratio / thrust coefficient from rocket.exhaust (Sutton & Biblarz eq. 3-16, 3-25),
#     composite solid (ammonium perchlorate + rubber binder + aluminium) at ~6 MPa: propellants.json
#   - motor case: thin-wall hoop stress t = p r SF / sigma_y; flat bulkhead t = r sqrt(3 p SF / 4 sigma_y)
#     (Roark, clamped circular plate)
#   - flight: vertical, thrust with the nozzle's pressure term (p_e - p_a) A_e, drag 1/2 rho v^2 Cd(M) A, standard air
#     (lapse 6.5 K/km to 11 km, isothermal above), Cd(M) body+fins: 0.42 subsonic, peak 0.75 at M 1.1, ~ M^-0.6 beyond
#   - stability: Barrowman (1967) centre of pressure: ogive nose CN 2 at 0.466 L_n; n fins
#     CN_f = (1 + R / (s + R)) 4 n (s/d)^2 / (1 + sqrt(1 + (2 l_m / (c_r + c_t))^2)); static margin (X_cp - X_cg)/d
#     1.5..3 calibers at lift-off and burn-out
#   - fin flutter: NACA TN 4197 (Martin 1958) as used in amateur and sounding rocketry:
#     V_f = a sqrt(G / (1.337 AR^3 p (lambda + 1) / (2 (AR + 2) (t/c)^3))); flight speed must stay below V_f / 1.5
#   - rail: the fins only steer once the air speed is high enough that a crosswind gust cannot swing the nose far;
#     exit speed v >= w / tan(alpha_max) (w = 5 m/s gust, alpha_max 10 deg) -> travel L = v^2 / (2 a), a = F/m - g
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from rocket import exhaust, bell
G0 = 9.80665

def air(h):
  T = 288.15 - 0.0065 * min(h, 11000); p = 101325 * (T / 288.15) ** 5.2559 if h <= 11000 else 22632 * math.exp(-(h - 11000) / (287.05 * 216.65 / G0))
  return p / (287.05 * T), p, math.sqrt(1.4 * 287.05 * T)
def cd(M): return 0.42 if M < 0.8 else 0.42 + (0.75 - 0.42) * (M - 0.8) / 0.3 if M < 1.1 else 0.75 * (1.1 / M) ** 0.6

def layout(D, mp, s, tf):
  """Lengths (m, from the nose tip), masses and positions for propellant mass mp, fin span s, fin thickness tf."""
  pp = json.load(open(os.path.join(HERE, 'propellants.json')))['propellants'][D['propellant']]
  d = D['diameter_m']; R = d / 2; pc = D['chamber_MPa'] * 1e6; sig = D['case_yield_MPa'] * 1e6; SF = D['safety_factor']
  t_case = max(0.002, pc * R * SF / sig); t_bh = R * math.sqrt(3 * pc * SF / (4 * sig))
  ri = R - t_case - 0.001; Lm = mp / (pp['rho_grain'] * D['loading'] * math.pi * ri * ri)   # grain (length Lm) fills 'loading' of the bore
  Lc = Lm + 0.08                                      # case: grain + forward closure 3 cm + aft closure 5 cm
  Ln = D['nose_calibers'] * d; Lp = D['bay_m']; cr = D['fin_chord_calibers'] * d
  ve, eps, cf = exhaust(pp, pc, 101325.0)
  m = []   # (name, mass, x of its centre from the tip)
  m.append(('nose', 0.67 * math.pi * R * Ln * 0.003 * 1850 + 0.3, 0.62 * Ln))   # glass-fibre ogive shell + tip
  m.append(('bay', 2 * math.pi * R * Lp * 0.002 * 2700, Ln + Lp / 2))
  m.append(('payload', D['payload_kg'], Ln + Lp * 0.45))
  m.append(('case', 2 * math.pi * R * Lc * t_case * 2700 + 2 * math.pi * R * R * t_bh * 2700, Ln + Lp + Lc / 2))
  m.append(('fins', D['fins'] * cr * s * tf * 2700, Ln + Lp + Lc - cr / 2))
  xs = Ln + Lp + Lc
  m.append(('nozzle', 2.2 * mp ** 0.5 * 0.1, xs + 0.06))
  m.append(('buttons', 0.2, Ln + Lp + Lc * 0.5))
  dry = sum(q[1] for q in m); x_dry = sum(q[1] * q[2] for q in m) / dry
  x_prop = Ln + Lp + 0.03 + Lm / 2
  return dict(pp=pp, d=d, R=R, t_case=t_case, t_bh=t_bh, Lm=Lm, Lc=Lc, Ln=Ln, Lp=Lp, cr=cr, s=s, tf=tf, ve=ve, eps=eps, cf=cf, masses=m, dry=dry, x_dry=x_dry, x_prop=x_prop, mp=mp,
              L_body=xs)

def cp(L):
  d, R, s, cr = L['d'], L['R'], L['s'], L['cr']; n = 4
  CNn, Xn = 2.0, 0.466 * L['Ln']
  lm = s   # rectangular fins: mid-chord line is straight out
  CNf = (1 + R / (s + R)) * (4 * n * (s / d) ** 2) / (1 + math.sqrt(1 + (2 * lm / (2 * cr)) ** 2))
  Xb = L['L_body'] - cr; Xf = Xb + (1 / 6) * (2 * cr - cr * cr / (2 * cr))
  return (CNn * Xn + CNf * Xf) / (CNn + CNf), CNf

def margin(L, mp_left):
  m = L['dry'] + mp_left; xcg = (L['dry'] * L['x_dry'] + mp_left * L['x_prop']) / m
  return (cp(L)[0] - xcg) / L['d'], xcg

def flutter_v(L, p, a):
  cr = L['cr']; s = L['s']; S = cr * s; AR = s * s / S; lam = 1.0; tc = L['tf'] / cr; G = 26e9   # aluminium shear modulus
  return a * math.sqrt(G / (1.337 * AR ** 3 * p * (lam + 1) / (2 * (AR + 2) * tc ** 3)))

def fly(D, L, dt=0.01):
  m0 = L['dry'] + L['mp']; F0 = D['thrust_weight'] * m0 * G0; mdot = F0 / L['ve']; tb = L['mp'] / mdot
  At = F0 / (D['chamber_MPa'] * 1e6 * L['cf']); Ae = At * L['eps']; A = math.pi * L['R'] ** 2 + 4 * L['s'] * L['tf']
  h = v = t = 0.0; m = m0; out = dict(tb=tb, F0=F0, mdot=mdot, At=At, Ae=Ae, qmax=0.0, vmax=0.0, gmax=0.0, flutter_ratio=0.0, Mmax=0.0)
  while True:
    rho, p, a = air(h); burning = t < tb
    F = (F0 + (101325 - p) * Ae) if burning else 0.0
    Dg = 0.5 * rho * v * v * cd(abs(v) / a) * A * (1 if v >= 0 else -1)
    acc = (F - Dg) / m - G0
    out['qmax'] = max(out['qmax'], 0.5 * rho * v * v); out['vmax'] = max(out['vmax'], v); out['gmax'] = max(out['gmax'], (F - Dg) / m / G0)
    out['Mmax'] = max(out['Mmax'], v / a)
    if v > 1: out['flutter_ratio'] = max(out['flutter_ratio'], v / flutter_v(L, p, a))
    v += acc * dt; h += v * dt; t += dt
    if burning: m -= mdot * dt
    if v < 0 and not burning: break
    if t > 600: break
  out.update(apogee_m=h, t_apogee=t)
  return out

def design(D):
  # 1. size propellant for the apogee (bisection), fins for the stability margin, fin thickness for flutter
  s = D['fin_span_calibers0'] * D['diameter_m']; tf = 0.004
  for _ in range(6):
    lo, hi = 1.0, 2000.0
    for _ in range(40):
      mp = (lo * hi) ** 0.5; L = layout(D, mp, s, tf); f = fly(D, L, 0.02)
      if f['apogee_m'] < D['apogee_km'] * 1000: lo = mp
      else: hi = mp
    L = layout(D, hi, s, tf)
    sm0, _ = margin(L, L['mp']); smb, _ = margin(L, 0.0)
    if min(sm0, smb) < D['margin_min']: s *= 1.08; continue
    f = fly(D, L, 0.01)
    if f['flutter_ratio'] > 1 / 1.5: tf *= 1.12; continue
    break
  for _ in range(60):   # final tweak loops: keep growing until both hold
    L = layout(D, L['mp'], s, tf); sm0, _ = margin(L, L['mp']); smb, _ = margin(L, 0.0); f = fly(D, L, 0.01)
    if min(sm0, smb) < D['margin_min']: s *= 1.04; continue
    if f['flutter_ratio'] > 1 / 1.5: tf *= 1.06; continue
    if f['apogee_m'] < D['apogee_km'] * 1000: L['mp'] *= 1.02; continue
    break
  m0 = L['dry'] + L['mp']; a0 = f['F0'] / m0 - G0
  v_exit = D['gust_ms'] / math.tan(math.radians(D['alpha_max_deg'])); travel = v_exit ** 2 / (2 * a0)
  L.update(flight=f, margin_liftoff=sm0, margin_burnout=smb, m0=m0, a0=a0, v_exit_need=v_exit, rail_travel=travel)
  return L

def spec(D):
  L = design(D); f = L['flight']; R = L['R']; parts = []; joints = []
  def P(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  za = D['stand_m']                       # rocket's aft end above the slab
  Lb = L['L_body']; top = za + Lb         # nose tip height
  def z(x): return top - x                # nose-tip distance -> height
  # tower: slab, blast plate, steel rail on the +x side, three braced legs
  rx = R + 0.045
  zb_aft = za + L['cr'] + 0.05                        # aft rail button (just above the fins' leading edge)
  z_rail_top = math.ceil((zb_aft + L['rail_travel'] * 1.15 + 0.05) * 2) / 2   # the aft button travels past the need, +15 %
  rail_len = z_rail_top; travel_avail = z_rail_top - zb_aft
  slab = 2.8
  P(id='slab', name='launch pad', shape='plank', material='concrete', c=[0.3, 0, -0.3], size=[slab, slab, 0.6], bevel=0.04, ground=True)
  P(id='blast_plate', name='blast deflector', shape='plate', material='steel', c=[0, 0, 0.04], size=[0.9, 0.9, 0.08], bevel=0.05, ground=True)
  J(id='blast_bolts', a='blast_plate', b='slab', kind='bolt', at=[0.35, 0.35, 0.0], axis=[0, 0, 1], d=0.016)
  P(id='rail', name='launch rail', shape='plank', material='rail_yellow', c=[rx + 0.03, 0, z_rail_top / 2], size=[0.06, 0.05, z_rail_top], bevel=0.05, ground=True)
  J(id='rail_foot', a='rail', b='slab', kind='bolt', at=[rx + 0.03, 0, 0.0], axis=[0, 0, 1], d=0.02)
  for k, (dx, dy) in enumerate(((1.0, 0.75), (1.0, -0.75), (-0.2, 0.0))):
    zt = z_rail_top * (0.72 if k < 2 else 0.5); x0 = rx + 0.03 + dx; y0 = dy if k < 2 else 0
    if k == 2: x0 = rx + 0.03 + 1.1; zt = z_rail_top * 0.45
    P(id='leg%d' % (k + 1), name='tower brace %d' % (k + 1), shape='rod', material='steel', p0=[x0, y0, 0.0], p1=[rx + 0.06, 0, zt], r=0.03, ground=True)
    J(id='leg%d_foot' % (k + 1), a='leg%d' % (k + 1), b='slab', kind='weld', at=[x0, y0, 0.01], axis=[0, 0, 1], d=0.03, material='steel')
    J(id='leg%d_head' % (k + 1), a='leg%d' % (k + 1), b='rail', kind='weld', at=[rx + 0.062, 0, zt], axis=[1, 0, 0], d=0.03, material='steel')
  # rocket from the nose down
  Ln, Lp, Lm, Lc, cr, s, tf = L['Ln'], L['Lp'], L['Lm'], L['Lc'], L['cr'], L['s'], L['tf']
  og = []
  for k in range(13):   # tangent ogive: r(x) for x from the tip
    x_ = Ln * k / 12; rho_ = (R * R + Ln * Ln) / (2 * R); og.append([max(0.002, math.sqrt(max(rho_ ** 2 - (Ln - x_) ** 2, 0)) + R - rho_), Ln - x_])
  P(id='nose', name='nose cone', shape='lathe', material='hull_white', p0=[0, 0, z(Ln)], axis=[0, 0, 1], profile=[[r_, zz] for r_, zz in reversed(og)], wall=0.003, sides=48)
  P(id='bay', name='instrument bay', shape='tube', material='hull_white', p0=[0, 0, za + Lc - 0.05], p1=[0, 0, z(Ln) + 0.04], r=R, wall=0.002)
  J(id='nose_screws', a='nose', b='bay', kind='bolt', at=[R * 0.99, 0, z(Ln) + 0.02], axis=[1, 0, 0], d=0.005)
  P(id='instruments', name='instrument deck', shape='disc', material='panel', c=[0, 0, z(Ln + Lp * 0.5)], r=R - 0.004, t=0.012, axis=[0, 0, 1])
  J(id='deck_screws', a='instruments', b='bay', kind='bolt', at=[R - 0.002, 0, z(Ln + Lp * 0.5)], axis=[1, 0, 0], d=0.004)
  P(id='chute', name='parachute pack', shape='rod', material='fabric', p0=[0, 0, z(Ln + Lp * 0.2)], p1=[0, 0, z(Ln + Lp * 0.05)], r=R * 0.7)
  P(id='chute_plate', name='parachute plate', shape='disc', material='panel', c=[0, 0, z(Ln + Lp * 0.2) - 0.006], r=R - 0.004, t=0.012, axis=[0, 0, 1])
  J(id='chute_tie', a='chute', b='chute_plate', kind='glue', at=[0, 0, 0])
  J(id='chute_plate_screws', a='chute_plate', b='bay', kind='bolt', at=[R - 0.002, 0, z(Ln + Lp * 0.2) - 0.006], axis=[1, 0, 0], d=0.004)

  P(id='case', name='motor case', shape='tube', material='hull_white', p0=[0, 0, za], p1=[0, 0, za + Lc], r=R, wall=L['t_case'])
  J(id='bay_coupler', a='bay', b='case', kind='bolt', at=[R * 0.99, 0, za + Lc - 0.025], axis=[1, 0, 0], d=0.006)
  rg = R - L['t_case'] - 0.001
  P(id='grain', name='propellant grain', shape='tube', material='grain', p0=[0, 0, za + 0.05], p1=[0, 0, za + 0.05 + Lm], r=rg, wall=rg * (1 - math.sqrt(1 - D['loading'])))
  J(id='grain_bond', a='grain', b='case', kind='glue', at=[0, 0, 0])
  rt = math.sqrt(f['At'] / math.pi); prof, re, Lnz = bell(rt, min(L['eps'], 12))
  sc = min(1.0, (R * 0.92) / re); prof = [[r_ * sc, z_ * sc] for r_, z_ in prof]   # the bell never wider than the case
  Lnz *= sc; tb_ = max(0.01, L['t_bh']); zt_ = za + tb_ - max(z_ for _, z_ in prof)   # chamber end sits in the closure's bore
  P(id='aft_closure', name='aft closure', shape='disc', material='steel', c=[0, 0, za + tb_ / 2], r=R - L['t_case'] - 0.0005, t=tb_, axis=[0, 0, 1])
  J(id='closure_ring', a='aft_closure', b='case', kind='bolt', at=[R - L['t_case'] / 2, 0, za + tb_ / 2], axis=[1, 0, 0], d=0.006)
  P(id='nozzle', name='nozzle', shape='lathe', material='nozzle_alloy', p0=[0, 0, zt_], axis=[0, 0, 1], profile=prof, wall=max(0.004, rt * 0.25), sides=40)
  rc_ = max(r_ for r_, _ in prof)
  J(id='nozzle_bolts', a='nozzle', b='aft_closure', kind='bolt', at=[rc_ * 0.95, 0, za + tb_ * 0.5], axis=[0, 0, 1], d=0.005)
  for k in range(4):
    a = math.pi / 4 + k * math.pi / 2; ca, sa = math.cos(a), math.sin(a)
    P(id='fin%d' % (k + 1), name='fin %d' % (k + 1), shape='plate', material='fin_paint', c=[ca * (R + s / 2), sa * (R + s / 2), za + cr / 2], size=[s, tf, cr], yaw=math.degrees(a), bevel=0.05)
    J(id='fin%d_root' % (k + 1), a='fin%d' % (k + 1), b='case', kind='weld', at=[ca * R * 1.01, sa * R * 1.01, za + cr * 0.4], axis=[0, 0, 1], d=0.008, material='al_li')
  for k, xb in enumerate((Ln + Lp + Lm * 0.15, Lb - cr - 0.05)):   # Lb - cr - 0.05 sits at zb_aft   # two rail buttons on the +x side, shear-pinned to the rail until it lifts
    zb = z(xb)
    P(id='button%d' % (k + 1), name='rail button %d' % (k + 1), shape='rod', material='steel', p0=[R - 0.004, 0, zb], p1=[rx + 0.002, 0, zb], r=0.012)
    J(id='button%d_screw' % (k + 1), a='button%d' % (k + 1), b='case', kind='bolt', at=[R - L['t_case'] / 2, 0, zb], axis=[1, 0, 0], d=0.006)
    J(id='button%d_pin' % (k + 1), a='button%d' % (k + 1), b='rail', kind='pin', at=[rx + 0.002, 0, zb], axis=[1, 0, 0], d=0.004)
  height = max(top, z_rail_top)
  mats = {'concrete': ['rock_face', [0.42, 0.41, 0.39], 0.4, 0.0, 2400], 'steel': ['metal_plate', [0.35, 0.35, 0.36], 0.3, 1.0, 7850],
          'rail_yellow': ['metal_plate', [0.55, 0.42, 0.08], 0.35, 0.0, 7850], 'hull_white': ['metal_plate', [0.62, 0.62, 0.6], 0.25, 0.0, 1850],
          'al_li': ['metal_plate', [0.78, 0.78, 0.77], 0.25, 1.0, 2700] if os.environ.get('SPACE_AL_LI_BARE', '1') == '1' else ['metal_plate', [0.6, 0.6, 0.6], 0.25, 0.0, 2700], 'fin_paint': ['metal_plate', [0.6, 0.6, 0.58], 0.25, 0.0, 2700],   # painted aluminium fins (14 Dec: bare scan relief read as quilted paper); al_li weld beads bare metal (rocket.py AL_LI, 15 Dec)
          'nozzle_alloy': ['metal_plate', [0.07, 0.07, 0.07], 0.5, 0.0, 1800],
          'grain': ['brown_mud_02', [0.25, 0.22, 0.2], 0.4, 0.0, L['pp']['rho_grain']], 'fabric': ['brown_leather', [0.6, 0.25, 0.08], 0.4, 0.0, 600],
          'panel': ['metal_plate', [0.1, 0.12, 0.1], 0.4, 0.0, 1900]}
  num = {'propellant': D['propellant'], 'propellant_kg': round(L['mp'], 1), 'lift_off_kg': round(L['m0'], 1), 'length_m': round(Lb, 2), 'diameter_m': L['d'],
         'isp_sl_s': round(L['ve'] / G0), 'thrust_kN': round(f['F0'] / 1000, 1), 'burn_s': round(f['tb'], 1), 'apogee_km': round(f['apogee_m'] / 1000, 1),
         'max_mach': round(f['Mmax'], 2), 'max_q_kPa': round(f['qmax'] / 1000, 1), 'max_g': round(f['gmax'], 1),
         'margin_liftoff_cal': round(L['margin_liftoff'], 2), 'margin_burnout_cal': round(L['margin_burnout'], 2),
         'fin_span_m': round(s, 3), 'fin_chord_m': round(cr, 3), 'fin_t_mm': round(tf * 1000, 1), 'flutter_ratio': round(f['flutter_ratio'], 2),
         'case_wall_mm': round(L['t_case'] * 1000, 1), 'chamber_MPa': D['chamber_MPa'], 'rail_m': rail_len, 'rail_exit_need_ms': round(L['v_exit_need'], 1),
         'rail_exit_ms': round(math.sqrt(2 * L['a0'] * travel_avail), 1)}
  theory = {'principle': 'A tube packed with a rubbery fuel-and-oxidiser solid burns from the inside out; the hot gas leaves through a narrowing then widening nozzle and pushes the rocket the other way. Fins at the tail keep the push of the air behind the weight, so the rocket points into the wind of its own speed like a weathervane.',
            'how': 'The rail holds it straight until it is fast enough for the fins to steer; it climbs through the air in %.0f s of burning, coasts up to %.0f km, and the nose section comes down under a parachute with its instruments.' % (f['tb'], f['apogee_m'] / 1000),
            'numbers': num}
  out = {'id': D['id'], 'name': D['name'], 'era': D.get('era', 'VII'), 'size': round(height, 2), 'tris': 120000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'painted metal surface', 'invention': True, 'backplate': D.get('backplate', 'derelict_highway_midday')},
         'fit': {'form': 'assembly', 'item_type': 'sounding_rocket', 'shape_bar': 'novel', 'bbox_m': [round(slab, 2), round(slab, 2), round(height, 2)],
                 'density': 2700, 'mass_kg': round(L['dry'] + L['mp'], 1), 'payload_kg': D['payload_kg'], 'tol': {'size': 0.2, 'mass': 0.6},
                 'uses': ['load', 'launch', 'recover'], 'features': ['launch_rail', 'parachute', 'radio', 'fins'], 'contents': [],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 12.0, 'function': {'kind': 'rocket', 'load_kg': D['payload_kg']}, 'theory': theory}}}
  return out, L

def measured(S, D):
  """Re-derive flight, stability, flutter, case strength and rail exit from the BUILT parts (craft_gates 'sounder')."""
  P = {p['id']: p for p in S['fit']['assembly']['parts']}; pp = json.load(open(os.path.join(HERE, 'propellants.json')))['propellants'][D['propellant']]
  fin = P['fin1']; s, tf, cr = fin['size']; gr = P['grain']; ro = gr['r']; ri = ro - gr['wall']; Lg = gr['p1'][2] - gr['p0'][2]
  mp = math.pi * (ro * ro - ri * ri) * Lg * pp['rho_grain']
  case = P['case']; R = case['r']; t_case = case['wall']; Lc = case['p1'][2] - case['p0'][2]
  Ln = max(z_ for _, z_ in P['nose']['profile']) - min(z_ for _, z_ in P['nose']['profile'])
  Dm = dict(D, diameter_m=2 * R, nose_calibers=Ln / (2 * R), fin_chord_calibers=cr / (2 * R))
  L = layout(Dm, mp, s, tf)
  f = fly(Dm, L, 0.01); m0 = L['dry'] + mp; a0 = f['F0'] / m0 - G0
  sm0, _ = margin(L, mp); smb, _ = margin(L, 0.0)
  rail = P['rail']; z_top = rail['c'][2] + rail['size'][2] / 2; zb = P['button2']['p0'][2]
  v_exit = math.sqrt(2 * a0 * max(z_top - zb, 0.0)); need = D['gust_ms'] / math.tan(math.radians(D['alpha_max_deg']))
  hoop = D['chamber_MPa'] * R / t_case
  return dict(mp=mp, apogee_km=f['apogee_m'] / 1000, margin_liftoff=sm0, margin_burnout=smb, flutter_ratio=f['flutter_ratio'],
              v_exit=v_exit, v_need=need, hoop_MPa=hoop, hoop_allow=D['case_yield_MPa'] / D['safety_factor'], qmax_kPa=f['qmax'] / 1000, Mmax=f['Mmax'])

def flight_photo(out):
  """Photo-only copy: the flight vehicle without its pad, rail and tower (14 Dec CPU colour check: the 10.5 m rail
  tower left the 3 m x 0.16 m rocket under 4 % of the frame, NO_OBJECT). Judged on materials only, never flown."""
  import copy; o = copy.deepcopy(out); A = o['fit']['assembly']
  drop = {p_['id'] for p_ in A['parts'] if p_.get('ground')}
  A['parts'] = [p_ for p_ in A['parts'] if p_['id'] not in drop]; A['joints'] = [j for j in A['joints'] if j['a'] not in drop and j['b'] not in drop]
  ln = A['theory']['numbers']['length_m'] + 0.1   # nozzle below the aft closure
  o['id'] = o['id'] + '_flight'; o['name'] = o['name'] + ' (flight vehicle, photo check)'; o['size'] = round(ln, 2)
  o['fit']['bbox_m'] = [0.5, 0.5, round(ln, 2)]; o['fit']['mass_kg'] = o['fit'].get('mass_craft_kg', o['fit']['mass_kg']); o['fit'].pop('mass_ground_kg', None); o['fit']['photo_only'] = True
  o['fit']['features'] = [f_ for f_ in o['fit']['features'] if f_ != 'launch_rail']
  return o

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); out, L = spec(D)
  from finish_specs import finish; out = finish(out)
  json.dump(out, open(sys.argv[2], 'w'), indent=1)
  json.dump(flight_photo(out), open(sys.argv[2].replace('.json', '_flight.json'), 'w'), indent=1)
  print('RAILCRAFT', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
