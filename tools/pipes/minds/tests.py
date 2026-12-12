# The physics gate must FAIL broken builds, not just pass good ones. Each case breaks one fixture in one way.
#   python3 tests.py      (exit 1 if any case is judged wrongly)
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import physics_gate as G
def load(n): return json.load(open(os.path.join(HERE, 'designs', n + '.json')))
def jn(d, jid): return next(j for j in d['joints'] if j['id'] == jid)
def pt(d, pid): return next(p for p in d['parts'] if p['id'] == pid)
CASES = []
def case(name, base, expect, needle=None):
  def deco(fn): CASES.append((name, base, fn, expect, needle)); return fn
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
@case('beacon falls over (crib shifted off its footing)', 'era1_fire_relay', 'FAIL', 'topples')
def _(d):
  for p in d['parts']:
    if p['id'] != 'footing': p['at'][0] += 1.2
  for j in d['joints']: j['at'][0] += 1.2
@case('part held by nothing', 'era1_fire_relay', 'FAIL', 'held by nothing')
def _(d): pt(d, 'fire_dish')['at'][2] += 0.3; pt(d, 'charcoal_bed')['at'][2] += 0.3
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
bad = 0
for name, base, fn, expect, needle in CASES:
  d = copy.deepcopy(load(base)); fn(d); r = G.check(d)
  ok = r['verdict'] == expect and (needle is None or expect == 'PASS' or any(needle in f for f in r['fails']))
  bad += not ok
  print('%-4s %-48s -> %s %s' % ('ok' if ok else 'BAD', name, r['verdict'], ('; '.join(r['fails'])[:150]) if not ok or expect == 'FAIL' else ''))
print('TESTS', 'PASS' if not bad else 'FAIL', len(CASES) - bad, '/', len(CASES))
sys.exit(1 if bad else 0)
