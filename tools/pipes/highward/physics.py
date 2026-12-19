# Highward pipeline, physics and engineering checks: exec'd inside vehicles/fit_vehicle.py (after size, before the
# feature checks) for every spec with fit.forms == 'highward'. Highward is the future, so it is held to real physics
# harder, not softer: real ISA air at altitude, real steel/aluminium/glass properties, real design limits.
# Uses fit_vehicle's names: L0 (model, metres, length x, up z, ground z=0), size, lo, hi, F, E, it, issues, notes, func,
# mass, com. Sets mass (by material), func (what it does and the numbers behind it), and adds issues.
# Numbers: ISA (ICAO Doc 7488); steel S355 E 210 GPa; aluminium 6082-T6 E 70 GPa; soda-lime glass 2500 kg/m3;
# footbridge comfort f1 >= 3 Hz vertical (Setra / EN 1990 A2 guidance), deflection <= span/360, crowd 5 kPa.
# Engine cross-check: ENGINES=<checkout of agole veyra-engines-1128 tools/veyra> makes the same numbers come from
# engines/physics.py (isa, air_density) and engines/structures.py (beam_deflection), and records both.
import bmesh, math, os, sys, json
_HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highward')   # __file__ is fit_vehicle.py (exec)
if _HW not in sys.path: sys.path.insert(0, _HW)
import hw_rules   # Blender-free rules: real limits on spec coefficients, Highward altitude, weighed battery, ISA, lift
from hw_rules import G0, isa_rho
issues += ['physics: ' + i_ for i_ in hw_rules.spec_issues(F, E)]
eng = {}
if os.environ.get('ENGINES') and os.path.isdir(os.environ['ENGINES']):
  try:
    sys.path.insert(0, os.environ['ENGINES']); from engines import physics as _ep, structures as _es
    eng = {'source': 'veyra engines', 'isa': _ep.isa, 'rho': lambda h: _ep.air_density(_ep.isa(h)[0] if isinstance(_ep.isa(h), (tuple, list)) else 288.15 - 0.0065 * h, _ep.pressure_at(h)),
           'defl': _es.beam_deflection}
  except Exception as e_: notes.append('engines not loaded (%s): ISA/beam formulas used directly' % e_)

# ---- mass by material: glass (second material slot) by volume, big skins by area, other closed parts by volume
# (seams under 0.1 mm are welded first, so a solid slab the LOD left with hairline seams still weighs as solid)
bm = bmesh.new(); bm.from_mesh(L0.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.faces.ensure_lookup_table()
roof_idx = {i for i, m_ in enumerate(L0.data.materials) if m_ and 'green_roof' in m_.name.lower()}   # 13 Dec: green roof substrate, weighed saturated
glass_idx = {i for i, m_ in enumerate(L0.data.materials) if m_ and ('glass' in m_.name.lower() or (m_.node_tree and any(n_.type == 'BSDF_PRINCIPLED' and n_.inputs['Transmission Weight'].default_value > 0.5 for n_ in m_.node_tree.nodes)))}
env_v = []   # closed envelopes (lift hull, plaza keel): the volume actually drawn, for the lift-mineral rule
comps = []; seen = set(); kg = {'glass': 0.0, 'skin': 0.0, 'parts': 0.0, 'ground': 0.0, 'roof': 0.0}; parts_n = {'glass': 0, 'skin': 0, 'parts': 0, 'ground': 0, 'roof': 0, 'open': 0}; glass_area = 0.0
RHO_GR = F.get('ground_density', 0)   # parts standing on the ground taller than 0.5 m (cast-stone landings, plinths): solid, their own density
SHELL = F.get('shell_kg_m2', 0.0); RHO_P = F.get('density', 2700); RHO_G = 2500.0
for f0 in bm.faces:
  if f0.index in seen: continue
  st_ = [f0]; comp = []
  while st_:
    f = st_.pop()
    if f.index in seen: continue
    seen.add(f.index); comp.append(f)
    for e in f.edges:
      for g in e.link_faces:
        if g.index not in seen: st_.append(g)
  closed = all(len(e.link_faces) == 2 for f in comp for e in f.edges)
  o = comp[0].verts[0].co; v6 = 0.0
  for f in comp:
    vs_ = [v.co for v in f.verts]
    for t in range(1, len(vs_) - 1): v6 += (vs_[0] - o).dot((vs_[t] - o).cross(vs_[t + 1] - o))
  vol_ = abs(v6) / 6; area_ = sum(f.calc_area() for f in comp); kg0_ = sum(kg.values())
  if roof_idx and sum(1 for f in comp if f.material_index in roof_idx) > len(comp) / 2:   # closed: its volume; opened by the LOD: half its area x green_t
    kg['roof'] += (vol_ if closed else area_ / 2 * F.get('green_t', 0.08)) * F.get('roof_density', 1100.0); parts_n['roof'] += 1   # extensive green roof substrate + plants, saturated
  elif sum(1 for f in comp if f.material_index in glass_idx) > len(comp) / 2:
    kg['glass'] += vol_ * RHO_G if closed else area_ / 2 * F.get('glass_t', 0.012) * RHO_G; parts_n['glass'] += 1; glass_area += area_ / 2
  elif SHELL and area_ > 4.0 and (not closed or vol_ / max(area_, 1e-6) < F.get('skin_ratio', 0.05) or vol_ > F.get('envelope_min_m3', 1e9)):   # envelopes (a lift hull) weigh by skin area too   # thin big skin: weigh by area (panels + frames)
    if closed and vol_ > F.get('envelope_min_m3', 1e9): env_v.append(vol_)
    kg['skin'] += area_ / (1 if closed and vol_ > F.get('envelope_min_m3', 1e9) else 2) * SHELL; parts_n['skin'] += 1   # a solidified skin counts both faces, a bare envelope one
  elif closed and RHO_GR and min(v.co.z for f in comp for v in f.verts) < lo.z + 0.02 and max(v.co.z for f in comp for v in f.verts) > lo.z + 0.5:
    kg['ground'] += vol_ * RHO_GR; parts_n['ground'] += 1
  elif closed: kg['parts'] += vol_ * RHO_P * F.get('solid_share', 1.0); parts_n['parts'] += 1   # solid_share: hollow sections/extrusions/honeycomb modelled solid
  else: parts_n['open'] += 1
  vz_ = [v.co for f in comp for v in f.verts]
  comps.append((min(v.z for v in vz_), sum(kg.values()) - kg0_, max(abs(v.x - (lo.x + size[0] / 2)) for v in vz_), max(abs(v.y - (lo.y + size[1] / 2)) for v in vz_)))   # (lowest point, kg, widest |x|, |y| off the centre): which body a part belongs to
bm.free()
extra = sum(x['kg'] for x in F.get('extra_kg', []))
mass = sum(kg.values()) + extra
issues[:] = [i for i in issues if not i.startswith('mass ')]
if abs(mass / F['mass_kg'] - 1) > F['tol']['mass']: issues.append('mass %.1f kg vs spec %.1f kg' % (mass, F['mass_kg']))
# lift mineral: what is lifted is judged at the heavier of the built and the spec mass (open parts weigh nothing in
# the measure above, and the fit gate lets mass sit tol away from the spec): uncertainty never counts as lift
lift_mass = max(mass, F['mass_kg'])
def drawn_volume(V_reckoned, what, Vd):
  """lift-mineral: cells fill the envelope actually built; a form that draws it smaller than the formula reckons fails"""
  if not Vd: issues.append('lift mineral: no %s envelope found to hold the vacuum cells' % what); return 0.0
  if Vd < 0.95 * V_reckoned: issues.append('lift mineral: %s envelope drawn with %.0f m3, lift reckoned on %.0f m3' % (what, Vd, V_reckoned))
  return min(Vd, V_reckoned)
func['mass_by_material_kg'] = {k: round(v, 2) for k, v in kg.items()}; func['mass_by_material_kg']['equipment'] = extra; func['parts'] = parts_n
print('HW_MASS', json.dumps(func['mass_by_material_kg']), parts_n, 'total %.1f kg' % mass)

from mathutils.bvhtree import BVHTree
tree = BVHTree.FromObject(L0, bpy.context.evaluated_depsgraph_get())
CX, CY = lo.x + size[0] / 2, lo.y + size[1] / 2   # fit_vehicle puts the model's corner at the origin: rays below are written centred
def ray(p, d, far=50.0):
  p = mathutils.Vector((p[0] + CX, p[1] + CY, p[2]))
  h = tree.ray_cast(p, mathutils.Vector(d).normalized(), far); return None if h[0] is None else (h[0] - mathutils.Vector((CX, CY, 0)), h[2])   # (point, polygon index)
def gaps_up(p):   # clear height above a point (first hit straight up)
  h = ray(p, (0, 0, 1)); return (h[0].z - p[2]) if h else None

form = F['form']
if form == 'skytram':
  # ---- the cabin: payload, clear height, doors, seats, what the lift hull must carry at Highward's altitude
  alt = E.get('lift', {}).get('altitude_m', 2000); rho_a = isa_rho(alt); rho_e = eng['rho'](alt) if eng else None
  pax = F.get('seats', 0) + F.get('standing', 0); pay = F['payload_kg']
  if pay < pax * 80: issues.append('payload %.0f kg is less than %d people at 80 kg' % (pay, pax))
  gross = mass + pay; gross_lift = lift_mass + pay; hull_m3 = gross_lift * 1.1 / rho_a   # vacuum cells: lift = rho_air * V (shell mass is the hull's own item)
  # floor: the highest up-facing hit at mid-cabin below 1 m
  fl = ray((0, 0.3, F.get('cabin_h', size[2] / 1.5) * 0.6), (0, 0, -1)); zf = fl[0].z if fl else None   # from inside the cabin, not the bbox (a tall hanger put the start above the roof)
  ch = gaps_up((0.0, 0.3, (zf or 0) + 0.05)) if zf is not None else None
  if ch is None or ch < 2.1: issues.append('clear height inside %.2f m < 2.10 m' % (ch or 0))
  # door opening: free passage through each side at mid-length, 0.9 m wide x 2.0 m tall
  door_ok = []
  for sgn in (-1, 1):
    ok = all(ray((dx, 0.0, (zf or 0) + dz), (0, sgn, 0), size[1]) is None or ray((dx, 0.0, (zf or 0) + dz), (0, sgn, 0), size[1])[0].y * sgn > size[1] / 2 - 0.1
             for dx in (-0.4, 0.0, 0.4) for dz in (0.2, 1.0, 1.9))
    door_ok.append(ok)
  # doors are drawn closed; their leaves sit in the opening (glass + frame), so a ray reaches the leaf at the skin line:
  # the test above treats a hit within 10 cm of the outer skin as the door leaf, not a wall
  if not all(door_ok): issues.append('door opening blocked on %s side' % ('both' if not any(door_ok) else 'one'))
  # widest point a platform edge must clear at boarding height (door leaves ride OUTSIDE the skin): rays in from both
  # sides over the doorway and 1.5 m either side, 0.1-2.0 m over the floor. cross_check.py turns it into the dock edge gap
  bw_ = 0.0
  for dx in (-2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4):
    for dz in (0.1, 0.6, 1.2, 2.0):
      for sgn in (-1, 1):
        h_ = ray((dx, sgn * size[1], (zf or 0) + dz), (0, -sgn, 0), 2 * size[1])
        if h_: bw_ = max(bw_, abs(h_[0].y))
  # dock: resting on its pads, nothing else touching the ground
  lowp = [v for v in L0.data.vertices if v.co.z < 0.01]
  func.update({'how': 'hangs', 'carried_by': 'lift hull (vacuum cells of the lift mineral) through the roof coupling, guided by its rope',
               'altitude_m': alt, 'air_density_kg_m3': round(rho_a, 4), 'air_density_engines': round(rho_e, 4) if rho_e else None,
               'payload_kg': pay, 'people': pax, 'gross_kg': round(gross, 1), 'gross_lift_kg': round(gross_lift, 1), 'hull_volume_needed_m3': round(hull_m3, 0),
               'hull_sphere_equiv_d_m': round((6 * hull_m3 / math.pi) ** (1 / 3), 1), 'floor_z_m': round(zf, 3) if zf else None,
               'clear_height_m': round(ch, 3) if ch else None, 'board_half_w_m': round(bw_, 3), 'doors_clear': door_ok, 'ground_vertices': len(lowp)})
  notes.append('lift hull must displace %.0f m3 at %d m (ISA %.3f kg/m3) with a 10%% margin: a separate item (hw_lift_hull)' % (hull_m3, alt, rho_a))
elif form == 'glassbridge' and F.get('suspension'):
  # ---- 19 Dec: glass SUSPENSION footbridge (the real cousin of a long glass bridge). Two parabolic main cables carry
  # the deck through hangers; backstays run over the tower saddles to anchor blocks bolted into rock. Checks, all from
  # the spec numbers that the form also draws: cable and hanger stress vs strand strength / 2.2, tower legs in
  # compression + buckling, anchors (rock bolts + block weight) vs backstay pull x 1.5, the edge girders between
  # hangers (span/360, S355/1.5), and the first vertical + lateral frequencies kept out of the footfall bands
  # (Setra 2006: vertical 1.0-2.6 Hz, lateral 0.5-1.2 Hz) unless tuned mass dampers (spec tmd) are drawn and sized.
  L = F['span_m']; Wd = F.get('deck_w', 3.4); fs = F.get('sag_m', L / 11.0); s_h = L / max(2, int(round(L / F.get('hanger_m', 3.0))))
  E_s = 210e9; fy = 355e6; fu = F.get('strand_fu_MPa', 1770.0) * 1e6; zd = F.get('deck_z', 1.6)
  q_c = max(2.5, min(5.0, 2.0 + 120.0 / (L + 30.0)))   # EN 1991-2 5.3.2.1 crowd load on a long footbridge, kPa
  m_lin = (kg['glass'] + kg['parts'] + kg['skin']) / (L + 2 * F.get('backstay_m', 7.0))   # kg/m: towers/cables/anchors smeared over the cable length (conservative)
  dead = m_lin * G0; live = q_c * 1000 * (Wd - 0.2); w = dead + live
  H = w * L ** 2 / (8 * fs); slope = 4 * fs / L; T_main = H * math.sqrt(1 + slope ** 2)   # both cables together
  rc = F.get('cable_r', 0.045); A_c = math.pi * rc ** 2 * 0.75   # locked-coil/strand fill ~0.75 of the circle
  sig_c = T_main / 2 / A_c
  if sig_c > fu / 2.2: issues.append('main cable stress %.0f MPa > %.0f MPa (strand / 2.2)' % (sig_c / 1e6, fu / 2.2 / 1e6))
  T_h = w * s_h / 2; A_h = math.pi * F.get('hanger_r', 0.018) ** 2 * 0.75; sig_h = T_h / A_h
  if sig_h > fu / 2.2: issues.append('hanger stress %.0f MPa > %.0f MPa' % (sig_h / 1e6, fu / 2.2 / 1e6))
  # backstay: saddle (zt) down to the anchor point at deck + 1.0, back_m behind the tower
  zt = zd + F.get('cable_low_m', 1.7) + fs; back = F.get('backstay_m', 7.0); drop = zt - (zd + 1.0)
  T_back = H / 2 * math.sqrt(1 + (drop / back) ** 2)   # per cable: horizontal balances the main span at a free saddle
  V_leg = H / 2 * (slope + drop / back)   # per leg: vertical from the main span + the backstay
  rt = F.get('tower_r', 0.3); tt = F.get('tower_t', 0.025); Lt = zt + 0.5 - (zd - 0.2)
  A_t = math.pi * (rt ** 2 - (rt - tt) ** 2); I_t = math.pi / 4 * (rt ** 4 - (rt - tt) ** 4)
  P_cr = math.pi ** 2 * E_s * I_t / (2.0 * Lt) ** 2   # cantilever out of the portal plane (K = 2)
  if V_leg / A_t > fy / 1.5: issues.append('tower leg stress %.0f MPa > %.0f MPa' % (V_leg / A_t / 1e6, fy / 1.5 / 1e6))
  if V_leg * 2.0 > P_cr: issues.append('tower leg buckles: load %.0f kN x 2 > Euler %.0f kN' % (V_leg / 1e3, P_cr / 1e3))
  ab = F.get('anchor_m', [2.4, 1.6, 1.4]); W_blk = ab[0] * ab[1] * ab[2] * 2300 * G0
  R_anc = F.get('anchor_bolts', 0) * F.get('bolt_kN', 400.0) * 1e3 + 0.5 * W_blk   # rock bolts (design capacity) + block friction
  if R_anc < 1.5 * T_back: issues.append('cable anchor holds %.0f kN < 1.5 x backstay pull %.0f kN' % (R_anc / 1e3, T_back / 1e3))
  # edge girders (rolled channels) between hangers carry half the deck each
  hg = F.get('edge_h', 0.45); bg = F.get('edge_b', 0.2); tg = F.get('edge_t', 0.02)
  A_g = hg * tg + 2 * (bg - tg) * tg; I_g = tg * hg ** 3 / 12 + 2 * (bg - tg) * tg * (hg / 2 - tg / 2) ** 2
  m_deck = (kg['glass'] + kg['parts'] * 0.5) / L   # deck share of the steel; towers/anchors are not on the bay
  w_g = (m_deck * G0 + live) / 2; d_b = 5 * w_g * s_h ** 4 / (384 * E_s * I_g); sig_b = w_g * s_h ** 2 / 8 * (hg / 2) / I_g
  if d_b > s_h / 360: issues.append('deck bay deflection %.1f mm > %.1f mm' % (d_b * 1e3, s_h / 360 * 1e3))
  if sig_b > fy / 1.5: issues.append('edge girder stress %.0f MPa > %.0f MPa' % (sig_b / 1e6, fy / 1.5 / 1e6))
  # frequencies: first antisymmetric vertical mode of the stiffened cable (n = 2), dead-load H; lateral = deck plate
  # (two channels at +-Wd/2) as a simple beam
  H_d = dead * L ** 2 / (8 * fs); EI_d = 2 * E_s * I_g; n_ = 2
  f_v = n_ / (2 * L) * math.sqrt(H_d / m_lin + (n_ * math.pi / L) ** 2 * EI_d / m_lin)
  I_lat = 2 * A_g * (Wd / 2) ** 2; f_l = math.pi / (2 * L ** 2) * math.sqrt(E_s * I_lat / m_lin)
  tmd = F.get('tmd', {}); tm_kg = tmd.get('kg', 0) * tmd.get('n', 0); modal = m_lin * L / 2
  damped = tm_kg >= 0.02 * modal   # >= 2 % of the modal mass (Millennium Bridge retrofit practice)
  for nm_, f_, lo_, hi_ in (('vertical', f_v, 1.0, 2.6), ('lateral', f_l, 0.5, 1.2)):
    if lo_ <= f_ <= hi_:
      if damped: notes.append('%s f1 %.2f Hz is in the footfall band %.1f-%.1f Hz: carried by %d tuned mass dampers (%.0f kg, %.1f %% of modal mass)' % (nm_, f_, lo_, hi_, tmd.get('n', 0), tm_kg, 100 * tm_kg / modal))
      else: issues.append('%s f1 %.2f Hz is in the footfall band %.1f-%.1f Hz and no tuned mass dampers are drawn' % (nm_, f_, lo_, hi_))
  rail = ray((0.0, Wd / 2 - 0.05, zd + 2.0), (0, 0, -1)); rail_h = (rail[0].z - zd) if rail else 0
  if rail_h < 1.08: issues.append('handrail %.2f m above the deck < 1.10 m' % rail_h)
  l_ = ray((0.37, 0.0, zd + 0.9), (0, 1, 0)); r_ = ray((0.37, 0.0, zd + 0.9), (0, -1, 0)); cw = (l_[0].y - r_[0].y) if (l_ and r_) else 0
  if cw < 2.4: issues.append('clear width %.2f m < 2.4 m (two prams pass)' % cw)
  hd = ray((0.37, 0.0, zd + 0.3), (0, 0, 1), far=4.0); head = (hd[0].z - zd) if hd else 99
  if head < 2.5: issues.append('headroom %.2f m < 2.5 m over the walkway' % head)
  gs = ray((L * 0.25 + 0.43, 0.0, zd + 0.5), (0, 0, -1))
  floor_glass = bool(gs) and gs[1] is not None and L0.data.polygons[gs[1]].material_index in glass_idx
  if not floor_glass: issues.append('walking surface is not glass at quarter span')
  func.update({'how': 'hangs', 'span_m': L, 'sag_m': fs, 'crowd_kPa': round(q_c, 2), 'deck_kg_m': round(m_lin, 1),
               'load_N_m': {'dead': round(dead), 'crowd': round(live)}, 'cable_H_kN': round(H / 1e3), 'cable_stress_MPa': round(sig_c / 1e6),
               'hanger_stress_MPa': round(sig_h / 1e6), 'backstay_kN': round(T_back / 1e3), 'tower_leg_kN': round(V_leg / 1e3), 'tower_euler_kN': round(P_cr / 1e3),
               'anchor_kN': round(R_anc / 1e3), 'bay_deflection_mm': round(d_b * 1e3, 2), 'edge_girder_MPa': round(sig_b / 1e6),
               'f1_vertical_Hz': round(f_v, 2), 'f1_lateral_Hz': round(f_l, 2), 'handrail_m': round(rail_h, 3), 'clear_width_m': round(cw, 3),
               'headroom_m': round(head, 2), 'glass_walk_surface': floor_glass, 'glass_area_m2': round(glass_area, 1)})
elif form == 'glassbridge':
  # ---- footbridge: two steel box girders carry dead + crowd load; deflection, stress, first vertical frequency
  L = F['span_m']; Wd = F.get('deck_w', F['bbox_m'][1]); h = F['girder_h']; b = F['girder_b']; t = F.get('girder_t', 0.02); E_s = 210e9; fy = 355e6
  I1 = (b * h ** 3 - (b - 2 * t) * (h - 2 * t) ** 3) / 12; I = 2 * I1; c = h / 2
  dead = (kg['glass'] + kg['skin'] + kg['parts']) * G0 / (L + 0.4)   # N/m: everything but the landings (on the ground) hangs on the span
  live = F.get('crowd_kpa', 5.0) * 1000 * (Wd - 0.2)
  w = dead + live; d = 5 * w * L ** 4 / (384 * E_s * I); M_ = w * L ** 2 / 8; sig = M_ * c / I
  d_e = None
  if eng:
    try: d_e = eng['defl'](w * L, L, E_s, I, support='simple', kind='udl')
    except Exception: d_e = None
  m_lin = dead / G0; f1 = (math.pi / (2 * L ** 2)) * math.sqrt(E_s * I / m_lin)
  if d > L / 360: issues.append('deflection %.0f mm > span/360 (%.0f mm)' % (d * 1000, L / 360 * 1000))
  if sig > fy / 1.5: issues.append('girder stress %.0f MPa > %.0f MPa (S355 / 1.5)' % (sig / 1e6, fy / 1.5 / 1e6))
  if f1 < 3.0: issues.append('first vertical frequency %.2f Hz < 3 Hz: it would bounce under footsteps' % f1)
  zd = F.get('deck_z', 1.6)
  rail = ray((0.0, Wd / 2 - 0.05, zd + 2.0), (0, 0, -1)); rail_h = (rail[0].z - zd) if rail else 0
  if rail_h < 1.08: issues.append('handrail %.2f m above the deck < 1.10 m' % rail_h)
  # clear walking width at hand height, measured across the middle of the span
  l_ = ray((0.37, 0.0, zd + 0.9), (0, 1, 0)); r_ = ray((0.37, 0.0, zd + 0.9), (0, -1, 0))   # off the panel joints (12 mm gaps every 1.5 m)
  cw = (l_[0].y - r_[0].y) if (l_ and r_) else 0
  if cw < 2.4: issues.append('clear width %.2f m < 2.4 m (two prams pass)' % cw)
  gs = ray((L * 0.25 + 0.43, 0.0, zd + 0.5), (0, 0, -1))   # off the 8 mm floor joints
  floor_glass = bool(gs) and gs[1] is not None and L0.data.polygons[gs[1]].material_index in glass_idx
  if not floor_glass: issues.append('walking surface is not glass at quarter span')
  func.update({'how': 'stands', 'span_m': L, 'girders': {'h_m': h, 'b_m': b, 't_m': t, 'I_m4_each': round(I1, 6)},
               'load_N_m': {'dead': round(dead), 'crowd': round(live)}, 'deflection_mm': round(d * 1000, 1), 'deflection_engines_mm': round(d_e * 1000, 1) if d_e else None,
               'limit_mm': round(L / 360 * 1000, 1), 'stress_MPa': round(sig / 1e6, 1), 'f1_Hz': round(f1, 2), 'handrail_m': round(rail_h, 3),
               'clear_width_m': round(cw, 3), 'glass_walk_surface': floor_glass, 'glass_area_m2': round(glass_area, 1)})
elif form == 'lifthull':
  # ---- buoyancy: vacuum cells displace the hull's volume of air; lift must carry the hull itself + the cabin it couples
  alt = E.get('lift', {}).get('altitude_m', 2000); rho_a = isa_rho(alt); rho_e = eng['rho'](alt) if eng else None
  HL, HW, HH = F['hull_m']; sc_ = size[0] / F['bbox_m'][0]
  a_, b_, c_ = HL * sc_ / 2, HW * sc_ / 2, HH * sc_ / 2
  # volume of the hull shape (forms.lifthull rad(x)): integrate the section area pi b c r(x)^2 along x
  N_ = 400; V_ = 0.0
  for i in range(N_):
    t = -1 + (i + .5) * 2 / N_; r2 = max(0.0, 1 - t * t) * (1 - 0.12 * max(0.0, -t) ** 2) ** 2; V_ += math.pi * b_ * c_ * r2 * (2 * a_ / N_)
  cell_share = F.get('cell_share', 0.92)   # the rest is frames, walkways, fan ducts inside the envelope
  V_r = V_; V_ = drawn_volume(V_r, 'hull', max(env_v) if env_v else 0.0)   # the closed envelope as built
  lift = hw_rules.vacuum_lift_kg(rho_a, V_, cell_share); carried = F.get('carries_kg', 0.0); margin = lift - lift_mass - carried
  if margin < 0.05 * (lift_mass + carried): issues.append('lift %.0f kg at %d m carries hull %.0f + cabin %.0f kg with %.0f kg spare (< 5%%)' % (lift, alt, lift_mass, carried, margin))
  func.update({'how': 'floats_in_air', 'altitude_m': alt, 'air_density_kg_m3': round(rho_a, 4), 'air_density_engines': round(rho_e, 4) if rho_e else None,
               'hull_volume_m3': round(V_), 'hull_volume_reckoned_m3': round(V_r), 'cell_share': cell_share, 'lift_kg': round(lift), 'hull_kg': round(lift_mass), 'hull_built_kg': round(mass), 'carries_kg': carried, 'spare_kg': round(margin),
               'lift_mineral': 'Veyra lift mineral vacuum cells (real_basis needs_research: no known material holds vacuum at this mass)'})
elif form == 'skyskiff':
  # ---- ducted-fan hover by momentum theory at Highward's altitude; battery endurance; disk loading
  alt = F.get('altitude_m', 2000); rho_a = isa_rho(alt); Rf = F['duct_r']; nf = F.get('fans', 4); A = nf * math.pi * Rf ** 2
  gross = mass + F['payload_kg']; T = gross * G0; FM = F.get('figure_of_merit', 0.75)
  P_hover = T ** 1.5 / math.sqrt(2 * rho_a * A) / FM / F.get('duct_gain', 1.26)   # a duct recovers ~26 % over an open rotor (thrust share, Pereira 2008)
  E_kwh = F['battery_kg'] * F.get('wh_per_kg', 450) / 1000 * 0.85
  t_hover = E_kwh * 1000 / P_hover * 60; DL = T / A
  if t_hover < 20: issues.append('hover endurance %.0f min < 20 min reserve' % t_hover)
  if DL > 1500: issues.append('disk loading %.0f N/m2 > 1500 (downwash would strip a deck)' % DL)
  func.update({'how': 'hovers', 'altitude_m': alt, 'air_density_kg_m3': round(rho_a, 4), 'gross_kg': round(gross, 1), 'fan_area_m2': round(A, 2),
               'disk_loading_N_m2': round(DL), 'hover_power_kW': round(P_hover / 1000, 1), 'battery_kWh': round(E_kwh, 1), 'hover_min': round(t_hover, 1)})
elif form == 'mooringmast':
  # ---- mooring mast: the moored hull's wind pull at the head; leg stress and buckling, head sway, platform rail.
  # Pull = 0.5 rho v^2 Cd A of the hull broadside-on at the design gust (a moored hull weathervanes; broadside is the
  # gust-before-it-swings case). Tower bending by the leg pairs; sway of a tapered lattice at its mid-height section.
  H = F['mast_h']; b0 = F['base_w']; b1 = F['top_w']; d_ = F['leg_d']; t_ = F['leg_t']; E_s = 210e9; fy = 355e6
  rho = isa_rho(F.get('altitude_m', 0)); v = F.get('gust_ms', 25.0); A_h = F['hull_side_m2']; Cd = F.get('hull_cd', 0.3)
  P = 0.5 * rho * v * v * Cd * A_h + F.get('line_pull_kN', 10.0) * 1000   # wind on the hull + winch line tension
  zp = H - 2.2; Aleg = math.pi * (d_ * d_ - (d_ - 2 * t_) ** 2) / 4; Ileg = math.pi * (d_ ** 4 - (d_ - 2 * t_) ** 4) / 64
  M_ = P * (zp + 1.95); dead_leg = (kg['parts'] + kg['skin']) * G0 / 4
  N_ = M_ / b0 / 2 + dead_leg   # two legs on the far side share the overturning couple
  sig = N_ / Aleg; Lp = (zp - 0.6) / F.get('panels', 8); Pcr = math.pi ** 2 * E_s * Ileg / (Lp ** 2); bf = Pcr / N_
  bm_ = (b0 + b1) / 2; I_t = 4 * Aleg * (bm_ / 2) ** 2; sway = P * zp ** 3 / (3 * E_s * I_t)
  # overturning: the foot pads + mast weight vs the pull (pads are not anchored in this check: worst case)
  W_ = (sum(kg.values()) + extra) * G0; ot = W_ * b0 / 2 / max(M_, 1.0)
  if sig > fy / 1.5: issues.append('leg stress %.0f MPa > %.0f MPa (S355 / 1.5)' % (sig / 1e6, fy / 1.5 / 1e6))
  if bf < 3.0: issues.append('leg buckling margin %.1f < 3 between panel points' % bf)
  if sway > zp / 200: issues.append('head sway %.0f mm > height/200 (%.0f mm)' % (sway * 1000, zp / 200 * 1000))
  # anchored feet are a computed claim (12 Dec review: 'anchored': true used to skip the check). Uplift on the worst
  # foot (two far legs share the couple, less a quarter of the dead weight) x 1.5 must sit under both the anchor bolts
  # (n x 0.9 fub As / 1.25, EN 1993-1-8; As = tensile stress area) and the pile's pull-out (pi d L shaft friction / 2)
  up_ = max(0.0, M_ / b0 / 2 - W_ / 4); anc = F.get('anchor') or {}
  if ot < 1.5:
    if not anc: issues.append('overturning safety %.2f < 1.5 and no anchor (bolts + pile) is specified' % ot)
    else:
      As_ = hw_rules.bolt_as_mm2(anc['bolt_d_mm']); Rb = anc['bolts_per_foot'] * 0.9 * anc['bolt_fub_MPa'] * As_ / 1.25 / 1000
      Rp = math.pi * anc['pile_d_m'] * anc['pile_l_m'] * anc['pile_qs_kPa'] / 2 + anc['pile_d_m'] ** 2 * math.pi / 4 * anc['pile_l_m'] * 24
      if 1.5 * up_ / 1000 > Rb: issues.append('anchor bolts hold %.0f kN per foot < 1.5 x uplift %.0f kN' % (Rb, up_ / 1000))
      if 1.5 * up_ / 1000 > Rp: issues.append('pile pull-out %.0f kN per foot < 1.5 x uplift %.0f kN' % (Rp, up_ / 1000))
      func['anchor'] = {'uplift_kN': round(up_ / 1000, 1), 'bolts_kN': round(Rb), 'pile_kN': round(Rp)}
  rail = ray((b1 / 2 + 0.8, 0.3, zp + 2.0), (0, 0, -1)); rail_h = (rail[0].z - zp) if rail else 0
  if rail_h < 1.05: issues.append('head platform rail %.2f m < 1.10 m' % rail_h)
  rung = []; z = 0.95   # ladder: rungs found every 0.3 m (+-30 mm), hoops overhead from 2.3 m
  for k_ in range(6):
    h_ = ray((0.0, F.get('ladder_y', -0.2), 0.9 + k_ * 0.3 + 0.15), (0, 0, -1), 0.3); rung.append(round(0.9 + k_ * 0.3 + 0.15 - h_[0].z, 3) if h_ else None)
  if any(r_ is None or r_ > 0.33 for r_ in rung): issues.append('ladder rungs not every 0.3 m (%s)' % rung)
  func.update({'how': 'stands', 'height_m': H, 'design_pull_kN': round(P / 1000, 1), 'air_density_kg_m3': round(rho, 4), 'gust_ms': v,
               'leg': {'d_m': d_, 't_m': t_, 'axial_kN': round(N_ / 1000, 1), 'stress_MPa': round(sig / 1e6, 1), 'buckling_margin': round(bf, 1)},
               'head_sway_mm': round(sway * 1000, 1), 'sway_limit_mm': round(zp / 200 * 1000, 1), 'overturning_safety': round(ot, 2),
               'platform_rail_m': round(rail_h, 3), 'rung_gaps_m': rung})
elif form == 'liftcell':
  # ---- one vacuum cell in its ground cradle. Lift mineral: lift = ISA air density x the cell volume as DRAWN (the closed
  # envelope); the cell is every part from the cradle top up (skin by area at the mineral's areal mass + valve, plate),
  # the cradle every part below. The cell must float (lift >= cell + 5 %); the parked spare must not: cradle + straps
  # hold its net pull down 1.5 times over. Wall vs air pressure: a vacuum cell carries the full outside pressure
  # (needs_research: no known material does at this areal mass), recorded with the numbers.
  alt = F.get('altitude_m', 2000); rho_a = isa_rho(alt); sc_ = size[2] / F['bbox_m'][2]
  R_, h_ = F['cell_r'] * sc_, F['cell_h'] * sc_; zc_ = F.get('cradle_h', 0.155) * sc_
  V_r = 3 * math.sqrt(3) / 2 * R_ * R_ * h_ * 0.995   # hexagonal prism, less the softened edges
  V_ = drawn_volume(V_r, 'cell', max(env_v) if env_v else 0.0)
  # cell parts: above the cradle top AND inside the cell's own plan (14 Dec: a box frame round the cradle has members up
  # at the cell's top; they are cradle steel, not cell)
  def _in_cell(c_): return c_[0] >= lo.z + zc_ - 0.01 and c_[2] <= R_ + 0.06 and c_[3] <= R_ * math.sqrt(3) / 2 + 0.06
  cell_kg = sum(c_[1] for c_ in comps if _in_cell(c_)); cradle_kg = sum(c_[1] for c_ in comps if not _in_cell(c_)) + extra
  lift = hw_rules.vacuum_lift_kg(rho_a, V_, 1.0); net = lift - cell_kg
  if cell_kg <= 0: issues.append('no cell found above the cradle')
  if net < 0.05 * cell_kg: issues.append('cell lifts %.2f kg at %d m but weighs %.2f kg: under 5 %% spare, it would not float' % (lift, alt, cell_kg))
  # parked at ground level the cell pulls harder (denser air): the cradle is judged there
  pull0 = hw_rules.vacuum_lift_kg(isa_rho(0), V_, 1.0) - cell_kg
  if cradle_kg < 1.5 * max(pull0, 0): issues.append('cradle %.1f kg holds a %.1f kg net pull at sea level with less than 1.5 x margin: the spare would drift off' % (cradle_kg, pull0))
  p_out = 101325.0 * (1 - 2.25577e-5 * alt) ** 5.25588
  func.update({'how': 'floats_in_air', 'altitude_m': alt, 'air_density_kg_m3': round(rho_a, 4), 'cell_volume_m3': round(V_, 3), 'cell_volume_reckoned_m3': round(V_r, 3),
               'lift_kg': round(lift, 2), 'cell_kg': round(cell_kg, 2), 'net_lift_kg': round(net, 2), 'cradle_kg': round(cradle_kg, 1), 'pull_at_sea_level_kg': round(pull0, 2),
               'wall_pressure_kPa': round(p_out / 1000, 1), 'lift_mineral': 'Veyra lift mineral vacuum cell (real_basis needs_research: wall holds %.0f kPa at %.2f kg/m2)' % (p_out / 1000, F.get('shell_kg_m2', 0))})
elif form == 'ropetower':
  # ---- rope tower. The design case is the Unmaking: a lift hull's cells fail and the track ropes CATCH its cabin at
  # midspan (cabin mass + payload, spec catch_kg, tied to the built cabin by cross_check.py). Per rope: T = (W L / 4 f) / n
  # + w L^2 / 8 f, safety vs minimum breaking force >= 3.5 (track ropes, EN 12927 asks >= 3.15). Locked-coil rope
  # 0.0058 kg/m per mm^2 of d^2. The tower: catch load down the column, wind on ropes + cabin + column, base bending,
  # Euler buckling of a cantilever (K = 2), sway <= H/200, holding-down bolts and piles at 1.5 x. The column diameter is
  # MEASURED (rays at mid height) and must match the spec it is judged on; ring rail and ladder rungs are probed.
  E_s = 210e9; fy = 355e6; H = size[2]; D0, D1, t_ = F['col_d0'], F['col_d1'], F['col_t']; zf = 0.8; zt = F['tower_h'] - 1.0
  LAT = bool(F.get('lattice')); zm = zf + (zt - zf) / 2
  if LAT:   # lattice: face width measured on a leg line (a ray along y = half the mid width meets the +x leg)
    h_ = ray((D0 + 3.0, (D0 + D1) / 4, zm), (-1, 0, 0), D0 + 6.0); Dm = 2 * (h_[0].x - F['leg_d'] / 2) if h_ else 0.0
  else:
    h_ = ray((D0 + 3.0, 0.0, zm), (-1, 0, 0), D0 + 6.0); Dm = 2 * h_[0].x if h_ else 0.0
  if abs(Dm / ((D0 + D1) / 2) - 1) > 0.05: issues.append('column %.2f m across at mid height, spec %.2f m (> 5 %%)' % (Dm, (D0 + D1) / 2))
  n_ = F.get('ropes', 2); d_ = F['rope_d_mm']; L = F['span_m']; f_ = F['sag'] * L; Wc = F['catch_kg'] * G0
  w_ = 0.0058 * d_ * d_ * G0; T_ = Wc * L / (4 * f_) / n_ + w_ * L * L / (8 * f_); MBF = F['rope_k'] * d_ * d_ * 1000; SF = MBF / T_
  if SF < 3.5: issues.append('track rope safety %.2f < 3.5 when it catches a %.0f kg cabin (T %.0f kN, MBF %.0f kN)' % (SF, F['catch_kg'], T_ / 1000, MBF / 1000))
  th = math.atan(4 * f_ / L); V_ = 2 * n_ * T_ * math.sin(th) + (sum(kg.values()) - kg['ground']) * G0
  rho = isa_rho(F.get('altitude_m', 0)); v = F.get('gust_ms', 25.0); q_ = 0.5 * rho * v * v
  P_r = q_ * 1.2 * (d_ / 1000 * L * n_ + F.get('cabin_side_m2', 29.0) / 2); P_c = q_ * 0.7 * (D0 + D1) / 2 * (zt - zf)
  zs_ = zt + 0.95; M_ = P_r * (zs_ - zf) + P_c * (zt - zf) / 2
  if LAT:
    # lattice: the moment is a push-pull couple in the legs (two legs each side at the base width), the catch load
    # shared by four; each leg buckles between panel points (K = 1); sway from the legs' parallel-axis stiffness
    ld, lt_ = F['leg_d'], F['leg_t']; Al = math.pi / 4 * (ld ** 2 - (ld - 2 * lt_) ** 2); Il = math.pi / 64 * (ld ** 4 - (ld - 2 * lt_) ** 4)
    Nl = M_ / (2 * D0) + V_ / 4; sig = Nl / Al; Lp = (zt - zf) / F.get('panels', 8); Pcr = math.pi ** 2 * E_s * Il / Lp ** 2
    Im = 4 * Al * ((D0 + D1) / 4) ** 2; sway = P_r * (zs_ - zf) ** 3 / (3 * E_s * Im); t_ = lt_; D0t = ld
    if ld / lt_ > 90: issues.append('leg D/t %.0f > 90: the leg tube wall would buckle locally (EN 1993-1-1 class 3 limit for S355)' % (ld / lt_))
    if sig > fy / 1.5: issues.append('column leg stress %.0f MPa > %.0f MPa (S355 / 1.5)' % (sig / 1e6, fy / 1.5 / 1e6))
    if Pcr < 3 * Nl: issues.append('column leg buckling margin %.1f < 3 between panel points' % (Pcr / Nl))
    Pcr_r = Pcr / Nl
  else:
    I0 = math.pi / 64 * (D0 ** 4 - (D0 - 2 * t_) ** 4); A0 = math.pi / 4 * (D0 ** 2 - (D0 - 2 * t_) ** 2)
    Dmid = (D0 + D1) / 2; Im = math.pi / 64 * (Dmid ** 4 - (Dmid - 2 * t_) ** 4)
    sig = M_ * D0 / 2 / I0 + V_ / A0; sway = P_r * (zs_ - zf) ** 3 / (3 * E_s * Im); Pcr = math.pi ** 2 * E_s * Im / (2 * (zt - zf)) ** 2
    if D0 / t_ > 90: issues.append('column D/t %.0f > 90: the tube wall would buckle locally (EN 1993-1-1 class 3 limit for S355)' % (D0 / t_))
    if sig > fy / 1.5: issues.append('column base stress %.0f MPa > %.0f MPa (S355 / 1.5)' % (sig / 1e6, fy / 1.5 / 1e6))
    if Pcr < 3 * V_: issues.append('column buckling margin %.1f < 3 under the catch load' % (Pcr / V_))
    Pcr_r = Pcr / V_
  if sway > (zs_ - zf) / 200: issues.append('head sway %.0f mm > height/200 (%.0f mm)' % (sway * 1000, (zs_ - zf) / 200 * 1000))
  # holding down: bolts on the base-plate circle, piles under the pad corners (the pad's own weight counts)
  anc = F.get('anchor') or {}; nb = anc.get('bolts', 12); rb = D0 / 2 + 0.15; W_all = sum(kg.values()) * G0
  Tb = max(0.0, M_ / (nb * rb / 2) - (V_ - 2 * n_ * T_ * math.sin(th)) / nb)
  if LAT and nb < 16: issues.append('holding-down bolt count %d: each lattice leg needs >= 4 (bolts both sides of its plate)' % nb)
  if LAT: Tb = max(0.0, (M_ / (2 * D0) - (V_ - 2 * n_ * T_ * math.sin(th)) / 4) / (nb / 4))   # per bolt, nb/4 bolts on each leg
  Rb = 0.9 * anc.get('bolt_fub_MPa', 0) * (hw_rules.bolt_as_mm2(anc['bolt_d_mm']) if anc.get('bolt_d_mm') in hw_rules.BOLT_PITCH else 0) / 1.25
  if 1.5 * Tb > Rb: issues.append('holding-down bolt holds %.0f kN < 1.5 x %.0f kN' % (Rb / 1000, Tb / 1000))
  pw = F['pad_w']; up_ = max(0.0, M_ / (0.8 * pw) / 2 - W_all / 4)
  Rp = math.pi * anc.get('pile_d_m', 0) * anc.get('pile_l_m', 0) * anc.get('pile_qs_kPa', 0) / 2 * 1000
  if 1.5 * up_ > Rp: issues.append('pile pull-out %.0f kN < 1.5 x uplift %.0f kN per pile' % (Rp / 1000, up_ / 1000))
  Ro = (D1 * 0.71 + F['leg_d'] / 2 + 1.0) if LAT else D1 / 2 + 1.1; zr = zt - 0.05; a_ = 2 * math.pi * 4.5 / 16
  rh_ = ray(((Ro - 0.04) * math.cos(a_), (Ro - 0.04) * math.sin(a_), zr + 2.0), (0, 0, -1), 3.0); rail_h = (rh_[0].z - zr) if rh_ else 0
  if rail_h < 1.08: issues.append('maintenance ring rail %.2f m < 1.10 m' % rail_h)
  def lxz(z): return -(D0 / 2 + (D1 / 2 - D0 / 2) * (z - zf) / (zt - zf)) - F.get('ladder_off', 0.25)
  rung = []
  for k_ in range(6):
    z_ = zf + 0.3 * (k_ + 1) + 0.15; hh = ray((lxz(z_), 0.0, z_), (0, 0, -1), 0.3); rung.append(round(z_ - hh[0].z, 3) if hh else None)
  if any(r_ is None or r_ > 0.33 for r_ in rung): issues.append('ladder rungs not every 0.3 m (%s)' % rung)
  func.update({'how': 'stands', 'height_m': round(H, 2), 'column_d_mid_m': round(Dm, 3), 'rope': {'n': n_, 'd_mm': d_, 'mbf_kN': round(MBF / 1000), 'catch_T_kN': round(T_ / 1000, 1), 'safety': round(SF, 2)},
               'catch_kg': F['catch_kg'], 'span_m': L, 'sag_m': round(f_, 1), 'axial_kN': round(V_ / 1000, 1), 'wind_kN': round((P_r + P_c) / 1000, 1), 'base_moment_kNm': round(M_ / 1000),
               'base_stress_MPa': round(sig / 1e6, 1), 'buckling_margin': round(Pcr_r, 1), 'lattice': LAT, 'head_sway_mm': round(sway * 1000, 1), 'bolt_kN': round(Tb / 1000, 1), 'bolt_capacity_kN': round(Rb / 1000),
               'pile_uplift_kN': round(up_ / 1000, 1), 'pile_capacity_kN': round(Rp / 1000), 'ring_rail_m': round(rail_h, 3), 'rung_gaps_m': rung})
elif form == 'skyplaza':
  # ---- pocket plaza: the keel's vacuum cells must carry the deck, its fittings and a crowd. Keel = paraboloid
  # r(z) = Rk sqrt(z/D): volume pi Rk^2 D / 2 (scaled to the built size).
  alt = F.get('altitude_m', 2000); rho_a = isa_rho(alt); sc_ = size[2] / F['bbox_m'][2]
  Rk = F['deck_r'] * F.get('keel_r_share', 0.96) * sc_; D = F['keel_d'] * sc_; V_ = math.pi * Rk * Rk * D / 2
  # the keel as built: it shares its top with the deck (not a closed shell on its own), so it is measured by slices,
  # rays from its axis out to the skin (seam ribs sit outside it), 80 slices x 32 bearings, polygon area per slice
  Vk = 0.0; nz_, na_ = 80, 32
  for i_ in range(nz_):
    z_ = D * (i_ + .5) / nz_; r_ = []
    for k_ in range(na_):
      h_ = ray((0.0, 0.0, z_), (math.cos(2 * math.pi * k_ / na_), math.sin(2 * math.pi * k_ / na_), 0), 4 * Rk + 1)
      r_.append(math.hypot(h_[0].x, h_[0].y) if h_ else 0.0)
    Vk += sum(0.5 * r_[k_] * r_[(k_ + 1) % na_] * math.sin(2 * math.pi / na_) for k_ in range(na_)) * D / nz_
  V_r = V_; V_ = drawn_volume(V_r, 'keel', Vk)
  cell_share = F.get('cell_share', 0.92); lift = hw_rules.vacuum_lift_kg(rho_a, V_, cell_share); crowd = F.get('crowd_people', 60) * 80.0
  margin = lift - lift_mass - crowd
  if margin < 0.05 * (lift_mass + crowd): issues.append('lift %.0f kg carries plaza %.0f + crowd %.0f kg with %.0f kg spare (< 5%%)' % (lift, lift_mass, crowd, margin))
  zd = (F['keel_d'] + F.get('deck_t', 0.6)) * sc_; Rr = F['deck_r'] * sc_
  # rim rail probed mid-panel on three bearings away from the gate (the old probe sat on a 1.1 m post at 180 deg: a
  # missing rail between posts still read 1.09 m); the lowest counts
  NP_ = 24; rr_ = (Rr - 0.12) * math.cos(math.pi / NP_); rail_hs = []
  for b_ in (math.pi + math.pi / NP_, math.pi / 2 + math.pi / NP_, -math.pi / 2 - math.pi / NP_):
    hs_ = [ray(((rr_ + e_) * math.cos(b_), (rr_ + e_) * math.sin(b_), zd + 2.0), (0, 0, -1)) for e_ in (-0.08, -0.04, 0.0, 0.04, 0.08)]   # 16 cm radial window (13 Dec: plan scale read off a wide keel)
    hs_ = [x_ for x_ in hs_ if x_]; h_ = max(hs_, key=lambda x_: x_[0].z) if hs_ else None
    dk_ = ray(((rr_ - 1.0) * math.cos(b_), (rr_ - 1.0) * math.sin(b_), zd + 2.0), (0, 0, -1))   # the deck as built beside it
    rail_hs.append((h_[0].z - (dk_[0].z if dk_ else zd)) if h_ else 0)
  rail_h = min(rail_hs)
  if rail_h < 1.08: issues.append('rim handrail %.2f m above the deck < 1.10 m' % rail_h)
  # gate clear width between its posts, along the balustrade bay it stands in. The leaves are measured shut (joined into
  # the model), so the probe runs just over their top rails (1.10 m) and under the post tops (1.15 m); walk.py checks a
  # person passes with them open
  ga_ = math.radians(F.get('gate_a_deg', 0.0)); gr_ = (Rr - 0.12 * sc_) * math.cos(math.pi / 24 if F.get('gate_a_deg') else 0.0)
  gd_ = ray(((gr_ - 0.8 * sc_) * math.cos(ga_), (gr_ - 0.8 * sc_) * math.sin(ga_), zd + 3.0), (0, 0, -1))   # the deck just inside the gate
  gz_ = gd_[0].z if gd_ else zd   # (the built deck can sit a few dm off zd after the LOD resize)
  gc_ = (gr_ * math.cos(ga_), gr_ * math.sin(ga_), gz_ + 1.13 * sc_); gt_ = (-math.sin(ga_), math.cos(ga_), 0.0)
  g1 = ray(gc_, gt_); g2 = ray(gc_, tuple(-x for x in gt_)); gw_ = (g1[0] - g2[0]).length if (g1 and g2) else 99
  if gw_ < 1.2: issues.append('dock gate clear width %.2f m < 1.2 m' % gw_)
  func.update({'how': 'floats_in_air', 'altitude_m': alt, 'air_density_kg_m3': round(rho_a, 4), 'keel_volume_m3': round(V_), 'keel_volume_reckoned_m3': round(V_r), 'cell_share': cell_share,
               'lift_kg': round(lift), 'plaza_kg': round(lift_mass), 'plaza_built_kg': round(mass), 'crowd_kg': crowd, 'spare_kg': round(margin), 'rim_rail_m': round(rail_h, 3), 'gate_clear_m': round(min(gw_, 99), 2),
               'lift_mineral': 'Veyra lift mineral vacuum cells (real_basis needs_research)'})
elif form == 'districtisland':
  # ---- district island: the keel's vacuum cells carry the deck, the towers on it (each weighed from its BUILT model by
  # towers/tower_physics.py: dead + EN 1991 imposed load, towers/<id>.physics.json) and a street crowd. Keel = drum of
  # radius Rk from Dt to D over a paraboloid tip: V = pi Rk^2 ((D - Dt) + Dt / 2). Measured as drawn by slices (rays
  # from the axis), 120 slices x 32 bearings. Air: the DECK's height (the tip hangs ~1 km lower in denser air: ignored,
  # so lift is never flattered).
  alt = F.get('altitude_m', 2000); rho_a = isa_rho(alt); sc_ = size[2] / F['bbox_m'][2]; sx_ = size[0] / F['bbox_m'][0]   # radial lengths scale with the plan size, heights with the height
  Rk = F['deck_r'] * F.get('keel_r_share', 0.95) * sx_; D = F['keel_d'] * sc_; Dt = F['tip_d'] * sc_
  V_ = hw_rules.keel_volume(dict(F, keel_d=D, tip_d=Dt), Rk)   # the shared shape rule (tip, tiers, lobes) the build draws
  Vk = 0.0; nz_, na_ = 120, 32
  for i_ in range(nz_):
    z_ = D * (i_ + .5) / nz_; r_ = []
    for k_ in range(na_):
      h_ = ray((0.0, 0.0, z_), (math.cos(2 * math.pi * k_ / na_), math.sin(2 * math.pi * k_ / na_), 0), 4 * Rk + 1)
      r_.append(math.hypot(h_[0].x, h_[0].y) if h_ else 0.0)
    Vk += sum(0.5 * r_[k_] * r_[(k_ + 1) % na_] * math.sin(2 * math.pi / na_) for k_ in range(na_)) * D / nz_
  V_r = V_; V_ = drawn_volume(V_r, 'keel', Vk)
  tw_dir = os.path.join(_HW, 'towers')
  towers_kg = 0.0; tw_ = []
  for t in F.get('towers', []):
    pj = os.path.join(tw_dir, '%s.physics.json' % t['id'])
    try: tp = json.load(open(pj))
    except Exception: issues.append('tower %s: no weighed result (%s): run towers/tower_physics.py on its built model' % (t['id'], pj)); continue
    if tp.get('verdict') != 'PASS': issues.append('tower %s fails its own physics: %s' % (t['id'], '; '.join(tp.get('issues', []))))
    kg_ = tp['dead_kg'] + tp['imposed_kg']; towers_kg += kg_; tw_.append({'id': t['id'], 'kg': kg_})
    fx_, fy_ = tp['size_m'][0], tp['size_m'][1]   # the built tower (balconies included) must sit on the deck, inside the ring street
    rc_ = math.hypot(abs(t['x']) + fx_ / 2, abs(t['y']) + fy_ / 2)
    if rc_ > F['deck_r'] * 0.72: issues.append('tower %s reaches %.1f m from the centre: over the ring street (%.1f m)' % (t['id'], rc_, F['deck_r'] * 0.72))
    if abs(t['w'] - tp['size_m'][0]) > 3.0 or abs(t['d'] - min(tp['size_m'][1], 99)) > 6.0: notes.append('tower %s pad %.0f x %.0f m vs built %.1f x %.1f m' % (t['id'], t['w'], t['d'], fx_, fy_))
    press_ = kg_ * hw_rules.G0 / (t['w'] * t['d']) / 1000
    if press_ > F.get('deck_kpa', 60.0): issues.append('tower %s bears %.0f kN/m2 on its pad > deck %.0f' % (t['id'], press_, F.get('deck_kpa', 60.0)))
  crowd = F.get('crowd_people', 600) * 80.0; cell_share = F.get('cell_share', 0.92)
  lift = hw_rules.vacuum_lift_kg(rho_a, V_, cell_share); margin = lift - lift_mass - towers_kg - crowd
  if margin < 0.05 * (lift_mass + towers_kg + crowd): issues.append('lift %.0f t carries island %.0f t + towers %.0f t + crowd %.0f t with %.0f t spare (< 5%%)' % (lift / 1000, lift_mass / 1000, towers_kg / 1000, crowd / 1000, margin / 1000))
  zd = (F['keel_d'] + F.get('deck_t', 3.0)) * sc_; Rr = F['deck_r'] * sx_
  NP_ = 96; rr_ = (Rr - 0.12) * math.cos(math.pi / NP_); rail_hs = []
  for b_ in (math.pi / NP_, math.pi / 2 + math.pi / NP_, math.pi + math.pi / NP_, -math.pi / 2 - math.pi / NP_):
    hs_ = [ray(((rr_ + e_) * math.cos(b_), (rr_ + e_) * math.sin(b_), zd + 3.0), (0, 0, -1)) for e_ in (-0.08, -0.04, 0.0, 0.04, 0.08)]   # a 16 cm radial window: the plan scale is read off the keel (13 Dec: a wide keel 0.1 % off moved the probe off a 56 mm rail)
    hs_ = [x_ for x_ in hs_ if x_]; h_ = max(hs_, key=lambda x_: x_[0].z) if hs_ else None
    dk_ = ray(((rr_ - 1.0) * math.cos(b_), (rr_ - 1.0) * math.sin(b_), zd + 3.0), (0, 0, -1))   # rail over the deck as built beside it
    rail_hs.append((h_[0].z - (dk_[0].z if dk_ else zd)) if h_ else 0)
  rail_h = min(rail_hs)
  if rail_h < 1.08: issues.append('edge handrail %.2f m above the deck < 1.10 m' % rail_h)
  func.update({'how': 'floats_in_air', 'altitude_m': alt, 'air_density_kg_m3': round(rho_a, 4), 'keel_volume_m3': round(V_), 'keel_volume_reckoned_m3': round(V_r), 'cell_share': cell_share,
               'lift_kg': round(lift), 'island_kg': round(lift_mass), 'island_built_kg': round(mass), 'towers': tw_, 'towers_kg': round(towers_kg), 'crowd_kg': crowd, 'spare_kg': round(margin),
               'edge_rail_m': round(rail_h, 3), 'keel_depth_m': round(D, 1), 'lift_mineral': 'Veyra lift mineral vacuum cells (real_basis needs_research)'})
elif form == 'skydock':
  # ---- dock platform: screen-door clear width, canopy headroom, edge gap to the cabin side, level boarding
  Lp, Wp, zp = F['plat_l'], F['plat_w'], F['plat_z']; ys = -Wp / 2 + 0.35; sc_ = size[0] / F['bbox_m'][0]
  ws_ = []
  for d in [b_ + d_ for b_ in F.get('berths_x', [0.0]) for d_ in F.get('doors_x', [-2.6, 2.6])]:   # every berth's doors
    a = ray((d * sc_, ys * sc_, (zp + 1.0) * sc_), (1, 0, 0), 3.0); b = ray((d * sc_, ys * sc_, (zp + 1.0) * sc_), (-1, 0, 0), 3.0)
    ws_.append(round((a[0].x - b[0].x) if (a and b) else 9.9, 3))
  if min(ws_) < 1.2: issues.append('screen door clear width %.2f m < 1.2 m' % min(ws_))
  head = gaps_up((0.0, 0.3 * sc_, (zp + 0.05) * sc_)); head = (head + 0.05) if head else 99
  if head < 2.3: issues.append('canopy headroom %.2f m < 2.3 m' % head)
  # the edge gap and the step are not typed claims any more (12 Dec review: cabin_edge_gap_m / cabin_floor_z were numbers
  # in the spec that nothing measured): the platform edge and top are measured here, the cabin's floor and widest point
  # at boarding height in the sky-tram's fit, and cross_check.py joins them on the cabin's guided line (spec track_y)
  e_ = ray((0.0, -Wp * sc_, (zp - 0.1) * sc_), (0, 1, 0), 2 * Wp * sc_); t_ = ray((0.0, (-Wp / 2 + 0.15) * sc_, (zp + 1.0) * sc_), (0, 0, -1), 3.0)
  edge_y = round(e_[0].y / sc_, 3) if e_ else None; top_z = round(t_[0].z / sc_, 3) if t_ else None
  if edge_y is None or top_z is None: issues.append('platform edge or top not found by the probes')
  func.update({'how': 'stands', 'door_clear_m': ws_, 'canopy_headroom_m': round(head, 2), 'edge_y_m': edge_y, 'platform_top_z_m': top_z,
               'track_y_m': F.get('track_y'), 'doors_x_m': F.get('doors_x', [-2.6, 2.6]), 'berths_x_m': F.get('berths_x', [0.0])})
elif form == 'hangglider':
  # ---- flex wing: wing loading, stall speed at Highward's height, glide ratio from span and drag
  # span and sail area are MEASURED on the build (12 Dec review: sail_m2 was a typed number the form never drew to):
  # span = tip to tip, sail = what covers the sky seen from straight above (60 x 60 ray grid); the spec numbers must
  # agree within 10 %. Air: Highward's height on a hot day (ISA + 15 C), the worst air a launch from the city meets
  b = size[1]; N_ = 60; nh_ = 0
  for i_ in range(N_):
    for j_ in range(N_):
      if ray(((i_ + .5) / N_ * size[0] - size[0] / 2, (j_ + .5) / N_ * size[1] - size[1] / 2, size[2] + 1.0), (0, 0, -1), size[2] + 2): nh_ += 1
  S = nh_ * size[0] * size[1] / N_ ** 2
  for k_, v_ in (('span_m', b), ('sail_m2', S)):
    if k_ in F and abs(v_ / F[k_] - 1) > 0.10: issues.append('%s built %.2f vs spec %.2f (> 10 %%)' % (k_, v_, F[k_]))
  pilot = F.get('pilot_kg', 80.0); alt = F.get('altitude_m', 2000); dT = F.get('hot_day_dT', 15.0)
  T_ = 288.15 - 0.0065 * alt; rho = isa_rho(alt) * T_ / (T_ + dT)
  W = (mass + pilot) * G0; ws = W / S; CLmax = F.get('cl_max', 1.3); vs = math.sqrt(2 * W / (rho * S * CLmax))
  AR = b * b / S; e = F.get('oswald', 0.75); CD0 = F.get('cd0', 0.035); LD = 0.5 * math.sqrt(math.pi * AR * e / CD0)
  if vs > 11.0: issues.append('stall speed %.2f m/s at %d m on a hot day (ISA+%.0f) > 11 m/s: no safe foot launch or landing' % (vs, alt, dT))
  if LD < 8.0: issues.append('glide ratio %.1f < 8' % LD)
  if mass > 35: issues.append('glider %.1f kg > 35 kg: one person cannot carry it to the edge' % mass)
  func.update({'how': 'glides', 'altitude_m': alt, 'hot_day_dT': dT, 'air_density_kg_m3': round(rho, 4), 'span_m': round(b, 2), 'sail_m2': round(S, 2), 'aspect_ratio': round(AR, 2),
               'wing_loading_N_m2': round(ws, 1), 'stall_ms': round(vs, 2), 'glide_ratio': round(LD, 1), 'glider_kg': round(mass, 1), 'pilot_kg': pilot})
elif form == 'paperglider':
  # ---- paper: mass from area x grammage (one sheet), balance ahead of the wing centre so it glides, not tumbles
  sheet_m2 = 0.210 * 0.297; m_paper = sheet_m2 * F.get('gsm', 80) / 1000.0
  mass = m_paper; issues[:] = [i for i in issues if not i.startswith('mass ')]
  if abs(mass / F['mass_kg'] - 1) > F['tol']['mass']: issues.append('mass %.4f kg vs spec %.4f kg' % (mass, F['mass_kg']))
  vs = [v.co for v in L0.data.vertices]; xs = [v.x for v in vs]; x0_, x1_ = min(xs), max(xs)
  # projected wing area from above and its centroid, by a ray grid; balance point = paper mass centroid (folds stack at the nose)
  N = 60; hits = []; ys = [v.y for v in vs]; y0_, y1_ = min(ys), max(ys)
  for i in range(N):
    for j in range(N):
      p = (x0_ + (x1_ - x0_) * (i + .5) / N, y0_ + (y1_ - y0_) * (j + .5) / N, size[2] + 1.0)
      if ray((p[0] - CX, p[1] - CY, p[2]), (0, 0, -1)): hits.append(p[0])   # ray() takes centred x/y and this grid is corner-based (was offset twice: 3 % of the wing seen)
  A = len(hits) * (x1_ - x0_) * (y1_ - y0_) / N ** 2; xac = sum(hits) / max(1, len(hits))
  # balance from the paper as DRAWN (12 Dec review: the old check put the hidden fold paper at 80 % of the length by
  # rule, so it could never fail). forms.paperglider draws the nose folds as stacked layers; every layer is one
  # solidified sheet (two faces), so drawn paper = face area / 2, and it must account for the sheet (+-15 %)
  vis_a = 0.0; vis_m = 0.0
  for p_ in L0.data.polygons:
    if p_.normal.length < 0.5: continue
    vis_a += p_.area; vis_m += p_.area * p_.center.x
  vis_a /= 2; vis_m /= 2
  if abs(vis_a / sheet_m2 - 1) > 0.15: issues.append('paper drawn %.4f m2 vs the A4 sheet %.4f m2: the folds are not all drawn' % (vis_a, sheet_m2))
  xcg = vis_m / max(1e-9, vis_a)
  load = mass / max(A, 1e-6)
  if not (x0_ < xcg and xcg > xac): issues.append('balance point %.3f behind the wing centre %.3f: it would stall and tumble' % (xcg - x0_, xac - x0_))
  func.update({'how': 'glides', 'paper_m2': round(sheet_m2, 4), 'wing_area_m2': round(A, 4), 'wing_loading_kg_m2': round(load, 3), 'balance_from_tail_m': round(xcg - x0_, 3), 'paper_drawn_m2': round(vis_a, 4),
               'wing_centre_from_tail_m': round(xac - x0_, 3), 'glide_speed_m_s': round(math.sqrt(2 * load * G0 / (isa_rho(0) * 0.6)), 2)})
print('HW_PHYSICS', json.dumps({k: v for k, v in func.items() if k not in ('features',)}), 'issues', issues)
