# The physics gate must FAIL broken builds, not just pass good ones. Each case breaks one fixture in one way.
#   python3 tests.py      (exit 1 if any case is judged wrongly; MINDS_JOBS=N runs N at once, default: all cores)
# Every invention in designs/ (hand fixtures and the World Clock's own) must PASS as built; planted faults must FAIL
# with the named reason. A case marked xfail is a known hole whose fix is not in this gate yet (the note says whose):
# it prints XFAIL and does not fail the run; if the hole closes it prints XPASS so the mark can come off.
import copy, glob, json, os, sys
JOBS = int(os.environ.get('MINDS_JOBS', os.cpu_count() or 1))
if JOBS > 1:   # one numpy thread per worker: cases run side by side instead
  for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(v, '1')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import physics_gate as G
import materials as M
def load(n): return json.load(open(os.path.join(HERE, 'designs', n + '.json')))
def jn(d, jid): return next(j for j in d['joints'] if j['id'] == jid)
def pt(d, pid): return next(p for p in d['parts'] if p['id'] == pid)
CASES = []
def case(name, base, expect, needle=None, xfail=None):
  def deco(fn): CASES.append((name, base, fn, expect, needle, xfail)); return fn
  return deco
@case('good wheels pass', 'era4_count_wheels', 'PASS')
def _(d): pass
@case('bolt with no fastener', 'era4_count_wheels', 'FAIL', 'no fastener')
def _(d): jn(d, 'crank_bolt').pop('fastener')
@case('bolt too short for what it holds', 'era4_count_wheels', 'FAIL', 'must pass')
def _(d): jn(d, 'crank_bolt')['fastener']['l_m'] = 0.012
@case('bolt so fat it breaks out of the gear', 'era4_count_wheels', 'FAIL', 'edge')
def _(d): jn(d, 'crank_bolt')['fastener'].update(d_m=0.009, l_m=0.04)
@case('crank floating 5 mm above the gear', 'era4_count_wheels', 'FAIL', 'do not touch')
def _(d): pt(d, 'crank')['at'][2] += 0.005
@case('gears too far apart to mesh', 'era4_count_wheels', 'FAIL', 'pitch circles')
def _(d):
  for p in d['parts']:
    if p['id'] in ('wheel', 'axle_wheel'): p['at'][0] += 0.004
  for j in d['joints']:
    if j['id'] in ('press_wheel', 'hinge_wheel', 'mark_glue'): j['at'][0] += 0.004
  pt(d, 'dial_mark')['at'][0] += 0.004
@case('claimed ratio not what the teeth give', 'era4_count_wheels', 'FAIL', 'claims')
def _(d): d['claims']['count.ratio'] = 12
@case('claim nothing computes', 'era4_count_wheels', 'FAIL', 'unbacked')
def _(d): d['claims']['thinks_per_day'] = 1e6
@case('stuff nobody has', 'era4_count_wheels', 'FAIL', 'not in the engines')
def _(d): pt(d, 'crank')['material'] = 'starmetal'
@case('gear with no axle move', 'era4_count_wheels', 'FAIL', 'cannot turn')
def _(d): d['moves'] = [m for m in d['moves'] if m['part'] != 'wheel']
@case('good relay passes', 'era5_wire_relay', 'PASS')
def _(d): pass
@case('wire cut: open circuit', 'era5_wire_relay', 'FAIL', 'open circuit')
def _(d):
  d['joints'] = [j for j in d['joints'] if j['id'] != 'solder_wire_out']
  pt(d, 'wire_out')['shape']['points'][0][2] += 0.01
@case('glass where copper wire should be', 'era5_wire_relay', 'FAIL', 'does not conduct')
def _(d): pt(d, 'wire_back')['material'] = 'glass'
@case('two iron plates make no cell', 'era5_wire_relay', 'FAIL', 'cell')
def _(d): pt(d, 'plate_copper')['material'] = 'iron'
@case('wooden core cannot pull', 'era5_wire_relay', 'FAIL', 'not iron')
def _(d): pt(d, 'core')['material'] = 'oak'
@case('armature too far for the magnet', 'era5_wire_relay', 'FAIL', 'armature needs')
def _(d):
  pt(d, 'arm')['at'][2] += 0.006; pt(d, 'post')['shape']['z'] += 0.012; pt(d, 'post')['at'][2] += 0.006; jn(d, 'hinge_arm')['at'][2] += 0.006
@case('claimed current too high', 'era5_wire_relay', 'FAIL', 'claims')
def _(d): d['claims']['drive.current_A'] = 0.5
@case('solder on wood', 'era5_wire_relay', 'FAIL', 'metals only')
def _(d): jn(d, 'press_core')['kind'] = 'solder'; jn(d, 'press_core')['fastener'] = {'material': 'tin'}
@case('good adder passes', 'era5_relay_adder', 'PASS')
def _(d): pass
@case('adder wired wrong (sum is OR)', 'era5_relay_adder', 'FAIL', 'output sum')
def _(d): d['logic']['elements'][3]['gate'] = 'and'
@case('logic element with no switching part', 'era5_relay_adder', 'FAIL', 'cannot switch')
def _(d): d['moves'] = [m for m in d['moves'] if m['part'] != 'arm_carry']
@case('good lenses pass', 'era6_light_relay', 'PASS')
def _(d): pass
@case('screen out of focus', 'era6_light_relay', 'FAIL', 'image forms')
def _(d):
  for p in d['parts']:
    if p['id'] in ('screen', 'stand_screen'): p['at'][0] += 0.04
  for j in d['joints']:
    if j['id'] in ('screen_solder', 'thread_screen'): j['at'][0] += 0.04
@case('lens of clay', 'era6_light_relay', 'FAIL', 'refractive')
def _(d): pt(d, 'lens_b')['material'] = 'fired_clay'
@case('good beacon passes', 'era1_fire_relay', 'PASS')
def _(d): pass
@case('beacon falls over (crib above the bottom logs shoved 1.2 m sideways)', 'era1_fire_relay', 'FAIL', 'topples')
def _(d):
  for p in d['parts']:
    if p['at'][2] > 0.1: p['at'][0] += 1.2
  for j in d['joints']:
    if j['at'][2] > 0.17: j['at'][0] += 1.2
@case('part held by nothing', 'era1_fire_relay', 'FAIL', 'held by nothing')
def _(d): pt(d, 'hearth')['at'][2] += 0.3; pt(d, 'charcoal_bed')['at'][2] += 0.3
@case('lashing made of iron rod', 'era1_fire_relay', 'FAIL', None)
def _(d): jn(d, 'lash3')['fastener']['material'] = 'granite'
@case('good sky-cable mast passes', 'era6_sky_cable', 'PASS')
def _(d): pass
@case('guy of thin cord snaps', 'era6_sky_cable', 'FAIL', 'guy guy_a')
def _(d): pt(d, 'guy_a')['shape']['r'] = 0.002
@case('anchor stone too light, dragged', 'era6_sky_cable', 'FAIL', 'sideways pull')
def _(d): pt(d, 'anchor_b')['shape'].update(x=0.3, y=0.3)
@case('no guys on an end mast', 'era6_sky_cable', 'FAIL', 'needs guys')
def _(d): d['nets'][0]['guys'] = []
@case('line strung too tight breaks', 'era6_sky_cable', 'FAIL', 'line')
def _(d): d['nets'][0]['sag_m'] = 0.1
@case('slender mast buckles', 'era6_sky_cable', 'FAIL', 'buckles')
def _(d): pt(d, 'mast')['shape']['r'] = 0.015
@case('good tally store passes', 'era1_tally_store', 'PASS')
def _(d): pass
@case('stone floating over the others', 'era1_tally_store', 'FAIL', 'do not touch')
def _(d): pt(d, 'stone4')['at'][2] += 0.02
@case('good line station passes', 'era5_line_station', 'PASS')
def _(d): pass
@case('key lifted off the anvil: open circuit', 'era5_line_station', 'FAIL', 'open circuit')
def _(d): pt(d, 'key_lever')['at'][2] += 0.004
@case('line too long for the sounder', 'era5_line_station', 'FAIL', 'receiver needs')
def _(d): pt(d, 'line')['length_m'] = 60000.0
@case('earth plate not in the ground', 'era5_line_station', 'FAIL', 'earth return')
def _(d): pt(d, 'earth_plate')['at'][2] += 0.05
@case('good heliograph passes', 'era4_heliograph', 'PASS')
def _(d): pass
@case('mirror of wood throws no beam', 'era4_heliograph', 'FAIL', 'polished metal')
def _(d): pt(d, 'mirror')['material'] = 'oak'
@case('bronze left rough, not polished', 'era4_heliograph', 'FAIL', 'polished metal')
def _(d): pt(d, 'mirror').pop('finish')
@case('lashed leg sunk into the head block', 'era4_heliograph', 'FAIL', 'sink')
def _(d): pt(d, 'leg0')['shape']['points'][0][2] += 0.02
@case('mirror fixed, cannot aim', 'era4_heliograph', 'FAIL', 'cannot be turned')
def _(d): d['moves'] = [m for m in d['moves'] if m['part'] != 'mirror']
@case('good relay memory passes', 'era5_relay_memory', 'PASS')
def _(d): pass
@case('latch wired as AND forgets the bit', 'era5_relay_memory', 'FAIL', 'claims')
def _(d): d['logic']['elements'][0]['gate'] = 'and'
@case('feedback wire left out of the latch', 'era5_relay_memory', 'FAIL', 'not wired')
def _(d):
  d['parts'] = [p for p in d['parts'] if p['id'] != 'w_nq0_q0']; d['joints'] = [j for j in d['joints'] if 'w_nq0_q0' not in j['id']]
@case('ring of inverters never settles', 'era5_relay_memory', 'FAIL', 'never settle')
def _(d): d['logic']['elements'] = [dict(id='q0', gate='not', inputs=['nq0'], part='arm_q0'), dict(id='nq0', gate='not', inputs=['x'], part='arm_nq0'),
                                    dict(id='x', gate='not', inputs=['q0'], part='arm_q1')]
@case('good spark station passes', 'era7_spark_station', 'PASS')
def _(d): pass
@case('receiver coil wound with 6 turns: off tune', 'era7_spark_station', 'FAIL', 'tunes to')
def _(d): pt(d, 'tank_coil')['shape']['turns'] = 6
@case('flint instead of pyrite: nothing rectifies', 'era7_spark_station', 'FAIL', 'does not rectify')
def _(d): pt(d, 'crystal')['material'] = 'flint'
@case('balls 30 mm apart: the coil cannot spark it', 'era7_spark_station', 'FAIL', 'gap needs')
def _(d):
  pt(d, 'ball_a')['at'][1] += 0.0135; pt(d, 'ball_b')['at'][1] -= 0.0135
@case('lead from receiver to the feed left out', 'era7_spark_station', 'FAIL', 'not wired')
def _(d):
  d['parts'] = [p for p in d['parts'] if p['id'] != 'lead_tb']; d['joints'] = [j for j in d['joints'] if 'tb_' not in j['id'] and 'ph2_lead' not in j['id'] and 'pb_lead' not in j['id']]
@case('hammer spring fixed: no break, no spark', 'era7_spark_station', 'FAIL', 'cannot move')
def _(d): d['moves'] = [m for m in d['moves'] if m['part'] != 'spring']
@case('covered lead only laid against the feed, not soldered', 'era7_spark_station', 'FAIL', 'not wired')
def _(d): d['joints'] = [j for j in d['joints'] if j['id'] != 'solder_tb_feed']
# job 47 (12 Dec): more planted faults in the spark station; the two that passed (a condenser plate slid off, a granite
# earphone magnet) closed in the gate the same day
@case('induction coil core of copper', 'era7_spark_station', 'FAIL', 'core is not iron')
def _(d): pt(d, 'ic_core')['material'] = 'copper'
@case('cells filled with fresh water', 'era7_spark_station', 'FAIL', 'not an electrolyte')
def _(d):
  for i in range(6): pt(d, 'brine%d' % i)['material'] = 'water'
@case('cells of copper on copper give no volts', 'era7_spark_station', 'FAIL', '0.00 V')
def _(d):
  for i in range(6): pt(d, 'iron%d' % i)['material'] = 'copper'
@case('tank condenser plate slid 20 mm off its twin', 'era7_spark_station', 'FAIL', 'tunes to')
def _(d): pt(d, 'plate_b')['at'][2] += 0.02
@case('whisker lifted off the crystal', 'era7_spark_station', 'FAIL', 'does not touch the crystal')
def _(d): pt(d, 'whisker')['at'][2] += 0.01
@case('gap balls of oak', 'era7_spark_station', 'FAIL', 'solder joins metals only')
def _(d):
  for b in ('ball_a', 'ball_b'): pt(d, b)['material'] = 'oak'
@case('dipole arms of bast fibre', 'era7_spark_station', 'FAIL', 'not a metal conductor')
def _(d):
  for b in ('arm_a', 'arm_b'): pt(d, b)['material'] = 'bast_fibre'
@case('earphone diaphragm of oak', 'era7_spark_station', 'FAIL', 'diaphragm is not iron')
def _(d): pt(d, 'diaphragm')['material'] = 'oak'
@case('earphone magnet of granite', 'era7_spark_station', 'FAIL', 'holds no magnetism')
def _(d): pt(d, 'phone_core')['material'] = 'granite'
@case('earphone names no magnet', 'era7_spark_station', 'FAIL', 'names no magnet')
def _(d): next(n for n in d['nets'] if n['kind'] == 'radio')['phone'].pop('magnet')
@case('secondary of 50 turns cannot step up', 'era7_spark_station', 'FAIL', 'does not step')
def _(d): pt(d, 'secondary')['shape']['turns'] = 50
@case('claims 5000 km reach', 'era7_spark_station', 'FAIL', 'reach_km')
def _(d): d['claims']['radio.reach_km'] = 5000
@case('claims ten times the frequency', 'era7_spark_station', 'FAIL', 'f_MHz')
def _(d): d['claims']['radio.f_MHz'] = 945.56
@case('primary of iron wire still sparks (more resistance, enough current)', 'era7_spark_station', 'PASS')
def _(d): pt(d, 'primary')['material'] = 'iron'
# era II messenger-bird loft and the wind check (12 Dec)
def _msg(d): return next(n for n in d['nets'] if n['kind'] == 'messenger')
@case('bird loft passes', 'era2_bird_loft', 'PASS')
def _(d): pass
@case('loft bird of 0.4 kg with a 2 m span', 'era2_bird_loft', 'FAIL', 'no flying shape')
def _(d): _msg(d)['bird']['span_m'] = 2.0
@case('loft bird fattened to 40% to claim more reach', 'era2_bird_loft', 'FAIL', 'at most 15%')
def _(d): _msg(d)['bird']['fat_frac'] = 0.4
@case('entrance slot only 60 mm high', 'era2_bird_loft', 'FAIL', 'entrance')
def _(d):
  for p in d['parts']:
    if p['id'] == 'front_low': p['shape']['z'] = 0.26; p['at'][2] += 0.04
@case('trap flap nailed shut', 'era2_bird_loft', 'FAIL', 'cannot swing in')
def _(d): d['moves'] = []
@case('loft claims 3000 km', 'era2_bird_loft', 'FAIL', 'reach_km')
def _(d): d['claims']['messenger.reach_km'] = 3000
@case('loft on a pine footing blows over in a gale', 'era2_bird_loft', 'FAIL', 'blows over')
def _(d): pt(d, 'footing')['material'] = 'pine'
@case('spark station mast on an oak footing blows over', 'era7_spark_station', 'FAIL', 'blows over')
def _(d): pt(d, 'footing')['material'] = 'oak'
@case('spark station on a 45 m/s storm coast', 'era7_spark_station', 'FAIL', 'blows over')
def _(d): d['site'] = dict(d.get('site') or {}, wind_ms=45)
@case('a pot is taken in from a storm: no wind test', 'era1_tally_store', 'PASS')
def _(d): d['site'] = dict(d.get('site') or {}, wind_ms=45)
@case('guy eye held by a 3 mm copper pin', 'era6_sky_cable', 'FAIL', 'pin into anchor_a holds')
def _(d): jn(d, 'pin_eye_a')['fastener'].update(material='copper', d_m=0.003)
@case('guy eye not pinned to its stone', 'era6_sky_cable', 'FAIL', None)
def _(d): d['joints'] = [j for j in d['joints'] if j['id'] != 'pin_eye_a']
def _vote(d): return next(n for n in d['nets'] if n['kind'] == 'crystal')
@case('crystal vote board passes', 'era6_crystal_vote', 'PASS')
def _(d): pass
@case('vote board claims an OR of three', 'era6_crystal_vote', 'FAIL', 'solved 00010111')
def _(d): _vote(d)['truth'] = [0, 1, 1, 1, 1, 1, 1, 1]
@case('points set on iron instead of pyrite', 'era6_crystal_vote', 'FAIL', 'both ways')
def _(d):
  for p in d['parts']:
    if p['id'].startswith('crystal'): p['material'] = 'iron'
@case('pull-ups wound of copper', 'era6_crystal_vote', 'FAIL', 'barely resists')
def _(d):
  for n in ('ab', 'bc', 'ac'): pt(d, 'res_' + n)['material'] = 'copper'
@case('pull-ups of a tenth the wire: the points burn', 'era6_crystal_vote', 'FAIL', 'burns it')
def _(d):
  for n in ('ab', 'bc', 'ac'): pt(d, 'res_' + n)['shape']['turns'] //= 10
@case('relay armature 4x heavier: no clear 1', 'era6_crystal_vote', 'FAIL', 'solved')
def _(d): p = pt(d, 'arm_out'); p['shape']['z'] = 0.024; p['at'][2] += 0.009
@case('plus stud of key A moved onto the minus stud of B', 'era6_crystal_vote', 'FAIL', 'a short')
def _(d): pt(d, 'stud_uA')['at'][1] = pt(d, 'stud_dB')['at'][1] - 0.0055
@case('point lifted off its crystal', 'era6_crystal_vote', 'FAIL', 'does not touch')
def _(d):
  for q in pt(d, 'whisker3')['shape']['points'][2:]: q[2] += 0.01
@case('key B glued fast', 'era6_crystal_vote', 'FAIL', 'key key_B cannot move')
def _(d): d['moves'] = [m for m in d['moves'] if m['part'] != 'key_B']
@case('minus stud of key C out of the key\'s swing', 'era6_crystal_vote', 'FAIL', 'cannot land')
def _(d): pt(d, 'stud_dC')['at'][0] -= 0.01
@case('vote board with an unbacked claim', 'era6_crystal_vote', 'FAIL', 'unbacked')
def _(d): d['claims']['vote.thoughts_per_s'] = 50
def _door(d): return next(n for n in d['nets'] if n['kind'] == 'door')
@case('door ring passes', 'eraB_door_ring', 'PASS')
def _(d): pass
@case('door fed down a long thin line (0.5 ohm)', 'eraB_door_ring', 'FAIL', 'the door rule needs')
def _(d): _door(d)['supply']['ohm'] = 0.5
@case('door fed at 600 V', 'eraB_door_ring', 'FAIL', 'the door rule needs')
def _(d): _door(d)['supply']['volts'] = 600.0
@case('door held for a slow cart: winding cooks', 'eraB_door_ring', 'FAIL', 'winding heats')
def _(d): _door(d)['crossing'] = {'length_m': 6.0, 'speed_m_s': 0.3}
@case('door wound of iron', 'eraB_door_ring', 'FAIL', None)
def _(d): pt(d, 'winding')['material'] = 'iron'
@case('door claims a 3 m opening', 'eraB_door_ring', 'FAIL', 'aperture_m')
def _(d): d['claims']['door.aperture_m'] = 3.0
@case('door: an iron cart (200 kg iron) driven through', 'eraB_door_ring', 'FAIL', 'pulled in with')
def _(d): _door(d)['crossing']['iron_kg'] = 200.0
@case('door: a bronze cart with no iron goes through', 'eraB_door_ring', 'PASS')
def _(d): _door(d)['crossing']['iron_kg'] = 0.0
@case('door: an iron bar left on the ground by the face', 'eraB_door_ring', 'FAIL', 'pulls iron part')
def _(d): d['parts'].append({'id': 'bar', 'material': 'iron', 'shape': {'kind': 'box', 'x': 0.2, 'y': 0.03, 'z': 0.03}, 'at': [0.0, -0.45, 0.015]})
@case('door: band of thick plain steel is pulled but holds', 'eraB_door_ring', 'PASS')
def _(d): pt(d, 'band')['material'] = 'steel'
@case('door: thin aluminium car skin crosses (tiny eddy drag)', 'eraB_door_ring', 'PASS')
def _(d): _door(d)['crossing'].update(metal=[{'material': 'aluminium', 't_m': 0.003, 'm3': 0.03}], push_N=500.0)
@case('door: copper block rammed through at 10 m/s, eddy drag beats the push', 'eraB_door_ring', 'FAIL', 'eddy drag')
def _(d): _door(d)['crossing'].update(metal=[{'material': 'copper', 't_m': 0.15, 'm3': 0.1}], speed_m_s=10.0, push_N=2000.0)
@case('ground-current station passes', 'era7_ground_station', 'PASS')
def _(d): pass
@case('ground station on molten-rock soil 5 S/m', 'era7_ground_station', 'FAIL', 'outside real soils')
def _(d): d['site']['soil_S_m'] = 5.0
@case('ground station buzzer glued: steady current', 'era7_ground_station', 'FAIL', 'cannot move')
def _(d): d['moves'] = [m for m in d['moves'] if m['part'] != 'arm']
@case('ground station earphone core of clay', 'era7_ground_station', 'FAIL', 'no standing magnet')
def _(d): pt(d, 'phone_core')['material'] = 'fired_clay'
@case('ground station claims 5 km', 'era7_ground_station', 'FAIL', 'ground.reach_km')
def _(d): d['claims']['ground.reach_km'] = 5.0
@case('ground station with one cell and a 0.2 m plate: not past its own plates', 'era7_ground_station', 'FAIL', 'not a signal')
def _(d):
  n = d['nets'][0]; n['cells'] = n['cells'][-1:]; n['path'] = [p for p in n['path'] if not any(p == '%s%d' % (a, k) for a in ('iron', 'brine', 'copper', 'link') for k in range(5))]
  pt(d, 'earth_plate')['shape'].update(x=0.2, y=0.2)
@case('rock-knocking station passes', 'era6_knock_station', 'PASS')
def _(d): pass
@case('knock station on rock of Q 5 (no real rock)', 'era6_knock_station', 'FAIL', 'outside real near-surface rock')
def _(d): d['site']['rock_Q'] = 5
@case('knock head laid on its side', 'era6_knock_station', 'FAIL', 'end-on')
def _(d): pt(d, 'head')['rot'] = [0, 90, 0]
@case('knock anvil on a 10 cm shim off the rock', 'era6_knock_station', 'FAIL', 'not seated')
def _(d): pt(d, 'anvil')['at'][2] += 0.1
@case('knock head of iron: the blow crushes the granite', 'era6_knock_station', 'FAIL', 'the blow presses')
def _(d): pt(d, 'head')['material'] = 'iron'
@case('knock rope tied by the pivot: one hauler cannot lift it', 'era6_knock_station', 'FAIL', 'lifting takes')
def _(d): _knock(d)['pull_at'] = [2.4, 0, 1.40]
@case('knock head not bound to the beam', 'era6_knock_station', 'FAIL', 'not fixed to the beam')
def _(d): d['joints'] = [j for j in d['joints'] if j['id'] != 'lash_head']
@case('knock lifted 4 deg on broken rock (Q 12): heard no farther than through the air', 'era6_knock_station', 'FAIL', 'not past 100 m')
def _(d): _knock(d)['lift_deg'] = 4; d['site']['rock_Q'] = 12
@case('knock listening bowl on a stool', 'era6_knock_station', 'FAIL', 'listening bowl')
def _(d):
  for q in ('bowl_wall', 'bowl_top'): pt(d, q)['at'][2] += 0.4
@case('knock station claims 1 km', 'era6_knock_station', 'FAIL', 'knock.reach_km')
def _(d): d['claims']['knock.reach_km'] = 1.0
def _knock(d): return next(n for n in d['nets'] if n['kind'] == 'knock')
# planted faults in the World Clock's own designs (designs/engine_day60): the gate must catch each one
@case('engine pot claims twice what it holds', 'engine_day60/dry_plain-hezu', 'FAIL', 'claims')
def _(d): d['claims']['holds_L'] *= 2
@case('engine fire pit claims 300 C hotter', 'engine_day60/dry_plain-pule', 'FAIL', 'claims')
def _(d): d['claims']['fire_C'] += 300
@case('engine cord claims three times its strength', 'engine_day60/frost_steppe-fobi', 'FAIL', 'claims')
def _(d): d['claims']['cord_N'] *= 3
@case('engine lens claims a longer focus', 'engine_day60/reed_mere-mimo', 'FAIL', 'claims')
def _(d): d['claims']['P1.focal_m'] *= 1.5
@case('engine wire made of oak', 'engine_day60/rocky_hill-fivo', 'FAIL', 'does not conduct')
def _(d): d['parts'][0]['material'] = 'oak'
@case('engine drum skin lifted off its body', 'engine_day60/forest_flats-hesu', 'FAIL', 'do not touch')
def _(d): d['parts'][-1]['at'][2] += 0.05
@case('engine cord held out 4 m straight and stiff', 'engine_day60/salt_shore-rohi', 'FAIL', 'is limp')
def _(d):
  p = pt(d, 'P2'); p['shape'] = {'kind': 'rod_path', 'points': [[-2.0, 0, 0], [2.0, 0, 0]], 'r': 0.0025}; p['at'] = [0.0, 0.0, 0.1035]
  jn(d, 'J1')['at'] = [0.0, 0.0, 0.1035]
# ---------------------------------------------------------------- planted faults, review of 12 Dec (duet/minds-invention-faults)
# Each one is a number or flag a design sets for itself that let it talk past the physics before this branch.
@case('declared light load: the arm still carries what falls', 'era6_sky_cable', 'FAIL', 'carries 164 N')
def _(d): jn(d, 'bolt_arm')['fastener']['d_m'] = 0.0009; jn(d, 'bolt_arm')['load_N'] = 1
@case('cord stronger than its own fibres (efficiency 1.0)', 'engine_day60/frost_steppe-fobi', 'FAIL', 'outside real limits')
def _(d): pt(d, 'P2')['efficiency'] = 1.0; d['claims']['cord_N'] *= 4
@case('thin guy rescued by efficiency 3.0', 'era6_sky_cable', 'FAIL', 'outside real limits')
def _(d): pt(d, 'guy_a')['shape']['r'] = 0.002; pt(d, 'guy_a')['efficiency'] = 3.0
@case('fire signal sent from a clay daub', 'era1_fire_relay', 'FAIL', 'neither burns')
def _(d): d['nets'][0]['path'] = ['hearth']; d['claims'] = {}
@case('clay hearth lifted 30 cm and marked loose', 'era1_fire_relay', 'FAIL', 'lying on nothing')
def _(d):
  for q in ('hearth', 'charcoal_bed'): pt(d, q)['at'][2] += 0.3; pt(d, q)['loose'] = True
@case('oak crank "fused" to a bronze gear', 'era4_count_wheels', 'FAIL', 'one piece of one stuff')
def _(d): j = jn(d, 'crank_bolt'); j['kind'] = 'fused'; j.pop('fastener')
@case('pinion with 15.5 teeth', 'era4_count_wheels', 'FAIL', 'whole number of teeth')
def _(d): pt(d, 'pinion')['shape']['teeth'] = 15.5
@case('clay hearth of negative thickness (weighs less than nothing)', 'era1_fire_relay', 'FAIL', 'positive number')
def _(d): pt(d, 'hearth')['shape']['z'] = -0.04
@case('coil wire said to be 1 mm long (8x the current)', 'era5_wire_relay', 'FAIL', 'is built')
def _(d):
  pt(d, 'coil')['length_m'] = 0.001; d['claims']['drive.current_A'] = 0.48
@case('earth return of -560 ohm carries 60 km', 'era5_line_station', 'FAIL', 'below what one plate')
def _(d): pt(d, 'line')['length_m'] = 60000.0; d['nets'][0]['earth_ohm'] = -560
@case('receiver threshold declared 0.1 mA on a 60 km line', 'era5_line_station', 'FAIL', 'receiver needs')
def _(d): pt(d, 'line')['length_m'] = 60000.0; d['nets'][0]['detect_A'] = 1e-4
@case('armature too far, excused by a 0.01 lever', 'era5_wire_relay', 'FAIL', 'outside what a relay')
def _(d):
  pt(d, 'arm')['at'][2] += 0.006; pt(d, 'post')['shape']['z'] += 0.012; pt(d, 'post')['at'][2] += 0.006
  jn(d, 'hinge_arm')['at'][2] += 0.006; jn(d, 'bolt_post')['fastener']['l_m'] += 0.012; d['nets'][0]['drives']['lever'] = 0.01
@case('square polished plate mirror throws its beam', 'era4_heliograph', 'PASS')
def _(d): pt(d, 'mirror')['shape'] = {'kind': 'box', 'x': 0.2, 'y': 0.2, 'z': 0.006}
@case('glaze named "bellows": charcoal fire claims 1300 C', 'engine_day60/dry_plain-pule', 'FAIL', 'do not blow')
def _(d): pt(d, 'P2')['material'] = 'charcoal'; pt(d, 'P3')['role'] = 'bellows'; d['claims']['fire_C'] = 1300
@case('signal net names a part that is not built', 'era1_fire_relay', 'FAIL', 'not built')
def _(d): d['nets'][0]['path'] = ['torch']
# holes the duet fault run found, closed 12 Dec: glued bonds carry load (shear x SDF contact area, softened by sun heat),
# hanging/wall mounts name what they hang from and its fixing, site heights are checked against the place
@case('crossarm held up by beeswax alone', 'era6_sky_cable', 'FAIL', 'cannot carry')
def _(d): j = jn(d, 'bolt_arm'); j['kind'] = 'glue'; j['fastener'] = {'material': 'beeswax'}
@case('beacon declared hanging', 'era1_fire_relay', 'FAIL', 'names nothing it hangs from')
def _(d): d['mount'] = 'hang'
@case('beacon on a 3000 m hill it does not build, claims 200 km', 'era1_fire_relay', 'FAIL', 'stands 3000 m up')
def _(d): d['nets'][0]['stands_on_m'] = 3000.0; d['claims']['beacon.reach_km'] = 199.6
# holes job 48 found (12 Dec): windings of bare wire turn on turn, a light from a lump of wax with no wick
@case('relay wound with bare wire, turn on turn', 'era5_wire_relay', 'FAIL', 'every turn touches')
def _(d): pt(d, 'coil').pop('covered')
@case('relay winding "covered" with copper', 'era5_wire_relay', 'FAIL', 'which conducts')
def _(d): pt(d, 'coil')['covered']['material'] = 'copper'
@case('covered wire thicker than its pitch', 'era5_wire_relay', 'FAIL', 'sit inside each other')
def _(d): pt(d, 'coil')['covered']['t_m'] = 0.0002
@case('spark coil secondary of bare wire', 'era7_spark_station', 'FAIL', 'every turn touches')
def _(d): pt(d, 'secondary').pop('covered')
@case('earphone wound with bare wire', 'era7_spark_station', 'FAIL', 'every turn touches')
def _(d): pt(d, 'phone_coil').pop('covered')
@case('candle with its wick pulled out', 'era6_light_relay', 'FAIL', 'no wick')
def _(d):
  d['parts'] = [p for p in d['parts'] if p['id'] != 'wick']; d['joints'] = [j for j in d['joints'] if j['id'] != 'wick_cast']

# holes the day-90 audit found (12 Dec, duet/world-clock-day90): grown tubes bigger or thinner than any bone or reed
# grows, and drum skins the converter laid on the ground under the body instead of over its mouth
@case('bone tube cut as bone grows passes', 'engine_day60/dry_plain-hezu', 'PASS')
def _(d):
  pt(d, 'P1')['shape'].update(r_in=0.012, r_out=0.02); pt(d, 'P1')['at'][2] = 0.037
  pt(d, 'P1_floor')['shape']['r'] = 0.0125; jn(d, 'P1_floor_J')['at'][0] = 0.012; d['claims'] = {}
@case('reed tube wider than a reed grows', 'engine_day60/dry_plain-hezu', 'FAIL', 'does not grow that wide')
def _(d):
  for p in d['parts']: p['material'] = 'reed'
  pt(d, 'P1')['shape'].update(r_in=0.03, r_out=0.034); pt(d, 'P1_floor')['shape']['r'] = 0.0305; jn(d, 'P1_floor_J')['at'][0] = 0.03; d['claims'] = {}
@case('drum skin laid on the ground under its body', 'engine_day60/forest_flats-hesu', 'FAIL', 'not stretched over the open mouth')
def _(d):
  pt(d, 'P1')['at'][2] = 0.001
  for q in ('P2', 'P2_floor'): pt(d, q)['at'][2] += 0.002
  jn(d, 'P2_floor_J')['at'][2] += 0.002; jn(d, 'J1')['at'][2] = 0.002
@case('drum skin lifted off its rim', 'engine_day60/forest_flats-hesu', 'FAIL', 'not stretched over the open mouth')
def _(d): pt(d, 'P1')['at'][2] += 0.02; jn(d, 'J1')['at'][2] += 0.02
# World Clock inventions the gate now fails, as built (findings for the invention engine, not gate bugs): each must
# keep failing for its named reason until the engine sends a real-size build
ENGINE_FINDINGS = {}
for day in ('engine_day60',):   # the day-60 snapshot is the engine before grown sizes (agole PR 50); day 90 is re-run after it
  for b in ('dry_plain-hezu', 'forest_flats-fite', 'frost_steppe-tebema', 'reed_mere-lolige', 'rocky_hill-zemele', 'salt_shore-difebu'):
    ENGINE_FINDINGS[day + '/' + b] = 'bone does not grow that thin'
  ENGINE_FINDINGS[day + '/reed_mere-vuga'] = 'reed does not grow that wide'
for b, why in ENGINE_FINDINGS.items():
  case('invention %s fails as built: %s' % (b, why), b, 'FAIL', why)(lambda d: None)
@case('bundle of 16 bound 2 m reeds claims it floats upright on its air', 'engine_day90/reed_mere-vuga', 'FAIL', 'float_kg')
def _(d): d['claims']['float_kg'] = 37.5
@case('bundle loses a reed: the rest no longer touch', 'engine_day90/reed_mere-vuga', 'FAIL', None)
def _(d): pt(d, 'P1_2')['at'][0] += 0.05
@case('fire in a wooden tub', 'engine_day60/dry_plain-pule', 'FAIL', 'burns, melts or cracks its own vessel')
def _(d): pt(d, 'P1')['material'] = 'oak'; pt(d, 'P1_floor')['material'] = 'oak'

# ---------------------------------------------------------------- every invention, as built, must pass
covered = {b for _, b, _, e, _, _ in CASES if e == 'PASS'}
for f in sorted(glob.glob(os.path.join(HERE, 'designs', '*.json')) + glob.glob(os.path.join(HERE, 'designs', 'engine_day60', '*.json'))
                + glob.glob(os.path.join(HERE, 'designs', 'engine_day90', '*.json'))):
  b = os.path.relpath(f, os.path.join(HERE, 'designs'))[:-5]
  if b not in covered and b not in ENGINE_FINDINGS: case('invention %s passes as built' % b, b, 'PASS')(lambda d: None)

# ---------------------------------------------------------------- checks on the data the gate trusts
LIMITS = {'density': (0.08, 22600), 'E': (1e5, 1.2e12), 'sigma': (1e-20, 6.31e7), 'n': (1.0, 2.6), 'potential_V': (-3.05, 1.6),
          'melts_C': (-273, 3700), 'strength': (1e4, 7e9), 'shear': (1e4, 5e9), 'fuel_MJ': (1, 142), 'k': (0.005, 2500)}
def stuff_in_real_limits():
  """Every material the gate can read has numbers inside what any real stuff has (silver conducts best, osmium is
  densest, hydrogen burns hottest per kg, diamond refracts most of the clear stuffs)."""
  out = []
  for n in sorted(set(M.OI) | set(M.EXTRA) | set(M.MATTER)):
    m = M.get(n)
    out += ['%s %s=%g' % (n, k, m[k]) for k, (lo, hi) in LIMITS.items() if m.get(k) is not None and not lo <= m[k] <= hi]
    out += ['%s f0_rgb=%s' % (n, m['f0_rgb'])] if m['f0_rgb'] and not all(0 < c <= 1 for c in m['f0_rgb']) else []
    out += ['%s is a metal that does not conduct' % n] if m['kind'] == 'metal' and (m['sigma'] or 0) < 1e5 else []
  return not out, '; '.join(out[:12]) or '%d materials inside real limits' % len(set(M.OI) | set(M.EXTRA) | set(M.MATTER))
def engine_mass_matches_build():
  """What the World Clock says each part weighs and what the build weighs agree within 1.5x (as built from its shape
  and stuff). The gate weighs the build, so a mismatch means stands, joint loads and floats are judged on a different
  thing from the one the engine invented."""
  out = []
  for f in sorted(glob.glob(os.path.join(HERE, 'designs', 'engine_day60', '*.json'))):
    d = json.load(open(f)); g = G.Gate(d); g.load_parts(); g.mass()
    for p in d['parts']:
      e = p.get('engine_mass_kg')
      b = g.part_kg.get(p['id'], 0) + g.part_kg.get(p['id'] + '_floor', 0)   # a vessel's floor is made in one piece with its wall
      if e and p['id'] in g.part_kg and not 1 / 1.5 <= b / e <= 1.5:
        out.append('%s %s %s %.3g kg built, engine %.3g kg' % (os.path.basename(f)[:-5], p['id'], p['material'], b, e))
  return not out, '%d parts off: ' % len(out) + '; '.join(out[:8])
def converter_puts_drum_skin_over_rim():
  """from_engine.py on an engine drum whose skin is listed first and is more than twice the rim: the skin must end up
  over the body's mouth (it used to become the ground sheet with the body standing on it), and the drum must pass."""
  import from_engine as FE
  b = {'id': 'test-drum', 'era': 'I', 'place': 'forest_flats', 'name': 'drum', 'for': 'sound_dB', 'claims': {}, 'moves': [],
       'parts': [{'id': 'P1', 'material': 'hide', 'role': 'head', 'shape': {'kind': 'box', 'length': 0.5, 'width': 0.5, 'thickness': 0.002}, 'mass_kg': 0.5},
                 {'id': 'P2', 'material': 'bark', 'role': 'vessel', 'shape': {'kind': 'tube', 'inner_radius': 0.119, 'wall': 0.004, 'height': 0.179}, 'mass_kg': 0.4}],
       'joints': [{'id': 'J1', 'kind': 'lash', 'a': 'P1', 'b': 'P2', 'fastener': {'material': 'bast_fibre', 'd_m': 0.005, 'count': 4}, 'load_N': 200}],
       'nets': [{'kind': 'sound', 'path': ['P1', 'P2']}]}
  d = FE.convert(b); r = G.check(d); skin = pt(d, 'P1')
  return r['verdict'] == 'PASS' and skin['at'][2] > 0.1, 'skin at %.3f m, %s %s' % (skin['at'][2], r['verdict'], '; '.join(r['fails'])[:200])
DATA = [('stuff the gate reads is inside real limits', stuff_in_real_limits, None),
        ('converter lays a drum skin over the rim', converter_puts_drum_skin_over_rim, None),
        ('engine part masses match the build', engine_mass_matches_build, None)]


def run_case(i):
  name, base, fn, expect, needle, xf = CASES[i]
  try:
    d = copy.deepcopy(load(base)); fn(d); r = G.check(d)
  except Exception as e:
    r = dict(verdict='CRASH', fails=['%s: %s' % (type(e).__name__, e)])
  ok = r['verdict'] == expect and (needle is None or expect == 'PASS' or any(needle in f for f in r['fails']))
  tag = ('XPASS' if ok else 'XFAIL') if xf else ('ok' if ok else 'BAD')
  return tag, '%-5s %-60s -> %s %s' % (tag, name, r['verdict'], ('; '.join(r['fails'])[:150]) if not ok or expect == 'FAIL' else '') + \
              ('\n        known hole: %s' % xf if xf and not ok else '')


if __name__ == '__main__':
  if JOBS > 1:
    from multiprocessing import Pool
    with Pool(JOBS) as pool: res = pool.map(run_case, range(len(CASES)))
  else: res = [run_case(i) for i in range(len(CASES))]
  for _, line in res: print(line)
  for name, fn, xf in DATA:
    ok, msg = fn(); tag = ('XPASS' if ok else 'XFAIL') if xf else ('ok' if ok else 'BAD'); res.append((tag, ''))
    print('%-5s %-60s -> %s%s' % (tag, name, msg[:300], ('\n        known hole: %s' % xf) if xf and not ok else ''))
  n = {t: sum(1 for x, _ in res if x == t) for t in ('ok', 'BAD', 'XFAIL', 'XPASS')}
  print('TESTS', 'PASS' if not n['BAD'] else 'FAIL', n['ok'], '/', n['ok'] + n['BAD'], '(%d known holes xfail, %d xpass)' % (n['XFAIL'], n['XPASS']))
  sys.exit(1 if n['BAD'] else 0)
