# Rocket / capsule generator: a launch vehicle designed from propulsion physics, written as an invention assembly
# spec (invent/assembly.py: parts + real fasteners + moving joints + function + theory), so it goes through the same
# craft -> fit -> shots -> material gates -> item checklist path as every invention. Veyra's people design their own
# craft: nothing here copies a real rocket; the shape follows from the numbers.
#   python3 rocket.py DESIGN.json OUT_SPEC.json        (DESIGN: see space/designs/*.json)
# Physics (sources):
#   - exhaust speed, ideal expansion of a frozen mixture (Sutton and Biblarz, Rocket Propulsion Elements, 9th ed.,
#     eq. 3-16): v_e = sqrt(2 g/(g-1) R T_c / M (1 - (p_e/p_c)^((g-1)/g))), times 0.94 (combustion + nozzle losses)
#   - nozzle area ratio from the pressure ratio (isentropic, eq. 3-25); throat area A_t = F / (p_c C_F)
#   - bell contour: 80 % bell (Rao 1958), throat round-off, parabola from 30 deg to 8 deg exit half angle
#   - staging: Tsiolkovsky dv = v_e ln(m0 / m1) per stage, the mission's dv split between the stages; each stage's
#     dry mass a fixed fraction of its propellant (structure and engines, 7-10 % for metal tanks)
#   - tanks: propellant mass / density (+3 % ullage), cylinders with 2:1 elliptical domes, sized to the diameter
#   - lift-off thrust/weight 1.3-1.5 at the planet's gravity; engines clustered to give it
#   - fins put the centre of pressure behind the centre of mass (stable in the dense air)
# Propellant data (chamber temperature, mean molar mass, ratio of specific heats, mixture ratio, densities) are
# equilibrium-combustion values (NASA CEA) at 7 MPa, in propellants.json; inventions may bring their own.
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
G0 = 9.80665; RU = 8.314462618

def exhaust(pp, pc, pe):
  g = pp['gamma']; T = pp['Tc_K']; M = pp['M_g_mol'] / 1000
  ve = math.sqrt(2 * g / (g - 1) * RU * T / M * (1 - (pe / pc) ** ((g - 1) / g))) * 0.94
  # area ratio (isentropic)
  pr = pe / pc
  eps = ((2 / (g + 1)) ** (1 / (g - 1)) * (1 / pr) ** (1 / g)) / math.sqrt((g + 1) / (g - 1) * (1 - pr ** ((g - 1) / g)))
  # thrust coefficient (vacuum-optimised part ignored at sea level: pressure term with p_a)
  cf = math.sqrt(2 * g * g / (g - 1) * (2 / (g + 1)) ** ((g + 1) / (g - 1)) * (1 - pr ** ((g - 1) / g)))
  return ve, eps, cf

def bell(rt, eps, n=18):
  """80 % Rao bell profile [[r, z]] from the chamber down to the exit (z < 0 below the throat)."""
  re = rt * math.sqrt(eps); L = 0.8 * (re - rt) / math.tan(math.radians(15))
  prof = []
  rc = rt * 1.7; Lc = rt * 3.2                                              # chamber, convergent
  prof += [[rc, Lc], [rc, Lc * 0.45]]
  for k in range(5):                                                         # convergent round-off into the throat
    a = math.radians(-30 + 30 * k / 4); prof.append([rt + 1.5 * rt * (1 - math.cos(a)) + (rc - rt) * (1 - k / 4) * 0.6, 1.5 * rt * math.sin(-a) * 0.8 + Lc * 0.1 * (1 - k / 4)])
  th0, th1 = math.radians(30), math.radians(8)
  for k in range(1, n + 1):                                                  # parabola: slope eases 30 -> 8 deg
    t = k / n; z = -L * t; r = rt + (re - rt) * (1 - (1 - t) ** 1.7)
    prof.append([r, z])
  return prof, re, L

def design(D):
  pp = json.load(open(os.path.join(HERE, 'propellants.json')))['propellants'][D['propellant']]
  g = D.get('gravity', 9.81); pc = D.get('chamber_MPa', 7.0) * 1e6
  st = []; m_up = D['payload_kg']
  dvs = D['dv_split']
  for i in reversed(range(len(dvs))):   # top stage first
    pe = D['exit_kPa'][i] * 1000; ve, eps, cf = exhaust(pp, pc, pe)
    f = D['dry_fraction'][i]; R_ = math.exp(dvs[i] / ve)
    # m0 = m_up + mp + f mp,  m0 / (m_up + f mp) = R  ->  mp = m_up (R - 1) / (1 + f - R f)
    mp = m_up * (R_ - 1) / (1 + f - R_ * f)
    if mp <= 0: raise ValueError('stage %d cannot reach its dv with this propellant' % (i + 1))
    m0 = m_up + mp * (1 + f)
    st.insert(0, {'stage': i + 1, 've': ve, 'isp_s': ve / G0, 'eps': eps, 'cf': cf, 'mp': mp, 'dry': f * mp, 'm0': m0, 'dv': dvs[i]})
    m_up = m0
  # thrust and engines
  for i, s in enumerate(st):
    tw = D['thrust_weight'][i]; F = tw * s['m0'] * (g if i == 0 else g * 0.6)
    n = max(1, math.ceil(F / (D['engine_kN'][i] * 1000))); Fe = F / n
    At = Fe / (pc * s['cf']); rt = math.sqrt(At / math.pi)
    s.update(thrust_N=F, engines=n, throat_r=rt)
  # engine layout: every bell must swing its full gimbal range (6 deg) without touching a neighbour or the skirt.
  # If the cluster does not fit the stage's diameter, use fewer, bigger engines (or a lower area ratio up top).
  R = D['diameter_m'] / 2
  for i, s in enumerate(st):
    kN = D['engine_kN'][i] * 1000
    for _ in range(40):
      n = max(1, math.ceil(s['thrust_N'] / kN)); Fe = s['thrust_N'] / n
      rt = math.sqrt(Fe / (pc * s['cf']) / math.pi); eps = min(s['eps'], 60)
      _, re, L = bell(rt, eps); sw = re + (L + 3.6 * rt) * math.sin(math.radians(6)) + 0.05   # swept radius: the bell swings round the gimbal above the chamber
      if n == 1: ok = sw <= R * 0.97; lay, rr = 'single', 0.0
      else:
        lay = 'centre+ring' if n >= 7 else 'ring'; nr = n - 1 if lay == 'centre+ring' else n
        rr = max(2 * sw if lay == 'centre+ring' else 0, sw / math.sin(math.pi / nr))
        ok = rr + sw <= R * 1.12   # the engine skirt may flare out to 1.12 R round a cluster
      if ok: break
      if n == 1 and s['eps'] > 12: s['eps'] *= 0.85; continue                         # single engine: shorter, narrower bell
      kN *= 1.15
    if not ok:   # was only recorded (fits=False) and the craft built anyway, bells swinging through the skirt
      raise ValueError('stage %d: no engine cluster fits a %.2f m body with full gimbal swing (best: %d engines, swept radius %.2f m)' % (s['stage'], D['diameter_m'], n, sw))
    s.update(engines=n, throat_r=rt, layout=lay, ring_r=rr, swept_r=sw, fits=ok, skirt_r=max(R, min(R * 1.12, rr + sw + 0.03)))
  # tanks
  Dm = D['diameter_m']; R = Dm / 2; rho_o, rho_f, OF = pp['rho_ox'], pp['rho_fuel'], pp['OF']
  for s in st:
    mo = s['mp'] * OF / (1 + OF); mf = s['mp'] / (1 + OF)
    s['V_ox'] = mo / rho_o * 1.03; s['V_fuel'] = mf / rho_f * 1.03
    dome = 2 / 3 * math.pi * R ** 2 * (R / 2)                              # 2:1 ellipsoidal dome volume
    s['L_ox'] = max(0.2, (s['V_ox'] - 2 * dome) / (math.pi * R ** 2)); s['L_fuel'] = max(0.2, (s['V_fuel'] - 2 * dome) / (math.pi * R ** 2))
  return pp, st

def spec(D):
  pp, st = design(D); R = D['diameter_m'] / 2; parts = []; joints = []; z = 0.0; feats = []
  def P(**k): parts.append(k); return k['id']
  def J(**k): joints.append(k)
  # stage 1 from the bottom up: engines, thrust structure, fuel tank, intertank, oxidiser tank, interstage
  for si, s in enumerate(st):
    top_stage = si == len(st) - 1
    n = s['engines']; prof, re, L = bell(s['throat_r'], min(s['eps'], 60))
    layout = s['layout']; ring_r = s['ring_r']
    z_eng = z + L + s['throat_r'] * 3.5
    for k in range(n):
      if layout == 'centre+ring' and k == 0: x, y = 0.0, 0.0
      else:
        nr = n - 1 if layout == 'centre+ring' else n; kk = k - 1 if layout == 'centre+ring' else k
        a = 2 * math.pi * kk / nr + 0.3; x, y = (ring_r * math.cos(a), ring_r * math.sin(a)) if n > 1 else (0.0, 0.0)
      eid = 's%d_engine%d' % (si + 1, k + 1)
      P(id=eid, name='stage %d engine %d bell' % (si + 1, k + 1), shape='lathe', material='nozzle_alloy', p0=[x, y, z_eng], axis=[0, 0, 1],
        profile=[[r_, z_] for r_, z_ in prof], wall=max(0.004, s['throat_r'] * 0.06), sides=40)
      P(id=eid + '_turbopump', name='turbopump', shape='rod', material='steel', p0=[x + s['throat_r'] * 2.3, y, z_eng + s['throat_r'] * 1.2],
        p1=[x + s['throat_r'] * 2.3, y, z_eng + s['throat_r'] * 2.9], r=s['throat_r'] * 0.75)
      ctop = z_eng + s['throat_r'] * 3.2; zt_ = ctop + s['throat_r'] * 1.2
      P(id=eid + '_mount', name='gimbal mount', shape='rod', material='steel', p0=[x, y, ctop - s['throat_r'] * 0.6], p1=[x, y, zt_ + 0.03], r=s['throat_r'] * 0.7)
      J(id=eid + '_mount_bolt', a=eid + '_mount', b='s%d_thrust' % (si + 1), kind='bolt', at=[x + s['throat_r'] * 0.25, y, zt_], axis=[0, 0, 1], d=0.02, material='steel')
      J(id=eid + '_pump_weld', a=eid + '_turbopump', b=eid, kind='weld', at=[x + s['throat_r'] * 1.7, y, ctop - s['throat_r'] * 0.5], axis=[0, 0, 1], d=0.03, material='steel')
      rt_ = s['throat_r']; zy = ctop - rt_ * 0.35
      for sg, nm in ((1, 'yoke'), (-1, 'yoke_b')):   # two lugs either side of the mount: the bell swings on the pin between them
        P(id=eid + '_' + nm, name='gimbal lug', shape='plank', material='steel', c=[x, y + sg * rt_ * 0.95, zy], size=[rt_ * 3.5, rt_ * 0.3, rt_ * 0.5])
        J(id=eid + '_' + nm + '_weld', a=eid + '_' + nm, b=eid, kind='weld', at=[x + math.sqrt(max((rt_ * 1.7) ** 2 - (rt_ * 0.95) ** 2, 0)), y + sg * rt_ * 0.95, zy], axis=[0, 0, 1], d=0.03, material='steel')
      J(id=eid + '_gimbal', a=eid + '_mount', b=eid + '_yoke', kind='axle', at=[x, y, ctop - s['throat_r'] * 0.35], axis=[0, 1, 0], d=max(0.02, s['throat_r'] * 0.3),
        material='steel', moves={'range_deg': [-6, 6]})
    zt = z_eng + s['throat_r'] * 4.4
    P(id='s%d_thrust' % (si + 1), name='stage %d thrust plate' % (si + 1), shape='disc', material='steel', c=[0, 0, zt + 0.03], r=R * 0.995, t=0.06, axis=[0, 0, 1])
    zs0 = z if si else 0.0; zs1 = zt + 0.06 + R / 2 + 0.15; Rb = s['skirt_r']   # aft skirt covers the lower dome, flared round a wide cluster
    P(id='s%d_skirt' % (si + 1), name='stage %d engine skirt' % (si + 1), shape='lathe', material='al_li', p0=[0, 0, zs0], axis=[0, 0, 1],
      profile=[[Rb, 0.0], [Rb, 0.25], [R * 1.002 + (Rb - R) * 0.3, (zt - zs0) * 0.8 + 0.25], [R * 1.002, zt - zs0 - 0.05], [R * 1.002, zs1 - zs0]], wall=0.006, sides=64)
    J(id='s%d_thrust_ring' % (si + 1), a='s%d_thrust' % (si + 1), b='s%d_skirt' % (si + 1), kind='weld', at=[R * 0.997, 0, zt + 0.03], axis=[0, 0, 1], d=0.03, material='steel')  # thrust plate to skirt
    if si: J(id='s%d_skirt_ring' % (si + 1), a='s%d_skirt' % (si + 1), b='interstage%d' % si, kind='bolt', at=[R, 0, z + 0.15], axis=[1, 0, 0], d=0.014)
    if si == 0 and D.get('launch_mount', True):
      # launch mount (p46 space3: free-standing, the slender stack tipped under 6 deg and the build laid it on its side;
      # real launchers never stand free: hold-down clamps bolt the skirt to a concrete mount until the engines reach
      # full thrust). A concrete slab under the skirt, four clamps bolted to slab and skirt between the fins.
      ms = 2 * Rb + 3.0
      P(id='mount_slab', name='launch mount', shape='plank', material='concrete', c=[0, 0, -0.4], size=[ms, ms, 0.8], bevel=0.04, ground=True)
      for k in range(4):
        a = k * math.pi / 2; ca, sa = math.cos(a), math.sin(a)
        P(id='clamp%d' % (k + 1), name='hold-down clamp %d' % (k + 1), shape='plank', material='steel', c=[ca * (Rb + 0.15), sa * (Rb + 0.15), 0.3], size=[0.3, 0.4, 0.6], yaw=math.degrees(a), ground=True)
        J(id='clamp%d_base' % (k + 1), a='clamp%d' % (k + 1), b='mount_slab', kind='bolt', at=[ca * (Rb + 0.22), sa * (Rb + 0.22), 0.0], axis=[0, 0, 1], d=0.03)
        J(id='clamp%d_hold' % (k + 1), a='clamp%d' % (k + 1), b='s1_skirt', kind='bolt', at=[ca * Rb, sa * Rb, 0.12], axis=[ca, sa, 0], d=0.03)
    z = zt + 0.06
    for tank in ('fuel', 'ox'):
      Lc = s['L_' + tank]; tid = 's%d_%s_tank' % (si + 1, tank)
      dome = [[R * math.cos(t_), R / 2 * math.sin(t_)] for t_ in [math.radians(a_) for a_ in range(0, 91, 10)]]
      prof = [[r_, -d_] for r_, d_ in reversed(dome)] + [[r_, Lc + d_] for r_, d_ in dome]
      prof = [[max(r_, 0.002), z_] for r_, z_ in prof]
      P(id=tid, name='stage %d %s tank' % (si + 1, 'fuel' if tank == 'fuel' else 'oxidiser'), shape='lathe', material='al_li' if tank == 'fuel' else 'al_li_frost',
        p0=[0, 0, z + R / 2], axis=[0, 0, 1], profile=prof, wall=0.005, sides=64)
      J(id=tid + '_ring', a=tid, b='s%d_skirt' % (si + 1) if tank == 'fuel' else 's%d_intertank' % (si + 1), kind='weld', at=[R, 0, z + R / 2 + 0.06], axis=[0, 0, 1], d=0.02, material='al_li')
      cyl_top = z + R / 2 + Lc
      if tank == 'fuel':   # intertank: the outer skin over the two domes that face each other
        P(id='s%d_intertank' % (si + 1), name='stage %d intertank' % (si + 1), shape='tube', material='al_li', p0=[0, 0, z + R / 2 + Lc - 0.05], p1=[0, 0, z + R / 2 + Lc + R + 0.1], r=R * 1.002, wall=0.006)
        J(id='s%d_intertank_weld' % (si + 1), a='s%d_intertank' % (si + 1), b=tid, kind='weld', at=[R, 0, z + R / 2 + Lc - 0.02], axis=[0, 0, 1], d=0.02, material='al_li')
      z += Lc + R + 0.05
    P(id='s%d_feedline' % (si + 1), name='stage %d cable and line tunnel' % (si + 1), shape='rod', material='al_li', p0=[R * 1.063, 0, cyl_top - min(0.3, s['L_ox'] * 0.2)], p1=[R * 1.063, 0, zt + 0.3], r=R * 0.07)
    J(id='s%d_feedline_weld' % (si + 1), a='s%d_feedline' % (si + 1), b='s%d_ox_tank' % (si + 1), kind='weld', at=[R * 1.003, R * 0.0305, cyl_top - min(1.0, s['L_ox'] / 2)], axis=[0, 0, 1], d=0.02, material='al_li')
    if si == 0 and D.get('fins', True):
      for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; c = [math.cos(a) * (R + 0.45 * R), math.sin(a) * (R + 0.45 * R), zt + R * 0.9]
        P(id='fin%d' % (k + 1), name='fin %d' % (k + 1), shape='plate', material='al_li', c=c, size=[0.9 * R, 0.03, 1.8 * R], yaw=math.degrees(a))
        J(id='fin%d_root' % (k + 1), a='fin%d' % (k + 1), b='s1_skirt', kind='weld', at=[math.cos(a) * R * 1.01, math.sin(a) * R * 1.01, zt + 0.4], axis=[0, 0, 1], d=0.03, material='al_li')
    if not top_stage:
      P(id='interstage%d' % (si + 1), name='interstage %d' % (si + 1), shape='tube', material='carbon', p0=[0, 0, cyl_top - 0.15], p1=[0, 0, z + 1.6 * R], r=R * 1.002, wall=0.008)   # covers the top dome
      for k in range(8):   # separation bolts round the interstage ring
        a = 2 * math.pi * k / 8
        J(id='sep%d_%d' % (si + 1, k + 1), a='interstage%d' % (si + 1), b='s%d_ox_tank' % (si + 1), kind='bolt', at=[R * math.cos(a), R * math.sin(a), cyl_top - 0.08], axis=[math.cos(a), math.sin(a), 0], d=0.014)
      z += 0.3
  P(id='adapter', name='capsule adapter', shape='tube', material='al_li', p0=[0, 0, cyl_top - 0.15], p1=[0, 0, z + 0.3], r=R * 1.002, wall=0.008)
  J(id='adapter_weld', a='adapter', b='s%d_ox_tank' % len(st), kind='weld', at=[R, 0, cyl_top - 0.08], axis=[0, 0, 1], d=0.02, material='al_li')
  # crew capsule: ablative shield (bowl), conical pressure hull, hatch on a hinge, windows, seats, controls
  cap = D['capsule']; cr = min(R * 1.0, cap['base_r']); ch = cap['height']
  P(id='heatshield', name='ablative heat shield', shape='bowl', material='ablative', c=[0, 0, z + 0.25], r=cr, depth=0.25, wall=0.05)
  P(id='hull', name='pressure hull', shape='lathe', material='hull_paint', p0=[0, 0, z + 0.25], axis=[0, 0, 1],
    profile=[[cr, 0.0], [cr * 0.98, 0.1], [cr * 0.42, ch * 0.92], [cr * 0.3, ch], [0.002, ch + 0.02]], wall=0.02, sides=64)
  J(id='shield_bolts', a='heatshield', b='hull', kind='bolt', at=[cr * 0.92, 0, z + 0.27], axis=[0, 0, 1], d=0.012)
  J(id='capsule_clamp', a='heatshield', b='adapter', kind='bolt', at=[R * 0.98, 0, z + 0.2], axis=[1, 0, 0], d=0.016)
  hrel = ch * 0.45; t_ = (hrel - 0.1) / (ch * 0.92 - 0.1); rh = cr * 0.98 + t_ * (cr * 0.42 - cr * 0.98)
  slope = math.atan2(cr * 0.98 - cr * 0.42, ch * 0.92 - 0.1)          # hull side leans in by this angle from vertical
  nx, nz = math.cos(slope), math.sin(slope); hz = z + 0.25 + hrel
  hx = rh * math.cos(0.0) + nx * 0.035; hzc = hz + nz * 0.035
  P(id='hatch', name='crew hatch', shape='plate', material='hull_paint', c=[hx, 0, hzc], size=[0.05, 0.7, 0.85], pitch=-math.degrees(slope))
  xf = math.sqrt(max(rh ** 2 - 0.36 ** 2, 0.01))
  P(id='hatch_frame', name='hatch frame', shape='plate', material='steel', c=[xf + nx * 0.01, 0.36, hz + nz * 0.01], size=[0.08, 0.06, 0.85], pitch=-math.degrees(slope))
  J(id='hatch_frame_weld', a='hatch_frame', b='hull', kind='weld', at=[math.sqrt(max(rh ** 2 - 0.33 ** 2, 0.01)), 0.33, hz], axis=[-math.sin(slope), 0, math.cos(slope)], d=0.02, material='steel')
  J(id='hatch_hinge', a='hatch_frame', b='hatch', kind='hinge', at=[xf + nx * 0.035, 0.365, hz + nz * 0.035], axis=[-math.sin(slope), 0, math.cos(slope)], d=0.025, moves={'range_deg': [0, 90]})
  for k, a in enumerate((0.9, -0.9)):
    P(id='window%d' % (k + 1), name='window %d' % (k + 1), shape='disc', material='window_glass', c=[cr * 0.62 * math.cos(a), cr * 0.62 * math.sin(a), z + 0.25 + ch * 0.6], r=0.12, t=0.04,
      axis=[math.cos(a), math.sin(a), 0.6])
  zf = z + 0.25 + 0.12
  P(id='deck', name='cabin floor', shape='disc', material='panel', c=[0, 0, zf], r=cr * 0.965 - 0.02, t=0.04, axis=[0, 0, 1])
  for k, y in enumerate((-0.35, 0.35)):
    P(id='seat%d' % (k + 1), name='couch %d' % (k + 1), shape='plank', material='seat_fabric', c=[-0.1, y, zf + 0.42], size=[1.2, 0.5, 0.12], pitch=20)
    P(id='seat%d_leg' % (k + 1), name='couch %d strut' % (k + 1), shape='rod', material='steel', p0=[-0.1, y, zf + 0.02], p1=[-0.1, y, zf + 0.4], r=0.04)
  P(id='panel', name='control panel', shape='plate', material='panel', c=[0.45, 0, zf + 0.95], size=[0.04, 1.0, 0.45], pitch=-30)
  P(id='panel_post', name='panel post', shape='rod', material='steel', p0=[0.45, 0, zf + 0.02], p1=[0.45, 0, zf + 0.92], r=0.04)
  for k in (1, 2): J(id='window%d_seal' % k, a='window%d' % k, b='hull', kind='glue', at=[0, 0, 0])
  J(id='deck_weld', a='deck', b='hull', kind='weld', at=[cr * 0.965 - 0.02, 0, zf], axis=[0, 0, 1], d=0.03, material='steel')
  for k in (1, 2):
    J(id='seat%d_foot' % k, a='seat%d_leg' % k, b='deck', kind='weld', at=[-0.1, (-0.35, 0.35)[k - 1], zf + 0.03], axis=[0, 0, 1], d=0.02, material='steel')
    J(id='seat%d_top' % k, a='seat%d' % k, b='seat%d_leg' % k, kind='bolt', at=[-0.1, (-0.35, 0.35)[k - 1], zf + 0.4], axis=[0, 0, 1], d=0.012)
  J(id='panel_mount', a='panel', b='panel_post', kind='bolt', at=[0.45, 0, zf + 0.9], axis=[1, 0, 0], d=0.01)
  J(id='panel_foot', a='panel_post', b='deck', kind='weld', at=[0.45, 0, zf + 0.03], axis=[0, 0, 1], d=0.02, material='steel')
  P(id='tower', name='escape tower', shape='rod', material='steel', p0=[0, 0, z + 0.25 + ch], p1=[0, 0, z + 0.25 + ch + cap.get('tower_m', 3.0)], r=0.11)
  # escape motor: a solid-motor case on top of the tower with a pointed nose (p56 space12: the old cone had its wide base
  # at the top, an upturned funnel on a pole)
  zt_ = z + 0.25 + ch + cap.get('tower_m', 3.0)
  P(id='tower_motor', name='escape motor case', shape='rod', material='steel', p0=[0, 0, zt_ - 0.05], p1=[0, 0, zt_ + 0.9], r=0.2)
  P(id='tower_nose', name='escape motor nose', shape='cone', material='steel', p0=[0, 0, zt_ + 0.88], p1=[0, 0, zt_ + 1.4], r=0.2)
  J(id='tower_base', a='tower', b='hull', kind='weld', at=[0, 0, z + 0.25 + ch], axis=[0, 0, 1], d=0.03, material='steel')
  J(id='tower_top', a='tower_motor', b='tower', kind='weld', at=[0, 0, zt_], axis=[0, 0, 1], d=0.03, material='steel')
  J(id='tower_nose_weld', a='tower_nose', b='tower_motor', kind='weld', at=[0, 0, zt_ + 0.89], axis=[0, 0, 1], d=0.03, material='steel')
  height = zt_ + 1.4
  m0 = st[0]['m0']; dry = sum(s['dry'] for s in st)
  # bare Al-Li tank alloy is a METAL (15 Dec, duet b3-audit-fixes): it was metal 0.0 at 0.62, a pale grey plastic that glb_audit's
  # albedo rule failed on 42 % of the hop's atlas; milled aluminium reads ~0.78 linear and mirrors the sky. SPACE_AL_LI_BARE=0: the old coat.
  AL_LI = ['metal_plate', [0.78, 0.78, 0.77], 0.25, 1.0, 2700] if os.environ.get('SPACE_AL_LI_BARE', '1') == '1' else ['metal_plate', [0.62, 0.62, 0.61], 0.25, 0.0, 2700]
  mats = {   # name: [scan, linear albedo target, contrast, metal, density]
    'concrete': ['rock_face', [0.42, 0.41, 0.39], 0.4, 0.0, 2400],
    'al_li': AL_LI, 'al_li_frost': ['metal_plate', [0.68, 0.69, 0.70], 0.35, 0.0, 2700],
    'nozzle_alloy': ['metal_plate', [0.13, 0.11, 0.10], 0.6, 1.0, 8900], 'carbon': ['metal_plate', [0.04, 0.04, 0.045], 0.3, 0.0, 1600],
    'ablative': ['brown_mud_02', [0.10, 0.07, 0.05], 0.7, 0.0, 1400], 'hull_paint': ['metal_plate', [0.55, 0.55, 0.54], 0.3, 0.0, 2700],
    'window_glass': ['metal_plate', [0.03, 0.035, 0.04], 0.1, 0.0, 2500], 'seat_fabric': ['brown_leather', [0.18, 0.17, 0.15], 0.5, 0.0, 300],
    'panel': ['metal_plate', [0.08, 0.08, 0.08], 0.4, 0.0, 2000]}
  theory = {'principle': 'Gas burned in a chamber and let out through a narrowing then widening nozzle leaves far faster than it went in; the push back on the craft is the mass of gas each second times its speed. Each stage throws away its empty tanks so the rest gets lighter and faster.',
            'how': 'Pumps feed fuel and oxidiser into %d engine(s) on the first stage; the bells swing a few degrees to steer. When the first stage is empty the bolts round the interstage are cut and the next stage lights. The crew ride in the capsule on top; the shield of charring resin takes the heat of coming home.' % st[0]['engines'],
            'numbers': {'propellant': D['propellant'], 'lift_off_mass_t': round(m0 / 1000, 1), 'height_m': round(height, 1), 'diameter_m': D['diameter_m'],
                        'stages': [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k in ('stage', 'isp_s', 'eps', 'mp', 'dry', 'm0', 'dv', 'thrust_N', 'engines')} for s in st],
                        'lift_off_thrust_weight': round(st[0]['thrust_N'] / (m0 * D.get('gravity', 9.81)), 2), 'payload_kg': D['payload_kg']}}
  out = {'id': D['id'], 'name': D['name'], 'size': round(height, 2), 'tris': 220000, 'engine': {},
         'prompt': '(invention: built from its own parts; no concept photo, no real-world look-alike)', 'avoid': [],
         'photo': {'material_query': 'painted aluminium panel close up', 'control_query': 'industrial metal tank', 'control_scan': 'wooden_ladder', 'invention': True,
                   'backplate': D.get('backplate', 'derelict_highway_midday')},
         'fit': {'form': 'assembly', 'item_type': 'spacecraft_crewed', 'shape_bar': 'novel', 'bbox_m': [round(2 * R * 1.9, 2), round(2 * R * 1.9, 2), round(height, 2)],
                 'density': 2700, 'mass_kg': round(dry, 1), 'payload_kg': round(m0 - dry, 1), 'tol': {'size': 0.15, 'mass': 0.6},
                 'uses': ['board', 'sit', 'open', 'look_out', 'launch', 'steer'], 'features': ['seat_belt', 'hatch', 'window', 'controls', 'heat_shield', 'escape_system', 'radio', 'light'],
                 'contents': [{'id': 'water_pouch', 'kind': 'drink', 'name': 'drinking water pouch', 'uses': ['open', 'pour', 'drink']},
                              {'id': 'food_pack', 'kind': 'food', 'name': 'meal pack', 'uses': ['open', 'heat', 'eat']},
                              {'id': 'oxygen', 'kind': 'supply', 'name': 'breathing oxygen bottles', 'uses': ['breathe']}],
                 'assembly': {'materials': mats, 'parts': parts, 'joints': joints, 'touch_mm': 12.0,
                              'function': {'kind': 'rocket', 'load_kg': D['payload_kg']}, 'theory': theory}}}
  return out, st

if __name__ == '__main__':
  D = json.load(open(sys.argv[1])); out, st = spec(D)
  from finish_specs import finish; out = finish(out)
  json.dump(out, open(sys.argv[2], 'w'), indent=1)
  n = out['fit']['assembly']['theory']['numbers']
  print('ROCKET', D['id'], 'height %.1f m, lift-off %.1f t, T/W %.2f,' % (n['height_m'], n['lift_off_mass_t'], n['lift_off_thrust_weight']),
        ' | '.join('stage %d: Isp %.0f s, eps %.0f, %d engines, prop %.1f t' % (s['stage'], s['isp_s'], s['eps'], s['engines'], s['mp'] / 1000) for s in st))
