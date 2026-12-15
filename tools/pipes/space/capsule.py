# Re-entry capsule: brings a crew home from orbit round Veyra through the air, on its own (the launcher's capsule as a
# craft of its own: what lands on the ground). Designed from physics and written as an invention assembly spec,
# judged by build/motion checks, re-entry physics and real-looking materials, never by likeness to a real capsule.
#   python3 capsule.py DESIGN.json OUT_SPEC.json
# Physics (sources):
#   - entry: point mass in the plane of the orbit, ballistic (no lift), round planet, exponential-fit air
#     rho = 1.225 exp(-h / 7200) (Earth-like air, as the engines' weather), drag 1/2 rho v^2 Cd A with Cd 1.4 for a
#     blunt shield at hypersonic speed (Newtonian, sphere-cone/spherical-segment shields 1.3-1.6)
#   - deorbit burn from a circular orbit: perigee lowered to give the entry angle at 120 km (vis-viva)
#   - stagnation heating, Sutton & Graves (1971): q = 1.7415e-4 sqrt(rho / r_n) v^3 (W/m2, SI), r_n the shield's
#     radius of curvature; heat load Q = integral q dt
#   - ablator: recession = Q / (rho_abl H_eff), H_eff ~ 30 MJ/kg for charring phenolic-resin ablators at these
#     fluxes; the shield must be >= 1.5 x recession + 1 cm of char/insulation
#   - parachutes: terminal speed v = sqrt(2 m g / (rho Cd S)), Cd 0.8 round canopy; canopy + lines ~ 0.06 kg/m2,
#     packed at ~ 450 kg/m3 (pressure-packed nylon)
#   - landing: solid retro motors fire just above the ground and take the last v_chute - 2 m/s: impulse m dv
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
G0 = 9.80665; MU = 3.904e14; RV = 6.340e6; H_ATM = 7200.0

def entry(D, m, A, rn, dt=0.05):
  """Ballistic entry from a circular orbit at D['orbit_km'] after a deorbit burn aiming at D['entry_deg'] at 120 km."""
  r0 = RV + D['orbit_km'] * 1e3; re = RV + 120e3; v0 = math.sqrt(MU / r0)
  # find the apoapsis speed (after the burn) that gives the entry flight-path angle at re (angular momentum + energy)
  gam = math.radians(D['entry_deg'])
  lo, hi = 0.5 * v0, v0
  for _ in range(60):
    va = (lo + hi) / 2; E = va * va / 2 - MU / r0; ve = math.sqrt(2 * (E + MU / re)); cg = r0 * va / (re * ve)
    if cg > math.cos(gam): hi = va
    else: lo = va
  dv = v0 - va; E = va * va / 2 - MU / r0; v = math.sqrt(2 * (E + MU / re)); g = gam   # negative: going down
  r = re; x = 0.0; t = 0.0; Cd = 1.4; Q = 0.0; out = dict(deorbit_dv=dv, v_entry=v, gmax=0.0, qmax=0.0)
  while r > RV + D['chute_km'] * 1e3:
    h = r - RV; rho = 1.225 * math.exp(-h / H_ATM)
    Dg = 0.5 * rho * v * v * Cd * A / m; gr = MU / r / r
    q = 1.7415e-4 * math.sqrt(rho / rn) * v ** 3; Q += q * dt; hot = q > 0.05 * out['qmax']; out['t_hot'] = out.get('t_hot', 0.0) + (dt if hot else 0.0); out['qmax'] = max(out['qmax'], q); out['gmax'] = max(out['gmax'], Dg / G0)
    dvdt = -Dg - gr * math.sin(g); dgdt = (-gr * math.cos(g) + v * v * math.cos(g) / r) / v
    v += dvdt * dt; g += dgdt * dt
    r += v * math.sin(g) * dt; x += v * math.cos(g) * dt * RV / r; t += dt
    if t > 3000: break
  out.update(Q=Q, v_chute=v, t_entry=t, range_km=x / 1e3)
  return out

def shield_need(D, f, rec):
  # recession x 1.5 + the depth the heat soaks into the char/insulation while it glows: 3 sqrt(alpha t_hot)
  # (alpha ~ 3e-7 m2/s for low-density phenolic char, the back face stays cool past ~3 diffusion lengths)
  return 1.5 * rec + 3 * math.sqrt(D.get('ablator_alpha', 3e-7) * f['t_hot'])
def chute_area(m, v_land, rho=1.225, Cd=0.8): return 2 * m * G0 / (rho * Cd * v_land ** 2)

def design(D):
  cr = D['base_r']; rn = D['nose_r_calibers'] * 2 * cr; A = math.pi * cr * cr
  m = D['mass_kg']; f = entry(D, m, A, rn)
  rec = f['Q'] / (D['ablator_rho'] * D['ablator_H_MJ'] * 1e6); t_shield = shield_need(D, f, rec)
  S = chute_area(m, D['chute_ms']); Dc = math.sqrt(4 * S / D['chutes'] / math.pi); canopy_kg = S * 0.06   # S = all canopies together
  pack_V = canopy_kg / 450.0
  I_retro = m * (D['chute_ms'] - 2.0)                       # N s the retros must give
  return dict(cr=cr, rn=rn, A=A, m=m, flight=f, recession=rec, t_shield=t_shield, S=S, Dc=Dc, canopy_kg=canopy_kg, pack_V=pack_V, I_retro=I_retro)

def spec(D):
  X = design(D); cr, ch = X['cr'], D['height']; parts = []; joints = []
  def P(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  z0 = D['leg_m']                                              # shield's lowest point above the ground on its landing legs
  ts = X['t_shield']; rn = X['rn']
  def sag(r_): return rn - math.sqrt(rn * rn - r_ * r_)   # the shield is a spherical cap of the nose radius the heating law uses
  dep = sag(cr) + 0.06                                     # + a short rounded shoulder up to the hull joint
  prof = [[max(0.002, cr * k / 10), sag(cr * k / 10)] for k in range(11)] + [[cr * 1.005, sag(cr) + 0.03], [cr * 0.995, dep]]
  P(id='heatshield', name='ablative heat shield', shape='lathe', material='ablative', p0=[0, 0, z0], axis=[0, 0, 1], profile=prof, wall=round(ts, 3), sides=64)
  P(id='hull', name='pressure hull', shape='lathe', material='hull_paint', p0=[0, 0, z0 + dep], axis=[0, 0, 1],
    profile=[[cr, 0.0], [cr * 0.98, 0.1], [cr * 0.42, ch * 0.92], [cr * 0.3, ch], [0.002, ch + 0.02]], wall=0.02, sides=64)
  J(id='shield_bolts', a='heatshield', b='hull', kind='bolt', at=[cr * 0.92, 0, z0 + dep + 0.02], axis=[0, 0, 1], d=0.012)
  zb = z0 + dep
  # backshell panel joins: the shell is built from riveted conical panels; each join is a thin proud strap (13 Dec, by
  # eye: one seamless cone read as a toy)
  def r_at(h): return cr * 0.98 + (h - 0.1) / (ch * 0.92 - 0.1) * (cr * 0.42 - cr * 0.98)
  for q, f in enumerate((0.80, 0.93)):   # above the hatch and the leg hinges (their swing hit lower joins)
    h0 = 0.1 + f * (ch * 0.92 - 0.1) - 0.018; h1 = h0 + 0.036
    P(id='join%d' % (q + 1), name='backshell panel join %d' % (q + 1), shape='lathe', material='seam', p0=[0, 0, z0 + dep], axis=[0, 0, 1], sides=64,
      profile=[[r_at(h0) + 0.007, h0], [r_at(h1) + 0.007, h1]], wall=0.008)
    J(id='join%d_weld' % (q + 1), a='join%d' % (q + 1), b='hull', kind='weld', at=[r_at(h0 + 0.018) + 0.003, 0, z0 + dep + h0 + 0.018], axis=[0, 0, 1], d=0.01, material='steel')
  # hatch on a hinge in the sloped side wall (the launcher capsule's proven layout)
  hrel = ch * 0.45; t_ = (hrel - 0.1) / (ch * 0.92 - 0.1); rh = cr * 0.98 + t_ * (cr * 0.42 - cr * 0.98)
  slope = math.atan2(cr * 0.98 - cr * 0.42, ch * 0.92 - 0.1); nx, nz = math.cos(slope), math.sin(slope); hz = zb + hrel
  P(id='hatch', name='crew hatch', shape='plate', material='hull_paint', c=[rh + nx * 0.035, 0, hz + nz * 0.035], size=[0.05, 0.7, 0.85], pitch=-math.degrees(slope))
  xf = math.sqrt(max(rh ** 2 - 0.36 ** 2, 0.01))
  P(id='hatch_frame', name='hatch frame', shape='plate', material='steel', c=[xf + nx * 0.01, 0.36, hz + nz * 0.01], size=[0.08, 0.06, 0.85], pitch=-math.degrees(slope))
  J(id='hatch_frame_weld', a='hatch_frame', b='hull', kind='weld', at=[math.sqrt(max(rh ** 2 - 0.33 ** 2, 0.01)), 0.33, hz], axis=[-math.sin(slope), 0, math.cos(slope)], d=0.02, material='steel')
  J(id='hatch_hinge', a='hatch_frame', b='hatch', kind='hinge', at=[xf + nx * 0.035, 0.365, hz + nz * 0.035], axis=[-math.sin(slope), 0, math.cos(slope)], d=0.025, moves={'range_deg': [0, 90]})
  for k, a in enumerate((0.9, -0.9)):
    P(id='window%d' % (k + 1), name='window %d' % (k + 1), shape='disc', material='window_glass', c=[cr * 0.62 * math.cos(a), cr * 0.62 * math.sin(a), zb + ch * 0.6], r=0.12, t=0.04, axis=[math.cos(a), math.sin(a), 0.6])
    J(id='window%d_seal' % (k + 1), a='window%d' % (k + 1), b='hull', kind='glue', at=[0, 0, 0])
  nret = D['retros']; Iper = X['I_retro'] / nret; rret = 0.06; Lret = max(0.25, Iper / (2300 * 1750 * math.pi * (rret - 0.006) ** 2 * 0.8))
  zf = zb + 0.05 + Lret + 0.04                                 # cabin floor over the equipment bay that holds the retros
  def hull_r(zr):   # inner radius of the hull profile at height zr above the shield joint
    pr = [[cr, 0.0], [cr * 0.98, 0.1], [cr * 0.42, ch * 0.92]]
    for (r0, z0_), (r1, z1_) in zip(pr, pr[1:]):
      if z0_ <= zr <= z1_: return r0 + (r1 - r0) * (zr - z0_) / (z1_ - z0_) - 0.02
    return cr * 0.42 - 0.02
  rd = hull_r(zf - zb) - 0.004
  P(id='deck', name='cabin floor', shape='disc', material='panel', c=[0, 0, zf], r=rd, t=0.04, axis=[0, 0, 1])
  J(id='deck_weld', a='deck', b='hull', kind='weld', at=[rd + 0.004, 0, zf], axis=[0, 0, 1], d=0.03, material='steel')
  ys = [(-0.35, 0.35), (-0.55, 0.0, 0.55)][min(D['crew'], 3) - 2] if D['crew'] >= 2 else (0.0,)
  for k, y in enumerate(ys):
    P(id='seat%d' % (k + 1), name='couch %d' % (k + 1), shape='plank', material='seat_fabric', c=[-0.1, y, zf + 0.42], size=[1.2, 0.45, 0.12], pitch=20)
    P(id='seat%d_leg' % (k + 1), name='couch %d crush strut' % (k + 1), shape='rod', material='steel', p0=[-0.1, y, zf + 0.02], p1=[-0.1, y, zf + 0.4], r=0.04)
    J(id='seat%d_foot' % (k + 1), a='seat%d_leg' % (k + 1), b='deck', kind='weld', at=[-0.1, y, zf + 0.03], axis=[0, 0, 1], d=0.02, material='steel')
    J(id='seat%d_top' % (k + 1), a='seat%d' % (k + 1), b='seat%d_leg' % (k + 1), kind='bolt', at=[-0.1, y, zf + 0.4], axis=[0, 0, 1], d=0.012)
  P(id='panel', name='control panel', shape='plate', material='panel', c=[0.45, 0, zf + 0.95], size=[0.04, 1.0, 0.45], pitch=-30)
  P(id='panel_post', name='panel post', shape='rod', material='steel', p0=[0.45, 0, zf + 0.02], p1=[0.45, 0, zf + 0.92], r=0.04)
  J(id='panel_mount', a='panel', b='panel_post', kind='bolt', at=[0.45, 0, zf + 0.9], axis=[1, 0, 0], d=0.01)
  J(id='panel_foot', a='panel_post', b='deck', kind='weld', at=[0.45, 0, zf + 0.03], axis=[0, 0, 1], d=0.02, material='steel')
  # parachute canister on the nose: holds the packed canopies (volume from the canopy mass)
  rcan = cr * 0.27; Lcan = max(0.25, X['pack_V'] / (math.pi * rcan * rcan) * 1.15)
  ztop = zb + ch
  P(id='chute_can', name='parachute canister', shape='tube', material='hull_paint', p0=[0, 0, ztop - 0.02], p1=[0, 0, ztop + Lcan], r=rcan, wall=0.006)
  P(id='chute_pack', name='packed parachutes', shape='rod', material='fabric', p0=[0, 0, ztop + 0.01], p1=[0, 0, ztop + Lcan - 0.03], r=rcan - 0.012)
  P(id='chute_lid', name='canister lid', shape='disc', material='hull_paint', c=[0, 0, ztop + Lcan + 0.01], r=rcan + 0.01, t=0.02, axis=[0, 0, 1])
  J(id='can_weld', a='chute_can', b='hull', kind='weld', at=[rcan, 0, ztop - 0.01], axis=[0, 0, 1], d=0.02, material='al_li')
  J(id='pack_tie', a='chute_pack', b='chute_can', kind='glue', at=[0, 0, 0])
  J(id='lid_bolts', a='chute_lid', b='chute_can', kind='bolt', at=[rcan - 0.003, 0, ztop + Lcan + 0.005], axis=[0, 0, 1], d=0.006)
  # retro motors under the shield's rim (fire through ports just before touchdown) and three landing legs
  for k in range(nret):   # under the floor, nozzles down through ports in the shield (fire just before touchdown)
    a = 2 * math.pi * (k + 0.5) / nret; ca, sa = math.cos(a), math.sin(a); rr = min(cr * 0.6, rd - rret - 0.05)
    P(id='retro%d' % (k + 1), name='retro motor %d' % (k + 1), shape='tube', material='steel', p0=[rr * ca, rr * sa, zf - 0.02 - Lret], p1=[rr * ca, rr * sa, zf - 0.02], r=rret, wall=0.006)
    J(id='retro%d_mount' % (k + 1), a='retro%d' % (k + 1), b='deck', kind='bolt', at=[(rr + rret - 0.003) * ca, (rr + rret - 0.003) * sa, zf - 0.02], axis=[0, 0, 1], d=0.008)
  for k in range(3):
    a = 2 * math.pi * k / 3 + math.pi / 3; ca, sa = math.cos(a), math.sin(a)
    top = [cr * 0.9 * ca, cr * 0.9 * sa, z0 + sag(cr * 0.9)]; foot = [(cr + 0.35) * ca, (cr + 0.35) * sa, 0.08]   # top on the shield's outer curve
    P(id='leg%d' % (k + 1), name='landing leg %d' % (k + 1), shape='rod', material='steel', p0=foot, p1=top, r=0.035)
    P(id='pad%d' % (k + 1), name='foot pad %d' % (k + 1), shape='disc', material='steel', c=[foot[0], foot[1], 0.04], r=0.16, t=0.08, axis=[0, 0, 1])
    J(id='leg%d_hinge' % (k + 1), a='leg%d' % (k + 1), b='heatshield', kind='hinge', at=top, axis=[-sa, ca, 0], d=0.025, moves={'range_deg': [0, 0]})
    J(id='leg%d_foot' % (k + 1), a='leg%d' % (k + 1), b='pad%d' % (k + 1), kind='weld', at=[foot[0], foot[1], 0.08], axis=[0, 0, 1], d=0.03, material='steel')
  f = X['flight']; height = ztop + Lcan + 0.02
  mats = {'seam': ['metal_plate', [0.40, 0.40, 0.39], 0.2, 0.0, 2700], 'ablative': ['brown_mud_02', [0.10, 0.07, 0.05], 0.7, 0.0, D['ablator_rho']], 'hull_paint': ['metal_plate', [0.55, 0.55, 0.54], 0.3, 0.0, 2700],
          'steel': ['metal_plate', [0.4, 0.39, 0.37], 0.3, 1.0, 7850], 'al_li': ['metal_plate', [0.78, 0.78, 0.77], 0.25, 1.0, 2700] if os.environ.get('SPACE_AL_LI_BARE', '1') == '1' else ['metal_plate', [0.62, 0.62, 0.61], 0.25, 0.0, 2700],   # bare alloy weld bead: a metal (rocket.py AL_LI)
          'window_glass': ['metal_plate', [0.03, 0.035, 0.04], 0.1, 0.0, 2500], 'seat_fabric': ['brown_leather', [0.18, 0.17, 0.15], 0.5, 0.0, 300],
          'fabric': ['brown_leather', [0.75, 0.35, 0.1], 0.4, 0.0, 450], 'panel': ['metal_plate', [0.08, 0.08, 0.08], 0.4, 0.0, 2000]}
  num = {'mass_kg': D['mass_kg'], 'crew': D['crew'], 'base_d_m': round(2 * cr, 2), 'shield_nose_r_m': round(X['rn'], 2), 'orbit_km': D['orbit_km'],
         'deorbit_dv_m_s': round(f['deorbit_dv'], 1), 'entry_speed_m_s': round(f['v_entry']), 'entry_deg': D['entry_deg'], 'peak_g': round(f['gmax'], 1),
         'peak_heat_kW_m2': round(f['qmax'] / 1000), 'heat_load_MJ_m2': round(f['Q'] / 1e6, 1), 'shield_recession_mm': round(X['recession'] * 1000, 1),
         'shield_mm': round(X['t_shield'] * 1000, 1), 'heating_s': round(f['t_hot']), 'speed_at_chutes_m_s': round(f['v_chute']), 'chutes': D['chutes'], 'canopy_d_m': round(X['Dc'], 1),
         'descent_m_s': D['chute_ms'], 'retro_impulse_kNs': round(X['I_retro'] / 1000, 1)}
  theory = {'principle': 'Coming down from orbit the capsule carries the speed of a thrown star; the air takes it away as heat. A broad, blunt shield pushes a cushion of glowing air ahead of it so most of the heat stays in the air, and a resin shield chars and flakes away carrying the rest. Big cloth canopies then slow it to a run, and small rockets under the floor take the last bump out of the landing.',
            'how': 'A short backwards burn of %.0f m/s drops the far side of the orbit into the air; the capsule meets it at %.0f m/s, %.1f deg down, takes up to %.1f g for a few minutes and %.0f kW/m2 on the shield, then opens %d canopies of %.0f m at %.0f km and fires its retros just above the ground.' % (f['deorbit_dv'], f['v_entry'], -D['entry_deg'], f['gmax'], f['qmax'] / 1000, D['chutes'], X['Dc'], D['chute_km']),
            'numbers': num}
  out = {'id': D['id'], 'name': D['name'], 'era': D.get('era', 'VII'), 'size': round(height, 2), 'tris': 120000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'invention': True, 'backplate': D.get('backplate', 'derelict_highway_midday')},
         'fit': {'form': 'assembly', 'item_type': 'spacecraft_capsule', 'shape_bar': 'novel', 'bbox_m': [round(2 * (cr + 0.5), 2), round(2 * (cr + 0.5), 2), round(height, 2)],
                 'density': 2700, 'mass_kg': D['mass_kg'], 'payload_kg': 80.0 * D['crew'], 'tol': {'size': 0.2, 'mass': 0.6},
                 'uses': ['board', 'sit', 'open', 'look_out', 'land'], 'features': ['seat_belt', 'hatch', 'window', 'controls', 'heat_shield', 'parachute', 'radio', 'light'],
                 'contents': [{'id': 'water_pouch', 'kind': 'drink', 'name': 'drinking water pouch', 'uses': ['open', 'pour', 'drink']},
                              {'id': 'food_pack', 'kind': 'food', 'name': 'meal pack', 'uses': ['open', 'heat', 'eat']},
                              {'id': 'survival_kit', 'kind': 'supply', 'name': 'landing survival kit', 'uses': ['open']}],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 12.0, 'function': {'kind': 'capsule', 'load_kg': 80.0 * D['crew']}, 'theory': theory}}}
  return out, X

def measured(S, D):
  """Re-derive entry heating, shield margin, canopy and retros from the BUILT parts (craft_gates 'capsule')."""
  P = {p['id']: p for p in S['fit']['assembly']['parts']}
  cr = max(r_ for r_, _ in P['heatshield']['profile']); ts = P['heatshield']['wall']; rn = D['nose_r_calibers'] * 2 * cr; m = D['mass_kg']
  f = entry(D, m, math.pi * cr * cr, rn); rec = f['Q'] / (D['ablator_rho'] * D['ablator_H_MJ'] * 1e6); need = shield_need(D, f, rec)
  pk = P['chute_pack']; Vp = math.pi * pk['r'] ** 2 * math.dist(pk['p0'], pk['p1']); canopy = Vp * 450.0
  S_tot = canopy / 0.06; v_land = math.sqrt(2 * m * G0 / (1.225 * 0.8 * S_tot))
  rets = [p for p in P.values() if p['id'].startswith('retro')]
  I = sum(2300 * 1750 * math.pi * (p['r'] - p['wall']) ** 2 * 0.8 * math.dist(p['p0'], p['p1']) for p in rets)
  v_touch = max(0.0, v_land - I / m)
  return dict(gmax=f['gmax'], qmax=f['qmax'], Q=f['Q'], recession=rec, shield=ts, shield_need=need, v_chute=f['v_chute'], v_descent=v_land, v_touch=v_touch)

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); out, X = spec(D)
  from finish_specs import finish; out = finish(out)
  json.dump(out, open(sys.argv[2], 'w'), indent=1)
  print('CAPSULE', D['id'], json.dumps(out['fit']['assembly']['theory']['numbers']))
