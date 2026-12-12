# Infrastructure and machines: does it WORK, on Veyra's physics. Plain Python (no Blender), so fit_works.py calls it
# with what it measured on the model, the game server can call it with live loads, and tests run anywhere.
# The laws come from the Veyra engines (agole branch veyra-engines-1128, tools/veyra/engines): physics.py for every
# material's density and stiffness (data/matter.json) and g; structures.py for beams (Euler-Bernoulli bending and
# deflection, Euler buckling). Strengths, friction and human forces the engines do not carry yet are in strength.json
# with their sources.
#   VEYRA=/path/to/tools/veyra python3 function.py   (self test on textbook cases)
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); ST = json.load(open(os.path.join(HERE, 'strength.json')))

def engines():
  for p in [os.environ.get('VEYRA', ''), '/workspace/veyra/tools/veyra', '/tmp/veyra/tools/veyra']:
    if p and os.path.exists(os.path.join(p, 'engines', 'structures.py')):
      if p not in sys.path: sys.path.insert(0, p)
      from engines import structures as S, physics as P
      return S, P, p
  raise RuntimeError('Veyra engines not found: set VEYRA to a checkout of agole veyra-engines-1128 tools/veyra')

def ellipse_I(b, h):
  """second moment of an elliptical (log) section b wide, h deep, about its horizontal axis: pi b h^3 / 64"""
  return math.pi * b * h ** 3 / 64.0

def log_bridge(m, spec):
  """m: span_m (support centre to centre), clear_span_m, beams [{b, h}] at mid-span, mass_beams_kg + mass_deck_kg (the
  load the beams carry), deck {width_m, cover, max_gap_m, top_m}, steps [rise_m]. spec: fit dict (payload_kg, wood)"""
  S, P, _ = engines(); g = P.g0; wood = spec.get('wood', 'pine')
  E = P.prop(wood, 'youngs_modulus'); mor = ST['materials'][wood]['mor_pa']; sf = ST['safety_factor']['natural_round_timber']
  if not m['beams']: return {'how': 'bears', 'beams': 0}, ['no beam found under the deck at mid-span']
  I = sum(ellipse_I(b['b'], b['h']) for b in m['beams']); c = max(b['h'] for b in m['beams']) / 2; L = m['span_m']
  w = (m['mass_beams_kg'] + m['mass_deck_kg']) * g / max(L, 1e-6) * (L / m.get('beam_len_m', L))   # self weight per metre
  P_ = spec['payload_kg'] * g   # the design crowd standing together at mid-span (worst case for a beam)
  M = S.beam_moment(P_, L, 'simple', 'centre') + S.beam_moment(w, L, 'simple', 'uniform')
  sig = S.bending_stress(M, c, I)
  d_person = S.beam_deflection(ST['people']['adult_kg'] * g, L, E, I, 'simple', 'centre')
  d_all = S.beam_deflection(P_, L, E, I, 'simple', 'centre') + S.beam_deflection(w, L, E, I, 'simple', 'uniform')
  cap = (mor / sf) * I / c   # moment the beams carry at the design stress
  extra_kg = max(0.0, (cap - S.beam_moment(w, L, 'simple', 'uniform')) / (L / 4) / g)
  f = {'how': 'bears', 'engine': 'structures.beam_moment/bending_stress/beam_deflection, physics.prop(%s)' % wood,
       'span_m': round(L, 3), 'clear_span_m': round(m['clear_span_m'], 3), 'beams': len(m['beams']), 'I_m4': float('%.4g' % I),
       'design_crowd_kg': spec['payload_kg'], 'stress_mpa': round(sig / 1e6, 2), 'allowable_mpa': round(mor / sf / 1e6, 2),
       'safety_vs_break': round(mor / max(sig, 1), 1), 'sag_one_person_mm': round(d_person * 1000, 2), 'sag_design_mm': round(d_all * 1000, 2),
       'carries_at_mid_kg': round(extra_kg), 'deck': m['deck'], 'steps_m': m['steps']}
  iss = []
  if len(m['beams']) < 2: iss.append('only %d beam under the deck at mid-span' % len(m['beams']))
  if sig > mor / sf: iss.append('beams overstressed: %.1f MPa with %d kg at mid-span (allowable %.1f)' % (sig / 1e6, spec['payload_kg'], mor / sf / 1e6))
  if d_all > L / 150: iss.append('sags %.0f mm under the design crowd (limit span/150 = %.0f mm)' % (d_all * 1000, L / 150 * 1000))
  if m['clear_span_m'] < spec.get('min_clear_m', 2.5): iss.append('clear span %.2f m: it does not bridge anything (need %.1f m)' % (m['clear_span_m'], spec.get('min_clear_m', 2.5)))
  dk = m['deck']
  if dk['width_m'] < 0.45: iss.append('deck %.2f m wide: a person needs 0.45 m' % dk['width_m'])
  if dk['cover'] < 0.78: iss.append('deck covers %.0f%% of the walking strip (need 78%%: round poles leave chinks)' % (dk['cover'] * 100))
  if dk['max_gap_m'] > 0.06: iss.append('a %.2f m gap in the deck: a foot goes through (max 0.06)' % dk['max_gap_m'])
  for r in m['steps']:
    if r > 0.32: iss.append('a %.2f m step onto the deck (max 0.32)' % r)
  return f, iss

def well_windlass(m, spec):
  """m: drum_r, crank_r, journal_r, rotor_kg (drum + crank), bucket_l, bucket_kg, rope_turns, wall_top_m, opening_r_m,
  bucket_r, drum_span_m, drum_d_m"""
  S, P, _ = engines(); g = P.g0; rho_w = P.prop('water', 'density')
  water_kg = m['bucket_l'] / 1000 * rho_w; rope_kg = spec['well_depth_m'] * math.pi * 0.011 ** 2 * ST['materials']['hemp_rope']['density']
  load = (water_kg + m['bucket_kg'] + rope_kg) * g
  mu = ST['friction']['wood_on_wood_dry']['mu']
  T_load = load * m['drum_r']; T_fric = mu * (load + m['rotor_kg'] * g) * m['journal_r']
  Fc = (T_load + T_fric) / m['crank_r']
  rope_m = m['rope_turns'] * 2 * math.pi * m['drum_r']
  E = P.prop('oak', 'youngs_modulus'); I = math.pi * m['drum_d_m'] ** 4 / 64; Lb = m['drum_span_m']
  sig = S.bending_stress(S.beam_moment(load, Lb, 'simple', 'centre'), m['drum_d_m'] / 2, I)
  rope_break = ST['materials']['hemp_rope']['break_n_per_mm2'] * math.pi * 11 ** 2
  turns_up = spec['well_depth_m'] / (2 * math.pi * m['drum_r'])
  f = {'how': 'lifts', 'engine': 'physics.prop(water density, oak E), structures.beam_moment/bending_stress',
       'water_kg': round(water_kg, 1), 'lift_n': round(load, 1), 'crank_force_n': round(Fc, 1), 'mechanical_advantage': round(m['crank_r'] / m['drum_r'], 2),
       'crank_turns_to_raise': round(turns_up, 1), 'rope_on_drum_m': round(rope_m, 1), 'well_depth_m': spec['well_depth_m'],
       'rope_safety': round(rope_break / load, 1), 'drum_stress_mpa': round(sig / 1e6, 2), 'parapet_m': round(m['wall_top_m'], 2), 'opening_r_m': round(m['opening_r_m'], 2)}
  iss = []
  if Fc > ST['people']['crank_force_sustained_n']: iss.append('crank needs %.0f N to raise a full bucket (a person keeps up %d N)' % (Fc, ST['people']['crank_force_sustained_n']))
  if rope_m < spec['well_depth_m']: iss.append('only %.1f m of rope on the drum for a %.1f m well' % (rope_m, spec['well_depth_m']))
  if rope_break / load < ST['safety_factor']['fibre_rope']: iss.append('rope safety %.1f (need %.0f)' % (rope_break / load, ST['safety_factor']['fibre_rope']))
  if not 0.6 <= m['wall_top_m'] <= 1.0: iss.append('well head %.2f m high: people lean over it safely at 0.6-1.0 m' % m['wall_top_m'])
  if m['opening_r_m'] < m['bucket_r'] + 0.12: iss.append('shaft opening %.2f m: the bucket (r %.2f) swings into the wall' % (m['opening_r_m'], m['bucket_r']))
  if m['bucket_l'] < 6: iss.append('bucket holds %.1f L: too small to be worth the turns' % m['bucket_l'])
  return f, iss

def kick_wheel(m, spec):
  """m: I_kgm2 (rotor about its axis, integrated from the built parts), rotor_kg, pivot_r, shaft_r, head_top_m,
  seat_m, foot_reach_m (seat front to flywheel rim, horizontal)"""
  S, P, _ = engines(); g = P.g0
  mu = ST['friction']['stone_pivot_greased']['mu']; W = m['rotor_kg'] * g
  T_f = mu * W * (2.0 / 3.0) * m['pivot_r'] + ST['friction']['wood_on_wood_dry']['mu'] * 20.0 * m['shaft_r']   # pivot (flat end) + top journal (~20 N side load from the hands)
  w_work = 120 * 2 * math.pi / 60; E_work = 0.5 * m['I_kgm2'] * w_work ** 2
  coast = m['I_kgm2'] * w_work / T_f
  kicks = E_work / max(1e-6, ST['people']['kick_work_j'] - T_f * 2 * math.pi * 0.5)   # each kick fights a half turn of friction
  T_hands = ST['people']['throwing_drag_nm']; hold = m['I_kgm2'] * (30 * 2 * math.pi / 60) / (T_hands + T_f)
  f = {'how': 'spins', 'engine': 'physics.g0; rotor inertia integrated from the built parts with engine densities',
       'I_kgm2': round(m['I_kgm2'], 3), 'rotor_kg': round(m['rotor_kg'], 1), 'friction_nm': round(T_f, 3), 'energy_at_120rpm_j': round(E_work),
       'coast_from_120rpm_s': round(coast, 1), 'kicks_to_120rpm': round(kicks, 1), 'seconds_hands_on_before_30rpm_lost': round(hold, 1),
       'head_above_seat_m': round(m['head_top_m'] - m['seat_m'], 3), 'foot_reach_m': round(m['foot_reach_m'], 3)}
  iss = []
  if coast < 20: iss.append('coasts only %.0f s from 120 rpm (a kick wheel runs on ~0.5-1 min)' % coast)
  if not 5 <= kicks <= 40: iss.append('%.0f kicks to reach 120 rpm (a working wheel: 5-40)' % kicks)
  if hold < 2.5: iss.append('loses 30 rpm in %.1f s under the hands: too light to throw on' % hold)
  if not 0.05 <= m['head_top_m'] - m['seat_m'] <= 0.3: iss.append('wheelhead %.2f m above the seat (a seated potter works at 0.05-0.3)' % (m['head_top_m'] - m['seat_m']))
  if not 0.1 <= m['foot_reach_m'] <= 0.5: iss.append('flywheel rim %.2f m from the seat front: the foot cannot kick it (0.1-0.5)' % m['foot_reach_m'])
  return f, iss

def wattle_fence(m, spec):
  """m: height_m, stake_r, stake_sp, solidity (woven share of the panel), gate_clear_m, gate_kg. Wind on the woven
  panel bends each stake at the ground (cantilever, uniform load); the gate must let a person with a load through."""
  S, P, _ = engines(); rho_a = P.air_density(288.15); v = spec.get('design_wind_ms', 25.0)
  q = 0.5 * rho_a * v ** 2; w = q * 1.2 * m['solidity'] * m['stake_sp']   # N per metre of stake height (Cd 1.2 for a porous panel)
  I = math.pi * (2 * m['stake_r']) ** 4 / 64; c = m['stake_r']
  M = S.beam_moment(w, m['height_m'], 'cantilever', 'uniform'); sig = S.bending_stress(M, c, I)
  mor = ST['materials']['pine']['mor_pa']; sf = ST['safety_factor']['natural_round_timber']
  E = P.prop('pine', 'youngs_modulus'); d = S.beam_deflection(w, m['height_m'], E, I, 'cantilever', 'uniform')
  f = {'how': 'stands', 'engine': 'physics.air_density + prop(pine E), structures.beam_moment/bending_stress/beam_deflection (cantilever stakes)',
       'design_wind_ms': v, 'solidity': round(m['solidity'], 2), 'stake_stress_mpa': round(sig / 1e6, 2), 'allowable_mpa': round(mor / sf / 1e6, 2),
       'top_sway_mm': round(d * 1000, 1), 'height_m': round(m['height_m'], 2), 'gate_clear_m': round(m['gate_clear_m'], 2), 'gate_kg': round(m['gate_kg'], 1),
       'note': 'hazel is not in the engines yet: pine strength and stiffness used (green pine is weaker, so conservative)'}
  iss = []
  if sig > mor / sf: iss.append('stakes overstressed in a %d m/s wind: %.1f MPa (allowable %.1f)' % (v, sig / 1e6, mor / sf / 1e6))
  if m['solidity'] < 0.6: iss.append('panel only %.0f%% woven: it does not keep animals in' % (m['solidity'] * 100))
  if not 0.9 <= m['height_m'] <= 1.6: iss.append('fence %.2f m high (a stock fence is 0.9-1.6 m)' % m['height_m'])
  if m['gate_clear_m'] < 0.85: iss.append('gate opening %.2f m: a person with a load needs 0.85 m' % m['gate_clear_m'])
  if m['gate_kg'] > 40: iss.append('gate weighs %.0f kg: too heavy to swing on rawhide hinges' % m['gate_kg'])
  return f, iss

def updraught_kiln(m, spec):
  """m: wall_area_m2 (outer), wall_t_m, chamber_m3, stoke_w_m, flue_r_m. Steady firing at the target temperature:
  heat through the clay wall (Fourier) equals what the outer face sheds by natural convection + radiation (engine
  laws); with the flue's share on top, how much wood per hour (engine heat of combustion of oak) a stoker must feed."""
  S, P, _ = engines(); Ta = 288.15; Ti = P.K(spec.get('firing_c', 950)); k = ST['materials']['fired_clay']['k_w_mk']; A = m['wall_area_m2']; t = m['wall_t_m']
  def net(To):   # conduction in minus loss out (W)
    return P.conduction(k, A, Ti - To, t) - A * P.h_natural(To, Ta, 1.0) * (To - Ta) - P.radiation(To, Ta, A, ST['materials']['fired_clay']['emissivity'])
  lo, hi = Ta + 0.1, Ti
  for _ in range(60):
    mid = (lo + hi) / 2
    if net(mid) > 0: lo = mid
    else: hi = mid
  To = (lo + hi) / 2; q_wall = P.conduction(k, A, Ti - To, t); q_all = q_wall / (1 - ST['kiln']['flue_share'])
  hc = P.prop('oak', 'heat_of_combustion'); wood = q_all / hc * 3600
  f = {'how': 'fires', 'engine': 'physics.conduction/h_natural/radiation, physics.prop(oak heat_of_combustion)', 'firing_c': spec.get('firing_c', 950),
       'outer_wall_c': round(P.C(To)), 'wall_loss_kw': round(q_wall / 1000, 1), 'total_kw': round(q_all / 1000, 1), 'wood_kg_per_h': round(wood, 1),
       'chamber_l': round(m['chamber_m3'] * 1000), 'stoke_w_m': round(m['stoke_w_m'], 2), 'flue_r_m': round(m['flue_r_m'], 2)}
  iss = []
  if wood > ST['kiln']['stoker_kg_per_h']: iss.append('needs %.0f kg of wood an hour at %d C: more than a stoker keeps up (%d)' % (wood, spec.get('firing_c', 950), ST['kiln']['stoker_kg_per_h']))
  if P.C(To) > 300: iss.append('outer wall %d C: too thin, it would crack and burn the stoker' % P.C(To))
  if m['chamber_m3'] < 0.15: iss.append('chamber %.0f L: holds too few pots to be worth a firing' % (m['chamber_m3'] * 1000))
  if not 0.2 <= m['stoke_w_m'] <= 0.5: iss.append('stoke hole %.2f m wide (split logs need 0.2-0.5)' % m['stoke_w_m'])
  if m['flue_r_m'] < 0.06: iss.append('flue r %.2f m: it would not draw' % m['flue_r_m'])
  return f, iss

def forge_bellows(m, spec):
  """m: board_l, board_w, open_deg (the hinged bellows), hearth_top_m, anvil_reach_m. Air per stroke = the wedge the
  top board sweeps; the engine's combustion of charcoal turns air into charcoal burned and heat; the hand force is the
  blast pressure on the board taken at the handle."""
  S, P, _ = engines(); import importlib; C = importlib.import_module('engines.chemistry')
  th = math.radians(m['open_deg']); v_stroke = 0.5 * m['board_l'] ** 2 * m['board_w'] * math.sin(th) * 0.85   # leather pleats take ~15%
  spm = spec.get('strokes_per_min', 40); rho = P.air_density(288.15)
  air_kg_h = v_stroke * spm * 60 * rho; burn = C.combustion('charcoal', 1.0); coal_kg_h = air_kg_h / burn['air_kg']; kw = coal_kg_h * burn['heat_J'] / 3600 / 1000
  p_blast = spec.get('blast_pa', 1000.0); F_hand = p_blast * m['board_l'] * m['board_w'] / 2
  f = {'how': 'blows', 'engine': 'chemistry.combustion(charcoal), physics.air_density', 'stroke_l': round(v_stroke * 1000, 1), 'strokes_per_min': spm,
       'air_kg_per_h': round(air_kg_h, 1), 'charcoal_kg_per_h': round(coal_kg_h, 2), 'heat_kw': round(kw, 1), 'flame_c': round(P.C(burn['flame_K'])),
       'hand_force_n': round(F_hand), 'hearth_top_m': round(m['hearth_top_m'], 2)}
  iss = []
  if coal_kg_h < 1.5: iss.append('bellows feed air for only %.1f kg charcoal/h (a working hearth burns 1.5+)' % coal_kg_h)
  if F_hand > 150: iss.append('pumping needs %.0f N: too hard to keep up (150)' % F_hand)
  if not 0.5 <= m['hearth_top_m'] <= 0.95: iss.append('hearth top %.2f m: a smith works at 0.5-0.95 m' % m['hearth_top_m'])
  if P.C(burn['flame_K']) < 1000: iss.append('charcoal flame %d C cannot bring bronze to working heat' % P.C(burn['flame_K']))
  return f, iss

def treadwheel_crane(m, spec):
  """m: wheel_r, drum_r, journal_r, axle_r, rotor_kg (wheel + axle + drum, integrated from the built parts), load_kg,
  crane_kg, com_x, front_x (base edge the crane would tip over), hook_x, mast_b, mast_h, jib_b, jib_arm (tip beyond the
  strut), drum_len, rope_d. Walkers stand ~25 deg up the wheel's rising side (the torque is their weight at R sin 25);
  the axle's friction takes back torque on the journals; the engines give oak's E, g, and the beam/strut formulas."""
  S, P, _ = engines(); g = P.g0; mu = ST['friction']['wood_on_wood_dry']['mu']; man = ST['people']['adult_kg']
  n = spec.get('walkers', 2); th = math.radians(25.0)
  T_walk = n * man * g * m['wheel_r'] * math.sin(th)
  T_fric0 = mu * (m['rotor_kg'] + n * man) * g * m['journal_r']
  cap_kg = (T_walk - T_fric0) / (g * (m['drum_r'] + mu * m['journal_r']))
  L = m['load_kg'] * g
  rope_break = ST['materials']['hemp_rope']['break_n_per_mm2'] * math.pi * (m['rope_d'] * 1000 / 2) ** 2
  E = P.prop('oak', 'youngs_modulus'); mor = ST['materials']['oak']['mor_pa'] / ST['safety_factor']['sawn_or_hewn_timber']
  Ij = S.rect_I(m['jib_b'], m['jib_b']); sig_j = S.bending_stress(S.beam_moment(L, m['jib_arm'], 'cantilever', 'end'), m['jib_b'] / 2, Ij)
  Im = S.rect_I(m['mast_b'], m['mast_b']); N_mast = 2 * L; P_cr = S.euler_buckling(E, Im, m['mast_h'], 1.0)
  M_r = (m['crane_kg'] + n * man) * g * (m['front_x'] - m['com_x']); M_o = L * (m['hook_x'] - m['front_x'])
  v_rope = 0.6 * m['drum_r'] / m['wheel_r']   # walking 0.6 m/s on the treads
  turns = spec['lift_m'] / (2 * math.pi * m['drum_r']); wind_len = turns * m['rope_d'] * 1.1
  head = m['wheel_r'] - 0.08 - m['axle_r']
  import importlib; Mc = importlib.import_module('engines.machines')
  tw_ = Mc.treadwheel_lift(n, m['wheel_r'], m['drum_r'], g=g)   # the machines engine's own walked-wheel rule, as a second opinion
  P_in = n * 85.0; P_out = L * v_rope * 0.5   # walkers' sustained power vs lifting the load at the walking pace (rope speed / 2: they slow under load)
  f = {'how': 'lifts', 'engine': 'physics.prop(oak E), g0, structures.beam_moment/bending_stress/rect_I/euler_buckling, machines.treadwheel_lift/check_no_free_work',
       'walkers': n, 'walk_torque_nm': round(T_walk), 'capacity_kg': round(cap_kg), 'load_kg': round(m['load_kg']),
       'rope_safety': round(rope_break / max(L, 1), 1), 'jib_stress_mpa': round(sig_j / 1e6, 2), 'jib_allow_mpa': round(mor / 1e6, 2),
       'mast_buckling_safety': round(P_cr / max(N_mast, 1), 1), 'tip_safety': round(M_r / max(M_o, 1), 2),
       'lift_speed_m_s': round(v_rope, 3), 'lift_time_s': round(spec['lift_m'] / v_rope), 'drum_turns': round(turns, 1), 'headroom_m': round(head, 2), 'engine_hold_kg': round(tw_['max_load_kg']), 'engine_lift_speed_m_s': round(tw_['lift_speed_ms_at_half'], 3)}
  iss = []
  if cap_kg < m['load_kg']: iss.append('%d walkers raise only %.0f kg; the block is %.0f kg' % (n, cap_kg, m['load_kg']))
  if rope_break / L < ST['safety_factor']['fibre_rope']: iss.append('rope safety %.1f (need %.0f)' % (rope_break / L, ST['safety_factor']['fibre_rope']))
  if sig_j > mor: iss.append('jib stress %.1f MPa over %.1f allowed' % (sig_j / 1e6, mor / 1e6))
  if P_cr < 3 * N_mast: iss.append('mast buckles at %.0f kN under %.0f kN (need x3)' % (P_cr / 1e3, N_mast / 1e3))
  if M_r < 1.5 * M_o: iss.append('tips over: restoring %.0f kN m vs %.0f kN m from the load (need x1.5)' % (M_r / 1e3, M_o / 1e3))
  if wind_len > m['drum_len']: iss.append('the drum is %.2f m long; %.1f turns of rope need %.2f m' % (m['drum_len'], turns, wind_len))
  if tw_['max_load_kg'] < m['load_kg']: iss.append('machines engine: %d walkers hold only %.0f kg' % (n, tw_['max_load_kg']))
  if not Mc.check_no_free_work(P_in, P_out): iss.append('lifting at %.3f m/s needs more than the walkers give' % (v_rope * 0.5))
  if head < 1.85: iss.append('only %.2f m from the bottom tread to the axle: walkers hit their heads' % head)
  if not 0.02 <= v_rope <= 0.3: iss.append('the load rises at %.3f m/s' % v_rope)
  return f, iss

def water_mill(m, spec):
  """m: wheel_r, wheel_w, bucket_depth, buckets, axle_r, gear_r, cogs, lantern_r, staves, stone_r, head_m, engage_m,
  rotor_kg. The machines engine gives the water's power for an overshot wheel and the gear train; the stones'
  output is the shaft power over the energy that grinding takes; the first law is checked."""
  S, P, _ = engines(); import importlib; Mc = importlib.import_module('engines.machines'); g = P.g0
  Q = spec['flow_m3_s']; H = m['head_m']; wp = Mc.water_power(Q, H, 'overshot', g=g)
  rpm_w = ST['milling']['rim_speed_m_s'] / (2 * math.pi * m['wheel_r']) * 60
  gt = Mc.gear_train([(m['cogs'], m['staves'])]); rpm_s = rpm_w * gt['speed_ratio']; P_st = wp['shaft_W'] * gt['efficiency']
  bk_v = m['bucket_depth'] * m['wheel_w'] * 2 * math.pi * (m['wheel_r'] - m['bucket_depth'] / 2) / m['buckets'] * 0.7   # leaning boards hold ~70% of the cell
  fill = Q / (m['buckets'] * rpm_w / 60) / bk_v
  meal = P_st / ST['milling']['grind_wh_per_kg']   # kg/h
  T = wp['shaft_W'] / (rpm_w * 2 * math.pi / 60); tau = 16 * T / (math.pi * (2 * m['axle_r']) ** 3); tau_ok = ST['materials']['oak']['shear_pa'] / ST['safety_factor']['sawn_or_hewn_timber']
  p_cog = 2 * math.pi * m['gear_r'] / m['cogs']; p_st = 2 * math.pi * m['lantern_r'] / m['staves']
  water_in = 1000 * g * Q * H; edge = 2 * math.pi * m['stone_r'] * rpm_s / 60
  f = {'how': 'grinds', 'engine': 'machines.water_power(overshot), machines.gear_train, machines.check_no_free_work, physics.g0',
       'flow_m3_s': Q, 'head_m': round(H, 2), 'water_power_w': round(water_in), 'wheel_shaft_w': round(wp['shaft_W']), 'wheel_rpm': round(rpm_w, 1),
       'gear_ratio': round(gt['speed_ratio'], 2), 'stone_rpm': round(rpm_s, 1), 'stone_edge_m_s': round(edge, 2), 'power_at_stones_w': round(P_st),
       'meal_kg_per_h': round(meal, 1), 'bucket_fill': round(fill, 2), 'axle_torque_nm': round(T), 'axle_shear_mpa': round(tau / 1e6, 2),
       'cog_pitch_m': round(p_cog, 3), 'stave_pitch_m': round(p_st, 3), 'engage_m': round(m['engage_m'], 3)}
  iss = []
  if not Mc.check_no_free_work(water_in, P_st): iss.append('the stones would get more power than the water gives')
  if fill > ST['milling']['bucket_fill_max']: iss.append('buckets %.0f%% full: they spill before the bottom' % (fill * 100))
  if meal < spec.get('meal_min_kg_h', 15): iss.append('only %.0f kg of meal an hour' % meal)
  if not 25 <= rpm_s <= 150: iss.append('stones turn at %.0f rpm (25-150 grinds)' % rpm_s)
  if abs(p_cog / p_st - 1) > 0.1: iss.append('cog pitch %.3f m vs stave pitch %.3f m: the gears do not mesh' % (p_cog, p_st))
  if not 0.02 <= m['engage_m'] <= 0.07: iss.append('cogs reach %.3f m past the staves (0.02-0.07 meshes)' % m['engage_m'])
  if tau > tau_ok: iss.append('axle shear %.2f MPa over %.2f' % (tau / 1e6, tau_ok / 1e6))
  return f, iss

def timber_jetty(m, spec):
  """m: deck_l, deck_w, bent_sp, pile_r, pile_free_m, stringers, stringer_b/h, plank_w/t, headstock_span, bollard_r,
  bollard_h (above the deck), deck_above_water, cover, max_gap. Crowd and point loads from the design codes;
  each member checked with the structures engine on oak's E from the matter data."""
  S, P, _ = engines(); g = P.g0; LD = ST['loads']; rho = P.prop('oak', 'density'); E = P.prop('oak', 'youngs_modulus')
  mor = ST['materials']['oak']['mor_pa'] / ST['safety_factor']['sawn_or_hewn_timber']
  bt = (m['deck_w'] - 0.4) / (m['stringers'] - 1); dead = (m['plank_t'] * rho + 0.14 * 0.14 * rho * 2 / m['deck_w']) * g
  w = (LD['crowd_pa'] + dead) * bt + m['stringer_b'] * m['stringer_h'] * rho * g
  Is = S.rect_I(m['stringer_b'], m['stringer_h']); sig_s = S.bending_stress(S.beam_moment(w, m['bent_sp'], 'simple', 'uniform'), m['stringer_h'] / 2, Is)
  sag = S.beam_deflection(w, m['bent_sp'], E, Is, 'simple', 'uniform')
  Ip = S.rect_I(m['plank_w'], m['plank_t']); sig_p = S.bending_stress(S.beam_moment(LD['foot_point_n'], bt, 'simple', 'centre'), m['plank_t'] / 2, Ip)
  bent = (LD['crowd_pa'] + dead) * m['deck_w'] * m['bent_sp'] + m['stringers'] * m['stringer_b'] * m['stringer_h'] * m['bent_sp'] * rho * g
  Ih = S.rect_I(0.24, 0.24); sig_h = S.bending_stress(S.beam_moment(bent / m['headstock_span'], m['headstock_span'], 'simple', 'uniform'), 0.12, Ih)
  N = bent / 2; Ipile = math.pi * m['pile_r'] ** 4 / 4; Pcr = S.euler_buckling(E, Ipile, m['pile_free_m'], 2.0)
  Ib = math.pi * m['bollard_r'] ** 4 / 4; sig_b = S.bending_stress(LD['bollard_pull_n'] * m['bollard_h'], m['bollard_r'], Ib)
  clear = m['deck_above_water'] - spec.get('tide_m', 0.8)
  f = {'how': 'carries', 'engine': 'structures.beam_moment/beam_deflection/bending_stress/rect_I/euler_buckling, physics.prop(oak)',
       'crowd_kpa': LD['crowd_pa'] / 1000, 'stringer_stress_mpa': round(sig_s / 1e6, 2), 'stringer_sag_mm': round(sag * 1000, 1), 'plank_stress_mpa': round(sig_p / 1e6, 2),
       'headstock_stress_mpa': round(sig_h / 1e6, 2), 'allow_mpa': round(mor / 1e6, 1), 'pile_load_kn': round(N / 1e3, 1), 'pile_buckling_safety': round(Pcr / N, 1),
       'bollard_stress_mpa': round(sig_b / 1e6, 2), 'deck_clear_high_water_m': round(clear, 2), 'cover': m['cover'], 'max_gap_m': m['max_gap'], 'waterline_m': round(m['waterline_m'], 3)}
  iss = []
  for nm, sg in (('stringers', sig_s), ('planks', sig_p), ('headstocks', sig_h), ('bollards', sig_b)):
    if sg > mor: iss.append('%s stressed %.1f MPa over %.1f' % (nm, sg / 1e6, mor / 1e6))
  if sag > m['bent_sp'] / 300: iss.append('stringers sag %.0f mm (limit span/300)' % (sag * 1000))
  if Pcr < 3 * N: iss.append('piles buckle at %.0f kN under %.0f kN (need x3)' % (Pcr / 1e3, N / 1e3))
  if clear < 0.4: iss.append('deck only %.2f m over high water' % clear)
  if m['cover'] < 0.85 or m['max_gap'] > 0.03: iss.append('deck cover %.2f, gap %.3f m (need 0.85+ and <= 0.03 for heels and hooves)' % (m['cover'], m['max_gap']))
  return f, iss

def power_pole(m, spec):
  """m: pole_h, r_base, attach_z, phase_gap_m, wire_d, conductors. The line: spec span, tension, voltage, power,
  length. The circuits engine gives the wire's resistance, heat and the line loss; the structures engine the pole's
  bending at the ground under wind on it and its wires; sag is the parabola w S^2 / 8 T."""
  S, P, _ = engines(); import importlib; Ci = importlib.import_module('engines.circuits'); g = P.g0; EL = ST['electric']
  A = math.pi * m['wire_d'] ** 2 / 4; w = P.prop('copper', 'density') * A * g; Sp = spec['span_m']; T = spec['wire_tension_n']
  sag = w * Sp ** 2 / (8 * T); low = m['attach_z'] - sag
  rho_air = P.air_density(288.15); q = 0.5 * rho_air * EL['wind_m_s'] ** 2
  F_wires = m['conductors'] * q * 1.2 * m['wire_d'] * Sp; F_pole = q * 1.0 * (m['r_base'] * 2 * 0.85) * m['pole_h']
  M = F_wires * m['attach_z'] + F_pole * m['pole_h'] / 2; sig = M * m['r_base'] / (math.pi * m['r_base'] ** 4 / 4)
  allow = ST['materials']['pine']['mor_pa'] / ST['safety_factor']['natural_round_timber']
  V = spec['volts']; Pw = spec['power_w']; I = Pw / V
  wr = Ci.wire('copper', 2 * spec['line_m'], m['wire_d'], I); ll = Ci.line_loss(Pw, V, wr['R_ohm'])
  need_gap = 0.1 + EL['phase_gap_m_per_kv'] * V / 1000
  f = {'how': 'carries power', 'engine': 'circuits.wire/line_loss, structures (bending), physics.prop(copper), air_density',
       'span_m': Sp, 'sag_m': round(sag, 2), 'lowest_wire_m': round(low, 2), 'wind_moment_knm': round(M / 1e3, 1), 'pole_stress_mpa': round(sig / 1e6, 2), 'allow_mpa': round(allow / 1e6, 1),
       'volts': V, 'current_a': round(I, 1), 'line_r_ohm': round(wr['R_ohm'], 2), 'loss_share': round(ll['loss_share'], 3), 'heat_w_per_m': round(wr['heat_W_per_m'], 2),
       'phase_gap_m': round(m['phase_gap_m'], 2), 'phase_gap_need_m': round(need_gap, 2)}
  iss = []
  if low < EL['clearance_road_m']: iss.append('wires sag to %.1f m at mid-span (road clearance %.1f)' % (low, EL['clearance_road_m']))
  if sig > allow: iss.append('pole stressed %.1f MPa in a %d m/s wind (allow %.1f)' % (sig / 1e6, EL['wind_m_s'], allow / 1e6))
  if ll['loss_share'] > EL['loss_share_max']: iss.append('line loses %.0f%% of the power' % (ll['loss_share'] * 100))
  if wr['heat_W_per_m'] > EL['heat_w_per_m_max']: iss.append('conductors heat %.1f W/m' % wr['heat_W_per_m'])
  if m['phase_gap_m'] < need_gap: iss.append('phases %.2f m apart; %.0f V needs %.2f m' % (m['phase_gap_m'], V, need_gap))
  return f, iss

def rail_track(m, spec):
  """m: I_rail (m4, integrated from the built section), c_head (m: neutral axis to head top), gauge_m, sleeper_sp,
  sleeper_l, sleeper_w. Rail on an elastic foundation (Hetenyi 1946): beta = (u / 4 E I)^(1/4), M = Q / (4 beta),
  y = Q beta / (2 u); a rail seat takes ~ Q beta sp / 2 and spreads over the sleeper's outer thirds."""
  S, P, _ = engines(); g = P.g0; TR = ST['track']; E = P.prop('steel', 'youngs_modulus')
  Q = spec['axle_t'] * 1000 * g / 2 * TR['dynamic_factor']; u = TR['modulus_pa']
  beta = (u / (4 * E * m['I_rail'])) ** 0.25; M = Q / (4 * beta); y = Q * beta / (2 * u)
  sig = S.bending_stress(M, m['c_head'], m['I_rail']); allow = TR['rail_yield_pa'] / TR['rail_sf']
  seat = Q * beta * m['sleeper_sp'] / 2; p_ = seat / (m['sleeper_w'] * m['sleeper_l'] / 3)
  f = {'how': 'carries trains', 'engine': 'physics.prop(steel E), structures.bending_stress, beam on elastic foundation',
       'wheel_load_kn': round(Q / 1e3, 1), 'rail_I_cm4': round(m['I_rail'] * 1e8), 'rail_stress_mpa': round(sig / 1e6), 'allow_mpa': round(allow / 1e6),
       'deflection_mm': round(y * 1000, 2), 'seat_load_kn': round(seat / 1e3, 1), 'ballast_pressure_kpa': round(p_ / 1e3), 'gauge_m': round(m['gauge_m'], 4)}
  iss = []
  if sig > allow: iss.append('rail stressed %.0f MPa under a %.0f t axle (allow %.0f)' % (sig / 1e6, spec['axle_t'], allow / 1e6))
  if y > TR['deflect_max_m']: iss.append('rail deflects %.1f mm' % (y * 1000))
  if p_ > TR['ballast_pressure_max_pa']: iss.append('ballast under the sleepers at %.0f kPa' % (p_ / 1e3))
  if abs(m['gauge_m'] - spec['gauge']) > 0.006: iss.append('gauge %.4f m vs %.4f' % (m['gauge_m'], spec['gauge']))
  return f, iss

def warp_loom(m, spec):
  """m: weight_kg (each, from its built volume), weights, threads_per_weight, weight_bottom_m, beam_r, frame_w,
  com_y, foot_y0/foot_y1 (the frame's footprint front/back). Tension per thread from the weights; the beam carries
  them all; the frame must not tip forward under the hanging weights."""
  S, P, _ = engines(); g = P.g0; LM = ST['loom']
  t_g = m['weight_kg'] * 1000 / m['threads_per_weight']; W = m['weight_kg'] * m['weights'] * g
  E = P.prop('oak', 'youngs_modulus'); I = math.pi * m['beam_r'] ** 4 / 4
  sig = S.bending_stress(S.beam_moment(W / m['frame_w'], m['frame_w'], 'simple', 'uniform'), m['beam_r'], I)
  sag = S.beam_deflection(W / m['frame_w'], m['frame_w'], E, I, 'simple', 'uniform')
  roll_n = W * m['beam_r'] / 0.3   # turning the beam by its lever peg against the weights
  f = {'how': 'weaves', 'engine': 'structures.beam_moment/bending_stress/beam_deflection, physics.prop(oak), g0',
       'weights': m['weights'], 'weight_kg': round(m['weight_kg'], 2), 'tension_g_per_thread': round(t_g, 1), 'beam_stress_mpa': round(sig / 1e6, 2), 'beam_sag_mm': round(sag * 1000, 2),
       'roll_force_n': round(roll_n, 1), 'weights_clear_m': round(m['weight_bottom_m'], 2), 'com_y': round(m['com_y'], 2), 'foot': [round(m['foot_y0'], 2), round(m['foot_y1'], 2)]}
  iss = []
  lo, hi = LM['thread_tension_g']
  if not lo <= t_g <= hi: iss.append('%.0f g per warp thread (looms work at %d-%d g)' % (t_g, lo, hi))
  if m['weight_bottom_m'] < LM['weight_clear_m']: iss.append('weights hang %.2f m off the floor' % m['weight_bottom_m'])
  if sig > ST['materials']['oak']['mor_pa'] / ST['safety_factor']['natural_round_timber']: iss.append('cloth beam overstressed')
  if not m['foot_y0'] < m['com_y'] < m['foot_y1']: iss.append('frame tips: its weight centre is outside its feet')
  if roll_n > ST['people']['crank_force_sustained_n']: iss.append('rolling the cloth needs %.0f N' % roll_n)
  return f, iss

def steam_engine(m, spec):
  """m: cyl_r (bore radius), stroke, rpm, I_fly (flywheel rotor, integrated from the built parts), boiler_r,
  shell_t. Indicated power from the mean effective pressure of expansion with cut-off; the machines engine's steam
  cycle bound and its real low-pressure steam reach give the efficiency and so the coal; the first law checked."""
  S, P, _ = engines(); import importlib; Mc = importlib.import_module('engines.machines'); ST_ = ST['steam']
  p1 = (spec['boiler_bar_g'] + 1.013) * 1e5; c = spec['cutoff']; pb = 1.1e5
  pm = p1 * c * (1 + math.log(1 / c)) - pb
  A = math.pi * m['cyl_r'] ** 2; ind = pm * A * m['stroke'] * 2 * m['rpm'] / 60
  shaft = ind * ST_['mech_eff']
  ideal = Mc.steam_cycle_ideal(spec['boiler_bar_g'] + 1.013, condenser_C=100.0)
  eff = ideal * Mc.REACH['low_pressure_steam']; coal = Mc.fuel_for(shaft * 3600, 'coal', eff)
  heat = coal * Mc.LHV_MJ_KG['coal'] * 1e6 / 3600; grate = math.pi * (m['boiler_r'] * 0.8) ** 2 * ST_['grate_kg_m2_h']
  w = m['rpm'] * 2 * math.pi / 60; dE = ST_['fluct_k'] * shaft / ST_['mech_eff'] * 60 / m['rpm']; Cs = dE / (m['I_fly'] * w * w)
  hoop = (p1 - 1.013e5) * m['boiler_r'] / m['shell_t']; vp = 2 * m['stroke'] * m['rpm'] / 60
  f = {'how': 'turns', 'engine': 'machines.steam_cycle_ideal/REACH/fuel_for/check_no_free_work, physics.water_tsat',
       'boiler_bar_g': spec['boiler_bar_g'], 'cutoff': c, 'mean_eff_pressure_bar': round(pm / 1e5, 2), 'indicated_kw': round(ind / 1e3, 1), 'shaft_kw': round(shaft / 1e3, 1),
       'cycle_ideal': round(ideal, 3), 'efficiency': round(eff, 4), 'coal_kg_per_h': round(coal, 1), 'grate_kg_per_h': round(grate, 1),
       'speed_fluctuation': round(Cs, 4), 'boiler_hoop_mpa': round(hoop / 1e6, 1), 'piston_speed_m_s': round(vp, 2)}
  iss = []
  if not Mc.check_no_free_work(heat, shaft): iss.append('the shaft would give more than the coal does')
  if coal > grate: iss.append('needs %.0f kg coal/h; the grate burns %.0f' % (coal, grate))
  if Cs > ST_['speed_fluct_max']: iss.append('speed swings %.1f%% each turn: flywheel too light' % (Cs * 100))
  if hoop > ST_['boiler_allow_pa']: iss.append('boiler shell at %.0f MPa (allow %.0f)' % (hoop / 1e6, ST_['boiler_allow_pa'] / 1e6))
  if vp > ST_['piston_speed_max']: iss.append('piston speed %.1f m/s' % vp)
  if shaft < spec.get('shaft_min_w', 3000): iss.append('only %.1f kW at the shaft' % (shaft / 1e3))
  return f, iss

def dry_stone_wall(m, spec):
  """m: height_m, base_w, top_w, mass_per_m_kg, treads [{z, proj}], tread_b, tread_h, coping_top_m. The wall stands by
  its own weight: overturning by wind on its face plus a line load leaning at the top against its weight's moment
  about the toe; sliding against base friction; bearing on the soil; each stile tread a stone cantilever under a
  person stepping (dynamic x1.5)."""
  S, P, _ = engines(); g = P.g0; Wd = ST['walls']; H = m['height_m']; b0 = m['base_w']
  W = m['mass_per_m_kg'] * g; v = spec.get('design_wind_ms', 30.0); q = 0.5 * P.air_density(288.15) * v ** 2
  Fw = q * 1.2 * H; Fl = Wd['lean_n_per_m']; Mo = Fw * H / 2 + Fl * H; Mr = W * b0 / 2
  slide = (Fw + Fl) / max(W * Wd['mu_stone_on_soil'], 1e-9); bearing = W / max(b0, 1e-6)
  person = ST['people'].get('adult_kg', 80) * g * 1.5
  tr = m['treads']; Mt = max((S.beam_moment(person, max(t['proj'], 1e-3), 'cantilever', 'end') for t in tr), default=0.0)
  It = m['tread_b'] * m['tread_h'] ** 3 / 12; sig_t = S.bending_stress(Mt, m['tread_h'] / 2, It) if tr else 0.0
  allow_t = ST['materials']['granite']['mor_pa'] / ST['safety_factor']['stone_compression']
  zs = [0.0] + sorted(t['z'] for t in tr); rises = [round(b - a, 3) for a, b in zip(zs, zs[1:])]; over = m['coping_top_m'] - (zs[-1] if tr else 0.0)
  batter = (b0 - m['top_w']) / 2 / max(H, 1e-6)
  f = {'how': 'stands', 'engine': 'physics.g0/air_density, structures.beam_moment/bending_stress (stile treads)',
       'height_m': round(H, 2), 'base_w_m': round(b0, 2), 'top_w_m': round(m['top_w'], 2), 'batter_per_face': '1:%.1f' % (1 / max(batter, 1e-6)),
       'kg_per_m': round(m['mass_per_m_kg']), 'overturn_sf': round(Mr / max(Mo, 1e-9), 2), 'slide_use': round(slide, 2), 'bearing_kpa': round(bearing / 1000, 1),
       'design_wind_ms': v, 'lean_n_per_m': Fl, 'tread_stress_mpa': round(sig_t / 1e6, 2), 'tread_allow_mpa': round(allow_t / 1e6, 2),
       'stile_rises_m': rises, 'step_over_m': round(over, 2), 'tread_proj_m': [round(t['proj'], 2) for t in tr]}
  iss = []
  if Mr / max(Mo, 1e-9) < Wd['overturn_sf']: iss.append('overturns: safety %.2f against wind %d m/s + %d N/m lean (need %.1f)' % (Mr / Mo, v, Fl, Wd['overturn_sf']))
  if slide > 1 / 1.5: iss.append('slides on its base (uses %.0f%% of friction, limit 67%%)' % (slide * 100))
  if bearing > Wd['soil_bearing_pa']: iss.append('presses %.0f kPa on the soil (allowable %.0f)' % (bearing / 1000, Wd['soil_bearing_pa'] / 1000))
  if not 0.08 <= batter <= 0.25: iss.append('batter 1:%.1f per face (dry walls lean in 1:4 to 1:12)' % (1 / max(batter, 1e-6)))
  if not 1.0 <= H <= 1.7: iss.append('wall %.2f m high (a stock wall is 1.0-1.7 m)' % H)
  if not tr: iss.append('no stile treads found: nobody can cross')
  if sig_t > allow_t: iss.append('a stile tread cracks under a person: %.1f MPa (allow %.1f)' % (sig_t / 1e6, allow_t / 1e6))
  for r in rises:
    if r > Wd['step_rise_max_m']: iss.append('a %.2f m stile rise (max %.2f)' % (r, Wd['step_rise_max_m']))
  if over > Wd['step_over_max_m']: iss.append('a %.2f m step from the top tread over the coping (max %.2f)' % (over, Wd['step_over_max_m']))
  for t in tr:
    if t['proj'] < Wd['tread_min_m']: iss.append('a tread sticks out only %.2f m (a foot needs %.2f)' % (t['proj'], Wd['tread_min_m']))
  return f, iss


def sett_road(m, spec):
  """m: crown_z, channel_z, half_w, kerb_top, footway_near, footway_far, footway_w, max_gap_m, max_step_m, sett_d, base_t.
  Drains: the crown sheds water to the channels and the footways fall to the kerb. Carries: an iron-tyred cart's wheel
  (impact x1.5) on one sett against the stone's crushing strength, spread at 45 deg through sett + base onto the soil.
  Rolls: the pull a horse needs on these setts against an earth road (rolling resistance x weight, physics.g0)."""
  S, P, _ = engines(); g = P.g0; R = ST['roads']; W = ST['walls']
  cf = (m['crown_z'] - m['channel_z']) / max(m['half_w'], 1e-6); upst = m['kerb_top'] - m['channel_z']; ffall = (m['footway_far'] - m['footway_near']) / max(m['footway_w'], 1e-6)
  Pw = R['cart_kg'] / 2 * g * R['impact']; a_, b_ = R['tyre_contact_m']; p_sett = Pw / (a_ * b_)
  d = m['sett_d'] + m['base_t']; p_soil = Pw / ((a_ + 2 * d) * (b_ + 2 * d))
  allow_c = ST['materials']['granite']['compressive_pa'] / ST['safety_factor']['stone_compression']
  pull_setts = R['crr_iron_on_setts'] * R['cart_kg'] * g; pull_earth = R['crr_iron_on_earth'] * R['cart_kg'] * g
  f = {'how': 'carries', 'engine': 'physics.g0; stone/soil strengths and rolling resistance from strength.json',
       'crossfall': '1:%.0f' % (1 / max(cf, 1e-6)), 'kerb_upstand_m': round(upst, 3), 'footway_fall': '1:%.0f' % (1 / max(ffall, 1e-6)) if ffall > 0 else 'flat/backfall',
       'max_joint_gap_m': round(m['max_gap_m'], 3), 'max_lip_m': round(m['max_step_m'], 3), 'wheel_on_sett_mpa': round(p_sett / 1e6, 1), 'sett_allow_mpa': round(allow_c / 1e6, 1),
       'soil_kpa': round(p_soil / 1000, 1), 'soil_allow_kpa': round(W['soil_bearing_pa'] / 1000), 'cart_kg': R['cart_kg'],
       'pull_on_setts_n': round(pull_setts), 'pull_on_earth_n': round(pull_earth), 'horses_on_setts': round(pull_setts / R['horse_pull_n'], 2), 'horses_on_earth': round(pull_earth / R['horse_pull_n'], 2)}
  iss = []
  if not R['crossfall_min'] <= cf <= R['crossfall_max']: iss.append('crossfall 1:%.0f (a sett road sheds water at 1:20 to 1:50)' % (1 / max(cf, 1e-6)))
  if not R['kerb_up_min'] <= upst <= R['kerb_up_max']: iss.append('kerb upstand %.3f m (keeps wheels out at 0.075-0.15 m)' % upst)
  if ffall <= 0.005: iss.append('footway does not fall to the kerb (water stands on it)')
  if m['max_gap_m'] > R['gap_max_m']: iss.append('a %.3f m gap in the setts: a heel or hoof catches (max %.3f)' % (m['max_gap_m'], R['gap_max_m']))
  if m['max_step_m'] > R['step_max_m']: iss.append('a %.3f m lip between setts (max %.3f)' % (m['max_step_m'], R['step_max_m']))
  if p_sett > allow_c: iss.append('a cart wheel crushes a sett: %.1f MPa (allow %.1f)' % (p_sett / 1e6, allow_c / 1e6))
  if p_soil > W['soil_bearing_pa']: iss.append('a wheel presses %.0f kPa on the soil under the base (allow %.0f)' % (p_soil / 1000, W['soil_bearing_pa'] / 1000))
  if pull_setts > R['horse_pull_n']: iss.append('one horse cannot pull a %d kg cart on it (%.0f N)' % (R['cart_kg'], pull_setts))
  return f, iss


def post_mill(m, spec):
  """m: sail_r, hub_z, clear_m, cogs, staves, brake_r, lantern_r, mass_total_kg, mass_turning_kg, pier_r, body_area_m2,
  body_z, sail_frames_m2, post_r, tail_arm_m, quarter_top_z, post_top_z. The machines engine gives the wind's power on
  the sails and the gear train; the stones' meal is power over grinding energy. In a gale with the cloth off the mill
  must not overturn on its piers; the tail pole must turn the body against crowntree friction; the post must carry it."""
  S, P, _ = engines(); import importlib; Mc = importlib.import_module('engines.machines'); g = P.g0; Wn = ST['wind']
  R = m['sail_r']; v = spec.get('work_wind_ms', Wn['work_wind_ms']); wp = Mc.wind_power(v, R, 'sail_windmill')
  rpm = Wn['tsr_common_sails'] * v / (2 * math.pi * R) * 60; gt = Mc.gear_train([(m['cogs'], m['staves'])]); rpm_s = rpm * gt['speed_ratio']
  P_st = wp['shaft_W'] * gt['efficiency']; meal = P_st / ST['milling']['grind_wh_per_kg']; tip = rpm * 2 * math.pi * R / 60
  rho = P.air_density(288.15); q = 0.5 * rho * Wn['storm_ms'] ** 2
  Fb = q * Wn['cd_body'] * m['body_area_m2']; Fs = q * Wn['cd_frame'] * m['sail_frames_m2'] * Wn['frame_solidity']
  Mo = Fb * m['body_z'] + Fs * m['hub_z']; edge = m['pier_r'] / math.sqrt(2); Mr = m['mass_total_kg'] * g * edge
  Tf = ST['friction']['wood_on_wood_dry']['mu'] * m['mass_turning_kg'] * g * (2 / 3) * m['post_r']; Ft = Tf / max(m['tail_arm_m'], 1e-6)
  people = math.ceil(Ft / Wn['push_sustained_n'])
  Mp = Fb * (m['body_z'] - m['quarter_top_z']) + Fs * (m['hub_z'] - m['quarter_top_z']); sig_p = S.bending_stress(Mp, m['post_r'], math.pi * m['post_r'] ** 4 / 4)
  allow_p = ST['materials']['oak']['mor_pa'] / ST['safety_factor']['natural_round_timber']
  p_cog = 2 * math.pi * (m['brake_r'] - 0.06) / m['cogs']; p_st = 2 * math.pi * m['lantern_r'] / m['staves']
  f = {'how': 'grinds', 'engine': 'machines.wind_power(sail_windmill)/gear_train/check_no_free_work, physics.air_density/g0, structures.bending_stress',
       'work_wind_ms': v, 'wind_in_w': round(wp['in_wind_W']), 'sails_shaft_w': round(wp['shaft_W']), 'sails_rpm': round(rpm, 1), 'tip_speed_m_s': round(tip, 1),
       'gear_ratio': round(gt['speed_ratio'], 2), 'stone_rpm': round(rpm_s), 'power_at_stones_w': round(P_st), 'meal_kg_per_h': round(meal, 1),
       'gale_ms': Wn['storm_ms'], 'overturn_sf': round(Mr / max(Mo, 1e-9), 2), 'mass_kg': round(m['mass_total_kg']), 'turning_kg': round(m['mass_turning_kg']),
       'tail_push_n': round(Ft), 'people_to_turn': people, 'post_stress_mpa': round(sig_p / 1e6, 2), 'post_allow_mpa': round(allow_p / 1e6, 2),
       'sail_clearance_m': round(m['clear_m'], 2), 'cog_pitch_m': round(p_cog, 3), 'stave_pitch_m': round(p_st, 3)}
  iss = []
  if not Mc.check_no_free_work(wp['in_wind_W'], P_st): iss.append('the stones would get more power than the wind gives')
  if not 60 <= rpm_s <= 160: iss.append('stones turn at %.0f rpm (60-160 grinds)' % rpm_s)
  if meal < spec.get('meal_min_kg_h', 15): iss.append('only %.0f kg of meal an hour' % meal)
  if tip > Wn['tip_speed_max_m_s']: iss.append('sail tips at %.0f m/s' % tip)
  if Mr / max(Mo, 1e-9) < 1.5: iss.append('overturns in a %d m/s gale: safety %.2f (need 1.5)' % (Wn['storm_ms'], Mr / Mo))
  if people > 3: iss.append('turning needs %d people on the tail pole (%.0f N)' % (people, Ft))
  if sig_p > allow_p: iss.append('main post overstressed in a gale: %.1f MPa (allow %.1f)' % (sig_p / 1e6, allow_p / 1e6))
  if m['clear_m'] < Wn['clear_min_m']: iss.append('sail tips pass %.2f m over the ground (need %.1f)' % (m['clear_m'], Wn['clear_min_m']))
  if abs(p_cog / p_st - 1) > 0.1: iss.append('cog pitch %.3f m vs stave pitch %.3f m: the gears do not mesh' % (p_cog, p_st))
  return f, iss


def lift_pump(m, spec):
  """m: bore_r, stroke_m, lever_long, lever_short, spout_z, water_depth_m. Physics engine: the atmosphere lifts the
  water under the bucket (P_ATM minus water's vapour pressure over rho g, with valve/leak losses), so the well's water
  must lie within that; the bucket then carries the column up to the spout. Grip force = column weight on the bucket
  x friction over the lever ratio; delivery = swept volume x volumetric efficiency x strokes."""
  S, P, _ = engines(); g = P.g0; W = ST['pumps']; rho = P.water_density(P.K(10)); A = math.pi * m['bore_r'] ** 2
  lift_max = (P.P_ATM - P.water_psat(P.K(10))) / (rho * g) * W['suction_eff']
  head = m['water_depth_m'] + m['spout_z']; F_b = rho * g * head * A * (1 + W['friction'])
  ratio = m['lever_long'] / max(m['lever_short'], 1e-6); F_g = F_b / ratio
  per = A * m['stroke_m'] * W['vol_eff']; lpm = per * 1000 * W['strokes_min']
  f = {'how': 'lifts water', 'engine': 'physics.P_ATM/water_psat/water_density/g0', 'suction_limit_m': round(lift_max, 2), 'water_depth_m': m['water_depth_m'],
       'head_m': round(head, 2), 'bucket_load_n': round(F_b), 'lever_ratio': round(ratio, 1), 'grip_force_n': round(F_g), 'litres_per_stroke': round(per * 1000, 2),
       'litres_per_min': round(lpm, 1), 'trough_fill_min': round(m['trough_l'] / max(lpm, 1e-6), 1)}
  iss = []
  if m['water_depth_m'] > lift_max: iss.append('the well water is %.1f m down: a lift pump draws %.1f m at most' % (m['water_depth_m'], lift_max))
  if F_g > W['grip_max_n']: iss.append('%.0f N on the handle (a person keeps up %.0f N)' % (F_g, W['grip_max_n']))
  if lpm < W['min_lpm']: iss.append('only %.1f L a minute' % lpm)
  return f, iss


def _g():
  """g from the Veyra engines where they are checked out; the standard value otherwise (these checks need nothing else)"""
  try: return engines()[1].g0, 'physics.g0'
  except Exception: return 9.80665, 'standard g (Veyra engines not checked out)'

def _rho(spec, wood):
  return ST['fire']['wood_density'].get(wood) or ST['materials'].get(wood, {}).get('density', 600)

def bow_drill(m, spec):
  """m: spindle_r, wrap_r (thong centre on the spindle), stroke_m, spindle_l, socket_edge_m, spindle_kg, spindle_I_kgm2.
  spec: press_n (down force on the bearing stone), stroke_s (one stroke), cord_preload_n (thong tension from the bow)"""
  _, gsrc = _g(); N = spec['press_n']; mu_s = ST['friction']['wood_socket_charred']['mu']; mu_b = ST['friction']['stone_pivot_greased']['mu']
  w = (m['stroke_m'] / spec['stroke_s']) / m['wrap_r']   # mean spindle speed, rad/s (no slip: rim speed = bow speed)
  T_tip = mu_s * N * (2.0 / 3.0) * m['spindle_r']; T_top = mu_b * N * (2.0 / 3.0) * m['spindle_r'] * 0.6   # flat ends: (2/3) r; the top is turned down to a blunt point
  P_socket = T_tip * w; P_arm = (T_tip + T_top) * w / ST['fire']['thong_bend_efficiency']
  dT = (T_tip + T_top) / m['wrap_r']; T0 = spec['cord_preload_n']; grip = math.exp(ST['friction']['rawhide_on_wood']['mu'] * 2 * math.pi)
  turns = m['stroke_m'] / (2 * math.pi * m['wrap_r']); rho_h, rho_s = _rho(spec, spec.get('hearth_wood', 'pine')), _rho(spec, spec.get('spindle_wood', 'pine'))
  f = {'how': 'makes fire', 'engine': 'friction and the capstan law here; ' + gsrc, 'rpm_mean': round(w * 60 / (2 * math.pi)), 'turns_per_stroke': round(turns, 2),
       'socket_torque_nm': round(T_tip, 3), 'socket_power_w': round(P_socket, 1), 'arm_power_w': round(P_arm, 1), 'thong_pull_n': round(dT, 1),
       'thong_ratio': round((T0 + dT) / T0, 2), 'thong_grip_limit': round(grip, 1), 'slenderness': round(m['spindle_l'] / (2 * m['spindle_r']), 1),
       'hearth_density': rho_h, 'spindle_density': rho_s, 'spindle_kg': round(m['spindle_kg'], 3)}
  iss = []
  if (T0 + dT) / T0 > grip: iss.append('the thong slips on the spindle: needs %.1f x its slack pull, one wrap grips %.1f x' % ((T0 + dT) / T0, grip))
  if P_socket < ST['fire']['socket_power_min_w']: iss.append('only %.1f W in the socket: too slow for an ember (%.0f W)' % (P_socket, ST['fire']['socket_power_min_w']))
  if P_arm > ST['people']['arm_power_sustained_w']: iss.append('%.0f W from one arm: more than a person keeps up (%.0f W)' % (P_arm, ST['people']['arm_power_sustained_w']))
  if turns < 2: iss.append('%.1f turns a stroke: the bow is too short for the spindle' % turns)
  if not 6 <= m['spindle_l'] / (2 * m['spindle_r']) <= 16: iss.append('spindle %.0f diameters long: it wobbles or burns through (6-16)' % (m['spindle_l'] / (2 * m['spindle_r'])))
  if rho_h > 650: iss.append('hearth of %s (%.0f kg/m3): too hard to char into dust' % (spec.get('hearth_wood'), rho_h))
  if rho_s > rho_h * 1.4: iss.append('spindle much harder than the hearth: it polishes the socket instead of wearing it to dust')
  if m['socket_edge_m'] > 2.2 * m['spindle_r']: iss.append('socket %.0f mm from the edge: the notch cannot reach it' % (m['socket_edge_m'] * 1000))
  return f, iss

def pump_drill(m, spec):
  """m: I_turning_kgm2 (spindle + flywheel + wound cord, integrated from the built parts), I_flywheel_kgm2, bar_kg,
  stroke_m, wound_rad (cord turned off per stroke), wrap_r. spec: press_n (hands on the bar), stroke_s (down and back up),
  coast_drag_nm (point and cords while the flywheel winds the bar back up)"""
  g, gsrc = _g(); Th = m['wound_rad']
  w_mean = 2 * Th / spec['stroke_s']; w_pk = 1.5 * w_mean   # eased down-and-up: fastest at the bottom of the stroke
  KE = 0.5 * m['I_turning_kgm2'] * w_pk ** 2; need = m['bar_kg'] * g * m['stroke_m'] + spec['coast_drag_nm'] * Th
  push = spec['press_n'] * m['stroke_m']
  f = {'how': 'bores', 'engine': 'rigid-body energy here; inertia integrated from the built parts; ' + gsrc, 'rpm_mean': round(w_mean * 60 / (2 * math.pi)),
       'rpm_peak': round(w_pk * 60 / (2 * math.pi)), 'energy_at_bottom_j': round(KE, 2), 'energy_to_rewind_j': round(need, 3), 'push_work_j': round(push, 2),
       'flywheel_share': round(m['I_flywheel_kgm2'] / max(m['I_turning_kgm2'], 1e-12), 3), 'turns_per_stroke': round(Th / (2 * math.pi), 2)}
  iss = []
  if KE < 1.5 * need: iss.append('the flywheel carries %.2f J at the bottom, %.2f J winds the bar back up: it stalls (want 1.5 x)' % (KE, need))
  if KE > push: iss.append('%.1f J to spin up but a %.0f N push gives %.1f J: too heavy to drive' % (KE, spec['press_n'], push))
  if not 1.0 <= Th / (2 * math.pi) <= 4.0: iss.append('%.1f turns a stroke (a pump drill unwinds 1-4)' % (Th / (2 * math.pi)))
  return f, iss

def fire_plough(m, spec):
  """m: groove_w, groove_d, groove_l, tip_r, stroke_m, shaft_deg, shaft_kg. spec: press_n (down the shaft), stroke_s"""
  _, gsrc = _g(); mu = ST['friction']['wood_socket_charred']['mu']; v = m['stroke_m'] / spec['stroke_s']
  N = spec['press_n']   # press_n is the load on the tip: the firemaker leans their weight down the shaft as well as pushing it along
  P = mu * N * v; arms = P / 0.8; rho_b, rho_s = _rho(spec, spec.get('board_wood', 'pine')), _rho(spec, spec.get('shaft_wood', 'oak'))
  f = {'how': 'makes fire', 'engine': 'sliding friction here; ' + gsrc, 'speed_mean_ms': round(v, 2), 'groove_power_w': round(P, 1), 'arm_power_w': round(arms, 1),
       'board_density': rho_b, 'shaft_density': rho_s, 'tip_fit': round(m['tip_r'] * 2 / m['groove_w'], 2)}
  iss = []
  if P < ST['fire']['groove_power_min_w']: iss.append('%.0f W in the groove: too little to char the dust (%.0f W)' % (P, ST['fire']['groove_power_min_w']))
  if arms > ST['people']['two_arm_power_burst_w']: iss.append('%.0f W from both arms: more than a minute of hard work gives (%.0f W)' % (arms, ST['people']['two_arm_power_burst_w']))
  if not 0.8 <= 2 * m['tip_r'] / m['groove_w'] <= 1.0: iss.append('tip %.0f mm in a %.0f mm groove: it rattles or binds' % (2000 * m['tip_r'], 1000 * m['groove_w']))
  if m['groove_l'] < m['stroke_m'] + 2 * m['tip_r'] + 0.05: iss.append('groove %.2f m for a %.2f m stroke: no room for the dust heap' % (m['groove_l'], m['stroke_m']))
  if rho_s < 1.2 * rho_b: iss.append('shaft no harder than the board: the tip wears away, not the groove')
  if not 20 <= m['shaft_deg'] <= 40: iss.append('shaft at %.0f deg: the stroke skids out of the groove or stabs it (20-40)' % m['shaft_deg'])
  return f, iss

def hand_drill(m, spec):
  """m: spindle_r (the stalk the palms roll), tip_r (the foreshaft's foot in the socket), spindle_l, run_m (how far the
  palms run down it, top to a hand's width above the board), hand_w, socket_r, socket_edge_m, notch_deg, spindle_kg.
  spec: press_n (down force through the palms), slide_m (each palm's travel a pass), pass_s, passes (a run down the
  spindle), reset_s (the hands jump back to the top: the spindle stops)"""
  _, gsrc = _g(); FI = ST['fire']; N = spec['press_n']; mu_s = ST['friction']['wood_socket_charred']['mu']; mu_p = ST['friction']['skin_on_wood']['mu']
  r, rt = m['spindle_r'], m['tip_r']
  w = (spec['slide_m'] / spec['pass_s']) / r   # mean spindle speed while rubbing (no slip: the rim moves with each palm)
  T_tip = mu_s * N * (2.0 / 3.0) * rt; P_socket = T_tip * w
  duty = spec['passes'] * spec['pass_s'] / (spec['passes'] * spec['pass_s'] + spec['reset_s'])
  flux = P_socket * duty / (math.pi * rt * rt)   # heat into the socket floor, averaged over a whole run with its reset
  F_t = T_tip / r   # the two palms together drive the rim this hard
  squeeze = math.hypot(F_t, N) / (2 * mu_p)   # each palm presses in this hard to carry the turn and the down push by friction
  turns = spec['slide_m'] / (2 * math.pi * r); drop = m['run_m'] / spec['passes']
  rho_h, rho_s, rho_f = _rho(spec, spec.get('hearth_wood', 'cedar')), _rho(spec, spec.get('spindle_wood', 'stalk')), _rho(spec, spec.get('fore_wood', spec.get('hearth_wood', 'cedar')))
  f = {'how': 'makes fire', 'engine': 'friction here; ' + gsrc, 'rpm_mean': round(w * 60 / (2 * math.pi)), 'turns_per_pass': round(turns, 2),
       'socket_torque_nm': round(T_tip, 4), 'socket_power_w': round(P_socket, 1), 'duty': round(duty, 2), 'socket_flux_kw_m2': round(flux / 1000, 1),
       'flux_min_kw_m2': round(FI['socket_flux_min_w_m2'] / 1000, 1), 'palm_drive_n': round(F_t, 1), 'palm_squeeze_n': round(squeeze, 1),
       'palm_run_m': round(m['run_m'], 3), 'drop_per_pass_m': round(drop, 3), 'slenderness': round(m['spindle_l'] / (2 * r), 1),
       'hearth_density': rho_h, 'spindle_density': rho_s, 'foreshaft_density': rho_f, 'spindle_kg': round(m['spindle_kg'], 4)}
  iss = []
  if flux < FI['socket_flux_min_w_m2']: iss.append('%.0f kW/m2 into the socket: too little for an ember (%.0f)' % (flux / 1000, FI['socket_flux_min_w_m2'] / 1000))
  if squeeze > ST['people']['palm_squeeze_sustained_n']: iss.append('each palm must squeeze %.0f N to drive it and push down (%.0f N kept up)' % (squeeze, ST['people']['palm_squeeze_sustained_n']))
  if m['run_m'] < FI['hand_run_min_m']: iss.append('spindle too short for two hands: the palms get %.2f m of run, want %.2f m' % (m['run_m'], FI['hand_run_min_m']))
  if not 0.008 <= 2 * r <= 0.02: iss.append('stalk %.0f mm thick: a hand drill spindle is 8-20 mm' % (2000 * r))
  if rt > r * 1.05: iss.append('the foreshaft is thicker than the stalk: the palms ride on the joint')
  if not 25 <= m['spindle_l'] / (2 * r) <= 80: iss.append('spindle %.0f diameters long: it whips or gives the palms no run (25-80)' % (m['spindle_l'] / (2 * r)))
  if turns < 1.5: iss.append('%.1f turns a pass: the stalk is too thick for the palms\' travel' % turns)
  if rho_h > 650: iss.append('hearth of %s (%.0f kg/m3): too hard to char into dust' % (spec.get('hearth_wood'), rho_h))
  if rho_f > rho_h * 1.4: iss.append('foreshaft much harder than the hearth: it polishes the socket instead of wearing it to dust')
  if m['socket_edge_m'] > m['socket_r'] + FI['socket_rim_to_edge_max_m']: iss.append('socket %.0f mm from the edge: the notch cannot reach its middle' % (m['socket_edge_m'] * 1000))
  if not 40 <= m['notch_deg'] <= 65: iss.append('notch %.0f deg: too narrow to gather dust or too wide to hold the ember (45-60)' % m['notch_deg'])
  return f, iss

def canal_lock(m, spec):
  """m: chamber_w, chamber_l, rise, depth, leaf_l (bottom), top_l, mitre_deg, rail_t, rail_h, rails, leaf_kg (each bottom
  leaf, from the mesh), top_kg, beam_arm (heel to the push end), beam_z_above_path, paddle_a (each), n_top, n_low,
  paddle_depth_top/low (paddle centre below the upper level), pinion_r, gear_ratio, key_r, freeboard, heel_r.
  Physics engine (water density, g): hydrostatic load on the shut leaves with the chamber full, the mitre thrust it
  puts through each leaf, the lowest rail bent between the posts; the push on the beam to swing a leaf once the levels
  are equal (pintle friction + water drag) and the head at which a keeper can no longer open it; fill and empty times
  through the paddles (Torricelli, falling head); the effort on the crank key to lift a paddle against its head."""
  S, P, _ = engines(); g = P.g0; L_ = ST['locks']; rho = P.water_density(P.K(12)); mu_p = ST['friction']['stone_pivot_greased']['mu']
  E_mor = ST['materials']['oak']['mor_pa'] / ST['safety_factor']['sawn_or_hewn_timber']; comp = L_['oak_compress_pa'] / ST['safety_factor']['sawn_or_hewn_timber']
  h1 = m['depth'] + m['rise']; h2 = m['depth']; th = math.radians(m['mitre_deg']); Lg = m['leaf_l']
  F_leaf = rho * g * Lg * (h1 ** 2 - h2 ** 2) / 2   # net water load on one bottom leaf, chamber full, lower pound at its level
  R_mitre = F_leaf / (2 * math.sin(th))   # each leaf's thrust along itself into the mitre and the heel quoin
  A_rails = m['rails'] * m['rail_t'] * m['rail_h']; sig_c = R_mitre / A_rails
  s_r = (h1 - 0.12) / max(1, m['rails'] - 1); q = rho * g * (h1 - h2) * s_r   # the lowest rail: net head over its share of the leaf
  I_r = S.rect_I(m['rail_h'], m['rail_t']); sig_b = S.bending_stress(S.beam_moment(q, Lg, 'simple', 'uniform'), m['rail_t'] / 2, I_r)
  ht = m['depth']; F_top = rho * g * m['top_l'] * ht ** 2 / 2   # top leaf with the chamber empty: the upper pound's depth over the sill
  q_t = rho * g * ht * (ht / max(1, m['rails_top'] - 1)); sig_t = S.bending_stress(S.beam_moment(q_t, m['top_l'], 'simple', 'uniform'), m['rail_t'] / 2, I_r)
  # swinging a leaf with the levels equal: pintle friction on its weight, plus water pushed aside by the leaf
  def push(kg, L, sub):
    W = kg * g; w = math.radians(90 - m['mitre_deg']) / L_['swing_s']   # mean turning rate through the arc
    T_f = mu_p * W * m['heel_r'] * 0.6   # pintle: the load bears on a cup ~0.6 of the post's radius
    T_d = 0.5 * rho * L_['plate_cd'] * sub * w ** 2 * L ** 4 / 4   # drag moment of a plate turning about one edge
    return (T_f + T_d) / m['beam_arm'], T_f, T_d
  P_low, Tf_l, Td_l = push(m['leaf_kg'], Lg, h2); P_top, Tf_t, Td_t = push(m['top_kg'], m['top_l'], ht)
  # the head a keeper can still open against: water load on the leaf's lever about the heel
  spare = L_['push_sustained_n'] * m['beam_arm'] - (Tf_l + Td_l)
  dh_open = max(0.0, spare / (rho * g * h2 * Lg * Lg / 2))   # dh x submerged depth x leaf x half the leaf as the arm
  # fill (top paddles) and empty (bottom paddles): falling head through submerged openings
  A = m['chamber_w'] * m['chamber_l']; k_ = L_['orifice_cd'] * math.sqrt(2 * g)
  t_fill = 2 * A * math.sqrt(m['rise']) / (k_ * m['n_top'] * m['paddle_a']); t_empty = 2 * A * math.sqrt(m['rise']) / (k_ * m['n_low'] * m['paddle_a'])
  q_max = k_ * m['n_top'] * m['paddle_a'] * math.sqrt(m['rise'])
  # lifting a paddle: friction of the board pressed by its head on the guides, plus its weight; through pinion and gear to the key
  def key(head):
    F_ = L_['paddle_mu'] * rho * g * head * m['paddle_a'] + m['paddle_kg'] * g
    return F_ * m['pinion_r'] / (m['gear_ratio'] * m['key_r']), F_
  K_top, Fp_top = key(m['paddle_head_top']); K_low, Fp_low = key(m['paddle_head_low'])
  f = {'how': 'lifts boats', 'engine': 'physics.water_density/g0, structures.beam_moment/bending_stress/rect_I',
       'rise_m': m['rise'], 'chamber_m': [round(m['chamber_w'], 2), round(m['chamber_l'], 2)], 'water_per_lockful_m3': round(A * m['rise'], 1),
       'leaf_load_kn': round(F_leaf / 1e3, 1), 'mitre_thrust_kn': round(R_mitre / 1e3, 1), 'rail_compression_mpa': round(sig_c / 1e6, 2), 'rail_bending_mpa': round(sig_b / 1e6, 2),
       'top_leaf_load_kn': round(F_top / 1e3, 1), 'top_rail_bending_mpa': round(sig_t / 1e6, 2), 'allow_bending_mpa': round(E_mor / 1e6, 1), 'allow_compression_mpa': round(comp / 1e6, 1),
       'push_bottom_n': round(P_low), 'push_top_n': round(P_top), 'push_limit_n': L_['push_sustained_n'], 'opens_against_head_mm': round(dh_open * 1000),
       'fill_s': round(t_fill), 'empty_s': round(t_empty), 'peak_inflow_m3_s': round(q_max, 2), 'key_force_top_n': round(K_top), 'key_force_bottom_n': round(K_low),
       'paddle_load_n': [round(Fp_top), round(Fp_low)], 'beam_height_m': round(m['beam_z_above_path'], 2), 'freeboard_m': round(m['freeboard'], 2), 'leaf_kg': round(m['leaf_kg']), 'top_kg': round(m['top_kg'])}
  iss = []
  if sig_b > E_mor: iss.append('lowest rail bent %.1f MPa over %.1f' % (sig_b / 1e6, E_mor / 1e6))
  if sig_t > E_mor: iss.append('top gate rail bent %.1f MPa over %.1f' % (sig_t / 1e6, E_mor / 1e6))
  if sig_c > comp: iss.append('mitre thrust crushes the rails: %.1f MPa over %.1f' % (sig_c / 1e6, comp / 1e6))
  if not 10 <= m['mitre_deg'] <= 30: iss.append('mitre %.0f deg: below 10 the thrust soars, over 30 the leaves get long' % m['mitre_deg'])
  for nm, P_ in (('bottom', P_low), ('top', P_top)):
    if P_ > L_['push_sustained_n']: iss.append('%s leaf needs %.0f N on its beam (a keeper leans %.0f N)' % (nm, P_, L_['push_sustained_n']))
  if dh_open > 0.15: iss.append('a keeper could force the gate open against %.0f mm of head: the leaf would slam' % (dh_open * 1000))
  for nm, t_ in (('fills', t_fill), ('empties', t_empty)):
    if not L_['fill_s'][0] <= t_ <= L_['fill_s'][1]: iss.append('chamber %s in %.0f s (keep %d-%d s)' % (nm, t_, L_['fill_s'][0], L_['fill_s'][1]))
  for nm, K in (('top', K_top), ('bottom', K_low)):
    if K > ST['people']['crank_force_sustained_n']: iss.append('%s paddle key needs %.0f N' % (nm, K))
  if not 0.75 <= m['beam_z_above_path'] <= 1.25: iss.append('balance beam %.2f m above the towpath (lean height 0.8-1.2 m)' % m['beam_z_above_path'])
  if m['freeboard'] < 0.25: iss.append('only %.2f m from the upper level to the coping' % m['freeboard'])
  return f, iss

def brick_kiln(m, spec):
  """m: inner_l/inner_w (m), wall_h, wall_t, set_h, set_share, n_fire, fire_w, wicket_w, brick [l, w, t], outer_area_m2,
  wall_kg. One firing of the setting to firing_c: the bricks' heat (engine-free mean cp) + driving off what water is left
  (engine latent heat) + the clay's bound water, the wall's stored heat, the wall's steady loss (engine conduction /
  convection / radiation, as the updraught kiln) over the firing, and the gas leaving the open top; wood to match
  (engine chemistry.combustion lower heating value). Also the setting's own weight on its bottom course, the draught of
  the hot gas column (engine air density), wall slenderness, fire hole and wicket sizes."""
  S, P, vp = engines(); from engines import chemistry as CH
  K_ = ST['brick_kiln']; Ta = 288.15; Tf = P.K(spec.get('firing_c', 1000)); g = P.g0
  bl, bw, bt = m['brick']; vb = bl * bw * bt; rho = spec.get('density', 1800)
  Vs = m['inner_l'] * m['inner_w'] * m['set_h']; nb = Vs * m['set_share'] / vb; Mb = nb * vb * rho
  cp = K_['brick_cp_j_kgk']; Lv = P.prop('water', 'latent_vaporisation'); cw = P.prop('water', 'specific_heat')
  Q_b = Mb * cp * (Tf - Ta); Q_w = Mb * spec.get('moisture', 0.03) * (cw * (373.15 - Ta) + Lv); Q_r = Mb * K_['dehydroxylation_mj_kg'] * 1e6
  Q_s = m['wall_kg'] * K_['wall_store_share'] * cp * (Tf - Ta) * 0.5
  k = ST['materials']['fired_clay']['k_w_mk']; A = m['outer_area_m2']; t = m['wall_t']
  def net(To): return P.conduction(k, A, Tf - To, t) - A * P.h_natural(To, Ta, 1.0) * (To - Ta) - P.radiation(To, Ta, A, ST['materials']['fired_clay']['emissivity'])
  lo, hi = Ta + 0.1, Tf
  for _ in range(60):
    mid = (lo + hi) / 2
    if net(mid) > 0: lo = mid
    else: hi = mid
  To = (lo + hi) / 2; hours = spec.get('firing_h', 60); Q_l = P.conduction(k, A, Tf - To, t) * hours * 3600 * 0.5   # the wall is at full heat for about half the firing
  Q = (Q_b + Q_w + Q_r + Q_s + Q_l) / (1 - K_['exhaust_share'])
  wood = Q / CH.combustion('wood', 1.0)['heat_J']; per_k = wood / nb * 1000; per_hole_h = wood / hours / m['n_fire']
  sig = rho * m['set_share'] * g * m['set_h'] / K_['setting_contact_share']
  dp = g * m['set_h'] * (P.air_density(Ta) - P.air_density(K_['gas_k']))
  f = {'how': 'fires bricks', 'engine': 'physics.conduction/h_natural/radiation/air_density/prop(water), chemistry.combustion(wood)', 'firing_c': spec.get('firing_c', 1000),
       'bricks': int(round(nb, -1)), 'bricks_t': round(Mb / 1000, 1), 'heat_gj': {'bricks': round(Q_b / 1e9, 1), 'water': round(Q_w / 1e9, 1), 'clay': round(Q_r / 1e9, 1),
       'wall_store': round(Q_s / 1e9, 1), 'wall_loss': round(Q_l / 1e9, 1), 'top_gas': round(Q * K_['exhaust_share'] / 1e9, 1)}, 'wood_t': round(wood / 1000, 1),
       'wood_per_1000_kg': round(per_k), 'wood_kg_per_hole_h': round(per_hole_h, 1), 'outer_wall_c': round(P.C(To)), 'setting_bottom_kpa': round(sig / 1000),
       'draught_pa': round(dp, 1), 'wall_h_over_t': round(m['wall_h'] / t, 1)}
  iss = []
  lo_, hi_ = K_['wood_per_1000_kg']
  if not lo_ <= per_k <= hi_: iss.append('%.0f kg of wood per 1000 bricks (real kilns %d-%d): the heat sums are off' % (per_k, lo_, hi_))
  if per_hole_h > ST['kiln']['stoker_kg_per_h']: iss.append('each fire hole burns %.0f kg an hour: more than a stoker feeds (%d)' % (per_hole_h, ST['kiln']['stoker_kg_per_h']))
  if P.C(To) > 300: iss.append('outer wall %d C: too thin' % P.C(To))
  if sig > K_['green_crush_pa'] / ST['safety_factor']['stone_compression']: iss.append('the setting crushes its bottom course: %.0f kPa on green brick (allow %.0f)' % (sig / 1000, K_['green_crush_pa'] / ST['safety_factor']['stone_compression'] / 1000))
  if dp < K_['draught_min_pa']: iss.append('only %.1f Pa of draught: the fires would smoke and die' % dp)
  if m['wall_h'] / t > K_['slender_max']: iss.append('walls %.1f times as high as thick: they would bow in the fire' % (m['wall_h'] / t))
  if not K_['fire_w_m'][0] <= m['fire_w'] <= K_['fire_w_m'][1]: iss.append('fire holes %.2f m wide (split wood needs %.2f-%.2f)' % (m['fire_w'], *K_['fire_w_m']))
  if m['wicket_w'] < K_['wicket_w_min_m']: iss.append('wicket %.2f m wide: setters cannot carry bricks through' % m['wicket_w'])
  return f, iss


def stone_bridge(m, spec):
  """m: span, rise, ring_d, spring_z, abut_t, bank_z, hump, barrel_w, parapet_t, parapet_h, road_w (m). Per metre of barrel:
  the ring cut into 40 voussoirs, each carrying its own weight and the fill and road above it (engine g); a thrust line
  through three hinges (both springings and the crown, at mid-ring) is one the arch can find: by the safe theorem, if it
  stays inside the ring the arch stands (Heyman). Checked with its own weight (middle third) and with a cart axle at the
  quarter span; joint stresses against the stone, the abutments' sliding and bearing, the road's grade, the parapet
  against a leaning crowd."""
  S_, P, _ = engines(); g = P.g0; B = ST['bridges']; W_ = ST['walls']
  Sp, f, d = m['span'], m['rise'], m['ring_d']; R = (Sp * Sp / 4 + f * f) / (2 * f); zs = m['spring_z']; zc = zs - (R - f); th0 = math.asin(Sp / 2 / R)
  X = Sp / 2 + m['abut_t']; deck = lambda x: m['bank_z'] + m['hump'] * max(0.0, 1 - (x / X) ** 2)
  rho = spec.get('density', 2300); rf = spec.get('fill_density', 2000); n = 40; rm = R + d / 2
  segs = []
  for k in range(n):
    a0 = -th0 + 2 * th0 * k / n; a1 = -th0 + 2 * th0 * (k + 1) / n; am = (a0 + a1) / 2
    wv = rho * g * (a1 - a0) / 2 * ((R + d) ** 2 - R * R); xv = rm * math.sin(am)
    xa, xb = (R + d) * math.sin(a0), (R + d) * math.sin(a1); xm = (xa + xb) / 2
    wf = rf * g * (xb - xa) * (deck(xm) - (zc + (R + d) * math.cos(am)))
    segs.append([a0, a1, wv, xv, wf, xm])
  A = (-rm * math.sin(th0), zc + rm * math.cos(th0)); Bp = (rm * math.sin(th0), A[1]); C = (0.0, zc + rm)
  def line(loads):
    """three-hinge thrust: H, the vertical reaction at A, and e/d at each joint"""
    Wt = sum(w for w, x in loads); VB = sum(w * (x - A[0]) for w, x in loads) / (Bp[0] - A[0]); VA = Wt - VB
    H = (VB * (Bp[0] - C[0]) - sum(w * (x - C[0]) for w, x in loads if x > C[0])) / (C[1] - Bp[1])
    es = []; smax = 0.0
    for k in range(n + 1):
      a = -th0 + 2 * th0 * k / n; xj, zj = rm * math.sin(a), zc + rm * math.cos(a)
      M0 = VA * (xj - A[0]) - sum(w * (xj - x) for w, x in loads if x < xj)
      zt = A[1] + M0 / H; e = (zt - zj) * math.cos(a); V = VA - sum(w for w, x in loads if x < xj)
      N = math.hypot(H, V)
      ea = abs(e); sg = N / d * (1 + 6 * ea / d) if ea <= d / 6 else (2 * N / (3 * max(1e-6, d / 2 - ea)) if ea < d / 2 else float('inf'))
      es.append(e / d); smax = max(smax, sg)
    return H, VA, max(abs(x) for x in es), smax
  dead = [(w[2], w[3]) for w in segs] + [(w[4], w[5]) for w in segs]
  Hd, VAd, ed, sd = line(dead)
  axle = spec.get('axle_kn', 30.0) * 1000 / B['spread_w_m']; live = dead + [(axle, -Sp / 4)]
  Hl, VAl, el, sl = line(live)
  allow = B['sandstone_compress_pa'] / ST['safety_factor']['stone_compression']
  Wab = rho * g * m['abut_t'] * m['bank_z']; slide = Hl / (VAl + Wab); bear = (VAl + Wab) / m['abut_t']
  grade = 2 * m['hump'] / X; fill = deck(0) - (zc + R + d)
  Mp = B['parapet_line_n_per_m'] * m['parapet_h']; Rp = rho * g * m['parapet_t'] * m['parapet_h'] * m['parapet_t'] / 2
  f_ = {'how': 'carries a road over the river', 'engine': 'physics.g0; thrust line by statics (three hinges, safe theorem)', 'radius_m': round(R, 2), 'springing_deg': round(math.degrees(th0), 1),
        'thrust_dead_kn_per_m': round(Hd / 1000, 1), 'thrust_cart_kn_per_m': round(Hl / 1000, 1), 'e_over_d_dead': round(ed, 3), 'e_over_d_cart': round(el, 3),
        'joint_stress_mpa': round(max(sd, sl) / 1e6, 2), 'allow_mpa': round(allow / 1e6, 1), 'abutment_slide': round(slide, 2), 'bearing_kpa': round(bear / 1000),
        'grade': round(grade, 3), 'crown_fill_m': round(fill, 2), 'parapet_sf': round(Rp / Mp, 2), 'road_w_m': round(m['road_w'], 2)}
  iss = []
  if ed > B['dead_e_max']: iss.append('own weight pushes the thrust line out of the middle third (e = %.2f d): joints would open' % ed)
  if el > B['live_e_max']: iss.append('a cart at the quarter span pushes the thrust line to %.2f d: the arch could hinge and fall' % el)
  if max(sd, sl) > allow: iss.append('joints squeezed %.1f MPa (stone allows %.1f)' % (max(sd, sl) / 1e6, allow / 1e6))
  if slide > W_['mu_stone_on_soil'] / W_['overturn_sf']: iss.append('abutments would slide: H/V %.2f over %.2f' % (slide, W_['mu_stone_on_soil'] / W_['overturn_sf']))
  if bear > B['gravel_bearing_pa']: iss.append('abutments press %.0f kPa on the gravel (allow %.0f)' % (bear / 1000, B['gravel_bearing_pa'] / 1000))
  if grade > B['grade_max']: iss.append('the hump climbs 1 in %.1f: too steep for a laden cart' % (1 / grade))
  if fill < B['fill_min_m']: iss.append('only %.2f m of fill over the crown' % fill)
  if Rp / Mp < W_['overturn_sf']: iss.append('a leaning crowd tips the parapet (safety %.2f)' % (Rp / Mp))
  if m['road_w'] < B['road_w_min_m']: iss.append('road %.2f m wide: a cart and a walker cannot pass' % m['road_w'])
  return f_, iss


def street_lamp(m, spec):
  """m: post_h, shaft_r, wall_t, crit_z (where the shaft is thinnest at the bottom), lant_w (side width), lant_h, arm_z, cock_z,
  lumens, spacing. A storm gust on lantern and post (engine drag), or the lamplighter on his ladder against the bar,
  bends the hollow cast shaft (engine bending stress): cast iron is brittle, so a factor of 4. The light: the mantle's
  lumens as a point source (I = lm / 4 pi), illuminance under the lamp and half way to the next; the gas it burns
  (efficacy check); and can the lamplighter's pole reach the cock from the pavement."""
  S, P, _ = engines(); L_ = ST['lamps']; g = P.g0; rho = P.air_density(288.15); v = L_['gust_m_s']
  F_l = P.drag(v, m['lant_w'] * m['lant_h'] * 1.15, L_['cd_box'], rho); z_l = m['post_h'] + m['lant_h'] / 2
  F_p = P.drag(v, 2 * m['shaft_r'] * m['post_h'], L_['cd_cyl'], rho)
  Mw = F_l * (z_l - m['crit_z']) + F_p * (m['post_h'] / 2 - m['crit_z'])
  W = (spec.get('lamplighter_kg', ST['people']['adult_kg']) + L_['ladder_kg']) * g; lean = math.radians(L_['lean_deg'])
  H = W * 0.5 / math.tan(lean)   # ladder against a smooth bar: the bar takes about half the weight times cot(lean)
  Ml = H * (m['arm_z'] - m['crit_z']) + 0.3 * Mw   # ladder work happens in fair weather: a third of the storm moment with it
  ro = m['shaft_r']; ri = ro - m['wall_t']; I = math.pi / 4 * (ro ** 4 - ri ** 4)
  sig = S.bending_stress(max(Mw, Ml), ro, I); allow = L_['cast_iron_uts_pa'] / L_['brittle_sf']
  Icd = m['lumens'] / (4 * math.pi); h = m['post_h'] + 0.2; d = m['spacing'] / 2
  E0 = Icd / h ** 2; Em = Icd * h / (d * d + h * h) ** 1.5
  Wg = L_['gas_m3_h'] * L_['gas_mj_m3'] * 1e6 / 3600; eff = m['lumens'] / Wg
  reach = L_['hand_m'] + L_['pole_m']
  f = {'how': 'lights the street', 'engine': 'physics.drag/air_density, structures.bending_stress', 'storm_moment_nm': round(Mw), 'ladder_moment_nm': round(Ml),
       'shaft_stress_mpa': round(sig / 1e6, 1), 'allow_mpa': round(allow / 1e6, 1), 'candela': round(Icd, 1), 'lux_under': round(E0, 2), 'lux_between': round(Em, 3),
       'gas_w': round(Wg), 'lm_per_w': round(eff, 2), 'pole_reach_m': reach, 'cock_z_m': round(m['cock_z'], 2)}
  iss = []
  if sig > allow: iss.append('the shaft bends %.0f MPa at its foot (cast iron allows %.0f): it would snap' % (sig / 1e6, allow / 1e6))
  lo, hi = L_['efficacy_lm_w']
  if not lo <= eff <= hi: iss.append('%.1f lm per watt of gas: a mantle gives %.1f-%.1f' % (eff, lo, hi))
  if E0 < L_['foot_lux_min']: iss.append('only %.2f lux under the lamp' % E0)
  if Em < L_['mid_lux_min']: iss.append('%.3f lux half way to the next lamp: the street goes dark between' % Em)
  if m['cock_z'] > reach: iss.append('the cock is %.1f m up: the pole reaches %.1f' % (m['cock_z'], reach))
  return f, iss


def bloomery(m, spec):
  """m: inner_r, shaft_h, wall_t (mean), tuyere_z (tip above the hearth floor), tuyere_deg, tap_top (arch top above the
  floor), board_l, board_w, open_deg, n_bellows. The blast (both bellows, strokes per minute each) sets how fast charcoal
  burns to CO (chemistry.combustion's air need, halved for CO); that over the hearth area is the burn rate a bloomery
  must sit in; the CO heat (28% of full burning) against conduction out through the clay shaft says if the hearth can
  hold smelting heat; the ore's silica sets the iron yield (fayalite slag takes 2 FeO per SiO2)."""
  S, P, _ = engines(); import importlib; C = importlib.import_module('engines.chemistry'); K_ = ST['bloomery']
  th = math.radians(m['open_deg']); v_stroke = 0.5 * m['board_l'] ** 2 * m['board_w'] * math.sin(th) * 0.85
  spm = spec.get('strokes_per_min', 30); rho = P.air_density(288.15); n = m.get('n_bellows', 2)
  air_l_min = v_stroke * spm * n * 1000; air_kg_h = air_l_min / 1000 * 60 * rho
  burn = C.combustion('charcoal', 1.0); coal_kg_h = air_kg_h / (burn['air_kg'] * K_['co_air_share'])
  A = math.pi * m['inner_r'] ** 2; rate = coal_kg_h / A
  P_w = coal_kg_h * burn['heat_J'] * K_['co_heat_share'] / 3600
  ro = m['inner_r'] + m['wall_t']; Q_w = 2 * math.pi * K_['clay_k_w_mk'] * m['shaft_h'] * K_['hot_dt_k'] / math.log(ro / m['inner_r'])
  fe_mw, o_mw, si_mw = 55.845, 15.999, 28.086   # g/mol
  fe_in = K_['ore_fe2o3'] * 2 * fe_mw / (2 * fe_mw + 3 * o_mw); fe_slag = K_['ore_sio2'] * 2 * fe_mw / (si_mw + 2 * o_mw)
  yld = max(0.0, fe_in - fe_slag); ore_kg = coal_kg_h * K_['run_h'] / K_['charcoal_per_ore']; bloom_kg = ore_kg * yld
  F_hand = K_['blast_pa'] * m['board_l'] * m['board_w'] / 2; hd = m['shaft_h'] / (2 * m['inner_r'])
  f = {'how': 'smelts iron', 'engine': 'chemistry.combustion(charcoal) to CO, physics.air_density, cylinder wall conduction, Fe2O3/SiO2 stoichiometry',
       'air_l_min': round(air_l_min), 'charcoal_kg_per_h': round(coal_kg_h, 1), 'burn_kg_m2_h': round(rate), 'heat_kw': round(P_w / 1000, 1), 'wall_loss_kw': round(Q_w / 1000, 1),
       'run_h': K_['run_h'], 'ore_kg': round(ore_kg), 'iron_yield': round(yld, 3), 'bloom_kg': round(bloom_kg, 1), 'hand_force_n': round(F_hand), 'h_over_d': round(hd, 2)}
  iss = []; lo, hi = K_['burn_kg_m2_h']
  if rate < lo: iss.append('the blast burns only %.0f kg/m2/h: the hearth runs cold and makes no bloom (needs %.0f+)' % (rate, lo))
  if rate > hi: iss.append('the blast burns %.0f kg/m2/h: the iron burns back into the slag (keep under %.0f)' % (rate, hi))
  if Q_w > K_['wall_loss_max_share'] * P_w: iss.append('the clay wall loses %.1f kW of %.1f: the hearth cannot hold smelting heat' % (Q_w / 1000, P_w / 1000))
  if not K_['h_over_d'][0] <= hd <= K_['h_over_d'][1]: iss.append('shaft %.1f times its bore: the ore %s' % (hd, 'reaches the hearth unreduced' if hd < K_['h_over_d'][0] else 'hangs up in the shaft'))
  if not K_['tuyere_z_m'][0] <= m['tuyere_z'] <= K_['tuyere_z_m'][1]: iss.append('tuyere %.2f m over the floor: the bloom has no room (%.2f-%.2f)' % ((m['tuyere_z'],) + tuple(K_['tuyere_z_m'])))
  if not K_['tuyere_deg'][0] <= m['tuyere_deg'] <= K_['tuyere_deg'][1]: iss.append('tuyere slopes %.0f deg: the blast misses the hearth' % m['tuyere_deg'])
  if m['tap_top'] >= m['tuyere_z']: iss.append('tapping arch reaches the tuyere: the blast blows out of the arch')
  if F_hand > 150: iss.append('pumping needs %.0f N: too hard to keep up (150)' % F_hand)
  if yld < 0.08: iss.append('the ore gives %.0f%% iron: the slag takes it all' % (yld * 100))
  return f, iss

def palisade(m, spec):
  """m: height_m (to the points), log_r, gap_m, embed_m, gate_w, leaf_kg, bar_b (its depth along the push), bar_h,
  bar_span (keeper to keeper), walk_z (walkway top). A crowd leaning on the wall bends each log as a cantilever from
  the trench; a ram's blow on the barred leaves is taken by the drawbar as a beam between its keepers (the ram's
  kinetic energy into the bar's bending spring: F = sqrt(2 E k), breaking at green oak's MOR, no safety factor for a
  blow); the walkway must let a defender see over the points yet keep their chest behind the logs."""
  S, P, _ = engines(); g = P.g0; K_ = ST['palisade']
  w = K_['crowd_n_per_m'] * (2 * m['log_r'] + m['gap_m']); Mc = w * K_['crowd_z_m']; I_l = math.pi * (2 * m['log_r']) ** 4 / 64
  sig_l = S.bending_stress(Mc, m['log_r'], I_l); allow_l = ST['materials']['pine']['mor_pa'] / ST['safety_factor']['natural_round_timber']
  E = P.prop('oak', 'youngs_modulus'); I_b = m['bar_h'] * m['bar_b'] ** 3 / 12; L = m['bar_span']; k = 48 * E * I_b / L ** 3
  E_ram = 0.5 * spec.get('ram_kg', 150.0) * spec.get('ram_ms', 2.5) ** 2; F_ram = math.sqrt(2 * E_ram * k)
  sig_b = S.bending_stress(F_ram * L / 4, m['bar_b'] / 2, I_b); mor_b = ST['materials']['oak']['mor_pa']
  mu = ST['friction']['wood_on_wood_dry']['mu']; F_open = mu * m['leaf_kg'] * g * 0.035 / max(m['gate_w'] / 2, 0.1) + K_['leaf_start_n']
  f = {'how': 'keeps people out', 'engine': 'structures.bending_stress (cantilever logs, beam bar), physics.prop(oak E), ram energy into the bar spring',
       'crowd_log_mpa': round(sig_l / 1e6, 2), 'log_allow_mpa': round(allow_l / 1e6, 1), 'ram_j': round(E_ram), 'ram_force_kn': round(F_ram / 1000, 1),
       'bar_stress_mpa': round(sig_b / 1e6, 1), 'bar_mor_mpa': round(mor_b / 1e6), 'leaf_kg': round(m['leaf_kg']), 'push_to_open_n': round(F_open),
       'embed_share': round(m['embed_m'] / m['height_m'], 2), 'eye_over_points_m': round(m['walk_z'] + K_['eye_m'] - m['height_m'], 2)}
  iss = []
  if m['height_m'] < K_['min_height_m']: iss.append('wall %.2f m: a man climbs over unaided (needs %.1f m)' % (m['height_m'], K_['min_height_m']))
  if m['gap_m'] > K_['max_gap_m']: iss.append('logs %.0f mm apart: a child or a spear gets through' % (m['gap_m'] * 1000))
  if 2 * m['log_r'] < K_['min_log_d_m']: iss.append('logs %.0f cm thick: an axe cuts through in minutes (%.0f cm+)' % (200 * m['log_r'], 100 * K_['min_log_d_m']))
  if m['embed_m'] < K_['embed_share'] * m['height_m']: iss.append('logs set %.2f m deep: under a third of their height, the wall leans over' % m['embed_m'])
  if sig_l > allow_l: iss.append('a crowd pushing bends each log %.1f MPa (allowable %.1f)' % (sig_l / 1e6, allow_l / 1e6))
  if sig_b > mor_b: iss.append('a ram blow snaps the drawbar: %.0f MPa (green oak breaks at %.0f)' % (sig_b / 1e6, mor_b / 1e6))
  if m['gate_w'] < K_['cart_w_m']: iss.append('gateway %.2f m: a cart needs %.1f m' % (m['gate_w'], K_['cart_w_m']))
  if m['leaf_kg'] > K_['leaf_max_kg']: iss.append('a gate leaf weighs %.0f kg: too heavy to swing by hand' % m['leaf_kg'])
  if m['walk_z'] + K_['eye_m'] < m['height_m'] + 0.05: iss.append('from the walkway a defender cannot see over the points')
  if m['walk_z'] + K_['chest_m'] > m['height_m']: iss.append('the walkway leaves a defender exposed above the chest')
  return f, iss

def dynamo(m, spec):
  """m: arm_r, arm_l, gap, pulley_r, shaft_r, rotor_kg. The field: the circuits engine's electromagnet (both coils in
  series, iron path + the two air gaps); the armature EMF: the drum-winding form of Faraday's law E = p Phi Z n / (60 a)
  (circuits.generator_emf on one turn gives the same N B A omega, kept as a cross-check); the armature copper's
  resistance from the engine's copper; the belt: Euler's capstan ratio on the leather; the shaft: torsion."""
  S, P, _ = engines(); import importlib; C = importlib.import_module('engines.circuits'); Mc = importlib.import_module('engines.machines'); K_ = ST['dynamo']
  n = spec['rpm']; w = n * 2 * math.pi / 60; p_ = spec['poles']; Z = spec['conductors']; a = spec['paths']
  ef = C.electromagnet(spec['field_turns'], spec['field_a'], K_['iron_len_m'], 2 * m['gap'], 1.0, mu_r=K_['mu_r']); B = ef['B_T']
  pole_area = K_['pole_arc'] * math.pi * 2 * m['arm_r'] * m['arm_l'] / p_; Phi = B * pole_area
  E = p_ * Phi * Z * n / (60 * a)
  one = C.generator_emf(1, B, 2 * m['arm_r'] * m['arm_l'], n)['peak_V']   # one full-pitch turn's peak EMF (N B A omega)
  I = spec['rated_a']; Ac = spec['conductor_mm2'] * 1e-6; Lc = Z * (m['arm_l'] + K_['end_turn_m']) / a
  Ra = C.wire('copper', Lc, math.sqrt(4 * Ac / math.pi), I / a)['R_ohm'] / a
  V = E - I * Ra - K_['brush_drop_v']; P_out = V * I; P_field = spec['field_a'] * V; P_cu = I ** 2 * Ra
  P_in = (P_out + P_field + P_cu + K_['brush_drop_v'] * I) / (1 - K_['mech_loss_share']); eta = P_out / P_in
  J = I / a / Ac; v_p = w * m['arm_r']; v_b = w * m['pulley_r']
  ef_ = math.exp(K_['belt_mu'] * math.pi); dT = P_in / v_b; T1 = dT * ef_ / (ef_ - 1); T1_allow = K_['belt_allow_n_mm2'] * spec['belt_w_mm'] * spec['belt_t_mm']
  Tq = P_in / w; tau = 16 * Tq / (math.pi * (2 * m['shaft_r']) ** 3)
  f = {'how': 'makes electricity', 'engine': 'circuits.electromagnet / generator_emf / wire(copper), machines.check_no_free_work, capstan belt, shaft torsion',
       'gap_b_t': round(B, 3), 'flux_wb': round(Phi, 4), 'emf_v': round(E, 1), 'one_turn_peak_v': round(one, 2), 'terminal_v': round(V, 1), 'output_kw': round(P_out / 1000, 2),
       'armature_ohm': round(Ra, 4), 'efficiency': round(eta, 3), 'current_density_a_mm2': round(J / 1e6, 2), 'rim_speed_ms': round(v_p, 1), 'belt_speed_ms': round(v_b, 1),
       'belt_tension_n': round(T1), 'belt_allow_n': round(T1_allow), 'shaft_tau_mpa': round(tau / 1e6, 1), 'input_kw': round(P_in / 1000, 2)}
  iss = []
  if B < K_['min_gap_b']: iss.append('the field gives only %.2f T in the gap: the coils are too weak for the iron and gap' % B)
  if V < spec['rated_v'] * 0.97: iss.append('it makes %.0f V at %d rpm under load, short of the %d V it is rated for' % (V, n, spec['rated_v']))
  if J > K_['j_max_a_mm2'] * 1e6: iss.append('armature copper carries %.1f A/mm2: it overheats (keep under %.0f)' % (J / 1e6, K_['j_max_a_mm2']))
  if v_p > K_['rim_max_ms']: iss.append('armature surface runs %.0f m/s: the bands would burst (%.0f)' % (v_p, K_['rim_max_ms']))
  if v_b > K_['belt_max_ms']: iss.append('belt runs %.0f m/s: it flaps and slips (keep under %.0f)' % (v_b, K_['belt_max_ms']))
  if T1 > T1_allow: iss.append('the belt is pulled with %.0f N: the leather allows %.0f' % (T1, T1_allow))
  if tau > K_['shaft_tau_pa']: iss.append('the shaft twists at %.0f MPa (allowable %.0f)' % (tau / 1e6, K_['shaft_tau_pa'] / 1e6))
  if not Mc.check_no_free_work(P_in, P_out): iss.append('the numbers make power from nothing')
  return f, iss

def stepping_stones(m, spec):
  """m: tops (each stone's top, measured by a ray down), xs (stone centres), bank_edges (x of each bank's top edge),
  water_z, bed_z, stone_w (smallest top width), stone_kg (lightest). A person crosses stone to stone: every stride
  (bank to stone, stone to stone) within a comfortable step; tops dry above the water and level enough to step;
  the stream's drag (0.5 rho v^2 Cd A on the stone's wetted face) can't slide a stone off its bed (friction on its
  weight less its buoyancy); a stone heavy enough not to rock under a person stepping onto its edge."""
  S, P, _ = engines(); g = P.g0; K_ = ST['stepping_stones']; rho_w = 1000.0
  pts = [m['bank_edges'][0]] + list(m['xs']) + [m['bank_edges'][1]]; strides = [abs(b - a) for a, b in zip(pts, pts[1:])]
  dry = [t - m['water_z'] for t in m['tops']]; steps = [abs(b - a) for a, b in zip(m['tops'], m['tops'][1:])]
  v = spec.get('flow_ms', 0.8); A = m['stone_w'] * (m['water_z'] - m['bed_z']); F_d = 0.5 * rho_w * v ** 2 * K_['cd'] * A
  vol = m['stone_kg'] / K_['stone_rho']; sub = (m['water_z'] - m['bed_z']) / max(1e-6, max(m['tops']) - m['bed_z'])
  F_f = K_['mu_bed'] * (m['stone_kg'] - rho_w * vol * sub) * g
  f = {'how': 'carries walkers across', 'engine': 'physics.g0, drag 0.5 rho v^2 Cd A against bed friction', 'strides_m': [round(s_, 2) for s_ in strides], 'tops_dry_m': [round(d, 3) for d in dry],
       'flow_ms': v, 'drag_n': round(F_d, 1), 'grip_n': round(F_f), 'stone_kg_min': round(m['stone_kg']), 'top_w_m': round(m['stone_w'], 2)}
  iss = []
  if max(strides) > K_['stride_max_m']: iss.append('a stride of %.2f m: too far to step (%.2f)' % (max(strides), K_['stride_max_m']))
  if min(dry) < K_['dry_min_m']: iss.append('a stone top only %.0f mm above the water: wet and slippery' % (min(dry) * 1000))
  if max(steps) > K_['level_max_m']: iss.append('tops differ by %.0f mm between stones: a trip' % (max(steps) * 1000))
  if m['stone_w'] < K_['top_w_min_m']: iss.append('a top %.2f m wide: a foot does not fit' % m['stone_w'])
  if F_f < K_['slide_sf'] * F_d: iss.append('the stream pushes %.0f N on a stone held by %.0f N: it walks downstream' % (F_d, F_f))
  if m['stone_kg'] < K_['stone_kg_min']: iss.append('a %.0f kg stone rocks underfoot' % m['stone_kg'])
  return f, iss

def aqueduct(m, spec):
  """m: span, ring_d, pier_t, spring_z, top_z, barrel_w, channel_w, wall_h, water_d. The channel's flow by Manning's
  formula on its gradient (spec); the arch ring against Heyman's least thickness for a semicircle under its own weight
  (t/R >= 0.106); a pier carries one bay of masonry and water (ashlar density, engine g) on its footing; a side wind
  on the tall narrow section against its weight about the leeward edge."""
  S, P, _ = engines(); g = P.g0; K_ = ST['aqueduct']; rho_s = spec.get('density', 2300)
  cw, d_ = m['channel_w'], m['water_d']; A = cw * d_; Rh = A / (cw + 2 * d_); slope = spec['gradient']
  v = Rh ** (2 / 3) * math.sqrt(slope) / K_['manning_n']; Q = A * v * 86400
  R = m['span'] / 2; Rm = R + m['ring_d'] / 2; bay = m['span'] + m['pier_t']
  arch_void = math.pi * R ** 2 / 2 + 2 * R * m['spring_z']
  vol_bay = bay * m['top_z'] * m['barrel_w'] - arch_void * m['barrel_w'] + 2 * (m['barrel_w'] - cw) / 2 * m['wall_h'] * bay
  W_bay = (vol_bay * rho_s + A * bay * 1000) * g; foot = m['pier_t'] * m['barrel_w']; sig = W_bay / foot
  allow = ST['bridges']['sandstone_compress_pa'] / ST['safety_factor']['stone_compression']; soil = ST['walls']['soil_bearing_pa'] * K_['footing_spread']
  q = 0.5 * 1.225 * spec.get('design_wind_ms', 30) ** 2; Fw = q * 1.3 * bay * (m['top_z'] + m['wall_h']) * K_['solid_share']
  Mo = Fw * (m['top_z'] + m['wall_h']) / 2; Mr = W_bay * m['barrel_w'] / 2; sf = Mr / Mo
  f = {'how': 'carries water', 'engine': 'physics.g0; Manning flow, Heyman least ring thickness, pier bearing, wind overturning', 'gradient': slope,
       'flow_ms': round(v, 2), 'flow_m3_day': round(Q), 'freeboard_m': round(m['wall_h'] - d_, 2), 'ring_t_over_r': round(m['ring_d'] / Rm, 3),
       'pier_stress_kpa': round(sig / 1000), 'stone_allow_kpa': round(allow / 1000), 'ground_allow_kpa': round(soil / 1000), 'wind_sf': round(sf, 2)}
  iss = []
  if v < K_['v_min']: iss.append('water creeps at %.2f m/s: silt settles and chokes the channel' % v)
  if v > K_['v_max']: iss.append('water races at %.2f m/s: it scours the lining' % v)
  if Q < spec.get('demand_m3_day', 2000): iss.append('it carries %.0f m3 a day, short of the %d the town needs' % (Q, spec.get('demand_m3_day', 2000)))
  if m['wall_h'] - d_ < K_['freeboard_m']: iss.append('only %.2f m of channel wall above the water: it overflows' % (m['wall_h'] - d_))
  if m['ring_d'] / Rm < K_['heyman_t_r']: iss.append("arch ring t/R %.3f under Heyman's 0.106: the arch folds" % (m['ring_d'] / Rm))
  if sig > allow: iss.append('a pier is crushed at %.0f kPa (stone allows %.0f)' % (sig / 1000, allow / 1000))
  if sig > soil: iss.append('a pier presses %.0f kPa on its footing: the ground gives (%.0f)' % (sig / 1000, soil / 1000))
  if sf < ST['walls']['overturn_sf']: iss.append('a side gale overturns it: safety %.2f (need %.1f)' % (sf, ST['walls']['overturn_sf']))
  return f, iss

def hand_press(m, spec):
  """m: crank_r, toggle_a, toggle_l, pull_deg, bar_l, forme_m2, head_span, head_b, head_h, bed_kg, drum_r. The toggle: the
  platen drop for each degree of bar shrinks to nothing as the toggle straightens, so by virtual work the force on the
  platen near the end of the pull is (pull x bar) / (dz/dphi): checked a few degrees short of straight. The head carries
  that force between the cheeks as a beam (engine bending stress, cast iron); the rounce winds the bed against the
  ribs' friction."""
  S, P, _ = engines(); K_ = ST['press']; Lm = ST['lamps']; g = P.g0
  r, a, L = m['crank_r'], m['toggle_a'], m['toggle_l']
  vz = lambda ph: math.sqrt(max(0.0, L * L - ((r * math.cos(ph) - a) ** 2 + (r * math.sin(ph)) ** 2)))
  ph0 = math.radians(m['pull_deg']); trv = vz(0.0) - vz(ph0); ps = math.radians(K_['stop_deg']); h = 1e-4
  dz = abs(vz(ps + h) - vz(ps - h)) / (2 * h); Fp = K_['pull_n'] * m['bar_l'] / max(dz, 1e-9)
  need = m['forme_m2'] * K_['face_share'] * K_['impression_pa']
  I = S.rect_I(m['head_b'], m['head_h']); sig = S.bending_stress(Fp * m['head_span'] / 4, m['head_h'] / 2, I); allow = Lm['cast_iron_uts_pa'] / Lm['brittle_sf']
  Fh = K_['mu_bed'] * m['bed_kg'] * g * m['drum_r'] / K_['rounce_arm_m']
  f = {'how': 'prints a sheet', 'engine': 'virtual work on the toggle; structures.rect_I/bending_stress', 'platen_travel_mm': round(trv * 1000, 1), 'platen_force_kn': round(Fp / 1000, 1),
       'needed_kn': round(need / 1000, 1), 'head_stress_mpa': round(sig / 1e6, 1), 'allow_mpa': round(allow / 1e6, 1), 'rounce_hand_n': round(Fh, 1)}
  iss = []
  if Fp < need: iss.append('the pull gives %.0f kN on the platen, a forme this size needs %.0f' % (Fp / 1000, need / 1000))
  if sig > allow: iss.append('the head bends %.0f MPa under the impression (cast iron allows %.0f): it would crack' % (sig / 1e6, allow / 1e6))
  lo, hi = K_['travel_m']
  if not lo <= trv <= hi: iss.append('platen travels %.0f mm (needs %.0f-%.0f)' % (trv * 1000, lo * 1000, hi * 1000))
  if Fh > ST['people']['crank_force_sustained_n']: iss.append('the rounce needs %.0f N at its handle' % Fh)
  return f, iss


def animal_mill(m, spec):
  """m: sweep_r, push_r, bar_z, bar_r, socket_out, runner_kg, cone_deg (half angle), grind_r (mean radius of the grinding
  band), hopper_m3. The animal's sustained draught (share of its weight, engine g) at the sweep's end against the
  runner's grinding friction (its weight pressed on the cone: N = W / sin(half angle)); the sweep bar as a cantilever
  (engine bending stress, oak); meal from the power by the energy grinding takes; the hopper's hours."""
  S, P, _ = engines(); g = P.g0; K_ = ST['animal_mill']
  Fp = K_['pull_share'] * spec['animal_kg'] * g; v = spec['walk_ms']; Pw = Fp * v; T_av = Fp * m['sweep_r']
  a = math.radians(m['cone_deg']); W = m['runner_kg'] * g; T_need = K_['mu_grain'] * W / math.sin(a) * m['grind_r']
  d = 2 * m['bar_r']; I = math.pi * d ** 4 / 64; sig = S.bending_stress(Fp * (m['sweep_r'] - m['socket_out']), d / 2, I)
  allow = ST['materials']['oak']['mor_pa'] / ST['safety_factor']['sawn_or_hewn_timber']
  rpm = v / (2 * math.pi * m['sweep_r']) * 60; meal = Pw / ST['milling']['grind_wh_per_kg']; hours = m['hopper_m3'] * K_['grain_rho'] / max(meal, 1e-6)
  f = {'how': 'grinds', 'engine': 'physics.g0; structures.bending_stress; draught vs grinding friction on the cone', 'pull_n': round(Fp), 'power_w': round(Pw),
       'torque_avail_nm': round(T_av), 'torque_need_nm': round(T_need), 'runner_rpm': round(rpm, 1), 'meal_kg_per_h': round(meal, 1), 'hopper_hours': round(hours, 1),
       'bar_stress_mpa': round(sig / 1e6, 1), 'allow_mpa': round(allow / 1e6, 1), 'runner_kg': round(m['runner_kg'])}
  iss = []
  if T_need > T_av: iss.append('the runner needs %.0f N m to turn, the animal gives %.0f at the bar' % (T_need, T_av))
  if sig > allow: iss.append('the sweep bar bends %.0f MPa at its socket (oak allows %.0f): it snaps' % (sig / 1e6, allow / 1e6))
  if m['sweep_r'] < K_['track_r_min']: iss.append('the animal walks a %.2f m circle: too tight for its legs' % m['sweep_r'])
  if m['push_r'] < K_['push_r_min']: iss.append('the push bar is %.2f m: no room for a person to lean into it and walk round' % m['push_r'])
  lo, hi = K_['harness_z']
  if not lo <= m['bar_z'] <= hi: iss.append('the sweep bar is %.2f m up: no harness reaches it' % m['bar_z'])
  if meal < spec.get('meal_min_kg_h', K_['meal_min_kg_h']): iss.append('only %.1f kg of meal an hour' % meal)
  if hours < K_['hopper_hours_min']: iss.append('the hopper runs dry in %.1f h' % hours)
  return f, iss


def oil_derrick(m, spec):
  """m: head_arm, tail_arm, crank_r, beam_b, beam_h, leg_b, girt_gap, derrick_h, base_half, top_half, total_kg. Cable-tool
  drilling: the tools and the line hang from the beam head; each stroke lifts them the stroke height and drops them
  (peak pull ~2x the hanging weight); the engine's belt must give that work at the stroke rate; the beam bends over
  the samson post (engine bending stress, pine); pulling the tools out loads the crown with both runs of the line
  and each leg buckles (Euler) between girts; a side gale on the lattice against the derrick's weight."""
  S, P, _ = engines(); g = P.g0; K_ = ST['derrick']; E = P.prop('pine', 'youngs_modulus')
  W = (spec['tools_kg'] + spec['cable_kg_m'] * spec['depth_m']) * g; sw = math.asin(min(1.0, m['crank_r'] / m['tail_arm'])); stroke = 2 * m['head_arm'] * math.sin(sw)
  n = spec['strokes_min']; Pw = W * stroke * n / 60 / K_['drive_eff']
  Mb = W * K_['impact_factor'] * m['head_arm']; I = S.rect_I(m['beam_b'], m['beam_h']); sig = S.bending_stress(Mb, m['beam_h'] / 2, I)
  allow = ST['materials']['pine']['mor_pa'] / ST['safety_factor']['sawn_or_hewn_timber']
  lean = math.atan((m['base_half'] - m['top_half']) * math.sqrt(2) / m['derrick_h'])
  Pleg = 2 * W * K_['pull_factor'] / 4 / math.cos(lean); Il = m['leg_b'] ** 4 / 12; Pcr = math.pi ** 2 * E * Il / m['girt_gap'] ** 2
  q = 0.5 * 1.225 * K_['wind_ms'] ** 2; A = K_['lattice_share'] * (m['base_half'] + m['top_half']) * m['derrick_h']; Mo = q * 1.3 * A * m['derrick_h'] * 0.45
  # the two windward guys pull down and upwind at their working load (wind square to a face: each guy at 45 deg to it)
  zg, dg = m['guy_z'], m['guy_d']; ag = m['base_half'] - (m['base_half'] - m['top_half']) * zg / m['derrick_h']; hz = dg - ag * math.sqrt(2)
  al = math.atan2(zg, hz); Tg = spec.get('guy_break_n', 0) / K_['guy_sf']
  Mg = 2 * Tg * (math.cos(al) / math.sqrt(2) * zg + math.sin(al) * (m['base_half'] + ag)) if m.get('n_guys', 0) >= 4 else 0.0
  Mr = m['total_kg'] * g * m['base_half'] + Mg; sf = Mr / Mo
  Fpit = W * K_['impact_factor'] * m['head_arm'] / m['tail_arm']
  f = {'how': 'drills', 'engine': 'physics.g0, matter E(pine); structures.rect_I/bending_stress; Euler buckling; wind', 'hang_kn': round(W / 1000, 1), 'stroke_m': round(stroke, 2),
       'strokes_min': n, 'power_kw': round(Pw / 1000, 1), 'engine_kw': spec['engine_kw'], 'beam_stress_mpa': round(sig / 1e6, 1), 'allow_mpa': round(allow / 1e6, 1),
       'leg_load_kn': round(Pleg / 1000, 1), 'leg_buckle_kn': round(Pcr / 1000), 'pitman_kn': round(Fpit / 1000, 1), 'wind_sf': round(sf, 2)}
  iss = []
  if Pw > spec['engine_kw'] * 1000: iss.append('drilling takes %.1f kW, the engine gives %.0f' % (Pw / 1000, spec['engine_kw']))
  if sig > allow: iss.append('the walking beam bends %.0f MPa over the samson post (pine allows %.0f): it breaks' % (sig / 1e6, allow / 1e6))
  if Pleg * K_['euler_sf'] > Pcr: iss.append('a leg carries %.0f kN pulling the tools, it buckles at %.0f between girts' % (Pleg / 1000, Pcr / 1000))
  lo, hi = K_['stroke_m']
  if not lo <= stroke <= hi: iss.append('a %.2f m stroke (drilling needs %.1f-%.1f)' % (stroke, lo, hi))
  lo, hi = K_['strokes_min']
  if not lo <= n <= hi: iss.append('%d strokes a minute (%d-%d drills)' % (n, lo, hi))
  if sf < K_['overturn_sf']: iss.append('a gale overturns the derrick: safety %.2f (need %.1f)' % (sf, K_['overturn_sf']))
  return f, iss


def anvil(m, spec):
  """m: anvil_kg, stump_kg, face_z, stump_r. The blow: of a hammer's energy a share m/(m+M) goes into moving the anvil
  instead of the work (inelastic momentum, engine g only for weight); the face at the smith's knuckle height; a sideways
  shove at the face against the anvil and stump's weight about the stump's foot edge."""
  S, P, _ = engines(); g = P.g0; K_ = ST['anvil']; mh = spec['hammer_kg']; M = m['anvil_kg']
  kept = M / (M + mh); Wt = (M + m['stump_kg']) * g; sf = Wt * m['stump_r'] / (300.0 * m['face_z'])
  f = {'how': 'takes the blows', 'engine': 'momentum (blow energy kept), weight vs a side shove (physics.g0)', 'anvil_kg': round(M, 1), 'hammer_kg': mh,
       'mass_ratio': round(M / mh, 1), 'energy_to_work': round(kept, 3), 'face_z_m': round(m['face_z'], 3), 'tip_sf': round(sf, 2)}
  iss = []
  if M / mh < K_['mass_ratio_min']: iss.append('anvil only %.0fx the hammer: it bounces and soaks the blow' % (M / mh))
  lo, hi = K_['face_z']
  if not lo <= m['face_z'] <= hi: iss.append('the face is %.2f m up: not at the smith\'s knuckle height' % m['face_z'])
  if sf < K_['tip_sf']: iss.append('a side blow tips anvil and stump over: safety %.2f' % sf)
  return f, iss


def town_gate(m, spec):
  """m: gate_w, head_m (passage headroom), wall_h, wall_t, ring_d, leaf_kg, bar_b, bar_h. The wall stands on its spread
  footing (ashlar weight, engine g, against firm ground x spread); the arch ring against Heyman's least thickness;
  a ram's blow on the shut leaves goes into the drawbar spanning the passage between its pocket and socket (ram energy
  into the bar's bending spring as for the palisade, green oak MOR); a loaded wagon must clear the passage."""
  S, P, _ = engines(); g = P.g0; K_ = ST['town_gate']; rho = spec.get('density', 2300)
  sig_f = rho * g * m['wall_h']; soil = ST['walls']['soil_bearing_pa'] * K_['footing_spread']
  R = m['gate_w'] / 2; Rm = R + m['ring_d'] / 2
  E = P.prop('oak', 'youngs_modulus'); I_b = m['bar_h'] * m['bar_b'] ** 3 / 12; L = m['gate_w']; k = 48 * E * I_b / L ** 3
  E_ram = 0.5 * spec.get('ram_kg', 400.0) * spec.get('ram_ms', 3.0) ** 2; F_ram = math.sqrt(2 * E_ram * k); sig_b = S.bending_stress(F_ram * L / 4, m['bar_b'] / 2, I_b)
  mor = ST['materials']['oak']['mor_pa']
  f = {'how': 'keeps a town', 'engine': 'physics.g0, prop(oak E); structures.bending_stress; Heyman ring; footing bearing', 'footing_kpa': round(sig_f / 1000), 'ground_allow_kpa': round(soil / 1000),
       'ring_t_over_r': round(m['ring_d'] / Rm, 3), 'ram_j': round(E_ram), 'ram_force_kn': round(F_ram / 1000, 1), 'bar_stress_mpa': round(sig_b / 1e6, 1), 'bar_mor_mpa': round(mor / 1e6),
       'leaf_kg': round(m['leaf_kg']), 'passage_w_m': round(m['gate_w'], 2), 'headroom_m': round(m['head_m'], 2)}
  iss = []
  if sig_f > soil: iss.append('the wall presses %.0f kPa on its footing: the ground gives (%.0f)' % (sig_f / 1000, soil / 1000))
  if m['ring_d'] / Rm < ST['aqueduct']['heyman_t_r']: iss.append("arch ring t/R %.3f under Heyman's 0.106: the arch folds" % (m['ring_d'] / Rm))
  if sig_b > mor: iss.append('a ram blow snaps the drawbar: %.0f MPa (green oak breaks at %.0f)' % (sig_b / 1e6, mor / 1e6))
  if m['gate_w'] < K_['cart_w_m']: iss.append('passage %.2f m: a wagon needs %.1f m' % (m['gate_w'], K_['cart_w_m']))
  if m['head_m'] < K_['cart_h_m']: iss.append('%.2f m under the arch: a loaded wagon needs %.1f m' % (m['head_m'], K_['cart_h_m']))
  if m['wall_h'] < K_['min_height_m']: iss.append('wall %.1f m: ladders top it easily' % m['wall_h'])
  if m['wall_t'] < K_['slender_min'] * m['wall_h']: iss.append('wall %.2f m thick for %.1f m high: too slender to stand a ram or earth behind it' % (m['wall_t'], m['wall_h']))
  if m['leaf_kg'] > K_['leaf_max_kg']: iss.append('a leaf weighs %.0f kg: no one swings it' % m['leaf_kg'])
  return f, iss


def tower_crane(m, spec):
  """m: total_kg, dead_moment_kgm (sum of mass x its reach from the mast axis, + toward the jib), tip_r, footing_half,
  footing_area, mast_b, panel, jib_h, slew_kg (everything above the mast top). Stability: with the rated tip load (x the
  hoisting dynamic factor) and unloaded the crane must stand on its footing's edge with margin; the mast's chords and
  the jib's bottom chords as round steel tubes (engine tube area/I) against yield and Euler buckling between lacing
  panels; the hoist's motor against the heaviest lift; the load chart stays within the tip moment; footing bearing."""
  S, P, _ = engines(); g = P.g0; K_ = ST['tower_crane']; E = P.prop('steel', 'youngs_modulus')
  A = S.tube_area(spec['chord_D'], spec['chord_t']); I = S.tube_I(spec['chord_D'], spec['chord_t']); allow = K_['steel_yield_pa'] / K_['steel_sf']
  Lt = (spec['tip_kg'] + spec['trolley_kg'] + spec['hook_kg']) * K_['dyn_factor']
  M_fwd = m['dead_moment_kgm'] + Lt * m['tip_r']; M_back = m['dead_moment_kgm']; Mr = (m['total_kg'] + Lt) * m['footing_half']; Mr0 = m['total_kg'] * m['footing_half']
  sf_f = Mr / max(M_fwd, 1e-6) if M_fwd > 0 else 99.0; sf_b = Mr0 / max(-M_back, 1e-6) if M_back < 0 else 99.0
  Mmast = max(abs(M_fwd), abs(M_back)) * g; Nch = (m['slew_kg'] + Lt) * g / 4 + Mmast / (2 * m['mast_b']); sig_m = Nch / A; Pcr_m = S.euler_buckling(E, I, m['panel'])
  M_jib = Lt * g * m['tip_r'] + m['jib_kg'] * g * m['tip_r'] / 2; Njb = M_jib / m['jib_h'] / 2; sig_j = Njb / A; Pcr_j = S.euler_buckling(E, I, m['jib_panel'])
  Php = spec['max_kg'] * g * spec['hoist_ms'] / K_['hoist_eff']; q = (m['total_kg'] + Lt) * g / m['footing_area']
  f = {'how': 'lifts', 'engine': 'physics.g0, prop(steel E); structures.tube_area/tube_I/euler_buckling; moments about the footing edge', 'tip_load_kg': spec['tip_kg'],
       'stability_loaded': round(sf_f, 2), 'stability_unloaded': round(sf_b, 2), 'mast_chord_kn': round(Nch / 1000), 'mast_chord_mpa': round(sig_m / 1e6), 'mast_buckle_kn': round(Pcr_m / 1000),
       'jib_chord_kn': round(Njb / 1000), 'jib_chord_mpa': round(sig_j / 1e6), 'allow_mpa': round(allow / 1e6), 'hoist_kw': round(Php / 1000, 1), 'motor_kw': spec['hoist_kw'], 'footing_kpa': round(q / 1000)}
  iss = []
  if sf_f < K_['overturn_sf']: iss.append('with %.0f kg at the tip it tips forward: safety %.2f' % (spec['tip_kg'], sf_f))
  if sf_b < K_['overturn_sf']: iss.append('unloaded, the counterweights tip it backward: safety %.2f' % sf_b)
  if sig_m > allow or Nch * 2 > Pcr_m: iss.append('a mast chord carries %.0f kN (%.0f MPa; buckles at %.0f kN)' % (Nch / 1000, sig_m / 1e6, Pcr_m / 1000))
  if sig_j > allow or Njb * 2 > Pcr_j: iss.append('the jib chords carry %.0f kN at the root (%.0f MPa; buckle at %.0f kN)' % (Njb / 1000, sig_j / 1e6, Pcr_j / 1000))
  if Php > spec['hoist_kw'] * 1000: iss.append('hoisting %.0f kg needs %.0f kW, the motor gives %.0f' % (spec['max_kg'], Php / 1000, spec['hoist_kw']))
  if spec['max_kg'] * spec['max_r'] > spec['tip_kg'] * m['tip_r'] * 1.05: iss.append('the load chart (%.0f kg at %.0f m) asks more moment than the tip rating' % (spec['max_kg'], spec['max_r']))
  if q > K_['ground_pa']: iss.append('the footing presses %.0f kPa: the ground gives' % (q / 1000))
  return f, iss


def quay_wall(m, spec):
  """m: wall_h, base_w, top_w, batter, wall_kn_m (weight per metre run), water_z (mid tide), bollard_d. A gravity retaining
  wall per metre run (Rankine active pressure from the fill and the quay's surcharge, plus water standing a metre higher
  in the fill than the tide outside at low water; the wall's own weight, buoyant below the water): sliding, overturning
  about the toe and toe pressure on the bed; the coping above the highest tide; a ship's line on a cast-iron bollard
  bending it at its root."""
  S, P, _ = engines(); g = P.g0; K_ = ST['quay']; Lm = ST['lamps']
  H, B = m['wall_h'], m['base_w']; phi = math.radians(spec['phi_deg']); Ka = (1 - math.sin(phi)) / (1 + math.sin(phi)); gs = spec['fill_kn_m3'] * 1000; q = spec['surcharge_kpa'] * 1000
  hw = K_['tidal_lag_m']; gw = 1000 * g
  Pa = 0.5 * Ka * gs * H * H + Ka * q * H + 0.5 * gw * hw * hw; Mo = 0.5 * Ka * gs * H * H * H / 3 + Ka * q * H * H / 2 + 0.5 * gw * hw * hw * hw / 3
  W = m['wall_kn_m'] * 1000 + m.get('wedge_kn_m', 0) * 1000; Mr = m['wall_kn_m'] * 1000 * m['wall_xg'] + m.get('wedge_kn_m', 0) * 1000 * m.get('wedge_xg', 0); N = W   # the fill standing on the battered back rides on the wall
  sl = K_['mu_base'] * N / Pa; ov = Mr / Mo; e = B / 2 - (Mr - Mo) / N; qt = N / B * (1 + 6 * e / B) if e <= B / 6 else 2 * N / (3 * (B / 2 - e))
  fb = H - spec['high_water_z']
  Fl = spec['line_pull_kn'] * 1000; d = m['bollard_d']; sig = Fl * 0.35 / (math.pi * d ** 3 / 32); allow = Lm['cast_iron_uts_pa'] / Lm['brittle_sf']
  f = {'how': 'holds the quay', 'engine': 'physics.g0; Rankine earth pressure, retaining wall sliding/overturning/bearing; bollard root bending', 'earth_push_kn_m': round(Pa / 1000, 1),
       'wall_kn_m': round(m['wall_kn_m'], 1), 'fill_on_back_kn_m': round(m.get('wedge_kn_m', 0), 1), 'sliding_sf': round(sl, 2), 'overturn_sf': round(ov, 2), 'toe_kpa': round(qt / 1000), 'freeboard_m': round(fb, 2), 'bollard_mpa': round(sig / 1e6, 1), 'allow_mpa': round(allow / 1e6, 1)}
  iss = []
  if sl < K_['sliding_sf']: iss.append('the fill pushes the wall out along its bed: sliding safety %.2f' % sl)
  if ov < K_['overturn_sf']: iss.append('the fill tips the wall over its toe: safety %.2f' % ov)
  if qt > K_['bearing_pa']: iss.append('the toe presses %.0f kPa on its bed (allows %.0f)' % (qt / 1000, K_['bearing_pa'] / 1000))
  if fb < K_['freeboard_min_m']: iss.append('the coping is %.2f m above the highest tide: waves wash the quay' % fb)
  if sig > allow: iss.append('a ship\'s line snaps the bollard at its root: %.0f MPa (cast iron %.0f)' % (sig / 1e6, allow / 1e6))
  return f, iss


def oil_pipeline(m, spec):
  """m: pipe_d, pipe_t (measured from the model), span_m (longest between supports), pipe_kg_m, col_A, col_I, col_h,
  footing_m2, footing_kg, shoe_l, beam_b, wheel_r. The line holds its operating pressure (hoop stress, ASME B31.4);
  full of crude it spans its supports (bending + longitudinal pressure stress, sag); the H-frame columns carry the
  reaction (Euler) on footings the ground bears; the shoes stay on their beams while the line grows and shrinks between
  anchors; the crude flows at a sensible speed and pump stations come a sensible distance apart (Darcy-Weisbach with
  Swamee-Jain friction); and one person turns the block valve through its gearing once the bypass has equalised it."""
  S, P, _ = engines(); g = P.g0; K_ = ST['pipeline']; E = P.prop('steel', 'youngs_modulus')
  D, t, L = m['pipe_d'], m['pipe_t'], m['span_m']; Di = D - 2 * t; p_ = spec['mop_mpa'] * 1e6; rho = spec['oil_rho']
  sh = p_ * D / (2 * t); sl = p_ * D / (4 * t)
  w = (m['pipe_kg_m'] + rho * math.pi / 4 * Di * Di) * g
  I = S.tube_I(D, t); Z = I / (D / 2); M = w * L * L / 10; sb = M / Z; sag = 5 * w * L ** 4 / (384 * E * I)
  Rr = 1.1 * w * L; Pc = Rr / 2 + m.get('beam_kg', 0) * g / 2; Pcr = S.euler_buckling(E, m['col_I'], K_['col_K'] * m['col_h'])
  q = (Pc + m['footing_kg'] * g) / m['footing_m2']
  mv = K_['alpha_per_k'] * spec['dT_k'] * spec['anchor_spacing_m'] / 2; seat = m['shoe_l'] / 2 - m['beam_b'] / 2
  A = math.pi / 4 * Di * Di; v = spec['throughput_m3_s'] / A; Re = v * Di / spec['oil_nu']
  f_ = 0.25 / math.log10(K_['roughness_m'] / (3.7 * Di) + 5.74 / Re ** 0.9) ** 2
  dpdx = f_ * rho * v * v / (2 * Di); km = (p_ - K_['suction_min_pa']) / dpdx / 1000; kw = spec['throughput_m3_s'] * (p_ - K_['suction_min_pa']) / K_['pump_eff'] / 1000
  dP = spec['equalised_dp_bar'] * 1e5; Tv = K_['breakaway'] * K_['seat_mu'] * dP * A * Di / 2 * 1.25   # seats + trunnion bearings (x1.25)
  Tw = Tv / (spec['gear_ratio'] * K_['gear_eff']); Fr = Tw / m['wheel_r']; turns = spec['gear_ratio'] / 4
  f = {'how': 'carries crude oil', 'engine': 'physics.g0, prop(steel E); structures.tube_I/euler_buckling; Barlow hoop stress, continuous-beam spans, Darcy-Weisbach/Swamee-Jain, worm-gear valve effort',
       'hoop_mpa': round(sh / 1e6), 'hoop_allow_mpa': round(K_['hoop_factor'] * K_['smys_pa'] / 1e6), 'span_m': round(L, 2), 'span_bending_mpa': round(sb / 1e6, 1),
       'long_mpa': round((sl + sb) / 1e6), 'long_allow_mpa': round(K_['long_factor'] * K_['smys_pa'] / 1e6), 'sag_mm': round(sag * 1000, 1), 'support_kn': round(Rr / 1000),
       'column_buckle_sf': round(Pcr / Pc, 1), 'footing_kpa': round(q / 1000), 'thermal_move_mm': round(mv * 1000), 'shoe_seat_mm': round(seat * 1000),
       'flow_ms': round(v, 2), 'reynolds': round(Re), 'friction': round(f_, 4), 'loss_kpa_km': round(dpdx, 1), 'station_km': round(km), 'station_kw': round(kw),
       'barrels_day': round(spec['throughput_m3_s'] * 86400 / 0.158987), 'valve_knm': round(Tv / 1000, 1), 'rim_n': round(Fr), 'wheel_turns': round(turns)}
  iss = []
  if sh > K_['hoop_factor'] * K_['smys_pa']: iss.append('the line bursts its design limit: hoop stress %.0f MPa (allowed %.0f)' % (sh / 1e6, K_['hoop_factor'] * K_['smys_pa'] / 1e6))
  if sl + sb > K_['long_factor'] * K_['smys_pa']: iss.append('full of crude the line overstresses between supports: %.0f MPa along it (allowed %.0f)' % ((sl + sb) / 1e6, K_['long_factor'] * K_['smys_pa'] / 1e6))
  if sag > L / K_['sag_ratio']: iss.append('the line sags %.0f mm between supports (allowed %.0f)' % (sag * 1000, L / K_['sag_ratio'] * 1000))
  if Pcr / Pc < K_['col_buckle_sf']: iss.append('a support column buckles under the line: safety %.1f' % (Pcr / Pc))
  if q > K_['soil_pa']: iss.append('a support footing presses %.0f kPa: the ground gives' % (q / 1000))
  if seat < mv: iss.append('the shoes walk off their beams as the line grows %.0f mm (seat %.0f mm)' % (mv * 1000, seat * 1000))
  if not K_['v_min_ms'] <= v <= K_['v_max_ms']: iss.append('the crude runs at %.2f m/s (sensible %.0f-%.0f)' % (v, K_['v_min_ms'], K_['v_max_ms']))
  if km < K_['station_min_km']: iss.append('pump stations would be every %.0f km: the line is too small for its flow' % km)
  if Fr > K_['rim_force_max_n']: iss.append('turning the valve takes %.0f N on the rim: one person cannot' % Fr)
  return f, iss


def dish_antenna(m, spec):
  """m: dish_d, depth_m, el_kg + el_cg_m (the dish's centre of mass from its elevation axis), total_kg, el_axis_z,
  footing_half, footing_m2, pedestal_r. Radio: aperture gain with Ruze surface loss, beamwidth, and the data rate a
  distant probe's downlink gives through it (free-space loss, noise temperature, required Eb/N0). Drives: the elevation
  motor holds the out-of-balance and the operating wind and slews at the tracking rate. Storm: stowed at the zenith in
  the survival wind it neither tips over its footing nor cracks its concrete pedestal; the ground bears it."""
  S, P, _ = engines(); g = P.g0; K_ = ST['dish']; rho_a = 1.225; c0 = 299792458.0
  D = m['dish_d']; lam = c0 / (spec['freq_ghz'] * 1e9); eps = spec['surface_rms_mm'] / 1000
  ruze = math.exp(-(4 * math.pi * eps / lam) ** 2); G = spec['aperture_eff'] * ruze * (math.pi * D / lam) ** 2; bw = 70 * lam / D
  Pr = spec['probe_tx_w'] * 10 ** (spec['probe_gain_dbi'] / 10) * G * (lam / (4 * math.pi * spec['probe_dist_m'])) ** 2
  rate = Pr / (K_['boltzmann'] * spec['system_temp_k']) / 10 ** (spec['ebn0_req_db'] / 10)
  A = math.pi * D * D / 4; q = 0.5 * rho_a * spec['op_wind_ms'] ** 2
  Tu = m['el_kg'] * g * m['el_cg_m']; Tw = K_['cm_wind'] * q * A * D; w = math.radians(spec['slew_deg_s']); kw = (Tu + Tw) * w / K_['drive_eff'] / 1000
  qs = 0.5 * rho_a * spec['survival_wind_ms'] ** 2; Fs = qs * K_['cd_stow'] * D * (m['depth_m'] + 0.5); hs = m['el_axis_z'] + m['depth_m']
  Mo = Fs * hs; Mr = m['total_kg'] * g * m['footing_half']; sf = Mr / Mo
  B = 2 * m['footing_half']; qb = m['total_kg'] * g / m['footing_m2'] + Mo / (B ** 3 / 6)
  rp = m['pedestal_r']; Mp = Fs * (hs - 0.6); Np = (m['total_kg'] * 0.45) * g; st = Mp / (math.pi * rp ** 3 / 4) - Np / (math.pi * rp * rp)
  f = {'how': 'listens to craft far away', 'engine': 'physics.g0; aperture gain + Ruze, free-space link budget, drive torque, storm overturning', 'wavelength_mm': round(lam * 1000, 1),
       'gain_dbi': round(10 * math.log10(G), 1), 'beamwidth_deg': round(bw, 3), 'surface_loss_db': round(-10 * math.log10(ruze), 2), 'downlink_kbps': round(rate / 1000),
       'out_of_balance_knm': round(Tu / 1000, 1), 'wind_knm': round(Tw / 1000, 1), 'el_drive_kw': round(kw, 2), 'storm_force_kn': round(Fs / 1000), 'storm_tip_sf': round(sf, 2),
       'footing_kpa': round(qb / 1000), 'pedestal_tension_mpa': round(st / 1e6, 2)}
  iss = []
  if eps > K_['ruze_frac'] * lam: iss.append('the surface is too rough for its wavelength: %.1f mm rms (limit %.1f)' % (eps * 1000, K_['ruze_frac'] * lam * 1000))
  if rate < spec['min_rate_bps']: iss.append('the probe\'s signal is too faint: %.0f kbps (need %.0f)' % (rate / 1000, spec['min_rate_bps'] / 1000))
  if kw > spec['el_drive_kw']: iss.append('the elevation drive cannot hold the dish: needs %.1f kW (motor %.1f)' % (kw, spec['el_drive_kw']))
  if sf < K_['survival_sf']: iss.append('a storm tips the antenna over its footing: safety %.2f' % sf)
  if qb > K_['soil_pa']: iss.append('the footing presses %.0f kPa in a storm: the ground gives' % (qb / 1000))
  if st > K_['concrete_ft_pa']: iss.append('a storm cracks the pedestal at its foot: %.1f MPa tension' % (st / 1e6))
  return f, iss


def line_shaft(m, spec):
  """m: motor/drive/lathe/cone/grinder pulley radii and wheel radius, the three belts' centre distances and widths,
  shaft_d, span_m (longest between hangers), heavy_kg (the heaviest pulley). Speeds down the line from the motor
  through each open belt (speed ratio = pulley radii); the lathe's cutting speed on its work and the grinding wheels'
  rim speed; each belt carries its machine's power without passing its working tension (capstan T1/T2 = e^(mu theta)
  on the smaller pulley's wrap); the motor carries both machines plus the line's losses; the shaft carries the
  torque within its allowed shear and twist and does not sag between hangers."""
  S, P, _ = engines(); g = P.g0; K_ = ST['line_shaft']; E = P.prop('steel', 'youngs_modulus'); G = E / 2.6
  n_m = spec['motor_rpm']; n_s = n_m * m['r_motor'] / m['r_drive']; n_l = n_s * m['r_lathe_p'] / m['r_cone']; n_g = n_s * m['r_grind_p'] / m['r_grinder']
  vcut = math.pi * spec['work_d'] * n_l; vw = 2 * math.pi * m['wheel_r'] * n_g / 60
  Pl, Pg = spec['lathe_kw'] * 1000, spec['grinder_kw'] * 1000; Pline = (Pl + Pg) / (1 - K_['losses'])
  def belt(Pw, r1, r2, C, w, n1):
    th = math.pi - 2 * math.asin(min(1.0, abs(r2 - r1) / C)); e = math.exp(K_['belt_mu'] * th); v = 2 * math.pi * r1 * n1 / 60
    T1 = Pw / v * e / (e - 1); return T1, K_['belt_sigma_pa'] * w * K_['belt_t'], math.degrees(th), v
  bm = belt(Pline, m['r_motor'], m['r_drive'], m['C_motor'], m['w_drive'], n_m); bl = belt(Pl, m['r_lathe_p'], m['r_cone'], m['C_lathe'], m['w_lathe'], n_s)
  bg = belt(Pg, m['r_grind_p'], m['r_grinder'], m['C_grinder'], m['w_grinder'], n_s)
  d = m['shaft_d']; T = Pline / (2 * math.pi * n_s / 60); tau = 16 * T / (math.pi * d ** 3); J = math.pi * d ** 4 / 32; tw = math.degrees(T / (G * J))
  I = math.pi * d ** 4 / 64; L = m['span_m']; w = P.prop('steel', 'density') * math.pi * d * d / 4 * g
  sag = 5 * w * L ** 4 / (384 * E * I) + m['heavy_kg'] * g * L ** 3 / (48 * E * I)
  f = {'how': 'drives a workshop', 'engine': 'physics.g0, prop(steel E, density); belt capstan, shaft torsion/twist/sag (Marks), cutting and wheel speeds',
       'shaft_rpm': round(n_s), 'lathe_rpm': round(n_l), 'grinder_rpm': round(n_g), 'cut_m_min': round(vcut, 1), 'wheel_ms': round(vw, 1), 'line_kw': round(Pline / 1000, 2),
       'motor_belt_n': [round(bm[0]), round(bm[1])], 'lathe_belt_n': [round(bl[0]), round(bl[1])], 'grinder_belt_n': [round(bg[0]), round(bg[1])], 'wraps_deg': [round(bm[2]), round(bl[2]), round(bg[2])],
       'shaft_mpa': round(tau / 1e6, 1), 'twist_deg_m': round(tw, 3), 'sag_mm': round(sag * 1000, 2)}
  iss = []
  if not K_['cut_min_m_min'] <= vcut <= K_['cut_max_m_min']: iss.append('the lathe cuts at %.0f m/min (sensible %.0f-%.0f): wrong cone step' % (vcut, K_['cut_min_m_min'], K_['cut_max_m_min']))
  if vw > K_['wheel_max_ms']: iss.append('the grinding wheels run at %.0f m/s: they can burst' % vw)
  if vw < K_['wheel_min_ms']: iss.append('the grinding wheels run at %.0f m/s: too slow to cut' % vw)
  for nm, b in (('motor', bm), ('lathe', bl), ('grinder', bg)):
    if b[0] > b[1]: iss.append('the %s belt slips or tears: needs %.0f N tight side (allows %.0f)' % (nm, b[0], b[1]))
  if Pline > spec['motor_kw'] * 1000: iss.append('the motor is too small: the line takes %.1f kW (motor %.1f)' % (Pline / 1000, spec['motor_kw']))
  if tau > K_['shaft_tau_pa'] or tw > K_['twist_deg_m']: iss.append('the line shaft twists too far: %.0f MPa, %.2f deg/m' % (tau / 1e6, tw))
  if sag > K_['defl_per_m'] * L: iss.append('the shaft sags %.1f mm between hangers (allowed %.1f)' % (sag * 1000, K_['defl_per_m'] * L * 1000))
  return f, iss


def robot_cell(m, spec):
  """m: link lengths off the built pivots (sx shoulder offset, L1, L2, tool_l), each link's mass and centre of mass
  from its joint (upper arm, forearm, wrist + tool), the turret's own inertia, pick and place points, fence distance,
  mesh opening and height, pedestal and anchor sizes. The shoulder and elbow drives must hold the payload with the arm
  stretched out level and still accelerate it; the base turn sets the cycle (trapezoidal move, rated speed and torque),
  which must keep up with the conveyor; the arm reaches its pick and place points; the fence stands outside every point
  the tool can reach with the mesh distance ISO 13857 asks for; the gate is locked or far enough for the stop time
  (ISO 13855); the pedestal and its anchors carry the emergency-stop overturning moment."""
  S, P, _ = engines(); g = P.g0; K_ = ST['robot_cell']; Mo = spec['motors']; mp = spec['payload_kg']
  sx, L1, L2, tl = m['shoulder_x'], m['upper_l'], m['fore_l'], m['tool_l']; reach = sx + L1 + L2 + tl
  mu, cu, mf, cf, mw = m['ua_kg'], m['ua_cg'], m['fa_kg'], m['fa_cg'], m['wrist_kg'] + mp
  tq = lambda j: Mo[j]['nm'] * Mo[j]['ratio'] * K_['eff']; om = lambda j: Mo[j]['rpm'] * 2 * math.pi / 60 / Mo[j]['ratio']
  # shoulder (j2) and elbow (j3) with everything stretched out level
  T2s = g * (mu * cu + mf * (L1 + cf) + mw * (L1 + L2)); I2 = mu * (cu * cu + (L1 / 2) ** 2 / 3) + mf * (L1 + cf) ** 2 + mw * (L1 + L2) ** 2
  T3s = g * (mf * cf + mw * L2); I3 = mf * cf * cf + mw * L2 * L2
  a2, a3 = (tq('j2') - T2s) / I2, (tq('j3') - T3s) / I3
  # base turn (j1): arm stretched level, payload on
  I1 = m['turret_I'] + mu * sx * sx + mf * (sx + L1 + cf) ** 2 + mw * (sx + L1 + L2) ** 2; a1 = tq('j1') / I1; w1 = om('j1')
  def tmove(th, w, a): return 2 * math.sqrt(th / a) if th < w * w / a else th / w + w / a
  t180 = tmove(math.pi, w1, a1); tv = tmove(math.radians(K_['move_deg']), om('j2'), max(a2, 1e-3))
  cycle = 2 * t180 + 4 * tv + 2 * K_['grip_s']; need = 60.0 / spec['parts_per_min']
  # reach: 2-link from the shoulder to the wrist over the pick (tool down, 3 cm clear of the tote top) and the place
  def reachable(r, z):
    d = math.hypot(r - sx, z - m['shoulder_z']); return abs(L1 - L2) <= d <= L1 + L2
  pick_ok = reachable(m['pick_r'], m['pick_z'] + tl + 0.03); place_ok = reachable(m['place_r'], m['place_z'] + tl + 0.03)
  # guarding
  e_mm = m['mesh_open'] * 1000; sr = next((d for e, d in K_['mesh_sr'] if e_mm <= e), None)
  clear = m['fence_r'] - reach; Ts = w1 / a1 + K_['ctrl_s']; Sd = K_['approach_ms'] * Ts + K_['C_m']
  # pedestal and anchors: emergency-stop moment at the floor
  M = K_['dyn_factor'] * (T2s + g * (mu + mf + mw) * sx)   # the stretched arm's moment about the base axis (shoulder moment + the links' weight at the shoulder offset)
  W = (m['robot_kg'] + m['base_kg'] + mp) * g; bh, ph = m['bolt_half'], m['plate_half']
  Tb = max(0.0, (M - W * ph) / (2 * (bh + ph))); sig = M / (math.pi * m['pedestal_r'] ** 2 * m['pedestal_t'])
  f = {'how': 'picks totes off a conveyor and stacks them on a pallet', 'engine': 'physics.g0; joint torque/inertia, trapezoidal moves, ISO 13855/13857/14120 guarding, pedestal bending, anchor tension',
       'reach_m': round(reach, 2), 'j2_static_nm': round(T2s), 'j2_avail_nm': round(tq('j2')), 'j2_alpha': round(a2, 1), 'j3_static_nm': round(T3s), 'j3_avail_nm': round(tq('j3')), 'j3_alpha': round(a3, 1),
       'j1_alpha': round(a1, 1), 'j1_deg_s': round(math.degrees(w1)), 'cycle_s': round(cycle, 2), 'cycle_need_s': round(need, 2), 'fence_clear_m': round(clear, 2), 'mesh_mm': round(e_mm, 1),
       'mesh_need_m': sr, 'stop_s': round(Ts, 2), 'gate_S_m': round(Sd, 2), 'base_moment_knm': round(M / 1000, 2), 'anchor_kn': round(Tb / 1000, 2), 'pedestal_mpa': round(sig / 1e6, 1),
       'belt_ms': round(spec['parts_per_min'] * m['tote_gap'] / 60, 3)}
  iss = []
  if a2 < K_['min_alpha']: iss.append('the shoulder cannot hold the load out: needs %.0f N m static, has %.0f (accel %.1f rad/s2)' % (T2s, tq('j2'), a2))
  if a3 < K_['min_alpha']: iss.append('the elbow cannot hold the load out: needs %.0f N m static, has %.0f (accel %.1f rad/s2)' % (T3s, tq('j3'), a3))
  if cycle > need: iss.append('the arm is too slow for the conveyor: %.1f s a cycle, a tote every %.1f s' % (cycle, need))
  if not pick_ok: iss.append('the arm cannot reach the tote on the conveyor')
  if not place_ok: iss.append('the arm cannot reach the pallet')
  if sr is None: iss.append('the fence mesh openings are %.0f mm: an arm goes straight through' % e_mm)
  elif clear < sr: iss.append('the fence is too close: the tool reaches within %.2f m of it, %.0f mm mesh needs %.2f m' % (clear, e_mm, sr))
  if m['fence_h'] < K_['fence_h_min']: iss.append('the fence is %.2f m high: people reach over it' % m['fence_h'])
  if m['bottom_gap'] > K_['bottom_gap_max']: iss.append('the gap under the fence is %.2f m: people crawl under it' % m['bottom_gap'])
  if not spec.get('guard_lock') and m['gate_clear'] < Sd: iss.append('the gate is %.2f m from the arm but it takes %.2f s to stop: needs %.2f m or guard locking' % (m['gate_clear'], Ts, Sd))
  if Tb > K_['anchor_kn'] * 1000: iss.append('the floor anchors pull out: %.1f kN each on an emergency stop' % (Tb / 1000))
  if sig > K_['steel_allow_pa']: iss.append('the pedestal bends: %.0f MPa' % (sig / 1e6))
  return f, iss


def launch_tower(m, spec):
  """m: rest clearance of everything above the clamps from the rocket axis; each arm swung out (its closest point to
  the axis), length, mass and inertia; tower face solidity, size, mass, leg box section and panel length; exhaust hole
  radius, deflector apex, table underside. The tower and the retracted arms stand off the rocket by its lift-off drift;
  the swung arms meet its skin; the tower carries the design storm (ASCE 7 lattice drag) without a leg buckling or
  lifting; the crew arm carries its crew without sagging; the umbilical arm swings clear in time; the table holds the
  rocket and its clamps hold it down until the engines are at full thrust."""
  S, P, _ = engines(); g = P.g0; K_ = ST['launch_tower']; E = P.prop('steel', 'youngs_modulus'); R = spec['rocket_d'] / 2
  e = m['solidity']; Cf = 4.0 * e * e - 5.9 * e + 4.0; q = 0.5 * K_['rho_air'] * (spec['wind_ms'] * K_['gust']) ** 2
  F = q * Cf * e * m['tower_b'] * m['tower_h']; M = F * m['tower_h'] / 2; W = m['tower_kg'] * g
  Cl = M / (2 * m['tower_b']) + W / 4; Tl = M / (2 * m['tower_b']) - W / 4
  b, t = m['leg_b'], m['leg_t']; A = b * b - (b - 2 * t) ** 2; I = (b ** 4 - (b - 2 * t) ** 4) / 12; r = math.sqrt(I / A)
  scr = min(K_['fy_pa'], math.pi ** 2 * E / (m['panel_m'] / r) ** 2) / K_['buckle_sf']
  def arm(L, kg, h, P_):
    Ia = 4 * K_['chord_a'] * (h / 2) ** 2; w = kg * g / L; return (w * L ** 4 / 8 + P_ * L ** 3 / 3) / (E * Ia)
  dcr = arm(m['crew_l'], m['crew_kg'], m['crew_h'], spec['crew_kg'] * g); dum = arm(m['umb_l'], m['umb_kg'], m['umb_h'], 0.0)
  ts = spec['umb_swing_s']; th = math.pi / 2; al = th / (ts / 4 * ts * 3 / 4)   # trapezoid: a quarter of the time accelerating
  Mw = 0.5 * K_['rho_air'] * K_['op_wind_ms'] ** 2 * K_['arm_cf'] * m['umb_l'] * m['umb_h'] * m['umb_l'] / 2; Td = m['umb_I'] * al + Mw
  Wr = spec['rocket_t'] * g; sc = Wr / (4 * m['col_a']); clamp = (spec['thrust_ratio'] - 1.0) * Wr / 4
  f = {'how': 'holds a rocket for launch and services it from the tower', 'engine': 'physics.g0, prop(steel E); ASCE 7 lattice drag, AISC leg buckling, arm cantilever, swing drive, table and hold-downs',
       'rest_gap_m': round(m['rest_r'] - R, 2), 'crew_gap_m': round(m['crew_swung_r'] - R, 2), 'umb_gap_m': round(m['umb_swung_r'] - R, 2), 'solidity': round(e, 3), 'cf': round(Cf, 2),
       'wind_kn': round(F / 1000), 'leg_c_kn': round(Cl / 1000), 'leg_t_kn': round(Tl / 1000), 'leg_mpa': round(Cl / A / 1e6, 1), 'leg_allow_mpa': round(scr / 1e6, 1),
       'crew_defl_mm': round(dcr * 1000, 1), 'umb_defl_mm': round(dum * 1000, 1), 'umb_drive_knm': round(Td / 1000, 1), 'column_mpa': round(sc / 1e6, 2), 'clamp_kn': round(clamp / 1000),
       'hole_d': round(2 * m['hole_r'], 2), 'plume_gap_m': round(m['table_under'] - m['deflector_top'], 2)}
  iss = []
  if m['rest_r'] - R < spec['drift_m']: iss.append('the tower or a retracted arm stands %.1f m from the rocket: it drifts %.1f m at lift-off' % (m['rest_r'] - R, spec['drift_m']))
  lo, hi = spec['hatch_gap']
  for nm, gap in (('crew', m['crew_swung_r'] - R), ('umbilical', m['umb_swung_r'] - R)):
    if gap < lo: iss.append('the %s arm swings into the rocket (%.2f m)' % (nm, gap))
    elif gap > hi: iss.append('the %s arm stops %.2f m short of the rocket' % (nm, gap))
  if Cl / A > scr: iss.append('a tower leg buckles in the storm: %.0f MPa (allowed %.0f)' % (Cl / A / 1e6, scr / 1e6))
  if Tl > K_['leg_anchor_kn'] * 1000: iss.append('a tower leg lifts off its anchors in the storm: %.0f kN' % (Tl / 1000))
  if dcr > m['crew_l'] / K_['defl_ratio']: iss.append('the crew arm sags %.0f mm with its crew' % (dcr * 1000))
  if Td > K_['umb_drive_knm'] * 1000: iss.append('the umbilical arm cannot swing clear in %.0f s: needs %.0f kN m' % (ts, Td / 1000))
  if sc > K_['concrete_pa']: iss.append('the table columns crush: %.1f MPa' % (sc / 1e6))
  if clamp > spec['clamp_kn'] * 1000: iss.append('the hold-down clamps let go before full thrust: %.0f kN each' % (clamp / 1000))
  if 2 * m['hole_r'] < spec['engines_d'] + K_['hole_margin_m']: iss.append('the exhaust hole (%.1f m) is too small for the engines' % (2 * m['hole_r']))
  if m['table_under'] - m['deflector_top'] < K_['plume_gap_m']: iss.append('the deflector is too close under the table: %.1f m' % (m['table_under'] - m['deflector_top']))
  return f, iss


def runway(m, spec):
  """m: built runway width and overall width with shoulders (rays across), slab thickness, joint spacing, shoulder
  drop at the edge, edge light height and offset. Width and overall width for the code letter (ICAO); the slab under
  one wide-body main-gear wheel at a doweled edge (Ioannides/Westergaard edge stress, a quarter carried across the
  joint) within the concrete's flexural strength; joints close enough not to crack between them; shoulders flush;
  edge lights low and near the edge; grooved surface deep enough to drain."""
  K_ = ST['runway']; c = spec['code_letter']; E, nu, k = K_['E_pa'], K_['nu'], spec['subgrade_k_mpa_m'] * 1e6; h = m['slab_t']
  ac = spec['aircraft']; Pw = ac['mtow_kg'] * ac['main_share'] / ac['main_wheels'] * 9.80665; a = math.sqrt(Pw / (math.pi * ac['tyre_mpa'] * 1e6))
  l = (E * h ** 3 / (12 * (1 - nu * nu) * k)) ** 0.25
  se = 3 * (1 + nu) * Pw / (math.pi * (3 + nu) * h * h) * (math.log(E * h ** 3 / (100 * k * a ** 4)) + 1.84 - 4 * nu / 3 + (1 - nu) / 2 + 1.18 * (1 + 2 * nu) * a / l)
  se *= (1 - spec['dowel_transfer']); allow = K_['mor_pa'] / K_['sf']
  gv = spec['groove']; mtd = gv['w_mm'] * gv['d_mm'] / gv['pitch_mm'] + gv['base_mtd_mm']
  f = {'how': 'aircraft land, take off and roll on it', 'engine': 'ICAO Annex 14 widths/lights, Ioannides edge stress (Westergaard), FAA joint spacing',
       'width_m': round(m['width'], 2), 'overall_m': round(m['overall'], 2), 'wheel_kn': round(Pw / 1000), 'contact_r_m': round(a, 3), 'radius_rel_m': round(l, 2),
       'edge_mpa': round(se / 1e6, 2), 'allow_mpa': round(allow / 1e6, 2), 'mtd_mm': round(mtd, 2), 'light_h_m': round(m['light_h'], 3)}
  iss = []
  if m['width'] + 0.05 < K_['width_m'][c]: iss.append('the runway is %.1f m wide: code %s needs %d m' % (m['width'], c, K_['width_m'][c]))
  if c in K_['overall_m'] and m['overall'] + 0.05 < K_['overall_m'][c]: iss.append('runway and shoulders are %.1f m: code %s needs %d m' % (m['overall'], c, K_['overall_m'][c]))
  if se > allow: iss.append('the slabs crack under the main gear: %.1f MPa at the edge (allowed %.1f)' % (se / 1e6, allow / 1e6))
  if m['joint_m'] > K_['joint_max_m']: iss.append('the slabs are %.1f m long: they crack between joints' % m['joint_m'])
  if m['drop'] > K_['drop_max']: iss.append('the shoulder drops %.0f mm at the edge: a wheel snags' % (m['drop'] * 1000))
  if m['light_h'] > K_['light_h_max']: iss.append('the edge lights stand %.2f m: an engine pod hits them' % m['light_h'])
  if m['light_off'] > K_['light_off_max']: iss.append('the edge lights are %.1f m off the edge' % m['light_off'])
  if mtd < K_['mtd_min_mm']: iss.append('the surface texture is %.2f mm deep: it aquaplanes when wet' % mtd)
  return f, iss


def motorway(m, spec):
  """m: lane width and count, hard shoulder, crossfall (rays across one carriageway), the three layer thicknesses
  (rays through them), barrier height over the median, guardrail top over the verge, post spacing, batter slope.
  The pavement's structural number carries the design traffic (AASHTO 1993); lanes, shoulder and crossfall within
  practice; the barrier is tall enough for its test level; the guardrail stands at its tested height with posts close
  enough; a batter too steep to recover from has a barrier at its top."""
  K_ = ST['motorway']; D = spec['design']
  SN = sum(a * t / 0.0254 * mm for a, t, mm in zip(D['a'], (m['t_asphalt'], m['t_base'], m['t_subbase']), D['m']))
  def w18(sn): return D['zr'] * D['s0'] + 9.36 * math.log10(sn + 1) - 0.20 + math.log10(D['dpsi'] / 2.7) / (0.40 + 1094 / (sn + 1) ** 5.19) + 2.32 * math.log10(D['mr_psi']) - 8.07
  need = math.log10(D['esal_m'] * 1e6); lo, hi = 0.5, 15.0
  for _ in range(60):
    mid = (lo + hi) / 2; lo, hi = (mid, hi) if w18(mid) < need else (lo, mid)
  SNr = hi; tl = K_['tl_h'][spec['test_level']]
  f = {'how': 'carries fast traffic both ways', 'engine': 'AASHTO 1993 structural number, AASHTO LRFD/MASH barrier and guardrail heights, Roadside Design Guide slopes',
       'sn': round(SN, 2), 'sn_need': round(SNr, 2), 'lane_m': round(m['lane_w'], 2), 'shoulder_m': round(m['shoulder'], 2), 'crossfall_pct': round(100 * m['crossfall'], 2),
       'barrier_m': round(m['barrier_h'], 3), 'rail_m': round(m['rail_h'], 3), 'batter_h_per_v': round(m['batter'], 2)}
  iss = []
  if SN < SNr: iss.append('the pavement is too thin for the traffic: structural number %.1f, needs %.1f' % (SN, SNr))
  if m['lane_w'] < K_['lane_min']: iss.append('the lanes are %.2f m: too narrow for trucks at speed' % m['lane_w'])
  if m['shoulder'] < K_['shoulder_min']: iss.append('the hard shoulder is %.1f m: a stopped truck blocks a lane' % m['shoulder'])
  if not K_['crossfall'][0] <= m['crossfall'] <= K_['crossfall'][1]: iss.append('the crossfall is %.1f%%: water ponds or cars slide' % (100 * m['crossfall']))
  if m['barrier_h'] < tl: iss.append('the median barrier is %.2f m: %s needs %.2f m' % (m['barrier_h'], spec['test_level'], tl))
  if not K_['rail_h'][0] <= m['rail_h'] <= K_['rail_h'][1]: iss.append('the guardrail top is at %.2f m: cars vault or dive under it' % m['rail_h'])
  if m['post_gap'] > K_['post_max'] + 1e-3: iss.append('the guardrail posts are %.2f m apart: the rail pockets' % m['post_gap'])
  if m['batter'] < K_['recoverable'] and m['rail_h'] <= 0: iss.append('the embankment batter is 1:%.1f with no barrier' % m['batter'])
  return f, iss


def sts_crane(m, spec):
  """m: crane weight and its moment about the waterside rail (everything but trolley and spreader, boom down),
  trolley+spreader mass, rail gauge, tip reach past the waterside rail and past the quay edge, crane weight's
  landward lever, broadside area and its height, wheel track half-width, lift height, clear width between legs.
  Tipping with 1.5 x the rated load at full outreach; wheel loads on the quay rails; hoist ropes' breaking load;
  storm along the quay against the tie-downs; outreach, lift and the spreader's passage; moves an hour."""
  S, P, _ = engines(); g = P.g0; K_ = ST['sts_crane']; L = (spec['rated_t'] + spec['spreader_t']) * 1000 * g
  OT = (K_['stab_load_factor'] * L + m['ts_kg'] * g) * m['tip_x']; R = m['crane_moment_kgm'] * g; sf = R / max(OT, 1e-6)
  W = (m['crane_kg'] + m['ts_kg']) * g; Rw = (W * (m['gauge'] - m['cg_from_w']) + L * (m['gauge'] + m['tip_x'])) / m['gauge']
  wheel = Rw / 2 / spec['wheels_per_corner']; mbl = spec['rope_falls'] * K_['rope_k'] * spec['rope_d_mm'] ** 2 * 1000
  q = 0.5 * K_['rho_air'] * spec['storm_ms'] ** 2; Fw = q * K_['cf'] * m['side_area']; up = (Fw * m['side_h'] - W * m['track_b']) / (2 * m['track_b']) / 2
  run = m['tip_x'] + m['gauge'] - 4.0; cyc = 2 * (run / spec['trolley_ms'] + K_['accel_s']) + 4 * (m['lift'] * 0.6 / spec['hoist_ms']) + 4 * 3.0; mph = 3600 / cyc
  f = {'how': 'lifts containers between ship and quay', 'engine': 'physics.g0; rigid-body tipping about the rails, wheel loads, wire rope breaking load, broadside storm drag, cycle time',
       'stability': round(sf, 2), 'wheel_kn': round(wheel / 1000), 'rope_sf': round(mbl / L, 2), 'storm_kn': round(Fw / 1000), 'tie_kn': round(max(up, 0.0) / 1000),
       'outreach_past_edge_m': round(m['out_past_edge'], 1), 'lift_m': round(m['lift'], 1), 'clear_m': round(m['clear_w'], 2), 'moves_h': round(mph, 1)}
  iss = []
  if sf < 1.0: iss.append('the crane tips over the water with %.0f t at the tip: stability %.2f' % (K_['stab_load_factor'] * (spec['rated_t'] + spec['spreader_t']), sf))
  if wheel > K_['wheel_kn'] * 1000: iss.append('the wheels crush the quay rail: %.0f kN each' % (wheel / 1000))
  if mbl < K_['rope_sf'] * L: iss.append('the hoist ropes are too weak: %.1f x the load (needs %.0f)' % (mbl / L, K_['rope_sf']))
  if up > spec['tie_down_kn'] * 1000: iss.append('a storm along the quay lifts the crane off its tie-downs: %.0f kN a corner' % (up / 1000))
  need = K_['rows_out'] * 2.44 + 3.0
  if m['out_past_edge'] < need: iss.append('the boom reaches %.1f m past the quay: a feeder needs %.1f m' % (m['out_past_edge'], need))
  if m['lift'] < K_['lift_min']: iss.append('it lifts only %.1f m above the quay' % m['lift'])
  if m['clear_w'] < 12.19 + 1.0: iss.append('a 40 ft container does not pass between the legs (%.1f m)' % m['clear_w'])
  if mph < K_['moves_min']: iss.append('only %.0f moves an hour' % mph)
  return f, iss


def station_platform(m, spec):
  """m: platform height over the rail head, edge offset from the running edge, face wall thickness and retained
  height, platform width, column setback from the edge, headroom under the valance, end ramp gradient, bench seat
  height, the nearest thing to the track centre at car-body heights, canopy bay, bracket cantilevers and section,
  column radius and height. The step and gap from the platform into a car; widths and setbacks; the face wall holding
  the fill and a crowd (Rankine, overturning about its toe); the cast-iron brackets and columns under snow and roof."""
  S, P, _ = engines(); K_ = ST['station']; D = spec['design']
  step = spec['car_floor'] - m['plat_h']; gap = (spec['gauge'] / 2 + m['edge_off']) - spec['car_half_w']
  ka = (1 - math.sin(math.radians(D['phi_deg']))) / (1 + math.sin(math.radians(D['phi_deg']))); H = m['wall_h']; t = m['wall_t']
  Mo = ka * D['fill_kn_m3'] * H ** 3 / 6 + ka * D['surcharge_kpa'] * H ** 2 / 2; Mr = D['brick_kn_m3'] * t * H * t / 2; otm = Mr / max(Mo, 1e-9)
  w = (D['snow_kpa'] + D['roof_dead_kpa']) * m['bay']; Mb = w * max(m['front_l'], m['back_l']) ** 2 / 2
  sb = Mb * 1e3 / (m['bracket_t'] * m['bracket_d'] ** 2 / 6) / 1e6
  Mu = w * abs(m['front_l'] ** 2 - m['back_l'] ** 2) / 2; Nc = w * (m['front_l'] + m['back_l']); r = m['col_r']
  sc = (Mu * 1e3 / (math.pi * r ** 3 / 4) - Nc * 1e3 / (math.pi * r ** 2)) / 1e6   # tension face of the column under the unbalanced canopy
  Ie = math.pi * r ** 4 / 4; Pcr = math.pi ** 2 * 100e9 * Ie / (2 * m['col_h']) ** 2 / 1e3   # Euler, a cantilever post (E cast iron ~100 GPa)
  f = {'how': 'passengers wait and board trains', 'engine': 'GI/RT7016 platform geometry, Rankine earth pressure on the face wall, cast iron beam bending, Euler buckling',
       'plat_h_m': round(m['plat_h'], 3), 'edge_m': round(m['edge_off'], 3), 'step_m': round(step, 3), 'gap_m': round(gap, 3), 'width_m': round(m['plat_w'], 2), 'col_edge_m': round(m['col_edge'], 2),
       'headroom_m': round(m['headroom'], 2), 'ramp': '1:%.1f' % (1 / max(m['ramp_grad'], 1e-6)), 'seat_m': round(m['seat_h'], 3), 'gauge_half_m': round(m['gauge_half'], 3),
       'wall_otm_sf': round(otm, 2), 'bracket_mpa': round(sb, 1), 'column_tension_mpa': round(sc, 1), 'column_buckle_sf': round(Pcr / max(Nc, 1e-9), 1)}
  iss = []
  if not K_['plat_h'][0] - 0.015 <= m['plat_h'] <= K_['plat_h'][1]: iss.append('the platform is %.3f m above the rail: passengers climb or step down into the car' % m['plat_h'])
  if not K_['edge_off'][0] <= m['edge_off'] <= K_['edge_off'][1]: iss.append('the platform edge is %.3f m from the running edge: trains strike it or leave a gap' % m['edge_off'])
  if step > K_['step_max']: iss.append('the step up into the car is %.2f m' % step)
  if gap < 0: iss.append('the car sill strikes the platform edge (overlap %.3f m)' % -gap)
  if gap > K_['gap_max']: iss.append('the gap between car and platform is %.2f m: feet slip through' % gap)
  if m['plat_w'] < K_['width_min']: iss.append('the platform is %.2f m wide: crowds stand at the edge' % m['plat_w'])
  if m['col_edge'] < K_['col_min']: iss.append('the canopy columns stand %.2f m from the edge: they pinch passengers to the train' % m['col_edge'])
  if m['headroom'] < K_['headroom_min']: iss.append('the valance is %.2f m above the platform: heads strike it' % m['headroom'])
  if m['ramp_grad'] > K_['ramp_max']: iss.append('the end ramp is 1:%.1f: too steep for prams and wheelchairs' % (1 / m['ramp_grad']))
  if not K_['seat_h'][0] <= m['seat_h'] <= K_['seat_h'][1]: iss.append('the bench seat is %.2f m high' % m['seat_h'])
  if m['gauge_half'] < spec['car_half_w'] + K_['gauge_clear']: iss.append('something stands %.2f m from the track centre: it fouls the passing cars' % m['gauge_half'])
  if otm < K_['otm_sf']: iss.append('the face wall overturns onto the track under the fill: SF %.2f' % otm)
  if sb > K_['iron_tension_mpa']: iss.append('the canopy brackets crack under snow: %.0f MPa in the cast iron' % sb)
  if sc > K_['iron_tension_mpa']: iss.append('the columns crack under the unbalanced canopy: %.0f MPa tension' % sc)
  if Pcr < 3 * Nc: iss.append('the columns buckle under the roof')
  return f, iss


def transmission_tower(m, spec):
  """m: crossarm tips (x from the tower axis) and heights, each conductor's height where it hangs, the shortest string
  (arm to conductor), the body's face beside the strings, the earth wires' position, the base width at 1 m, the
  tower's area across the line and that area's height, the weighed tower steel, the base legs' panel length.
  The conductor's sag at everyday tension and when hot; ground clearance at mid-span; the strings' swing in a gale
  and the air left to the steel; phase-to-phase spacing for the voltage and the sag; the earth wires' shielding
  angle; legs buckling and footings pulled out under the gale on the wires and the tower (EN 50341 / EC3 style)."""
  S, P, _ = engines(); g = P.g0; K_ = ST['transmission']; rho = P.air_density(288.15)
  w = spec['cond_kg_m'] * g; Sp = spec['span_m']; T = spec['tension_n']; D = w * Sp ** 2 / (8 * T)
  dL = K_['alpha_acsr'] * (K_['t_hot_c'] - K_['t_eds_c']) * Sp; Dh = math.sqrt(D ** 2 + 3 * Sp * dL / 8)
  zc = [m['z_cond_low'], m['z_cond_mid'], m['z_cond_top']]; xc = [m['tip_x_low'] - 0.06, m['tip_x_mid'] - 0.06, m['tip_x_top'] - 0.06]
  clear = min(zc) - Dh
  q = 0.5 * rho * K_['wind_ms'] ** 2; fw = q * K_['cd_cond'] * spec['cond_d']; th = math.atan2(fw, w); Li = m['string_l']
  still = min(x - m['body_x'] for x in xc) - spec['cond_d'] / 2
  swung = min(min(x - Li * math.sin(th) for x in xc) - m['body_x'], Li * math.cos(th) - 0.1)
  pp = min(math.hypot(xc[i + 1] - xc[i], zc[i + 1] - zc[i]) for i in range(2)); need_pp = K_['k_swing'] * math.sqrt(Dh + Li) + K_['dpp_m_per_kv'] * spec['volts_kv']
  sh = math.degrees(math.atan2(xc[2] - m['earth_x'], m['earth_z'] - zc[2]))
  Fc = 6 * fw * Sp + 2 * q * K_['cd_cond'] * spec['earth_d'] * Sp; Ft = q * K_['cf_lattice'] * m['wind_area']
  M = Fc * sum(zc) / 3 + Ft * m['wind_z']; W = m['tower_kg'] * g + (6 * w + 2 * spec['earth_kg_m'] * g) * Sp
  b = m['base_b1']; Nl = K_['gamma'] * (M / b / 2 + W / 4); Up = K_['gamma'] * (M / b / 2) - W / 4
  A = spec['leg_angle']['A_mm2'] * 1e-6; r = spec['leg_angle']['r_vv_mm'] * 1e-3; fy = K_['fy_mpa'] * 1e6; E = P.prop('steel', 'youngs_modulus')
  lam = m['panel_low'] / r / (math.pi * math.sqrt(E / fy)); ph = 0.5 * (1 + 0.34 * (lam - 0.2) + lam ** 2); chi = min(1.0, 1 / (ph + math.sqrt(ph ** 2 - lam ** 2)))
  Nb = chi * A * fy / K_['gamma_m1']
  B, h = spec['footing']['B'], spec['footing']['depth']; A2 = (B + 2 * h * math.tan(math.radians(K_['cone_deg']))) ** 2
  Rup = (h / 3 * (B * B + A2 + math.sqrt(B * B * A2)) - B * B * h) * K_['soil_kn_m3'] * 1e3 + B * B * h * 24e3
  f = {'how': 'carries two high-voltage circuits across country', 'engine': 'physics.g0, physics.air_density, physics.prop(steel E); parabolic sag + thermal elongation, string swing, EN 50341 clearances, EC3 buckling curve b, soil cone uplift',
       'sag_m': round(D, 2), 'sag_hot_m': round(Dh, 2), 'ground_clear_m': round(clear, 2), 'eds_share': round(T / spec['cond_uts_n'], 3), 'swing_deg': round(math.degrees(th), 1),
       'still_air_m': round(still, 2), 'swung_air_m': round(swung, 2), 'phase_m': round(pp, 2), 'phase_need_m': round(need_pp, 2), 'shield_deg': round(sh, 1),
       'gale_moment_knm': round(M / 1e3), 'leg_kn': round(Nl / 1e3), 'leg_cap_kn': round(Nb / 1e3), 'uplift_kn': round(max(Up, 0) / 1e3), 'footing_cap_kn': round(Rup / 1e3)}
  iss = []
  if clear < K_['ground_clear_m']: iss.append('the hot conductors sag to %.1f m above the ground at mid-span (needs %.1f m)' % (clear, K_['ground_clear_m']))
  if T / spec['cond_uts_n'] > K_['eds_max']: iss.append('the conductors are strung at %.0f%% of their strength: they fatigue in the wind' % (100 * T / spec['cond_uts_n']))
  if still < K_['still_air_m']: iss.append('a conductor hangs %.2f m from the tower steel: it flashes over' % still)
  if swung < K_['swung_air_m']: iss.append('in a gale the strings swing %.0f deg and leave %.2f m to the steel: it flashes over' % (math.degrees(th), swung))
  if pp < need_pp: iss.append('the phases are %.2f m apart: they clash at mid-span (needs %.2f m)' % (pp, need_pp))
  if sh > K_['shield_max_deg']: iss.append('the earth wires shield the top phases at %.0f deg: lightning strikes the conductors' % sh)
  if Nl > Nb: iss.append('a base leg buckles in the gale: %.0f kN on a %.0f kN angle' % (Nl / 1e3, Nb / 1e3))
  if Up > Rup: iss.append('the windward footings pull out of the ground: %.0f kN uplift' % (Up / 1e3))
  return f, iss


def smoking_rack(m, spec):
  """m: fire bed top, rack height, lowest strip, legs' spread at the foot, height, rack pole offset, span, strip count,
  rack pole radius. The smouldering fire's plume (Heskestad: virtual origin, centreline temperature rise, plume
  radius) must warm the fish enough to dry and smoke them without cooking them; flames must stay below the strips;
  the rack poles must carry the wet fish (green round timber in bending); the A-frames must be splayed enough to stand."""
  S, P, _ = engines(); g = P.g0; K_ = ST['smoking']; rho = P.air_density(288.15); Ta = 288.15
  Q = spec['smoulder_kw']; Qc = K_['convective'] * Q * 1e3; D = spec['fire_d']
  z0 = -1.02 * D + 0.083 * Q ** 0.4; z = m['rack_z'] - m['bed_z']
  dT = 9.1 * (Ta / (g * K_['cp'] ** 2 * rho ** 2)) ** (1 / 3) * Qc ** (2 / 3) * max(z - z0, 1e-3) ** (-5 / 3)
  b = 0.12 * math.sqrt((Ta + dT) / Ta) * (z - z0); Lf = max(0.0, 0.235 * Q ** 0.4 - 1.02 * D)
  w = m['strips'] / 2 * spec['strip_kg'] * K_['wet_factor'] * g / m['span']; M = w * m['span'] ** 2 / 8; sig = M / (math.pi * m['rack_r'] ** 3 / 4)
  allow = ST['materials']['pine']['mor_pa'] / ST['safety_factor']['natural_round_timber']; spl = m['base_spread'] / m['height']
  f = {'how': 'smokes and dries fish over a smouldering fire', 'engine': 'physics.g0, physics.air_density; Heskestad fire plume, green round timber bending',
       'rack_over_fire_m': round(z, 2), 'smoke_rise_k': round(dT, 1), 'rack_c': round(dT + 15, 1), 'plume_r_m': round(b, 2), 'flame_m': round(Lf, 2),
       'strip_clear_m': round(m['strip_bottom'] - m['bed_z'], 2), 'pole_mpa': round(sig / 1e6, 2), 'allow_mpa': round(allow / 1e6, 1), 'splay': round(spl, 2)}
  iss = []
  if dT > K_['rise_max_k']: iss.append('the rack sits in %.0f K hot smoke: the fish cook and drip into the fire' % dT)
  if dT < K_['rise_min_k']: iss.append('the smoke is only %.0f K warm at the rack: the fish rot before they dry' % dT)
  if m['rack_y'] > K_['plume_k'] * b: iss.append('the rack poles stand outside the smoke plume (%.2f m out, plume %.2f m)' % (m['rack_y'], b))
  if m['strip_bottom'] - m['bed_z'] < max(K_['clear_min_m'], Lf + 0.2): iss.append('the fish hang %.2f m over the embers: they scorch' % (m['strip_bottom'] - m['bed_z']))
  if sig > allow: iss.append('the rack poles break under the wet fish: %.1f MPa' % (sig / 1e6))
  if spl < K_['splay_min']: iss.append('the A-frames are splayed only %.2f: the rack topples into the fire' % spl)
  return f, iss


FORMS = {'log_bridge': log_bridge, 'well_windlass': well_windlass, 'kick_wheel': kick_wheel, 'wattle_fence': wattle_fence, 'updraught_kiln': updraught_kiln, 'forge_bellows': forge_bellows, 'treadwheel_crane': treadwheel_crane, 'water_mill': water_mill, 'timber_jetty': timber_jetty, 'power_pole': power_pole, 'rail_track': rail_track, 'warp_loom': warp_loom, 'steam_engine': steam_engine, 'dry_stone_wall': dry_stone_wall, 'sett_road': sett_road, 'post_mill': post_mill, 'lift_pump': lift_pump, 'bow_drill': bow_drill, 'pump_drill': pump_drill, 'fire_plough': fire_plough, 'hand_drill': hand_drill, 'canal_lock': canal_lock, 'brick_kiln': brick_kiln, 'stone_bridge': stone_bridge, 'street_lamp': street_lamp, 'hand_press': hand_press, 'bloomery': bloomery, 'palisade': palisade, 'dynamo': dynamo, 'stepping_stones': stepping_stones, 'aqueduct': aqueduct, 'animal_mill': animal_mill, 'oil_derrick': oil_derrick, 'anvil': anvil, 'town_gate': town_gate, 'tower_crane': tower_crane, 'quay_wall': quay_wall, 'oil_pipeline': oil_pipeline, 'dish_antenna': dish_antenna, 'line_shaft': line_shaft, 'robot_cell': robot_cell, 'launch_tower': launch_tower, 'runway': runway, 'motorway': motorway, 'sts_crane': sts_crane, 'station_platform': station_platform, 'transmission_tower': transmission_tower, 'smoking_rack': smoking_rack}

if __name__ == '__main__':   # textbook checks: a 4 m pine log pair carries a crowd; a windlass needs a modest crank force
  S, P, p = engines(); print('engines', p)
  f, i = log_bridge({'span_m': 4.2, 'clear_span_m': 3.6, 'beams': [{'b': 0.28, 'h': 0.28}] * 2, 'mass_beams_kg': 290, 'mass_deck_kg': 90, 'beam_len_m': 5.2,
                     'deck': {'width_m': 0.9, 'cover': 0.95, 'max_gap_m': 0.03, 'top_m': 0.58}, 'steps': [0.28, 0.3]}, {'payload_kg': 320, 'wood': 'pine'})
  print('BRIDGE', json.dumps(f), i)
  f, i = well_windlass({'drum_r': 0.111, 'crank_r': 0.34, 'journal_r': 0.035, 'rotor_kg': 45, 'bucket_l': 11.7, 'bucket_kg': 3.0, 'rope_turns': 12, 'wall_top_m': 0.8,
                        'opening_r_m': 0.48, 'bucket_r': 0.13, 'drum_span_m': 1.6, 'drum_d_m': 0.2}, {'well_depth_m': 6.0})
  print('WELL', json.dumps(f), i)
  f, i = kick_wheel({'I_kgm2': 7.1, 'rotor_kg': 115, 'pivot_r': 0.02, 'shaft_r': 0.03, 'head_top_m': 0.64, 'seat_m': 0.48, 'foot_reach_m': 0.3}, {})
  print('KICK', json.dumps(f), i)
