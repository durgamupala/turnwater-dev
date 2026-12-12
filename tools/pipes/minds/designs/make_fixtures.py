# Test designs for the minds pipeline, written in the build-design format (../DESIGN.md) the way the invention engine
# writes them: every part, joint and fastener, with claims the physics gate must reproduce. These stand in until the
# World Clock's open invention engine emits its own designs; they are NOT a list of inventions for Veyra (the engine
# decides what people invent). Each one exercises a different kind of physics:
#   era1_fire_relay   fire signal on a log crib: horizon reach on Veyra's curve, resting stacks, lashings
#   era4_count_wheels gear reckoner: spur mesh, tooth size, ratio, axles, bolts
#   era5_wire_relay   iron|brine|copper cell driving an electromagnet: EMF from electrode potentials, current, pull
#   era5_relay_adder  five relays computing a sum and carry: logic truth table on physical switching parts
#   era6_light_relay  two-lens light path: lensmaker focal lengths, image lands on the receiving plate
#   era1_tally_store  counting stones in a sealed pot and a knotted thong: capacity, cord strength, resting contents
#   era4_heliograph   sun-flash mirror on a tripod: beam intensity from the sun's size, daylight seeing limit, horizon
#   era5_relay_memory two bits kept in relay set/reset latches: stepped through a write/hold/erase sequence
#   era5_line_station earth-return wire line station: 4 cells in series, key, sounder, 5 km reach (engine MNA solver)
#   era7_spark_station spark radio: dipole frequency, Paschen gap, induction-coil charge, tuned receiver, Friis reach
#   era6_sky_cable    end mast of a strung line: sag and pull of the wires, guy ropes, mast buckling (span physics)
#   era7_ground_station ground-current signalling: dipole through the soil, buzzer, earphone (no wire between stations)
#   era6_crystal_vote crystal-contact logic: 2-of-3 vote solved as a circuit (pyrite contacts, wound resistors, keys, relay)
#   era6_knock_station rock knocking: drop-beam blow, anvil on bedrock radiating a surface wave, listening bowl (no wire)
#   python3 make_fixtures.py   (writes *.json next to this file)
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))


def part(pid, mat, kind, at, rot=None, **dims):
  p = {'id': pid, 'material': mat, 'shape': dict(kind=kind, **dims), 'at': [round(v, 6) for v in at]}
  if rot: p['rot'] = rot
  return p


def joint(jid, kind, a, b, at, axis=None, **fast):
  j = {'id': jid, 'kind': kind, 'a': a, 'b': b, 'at': [round(v, 6) for v in at]}
  if axis: j['axis'] = axis
  if fast: j['fastener'] = fast
  return j


def fire_relay():
  """A hill-top fire signal as people without metal build one: a crib of pine logs laid straight on the earth, crossing
  layers lashed at a corner, a deck of logs across the top daubed with a hand-thick layer of clay as the hearth, and a
  bed of charcoal on that. (Job 48, 12 Dec: no longer on a cut 2-tonne granite slab or a 1.5 m fired dish, which
  nobody without metal tools or a kiln could make.)"""
  P, J = [], []
  r = 0.08; z = r; layers = 8
  for k in range(layers):
    along_x = k % 2 == 0
    for s in (-1, 1):
      pid = 'log%d%s' % (k, 'ab'[s > 0])
      at = (0, s * 0.6, z) if along_x else (s * 0.6, 0, z)
      P.append(part(pid, 'pine', 'cylinder', at, rot=[0, 90, 0] if along_x else [90, 0, 0], r=r, h=1.5))
    if k:   # lash one crossing of each layer to the layer below with bast cord
      J.append(joint('lash%d' % k, 'lash', 'log%da' % k, 'log%da' % (k - 1), (-0.6, -0.6, z - r), material='cord', d_m=0.008, wraps=8))
    z += 2 * r
  # the deck: nine logs side by side across the top layer (which runs along y), the outer two lashed down
  ys = [round(-0.64 + 2 * r * i, 3) for i in range(9)]
  for i, yy in enumerate(ys):
    P.append(part('deck%d' % i, 'pine', 'cylinder', (0, yy, z), rot=[0, 90, 0], r=r, h=1.5))
  for i in (0, len(ys) - 1):
    J.append(joint('lash_deck%d' % i, 'lash', 'deck%d' % i, 'log%db' % (layers - 1), (0.6, ys[i], z - r), material='cord', d_m=0.008, wraps=8))
  top = z + r
  P.append(part('hearth', 'clay', 'box', (0, 0, top + 0.02), x=1.4, y=1.4, z=0.04))          # daub pressed onto the deck
  P.append(part('charcoal_bed', 'charcoal', 'cylinder', (0, 0, top + 0.04 + 0.05), r=0.5, h=0.1))
  reach = (math.sqrt(2 * 6.34e6 * (top + 0.14)) + math.sqrt(2 * 6.34e6 * 1.6)) / 1000
  return dict(id='era1_fire_relay', era='I', name='(engine names it)', mount='ground', parts=P, joints=J,
              nets=[dict(id='beacon', kind='sight', path=['charcoal_bed'], observer_h_m=1.6)],
              uses=[{'use': 'light', 'at': [0, -0.9, 1.0]}, {'use': 'climb', 'at': [0, -0.9, 0.3]}],
              claims={'beacon.reach_km': round(reach, 2)})


def count_wheels():
  P, J, MV = [], [], []
  P.append(part('bed', 'oak', 'box', (-0.02, 0, 0.02), x=0.50, y=0.34, z=0.04))
  gears = [('pinion', -0.165, 0.015, 15), ('wheel', 0.0, 0.150, 150)]
  for gid, x, r, n in gears:
    ax = 'axle_' + gid
    P.append(part(ax, 'iron', 'cylinder', (x, 0, 0.052), r=0.004, h=0.044))         # 0.03..0.074: 10 mm in the bed, flush with the gear
    J.append(joint('press_' + gid, 'press', ax, 'bed', (x, 0, 0.035)))
    P.append(part(gid, 'bronze', 'gear', (x, 0, 0.07), r=r, h=0.008, teeth=n))
    J.append(joint('hinge_' + gid, 'hinge', gid, ax, (x, 0, 0.07), axis=[0, 0, 1], material='iron', d_m=0.008, l_m=0.044, through=[gid]))
    MV.append({'part': gid, 'kind': 'rotate', 'axis': [0, 0, 1], 'range': [-360, 360]})
  P.append(part('crank', 'oak', 'box', (-0.165, 0.035, 0.08), x=0.016, y=0.07, z=0.012))
  J.append(joint('crank_bolt', 'bolt', 'crank', 'pinion', (-0.165, 0.009, 0.074), axis=[0, 0, 1], material='iron', d_m=0.003, l_m=0.026))
  P.append(part('dial_mark', 'ochre', 'box', (0.0, 0.12, 0.0745), x=0.004, y=0.02, z=0.001))
  J.append(joint('mark_glue', 'glue', 'dial_mark', 'wheel', (0.0, 0.12, 0.0742), material='resin'))
  return dict(id='era4_count_wheels', era='IV', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV,
              nets=[dict(id='count', kind='mechanical', path=['pinion', 'wheel'])],
              uses=[{'use': 'turn', 'part': 'crank'}, {'use': 'read', 'part': 'wheel'}],
              claims={'count.ratio': 10.0})


def relay(P, J, MV, tag, cx, cy):
  """One electromagnet relay on the shared board: iron core pressed in, a 10-layer thread-covered copper winding glued on, an iron
  armature hinged on a bolted oak post 1 mm above the core."""
  P.append(part('core' + tag, 'iron', 'cylinder', (cx, cy, 0.04), r=0.01, h=0.06))            # z 0.01..0.07
  J.append(joint('press_core' + tag, 'press', 'core' + tag, 'board', (cx, cy, 0.015)))
  # bast-thread-covered magnet wire (0.4 mm copper, 0.05 mm thread): bare wire wound turn on turn would short itself
  P.append(part('coil' + tag, 'copper', 'coil', (cx, cy, 0.045), r_coil=0.0105, r_wire=0.0002, pitch=0.0005, turns=88, layers=10))
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': 0.00005}
  J.append(joint('glue_coil' + tag, 'glue', 'coil' + tag, 'core' + tag, (cx + 0.0101, cy, 0.045), material='resin'))
  P.append(part('post' + tag, 'oak', 'box', (cx + 0.05, cy, 0.0675), x=0.012, y=0.02, z=0.095))  # 0.02..0.115
  J.append(joint('bolt_post' + tag, 'bolt', 'post' + tag, 'board', (cx + 0.05, cy, 0.02), axis=[0, 0, 1], material='iron', d_m=0.005, l_m=0.12))
  P.append(part('arm' + tag, 'iron', 'box', (cx + 0.022, cy, 0.075), x=0.062, y=0.012, z=0.008))   # bottom 0.071: 1 mm gap
  J.append(joint('hinge_arm' + tag, 'hinge', 'arm' + tag, 'post' + tag, (cx + 0.049, cy, 0.075), axis=[0, 1, 0], material='iron', d_m=0.003, l_m=0.034))
  MV.append({'part': 'arm' + tag, 'kind': 'rotate', 'axis': [0, 1, 0], 'range': [-4, 0]})
  # the switched contact: a copper spring under the armature, 0.5 mm below it (the 4 deg pull-in closes it)
  P.append(part('spring' + tag, 'copper', 'box', (cx + 0.03, cy, 0.04525), x=0.004, y=0.024, z=0.0505))   # 0.02..0.0705
  J.append(joint('seat_spring' + tag, 'press', 'spring' + tag, 'board', (cx + 0.03, cy, 0.02)))


def logic_wires(P, J, els, inputs, xs, cy=0.0, front=-0.05):
  """Wire a relay network as its logic says: every input of every element is a copper wire from the source's contact
  spring (or an input terminal on the board's front edge) to the element's coil, soldered at both ends. Each wire
  runs at its own height and lane so no two wires touch."""
  ids = [e['id'] for e in els]; n = 0; used_src, used_dst = {}, {}
  for k, i in enumerate(inputs):
    tx = xs[0] - 0.02 + 0.03 * k
    P.append(part('term_' + i, 'copper', 'cylinder', (tx, front, 0.035), r=0.003, h=0.03))   # 0.02..0.05
    J.append(joint('seat_term_' + i, 'press', 'term_' + i, 'board', (tx, front, 0.02)))
  for e in els:
    e['coil'] = 'coil_' + e['id']; e['contact'] = 'spring_' + e['id']
    for i in e['inputs']:
      if i in ids: sx, sz = xs[ids.index(i)] + 0.03, 0.0705
      else: sx, sz = xs[0] - 0.02 + 0.03 * inputs.index(i), 0.05
      ks = used_src.setdefault(i, 0); used_src[i] += 1; kd = used_dst.setdefault(e['id'], 0); used_dst[e['id']] += 1
      sy = cy + (-1 if ks % 2 == 0 else 1) * (0.009 + 0.0035 * (ks // 2)) if i in ids else front
      dx = xs[ids.index(e['id'])]; side = -1 if kd == 0 else 1          # first input enters the coil from the front, the second from the back
      z = 0.13 + 0.006 * n; lane = cy + 0.035 + 0.0045 * n
      pts = [[sx, sy, sz + 0.0008], [sx, sy, z], [sx, lane, z], [dx, lane, z], [dx, cy + side * 0.03, z], [dx, cy + side * 0.03, 0.045], [dx, cy + side * 0.0161, 0.045]]
      wid = 'w_%s_%s' % (i, e['id']); P.append(part(wid, 'copper', 'rod_path', (0, 0, 0), r=0.0008, points=[[round(c, 6) for c in p] for p in pts]))
      J.append(joint('sol_a_' + wid, 'solder', wid, 'spring_' + i if i in ids else 'term_' + i, (sx, sy, sz), material='tin'))
      J.append(joint('sol_b_' + wid, 'solder', wid, 'coil_' + e['id'], (dx, cy + side * 0.0153, 0.045), material='tin'))
      n += 1


def wire_relay():
  P, J, MV = [], [], []
  P.append(part('board', 'oak', 'box', (0.12, 0, 0.01), x=0.30, y=0.16, z=0.02))
  relay(P, J, MV, '', 0.15, 0)
  # the cell: a fired-clay pot of brine with an iron and a copper plate standing in it
  P.append(part('pot_floor', 'fired_clay', 'cylinder', (-0.12, 0, 0.004), r=0.06, h=0.008))
  P.append(part('pot_wall', 'fired_clay', 'tube', (-0.12, 0, 0.068), r_out=0.06, r_in=0.052, h=0.12))
  J.append(joint('pot_seal', 'glue', 'pot_wall', 'pot_floor', (-0.12, 0.056, 0.008), material='resin'))
  P.append(part('brine', 'brine', 'cylinder', (-0.12, 0, 0.053), r=0.0515, h=0.09))
  P[-1]['loose'] = True
  P.append(part('plate_iron', 'iron', 'box', (-0.14, 0, 0.078), x=0.004, y=0.04, z=0.14))
  P.append(part('plate_copper', 'copper', 'box', (-0.10, 0, 0.078), x=0.004, y=0.04, z=0.14))
  top = 0.148 + 0.0008
  P.append(part('wire_out', 'copper', 'rod_path', (0, 0, 0), r=0.0008,
                points=[[-0.10, 0.0, top], [-0.10, 0.03, 0.20], [0.20, 0.03, 0.20], [0.20, 0.0, 0.045], [0.15 + 0.0153 + 0.0008, 0.0, 0.045]]))
  P.append(part('wire_back', 'copper', 'rod_path', (0, 0, 0), r=0.0008,
                points=[[0.15 - 0.0153 - 0.0008, 0.0, 0.045], [0.10, 0.0, 0.045], [0.10, -0.03, 0.20], [-0.14, -0.03, 0.20], [-0.14, 0.0, top]]))
  for w, pl, at in (('wire_out', 'plate_copper', (-0.10, 0, 0.1485)), ('wire_back', 'plate_iron', (-0.14, 0, 0.1485))):
    J.append(joint('solder_' + w, 'solder', w, pl, at, material='tin'))
  J.append(joint('solder_coil_out', 'solder', 'wire_out', 'coil', (0.1661, 0, 0.045), material='tin'))
  J.append(joint('solder_coil_back', 'solder', 'wire_back', 'coil', (0.1339, 0, 0.045), material='tin'))
  return dict(id='era5_wire_relay', era='V', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV,
              nets=[dict(id='drive', kind='electric', path=['plate_copper', 'wire_out', 'coil', 'wire_back', 'plate_iron', 'brine'],
                         cells=[{'anode': 'plate_iron', 'cathode': 'plate_copper', 'electrolyte': 'brine'}],
                         drives={'coil': 'coil', 'core': 'core', 'armature': 'arm'})],
              uses=[{'use': 'switch', 'part': 'arm'}, {'use': 'connect'}],
              claims={'drive.emf_V': 0.78, 'drive.current_A': 0.071})


def relay_adder():
  P, J, MV = [], [], []
  P.append(part('board', 'oak', 'box', (0.24, 0.0, 0.01), x=0.56, y=0.12, z=0.02))
  names = ['n1', 'n2', 'n3', 'sum', 'carry']
  for i, n in enumerate(names): relay(P, J, MV, '_' + n, 0.03 + 0.105 * i, 0)
  logic = dict(inputs=['a', 'b'], outputs=['sum', 'carry'], elements=[
    dict(id='n1', gate='nand', inputs=['a', 'b'], part='arm_n1'),
    dict(id='n2', gate='nand', inputs=['a', 'n1'], part='arm_n2'),
    dict(id='n3', gate='nand', inputs=['b', 'n1'], part='arm_n3'),
    dict(id='sum', gate='nand', inputs=['n2', 'n3'], part='arm_sum'),
    dict(id='carry', gate='not', inputs=['n1'], part='arm_carry')],
    truth={'sum': [0, 1, 1, 0], 'carry': [0, 0, 0, 1]})
  logic_wires(P, J, logic['elements'], logic['inputs'], [0.03 + 0.105 * i for i in range(len(names))])
  return dict(id='era5_relay_adder', era='V', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV, logic=logic,
              uses=[{'use': 'switch', 'part': 'arm_n1'}], claims={})


def light_relay():
  """Lamp -> lens a (f 0.10 m) forms an image 0.30 m behind it; lens b (f 0.05 m) 0.10 m past that image re-forms it
  0.10 m behind itself, on the receiving plate. The gate recomputes every distance from the glass and the radii."""
  P, J = [], []
  P.append(part('rail', 'oak', 'box', (0.18, 0, 0.015), x=0.74, y=0.06, z=0.03))
  def stand(tag, x, h):
    P.append(part('stand_' + tag, 'bronze', 'cylinder', (x, 0, 0.03 + h / 2), r=0.006, h=h))
    J.append(joint('thread_' + tag, 'thread', 'stand_' + tag, 'rail', (x, 0, 0.03)))   # stand screwed into a tapped hole
  n = 1.52; f1 = 0.10; f2 = 0.05; zc = 0.16
  for tag, x, r, f in (('a', 0.0, 0.03, f1), ('b', 0.40, 0.025, f2)):
    R = 2 * (n - 1) * f                               # symmetric biconvex: 1/f = (n-1) 2/R
    stand(tag, x, zc - 0.03 - r - 0.004)
    P.append(part('ring_' + tag, 'bronze', 'tube', (x, 0, zc), rot=[0, 90, 0], r_out=r + 0.004, r_in=r, h=0.008))
    J.append(joint('solder_ring_' + tag, 'solder', 'ring_' + tag, 'stand_' + tag, (x, 0, zc - r - 0.004), material='tin'))
    t = 2 * (R - math.sqrt(R * R - r * r)) + 0.001
    P.append(part('lens_' + tag, 'glass', 'lens', (x, 0, zc), rot=[0, 90, 0], r=r, t=round(t, 5), R1=round(R, 5), R2=round(R, 5)))
    J.append(joint('seat_' + tag, 'glue', 'lens_' + tag, 'ring_' + tag, (x, 0, zc + r), material='resin'))
  # the lamp is a beeswax candle in a bronze drip dish, its bast wick set so the flame's bright zone (8 mm over the wick
  # tip) is on the lenses' axis: a lump of wax with no wick gives no steady flame
  wt = zc - 0.0088; ct = wt - 0.006; ch = 0.032; db = ct - ch - 0.002
  stand('lamp', -0.15, db - 0.03)
  P.append(part('drip_dish', 'bronze', 'cylinder', (-0.15, 0, db + 0.001), r=0.018, h=0.002))
  J.append(joint('solder_dish', 'solder', 'drip_dish', 'stand_lamp', (-0.15, 0, db), material='tin'))
  P.append(part('lamp', 'beeswax', 'cylinder', (-0.15, 0, ct - ch / 2), r=0.009, h=ch))
  J.append(joint('lamp_seat', 'glue', 'lamp', 'drip_dish', (-0.15, 0, db + 0.002), material='resin'))
  P.append(part('wick', 'bast_fibre', 'rod_path', (0, 0, 0), r=0.0008, points=[[-0.15, 0, ct - 0.012], [-0.15, 0, wt - 0.0008]]))
  J.append(joint('wick_cast', 'press', 'wick', 'lamp', (-0.15, 0, ct)))   # the wax is poured round the wick
  stand('screen', 0.50, zc - 0.03 - 0.04)
  P.append(part('screen', 'bronze', 'box', (0.50, 0, zc), x=0.003, y=0.08, z=0.08))
  J.append(joint('screen_solder', 'solder', 'screen', 'stand_screen', (0.50, 0, zc - 0.04), material='tin'))
  return dict(id='era6_light_relay', era='VI', name='(engine names it)', mount='ground', parts=P, joints=J,
              nets=[dict(id='beam', kind='light', path=['lamp', 'lens_a', 'lens_b', 'screen'], image_on='screen')],
              uses=[{'use': 'light', 'part': 'lamp'}, {'use': 'read', 'part': 'screen'}],
              claims={'lens_a.focal_m': f1, 'lens_b.focal_m': f2, 'beam.image_m': 0.10})


def tally_store():
  """A fired pot of counting stones with a knotted hide thong tied round its neck: one knot per count kept."""
  P, J = [], []
  P.append(part('pot_floor', 'fired_clay', 'cylinder', (0, 0, 0.006), r=0.09, h=0.012)); P[-1]['role'] = 'floor'
  P.append(part('pot_wall', 'fired_clay', 'tube', (0, 0, 0.11), r_out=0.09, r_in=0.08, h=0.2))     # z 0.01..0.21
  J.append(joint('pot_seal', 'glue', 'pot_wall', 'pot_floor', (0, 0.085, 0.011), material='resin'))
  k = 0
  for i, (x, y) in enumerate([(-0.035, -0.035), (0.035, -0.035), (-0.035, 0.035), (0.035, 0.035), (0, 0)]):
    zc = 0.012 + 0.03 + (0.0339 if i == 4 else 0.0)
    P.append(part('stone%d' % i, 'granite', 'sphere', (x, y, zc), r=0.03))
    J.append(joint('in%d' % i, 'rests_in', 'stone%d' % i, 'pot_floor' if i < 4 else 'stone0', (x, y, zc - 0.03) if i < 4 else (-0.0175, -0.0175, 0.059)))
  # the thong: one turn round the pot just under the rim, then hanging down the side with a knot per count
  rr = 0.09 + 0.003; ring = [[round(rr * math.cos(t), 6), round(rr * math.sin(t), 6), 0.19] for t in [2 * math.pi * s / 24 for s in range(25)]]
  P.append(part('thong_ring', 'hide', 'rod_path', (0, 0, 0), r=0.003, points=ring))
  P.append(part('thong_tail', 'hide', 'rod_path', (0, 0, 0), r=0.003, points=[[rr, 0, 0.19], [rr + 0.004, 0, 0.12], [rr + 0.004, 0, 0.04]]))
  J.append(joint('tie', 'lash', 'thong_tail', 'thong_ring', (rr, 0, 0.19), material='hide', d_m=0.006, wraps=2))
  J.append(joint('grip', 'lash', 'thong_ring', 'pot_wall', (rr - 0.003, 0, 0.19), material='hide', d_m=0.006, wraps=1))
  for n, z in enumerate([0.16, 0.14, 0.11, 0.09, 0.07]):
    x = rr + 0.004 * (0.19 - z) / 0.07 if z > 0.12 else rr + 0.004
    P.append(part('knot%d' % n, 'hide', 'sphere', (x, 0, z), r=0.006))
    J.append(joint('knot_j%d' % n, 'fused', 'knot%d' % n, 'thong_tail', (x, 0, z)))
  hold = math.pi * 0.08 ** 2 * (0.2 - 0.012) * 1000   # inner bore less the floor, litres (stones are what it holds)
  return dict(id='era1_tally_store', era='I', name='(engine names it)', mount='ground', parts=P, joints=J,
              uses=[{'use': 'store'}, {'use': 'write', 'part': 'thong_tail'}, {'use': 'read', 'part': 'thong_tail'}],
              claims={'holds_L': round(hold, 2)})


def sky_cable():
  """The end mast of a strung line: a pine mast pinned into a stone footing, an oak crossarm bolted on, two fired-clay
  insulators carrying copper lines out to the next mast 60 m away, and two cord guys back to stone anchors."""
  import sys; sys.path.insert(0, os.path.dirname(HERE)); import materials as M
  P, J = [], []
  P.append(part('footing', 'granite', 'box', (0, 0, 0.1), x=0.8, y=0.8, z=0.2))
  P.append(part('mast', 'pine', 'cylinder', (0, 0, 3.2), r=0.08, h=6.0))                      # z 0.2..6.2
  J.append(joint('pin_mast', 'pin', 'mast', 'footing', (0, 0, 0.2), axis=[0, 0, 1], material='iron', d_m=0.025, l_m=0.4, through=['footing']))
  P.append(part('arm', 'oak', 'box', (0.12, 0, 5.9), x=0.08, y=1.2, z=0.1))
  J.append(joint('bolt_arm', 'bolt', 'arm', 'mast', (0.08, 0, 5.9), axis=[1, 0, 0], material='iron', d_m=0.012, l_m=0.3))
  span, sag, wires = 60.0, 1.0, []
  for s in (-1, 1):
    tag = 'ab'[s > 0]; y = 0.5 * s
    P.append(part('insulator_' + tag, 'fired_clay', 'cylinder', (0.12, y, 5.99), r=0.03, h=0.08))   # 5.95..6.03
    J.append(joint('seat_' + tag, 'glue', 'insulator_' + tag, 'arm', (0.12, y, 5.95), material='resin'))
    P.append(part('line_' + tag, 'copper', 'rod_path', (0, 0, 0), r=0.002, points=[[0.12, y, 6.032], [1.6, y, 6.0]]))
    P[-1]['line'] = True
    J.append(joint('tie_' + tag, 'lash', 'insulator_' + tag, 'line_' + tag, (0.12, y, 6.03), material='copper', d_m=0.002, wraps=6))
    wires.append('line_' + tag)
    ax, ay = -4.0, 2.5 * s
    P.append(part('anchor_' + tag, 'granite', 'box', (ax, ay, 0.2), x=0.8, y=0.8, z=0.4))   # a dead-man stone, mu 0.5 on soil
    # a forged iron eye pinned into the dead-man stone: the guy is tied through it, not laid on the stone
    P.append(part('eye_' + tag, 'iron', 'tube', (ax, ay, 0.435), rot=[90, 0, 0], r_out=0.035, r_in=0.022, h=0.014))   # z 0.4..0.47
    J.append(joint('pin_eye_' + tag, 'pin', 'eye_' + tag, 'anchor_' + tag, (ax, ay, 0.4), axis=[0, 0, 1], material='iron', d_m=0.022, l_m=0.42, through=['anchor_' + tag]))
    d = math.hypot(ax, ay); top = [0.08 * ax / d, 0.08 * ay / d, 5.4]; bot = [ax, ay, 0.4762]
    P.append(part('guy_' + tag, 'cord', 'rod_path', (0, 0, 0), r=0.006, points=[top, bot]))
    P[-1]['twisted'] = True
    J.append(joint('guy_top_' + tag, 'lash', 'guy_' + tag, 'mast', top, material='cord', d_m=0.006, wraps=6))
    J.append(joint('guy_foot_' + tag, 'lash', 'eye_' + tag, 'guy_' + tag, [ax, ay, 0.4702], material='cord', d_m=0.006, wraps=4))
  A = math.pi * 0.002 ** 2; H = 2 * M.get('copper')['density'] * A * M.G_VEYRA * span ** 2 / (8 * sag)
  return dict(id='era6_sky_cable', era='VI', name='(engine names it)', mount='ground', parts=P, joints=J,
              nets=[dict(id='line', kind='span', mast='mast', wires=wires, span_m=span, sag_m=sag, guys=['guy_a', 'guy_b'], toward='+x')],
              uses=[{'use': 'connect', 'part': 'line_a'}, {'use': 'climb', 'at': [-0.3, 0, 0.2]}],
              claims={'line.tension_N': round(H, 1)})


def line_station():
  """One station of an earth-return wire line: four iron|brine|copper cells in series, a copper tapping key, a relay
  sounder, an earth plate set in the ground and the lead to a 5 km line. The far station is the same build; the
  gate checks the current still pulls the far sounder's armature after 5 km of line and the ground return."""
  P, J, MV = [], [], []
  P.append(part('board', 'oak', 'box', (0.15, 0, 0.01), x=0.5, y=0.2, z=0.02))
  relay(P, J, MV, '', 0.25, 0)
  top = 0.148 + 0.0008; path = []
  xs = [-0.2, -0.05, 0.10, 0.25]; y = 0.25
  for k, x in enumerate(xs):
    t = str(k)
    P.append(part('pot_floor' + t, 'fired_clay', 'cylinder', (x, y, 0.004), r=0.06, h=0.008))
    P.append(part('pot_wall' + t, 'fired_clay', 'tube', (x, y, 0.068), r_out=0.06, r_in=0.052, h=0.12))
    J.append(joint('pot_seal' + t, 'glue', 'pot_wall' + t, 'pot_floor' + t, (x, y + 0.056, 0.008), material='resin'))
    P.append(part('brine' + t, 'brine', 'cylinder', (x, y, 0.053), r=0.0515, h=0.09)); P[-1]['loose'] = True
    P.append(part('iron' + t, 'iron', 'box', (x - 0.02, y, 0.078), x=0.004, y=0.04, z=0.14))
    P.append(part('copper' + t, 'copper', 'box', (x + 0.02, y, 0.078), x=0.004, y=0.04, z=0.14))
    path += ['iron' + t, 'brine' + t, 'copper' + t]
    if k < len(xs) - 1:
      xn = xs[k + 1] - 0.02
      P.append(part('link' + t, 'copper', 'rod_path', (0, 0, 0), r=0.0008, points=[[x + 0.02, y, top], [x + 0.02, y, 0.19], [xn, y, 0.19], [xn, y, top]]))
      J.append(joint('solder_a' + t, 'solder', 'link' + t, 'copper' + t, (x + 0.02, y, 0.1485), material='tin'))
      J.append(joint('solder_b' + t, 'solder', 'link' + t, 'iron' + str(k + 1), (xn, y, 0.1485), material='tin'))
      path.append('link' + t)
  # the key: a copper lever hinged on an oak cheek beside it, its tip resting on a copper anvil (pressed = line closed)
  P.append(part('key_block', 'oak', 'box', (-0.045, -0.066, 0.0425), x=0.03, y=0.02, z=0.045))     # z 0.02..0.065, y -0.076..-0.056
  J.append(joint('bolt_key_block', 'bolt', 'key_block', 'board', (-0.045, -0.066, 0.02), axis=[0, 0, 1], material='iron', d_m=0.004, l_m=0.08))
  P.append(part('key_anvil', 'copper', 'box', (0.04, -0.05, 0.0325), x=0.02, y=0.02, z=0.025))     # z 0.02..0.045
  J.append(joint('pin_anvil', 'pin', 'key_anvil', 'board', (0.04, -0.05, 0.02), axis=[0, 0, 1], material='copper', d_m=0.003, l_m=0.05))
  P.append(part('key_lever', 'copper', 'box', (0.0, -0.05, 0.051), x=0.11, y=0.012, z=0.012))      # z 0.045..0.057: rests on the anvil
  J.append(joint('hinge_key', 'hinge', 'key_lever', 'key_block', (-0.045, -0.056, 0.051), axis=[0, 1, 0], material='iron', d_m=0.003, l_m=0.04))
  MV.append({'part': 'key_lever', 'kind': 'rotate', 'axis': [0, 1, 0], 'range': [0, 3]})
  cx = xs[-1] + 0.02
  P.append(part('wire_key', 'copper', 'rod_path', (0, 0, 0), r=0.0008, points=[[cx, y, top], [cx, y, 0.21], [-0.03, y, 0.21], [-0.03, -0.05, 0.08], [-0.03, -0.05, 0.0578]]))
  J.append(joint('solder_key_cell', 'solder', 'wire_key', 'copper3', (cx, y, 0.1485), material='tin'))
  J.append(joint('solder_key_lever', 'solder', 'wire_key', 'key_lever', (-0.03, -0.05, 0.057), material='tin'))
  ce = 0.25 + 0.0161
  P.append(part('wire_coil', 'copper', 'rod_path', (0, 0, 0), r=0.0008, points=[[0.04, -0.06, 0.0408], [0.04, -0.06, 0.06], [0.25 - 0.0161, -0.06, 0.06], [0.25 - 0.0161, 0.0, 0.045]]))
  J.append(joint('solder_anvil', 'solder', 'wire_coil', 'key_anvil', (0.04, -0.06, 0.04), material='tin'))
  J.append(joint('solder_coil_in', 'solder', 'wire_coil', 'coil', (0.25 - 0.0161, 0, 0.045), material='tin'))
  P.append(part('line', 'copper', 'rod_path', (0, 0, 0), r=0.002, points=[[ce, 0.0, 0.045], [0.38, 0.0, 0.045], [0.38, 0.0, 0.021], [0.46, 0.0, 0.021]]))   # leaves the board edge for the mast
  P[-1].update(line=True, length_m=5000.0)
  J.append(joint('solder_line', 'solder', 'line', 'coil', (ce, 0, 0.045), material='tin'))
  P.append(part('earth_plate', 'copper', 'box', (-0.35, 0.25, 0.0015), x=0.2, y=0.2, z=0.003)); P[-1]['earth'] = True
  P.append(part('wire_earth', 'copper', 'rod_path', (0, 0, 0), r=0.0008, points=[[-0.35, 0.25, 0.003], [-0.35, 0.25, 0.2], [-0.22, 0.25, 0.2], [-0.22, 0.25, top]]))
  J.append(joint('solder_earth_plate', 'solder', 'wire_earth', 'earth_plate', (-0.35, 0.25, 0.003), material='tin'))
  J.append(joint('solder_earth_cell', 'solder', 'wire_earth', 'iron0', (-0.22, 0.25, 0.1485), material='tin'))
  path += ['wire_key', 'key_lever', 'key_anvil', 'wire_coil', 'coil', 'line', 'earth_plate', 'wire_earth']
  cells = [{'anode': 'iron%d' % k, 'cathode': 'copper%d' % k, 'electrolyte': 'brine%d' % k} for k in range(len(xs))]
  import sys; sys.path.insert(0, os.path.dirname(HERE)); import materials as M
  emf = len(xs) * (M.get('copper')['potential_V'] - M.get('iron')['potential_V'])   # the engines' electrode potentials
  return dict(id='era5_line_station', era='V', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV,
              nets=[dict(id='line', kind='electric', path=path, cells=cells, **{'return': 'earth'},
                         drives={'coil': 'coil', 'core': 'core', 'armature': 'arm'})],
              uses=[{'use': 'switch', 'part': 'key_lever'}, {'use': 'connect', 'part': 'line'}],
              claims={'line.emf_V': round(emf, 3)})


def spark_station():
  """A spark radio station: a 1.5 m copper dipole on an oak crossarm atop a pine mast, its two arms ending in copper
  balls 3 mm apart; an induction coil (iron core, 324-turn primary, 18400-turn secondary, all thread-covered wire) fed by six iron|brine|copper
  cells through a hammer interrupter, its secondary wired to the balls; across the same feed a 4-turn coil and a plate
  condenser tuned to the dipole, with a pyrite crystal, copper whisker and an iron-diaphragm earphone in series."""
  import sys; sys.path.insert(0, os.path.dirname(HERE)); import materials as M
  P, J, MV = [], [], []
  w = 0.0008; ws = []        # hook-up wire radius
  def wire(wid, pts, r=w):
    P.append(part(wid, 'copper', 'rod_path', (0, 0, 0), r=r, points=[[round(v, 6) for v in q] for q in pts])); ws.append(wid)
  # mast, crossarm, dipole
  P.append(part('footing', 'granite', 'box', (0, 0, 0.1), x=0.5, y=0.5, z=0.2))
  P.append(part('mast', 'pine', 'cylinder', (0, 0, 1.3), r=0.05, h=2.2))                        # z 0.2..2.4
  J.append(joint('pin_mast', 'pin', 'mast', 'footing', (0, 0, 0.2), axis=[0, 0, 1], material='iron', d_m=0.02, l_m=0.35, through=['footing']))
  P.append(part('crossarm', 'oak', 'box', (0.075, 0, 2.3), x=0.05, y=1.6, z=0.06))             # x 0.05..0.1, z 2.27..2.33
  J.append(joint('bolt_crossarm', 'bolt', 'crossarm', 'mast', (0.05, 0, 2.3), axis=[1, 0, 0], material='iron', d_m=0.01, l_m=0.16))
  half = 0.75; ztop = 2.33
  for s, t in ((1, 'a'), (-1, 'b')):
    P.append(part('ball_' + t, 'copper', 'sphere', (0.075, s * 0.0115, ztop + 0.01), r=0.01))   # 3 mm apart
    J.append(joint('glue_ball_' + t, 'glue', 'ball_' + t, 'crossarm', (0.075, s * 0.0115, ztop), material='resin'))
    P.append(part('arm_' + t, 'copper', 'rod_path', (0, 0, 0), r=0.003, points=[[0.075, s * 0.012, ztop + 0.003], [0.075, s * half, ztop + 0.003]]))
    J.append(joint('solder_arm_' + t, 'solder', 'arm_' + t, 'ball_' + t, (0.075, s * 0.014, ztop + 0.003), material='tin'))
    for k, y in enumerate((0.35, 0.7)):
      J.append(joint('lash_arm_%s%d' % (t, k), 'lash', 'arm_' + t, 'crossarm', (0.075, s * y, ztop + 0.003), material='cord', d_m=0.002, wraps=4))
    # feeder from the ball down the mast to the induction coil's secondary
    wire('feed_' + t, [(0.075, s * 0.018, ztop + 0.015), (0.12, s * 0.018, ztop + 0.015), (0.12, s * 0.018, 0.3), (0.45, s * 0.017, 0.3), (0.45, s * 0.017, 0.155)])
    J.append(joint('solder_feed_ball_' + t, 'solder', 'feed_' + t, 'ball_' + t, (0.075, s * 0.018, ztop + 0.015), material='tin'))
    J.append(joint('solder_feed_sec_' + t, 'solder', 'feed_' + t, 'secondary', (0.45, s * 0.017, 0.155), material='tin'))
  # board, induction coil, hammer interrupter
  P.append(part('board', 'oak', 'box', (0.55, 0, 0.01), x=0.6, y=0.3, z=0.02))                  # x 0.25..0.85
  cx = 0.45
  P.append(part('ic_core', 'iron', 'cylinder', (cx, 0, 0.09), r=0.01, h=0.16))                  # z 0.01..0.17, set 10 mm into the board
  J.append(joint('press_ic_core', 'press', 'ic_core', 'board', (cx, 0, 0.015)))
  # every winding is thread-covered wire (bare turns touching would short): primary 1 mm copper, 0.1 mm thread
  P.append(part('primary', 'copper', 'coil', (cx, 0, 0.095), r_coil=0.0105, r_wire=0.0005, pitch=0.0012, turns=108, layers=3))
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': 0.0001}
  J.append(joint('glue_primary', 'glue', 'primary', 'ic_core', (cx + 0.01, 0, 0.095), material='resin'))
  # secondary 0.2 mm copper, 0.03 mm thread, wound over the primary's covered outside (14.1 mm)
  P.append(part('secondary', 'copper', 'coil', (cx, 0, 0.095), r_coil=0.0143, r_wire=0.0001, pitch=0.00026, turns=460, layers=40))
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': 0.00003}
  J.append(joint('glue_secondary', 'glue', 'secondary', 'primary', (cx + 0.0141, 0, 0.095), material='resin'))
  P.append(part('post_i', 'oak', 'box', (cx + 0.07, 0, 0.105), x=0.015, y=0.02, z=0.17))       # x .5125..5275, z .02..19
  J.append(joint('bolt_post_i', 'bolt', 'post_i', 'board', (cx + 0.07, 0, 0.02), axis=[0, 0, 1], material='iron', d_m=0.004, l_m=0.2))
  P.append(part('spring', 'iron', 'box', (cx + 0.031, 0, 0.1725), x=0.078, y=0.012, z=0.001))   # z .172..173, 2 mm over the core; its end in a slot in the post
  J.append(joint('screw_spring', 'thread', 'spring', 'post_i', (cx + 0.066, 0, 0.1725), axis=[0, 0, 1], material='iron', d_m=0.003, l_m=0.012))
  MV.append({'part': 'spring', 'kind': 'rotate', 'axis': [0, 1, 0], 'range': [-1, 0]})
  P.append(part('hammer', 'iron', 'cylinder', (cx, 0, 0.17125), r=0.008, h=0.0015))           # .1705..172: 0.5 mm over the core
  J.append(joint('rivet_hammer', 'rivet', 'hammer', 'spring', (cx, 0, 0.172), axis=[0, 0, 1], material='iron', d_m=0.0015, l_m=0.004))
  P.append(part('post_c', 'oak', 'box', (cx + 0.035, 0.028, 0.1025), x=0.012, y=0.012, z=0.165))  # y .022..034, z .02..185
  J.append(joint('bolt_post_c', 'bolt', 'post_c', 'board', (cx + 0.035, 0.028, 0.02), axis=[0, 0, 1], material='iron', d_m=0.004, l_m=0.19))
  P.append(part('contact_arm', 'copper', 'box', (cx + 0.035, 0.013, 0.179), x=0.006, y=0.026, z=0.006))  # y 0..026, z .176..182
  J.append(joint('screw_contact_arm', 'thread', 'contact_arm', 'post_c', (cx + 0.035, 0.028, 0.179), axis=[0, 1, 0], material='iron', d_m=0.002, l_m=0.02))
  P.append(part('contact', 'copper', 'cylinder', (cx + 0.035, 0, 0.1745), r=0.0015, h=0.003))  # .173..176: rests on the spring
  J.append(joint('thread_contact', 'thread', 'contact', 'contact_arm', (cx + 0.035, 0, 0.176), axis=[0, 0, 1], material='copper', d_m=0.003, l_m=0.006))
  # six cells on the ground beside the board
  xs = [0.3 + 0.15 * k for k in range(6)]; y = -0.36; top = 0.148 + w; path = []
  for k, x in enumerate(xs):
    t = str(k)
    P.append(part('pot_floor' + t, 'fired_clay', 'cylinder', (x, y, 0.004), r=0.06, h=0.008))
    P.append(part('pot_wall' + t, 'fired_clay', 'tube', (x, y, 0.068), r_out=0.06, r_in=0.052, h=0.12))
    J.append(joint('pot_seal' + t, 'glue', 'pot_wall' + t, 'pot_floor' + t, (x, y + 0.056, 0.008), material='resin'))
    P.append(part('brine' + t, 'brine', 'cylinder', (x, y, 0.053), r=0.0515, h=0.09)); P[-1]['loose'] = True
    P.append(part('iron' + t, 'iron', 'box', (x - 0.02, y, 0.078), x=0.004, y=0.08, z=0.14))
    P.append(part('copper' + t, 'copper', 'box', (x + 0.02, y, 0.078), x=0.004, y=0.08, z=0.14))
    path += ['iron' + t, 'brine' + t, 'copper' + t]
    if k < len(xs) - 1:
      xn = xs[k + 1] - 0.02
      wire('link' + t, [(x + 0.02, y, top), (x + 0.02, y, 0.19), (xn, y, 0.19), (xn, y, top)])
      J.append(joint('solder_a' + t, 'solder', 'link' + t, 'copper' + t, (x + 0.02, y, 0.1485), material='tin'))
      J.append(joint('solder_b' + t, 'solder', 'link' + t, 'iron' + str(k + 1), (xn, y, 0.1485), material='tin'))
      path.append('link' + t)
  xl = xs[-1] + 0.02
  wire('wire_p', [(cx, -0.0115, 0.031), (cx, -0.2, 0.031), (xl + 0.03, -0.2, 0.031), (xl + 0.03, -0.2, 0.21), (xl, -0.2, 0.21), (xl, y, 0.21), (xl, y, top)])
  J.append(joint('solder_p_cell', 'solder', 'wire_p', 'copper5', (xl, y, 0.1485), material='tin'))
  J.append(joint('solder_p_coil', 'solder', 'wire_p', 'primary', (cx, -0.0115, 0.031), material='tin'))
  wire('wire_ps', [(cx, 0.0115, 0.031), (cx, 0.06, 0.031), (cx + 0.055, 0.06, 0.031), (cx + 0.055, 0.06, 0.18), (cx + 0.055, 0, 0.18), (cx + 0.055, 0, 0.1733)])
  J.append(joint('solder_ps_coil', 'solder', 'wire_ps', 'primary', (cx, 0.0115, 0.031), material='tin'))
  J.append(joint('solder_ps_spring', 'solder', 'wire_ps', 'spring', (cx + 0.055, 0, 0.173), material='tin'))
  x0 = xs[0] - 0.02
  wire('wire_ret', [(cx + 0.035, 0.02, 0.1823), (cx + 0.035, 0.02, 0.23), (cx + 0.035, 0.05, 0.23), (x0, 0.05, 0.23), (x0, y, 0.23), (x0, y, top)])
  J.append(joint('solder_ret_arm', 'solder', 'wire_ret', 'contact_arm', (cx + 0.035, 0.02, 0.182), material='tin'))
  J.append(joint('solder_ret_cell', 'solder', 'wire_ret', 'iron0', (x0, y, 0.1485), material='tin'))
  path += ['wire_p', 'primary', 'wire_ps', 'spring', 'contact', 'contact_arm', 'wire_ret']
  # the tuned receiver: 4-turn coil on an oak former, plate condenser spaced to tune it to the dipole
  c = 299792458.0; L_dip = 2 * (half + 0.003); f = 0.95 * c / (2 * L_dip)
  tx, ty = 0.66, 0.08; rcl, turns, pitch = 0.01, 4, 0.005
  P.append(part('former', 'oak', 'cylinder', (tx - 0.01, ty, 0.035), r=0.009, h=0.03))         # z .02..05
  J.append(joint('glue_former', 'glue', 'former', 'board', (tx - 0.01, ty, 0.02), material='resin'))
  P.append(part('tank_coil', 'copper', 'coil', (tx - 0.01, ty, 0.035), r_coil=rcl, r_wire=0.001, pitch=pitch, turns=turns))   # .024..046
  J.append(joint('glue_tank', 'glue', 'tank_coil', 'former', (tx - 0.01 + 0.0095, ty, 0.035), material='resin'))
  Lt = 4e-7 * math.pi * turns ** 2 * math.pi * rcl ** 2 / (pitch * turns + 0.9 * rcl)
  Ct = 1 / ((2 * math.pi * f) ** 2 * Lt); A = 0.04 * 0.04; d = 8.8541878128e-12 * A / Ct
  xa = 0.72; xb = xa + 0.001 + d
  P.append(part('plate_a', 'copper', 'box', (xa, ty, 0.04), x=0.001, y=0.04, z=0.04))
  P.append(part('plate_b', 'copper', 'box', (xb, ty, 0.04), x=0.001, y=0.04, z=0.04))
  P.append(part('block_a', 'oak', 'box', (xa - 0.0055, ty, 0.04), x=0.01, y=0.04, z=0.04))
  P.append(part('block_b', 'oak', 'box', (xb + 0.0055, ty, 0.04), x=0.01, y=0.04, z=0.04))
  for t in 'ab':
    J.append(joint('glue_plate_' + t, 'glue', 'plate_' + t, 'block_' + t, ((xa if t == 'a' else xb), ty, 0.04), material='resin'))
    J.append(joint('glue_block_' + t, 'glue', 'block_' + t, 'board', ((xa - 0.0055 if t == 'a' else xb + 0.0055), ty, 0.02), material='resin'))
  ht = 0.035 + pitch * turns / 2      # coil ends: the helix starts and ends at angle 0 (on +x of its axis)
  wire('lead_ta', [(xa, 0.065, 0.0595), (xa, 0.065, 0.075), (0.45, 0.065, 0.075), (0.45, 0.065, 0.2), (0.45, 0.0176, 0.2)])
  J.append(joint('solder_ta_plate', 'solder', 'lead_ta', 'plate_a', (xa, 0.065, 0.0595), material='tin'))
  J.append(joint('solder_ta_feed', 'solder', 'lead_ta', 'feed_a', (0.45, 0.0176, 0.2), material='tin'))
  wire('stub_ta', [(tx, ty, ht), (tx, ty, 0.06), (tx, 0.065, 0.06), (tx, 0.065, 0.0745)])
  J.append(joint('solder_stub_coil', 'solder', 'stub_ta', 'tank_coil', (tx, ty, ht), material='tin'))
  J.append(joint('solder_stub_lead', 'solder', 'stub_ta', 'lead_ta', (tx, 0.065, 0.0745), material='tin'))
  hb = 0.035 - pitch * turns / 2
  wire('lead_tb', [(tx, ty, hb), (0.69, ty, hb), (0.69, -0.08, hb), (0.69, -0.08, 0.25), (0.45, -0.08, 0.25), (0.45, -0.0176, 0.25)])
  J.append(joint('solder_tb_coil', 'solder', 'lead_tb', 'tank_coil', (tx, ty, hb), material='tin'))
  J.append(joint('solder_tb_feed', 'solder', 'lead_tb', 'feed_b', (0.45, -0.0176, 0.25), material='tin'))
  wire('wire_pb', [(xb, 0.095, 0.0595), (xb, 0.095, 0.09), (xb, -0.08, 0.09), (0.6908, -0.08, 0.09)])
  J.append(joint('solder_pb_plate', 'solder', 'wire_pb', 'plate_b', (xb, 0.095, 0.0595), material='tin'))
  J.append(joint('solder_pb_lead', 'solder', 'wire_pb', 'lead_tb', (0.6908, -0.08, 0.09), material='tin'))
  # detector: pyrite set in a copper cup, a copper whisker on a post; earphone: lodestone core, coil, iron diaphragm
  ux, uy = 0.79, -0.06
  P.append(part('cup', 'copper', 'cylinder', (ux, uy, 0.024), r=0.01, h=0.008))                 # .02..028
  J.append(joint('pin_cup', 'pin', 'cup', 'board', (ux, uy, 0.02), axis=[0, 0, 1], material='copper', d_m=0.003, l_m=0.03))
  P.append(part('crystal', 'pyrite', 'box', (ux, uy, 0.031), x=0.008, y=0.008, z=0.008))       # .027..035, pressed 1 mm into the cup's soft metal
  J.append(joint('press_crystal', 'press', 'crystal', 'cup', (ux, uy, 0.0275)))
  P.append(part('whisker_post', 'copper', 'cylinder', (ux + 0.04, uy, 0.0325), r=0.003, h=0.025))  # .02..045
  J.append(joint('press_whisker_post', 'press', 'whisker_post', 'board', (ux + 0.04, uy, 0.022)))
  P.append(part('whisker', 'copper', 'rod_path', (0, 0, 0), r=0.0002, points=[[ux + 0.04, uy, 0.0445], [ux + 0.04, uy, 0.05], [ux, uy, 0.05], [ux, uy, 0.0351]]))
  J.append(joint('solder_whisker', 'solder', 'whisker', 'whisker_post', (ux + 0.04, uy, 0.0445), material='tin'))
  MV.append({'part': 'whisker', 'kind': 'rotate', 'axis': [0, 0, 1], 'range': [-10, 10]})
  wire('wire_cup', [(ux, uy - 0.0095, 0.024), (ux, -0.11, 0.024), (0.76, -0.11, 0.024), (0.76, -0.11, 0.11), (0.76, 0.0595, 0.11), (xa, 0.0595, 0.11), (xa, 0.0595, 0.0595)])
  J.append(joint('solder_cup', 'solder', 'wire_cup', 'cup', (ux, uy - 0.0095, 0.024), material='tin'))
  J.append(joint('solder_cup_plate', 'solder', 'wire_cup', 'plate_a', (xa, 0.0595, 0.0595), material='tin'))
  px, py = 0.815, 0.08
  P.append(part('phone_floor', 'oak', 'cylinder', (px, py, 0.022), r=0.03, h=0.004))           # .02..024
  J.append(joint('glue_phone_floor', 'glue', 'phone_floor', 'board', (px, py, 0.02), material='resin'))
  P.append(part('phone_case', 'oak', 'tube', (px, py, 0.034), r_out=0.03, r_in=0.026, h=0.02))  # .024..044
  J.append(joint('glue_phone_case', 'glue', 'phone_case', 'phone_floor', (px, py + 0.028, 0.024), material='resin'))
  P.append(part('phone_core', 'lodestone', 'cylinder', (px, py, 0.03375), r=0.006, h=0.0195))  # .024..0435
  J.append(joint('glue_phone_core', 'glue', 'phone_core', 'phone_floor', (px, py, 0.024), material='resin'))
  P.append(part('phone_coil', 'copper', 'coil', (px, py, 0.0315), r_coil=0.0065, r_wire=0.0001, pitch=0.00026, turns=46, layers=20))
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': 0.00003}
  J.append(joint('glue_phone_coil', 'glue', 'phone_coil', 'phone_core', (px + 0.0062, py, 0.0315), material='resin'))
  P.append(part('diaphragm', 'iron', 'cylinder', (px, py, 0.04415), r=0.028, h=0.0003))        # rests on the rim, 0.5 mm over the core
  J.append(joint('glue_diaphragm', 'glue', 'diaphragm', 'phone_case', (px, py + 0.027, 0.044), material='resin'))
  # earphone leads leave through holes drilled in the case wall
  wire('wire_ph1', [(px, py - 0.008, 0.03), (px, py - 0.04, 0.03), (ux + 0.04, py - 0.04, 0.03), (ux + 0.04, uy + 0.0028, 0.03)], r=0.0005)
  J.append(joint('solder_ph1_coil', 'solder', 'wire_ph1', 'phone_coil', (px, py - 0.008, 0.03), material='tin'))
  J.append(joint('hole_ph1', 'press', 'wire_ph1', 'phone_case', (px, py - 0.028, 0.03)))
  J.append(joint('solder_ph1_post', 'solder', 'wire_ph1', 'whisker_post', (ux + 0.04, uy + 0.0028, 0.03), material='tin'))
  wire('wire_ph2', [(px + 0.008, py, 0.036), (px + 0.045, py, 0.036), (px + 0.045, -0.12, 0.036), (0.69, -0.12, 0.036), (0.69, -0.0808, 0.036)], r=0.0005)
  J.append(joint('solder_ph2_coil', 'solder', 'wire_ph2', 'phone_coil', (px + 0.008, py, 0.036), material='tin'))
  J.append(joint('hole_ph2', 'press', 'wire_ph2', 'phone_case', (px + 0.028, py, 0.036)))
  J.append(joint('solder_ph2_lead', 'solder', 'wire_ph2', 'lead_tb', (0.69, -0.0808, 0.036), material='tin'))
  cells = [{'anode': 'iron%d' % k, 'cathode': 'copper%d' % k, 'electrolyte': 'brine%d' % k} for k in range(len(xs))]
  radio = dict(id='radio', kind='radio', supply='feed', arms=['arm_a', 'arm_b'], gap=['ball_a', 'ball_b'], primary='primary',
               secondary='secondary', core='ic_core', hammer_spring='spring', hammer=['hammer'],
               tank={'coil': 'tank_coil', 'plates': ['plate_a', 'plate_b']},
               detector={'crystal': 'crystal', 'whisker': 'whisker', 'wires': [['cup', 'plate_a']]},
               phone={'coil': 'phone_coil', 'magnet': 'phone_core', 'diaphragm': 'diaphragm', 'wires': [['phone_coil', 'whisker_post'], ['phone_coil', 'tank_coil']]})
  return dict(id='era7_spark_station', era='VII', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV,
              nets=[dict(id='feed', kind='electric', path=path, cells=cells), radio],
              uses=[{'use': 'switch', 'part': 'spring'}, {'use': 'listen', 'part': 'diaphragm'}, {'use': 'tune', 'part': 'whisker'}],
              claims={'radio.f_MHz': round(f / 1e6, 3)})


def heliograph():
  """Sun-flash signal: a polished bronze mirror on two pivots (a turning yoke on a tripod head and a tilting axle in
  the yoke), the tripod of three oak legs lashed to the head block, set on a 6 m stone signal platform."""
  P, J, MV = [], [], []
  hz = 1.3; P.append(part('head', 'oak', 'box', (0, 0, hz), x=0.12, y=0.12, z=0.06))      # z 1.27..1.33
  for k in range(3):
    a = math.radians(90 + 120 * k); top = [0.06 * math.cos(a), 0.06 * math.sin(a), hz - 0.03 - 0.025]; foot = [0.55 * math.cos(a), 0.55 * math.sin(a), 0.025]
    P.append(part('leg%d' % k, 'oak', 'rod_path', (0, 0, 0), r=0.025, points=[top, foot]))
    J.append(joint('lash_leg%d' % k, 'lash', 'leg%d' % k, 'head', (top[0], top[1], hz - 0.03), material='hide', d_m=0.006, wraps=6))
  P.append(part('yoke_base', 'oak', 'box', (0, 0, hz + 0.045), x=0.08, y=0.08, z=0.03))              # 1.33..1.36, turns on the head
  J.append(joint('pivot_turn', 'hinge', 'yoke_base', 'head', (0, 0, hz + 0.03), axis=[0, 0, 1], material='iron', d_m=0.01, l_m=0.1))
  MV.append({'part': 'yoke_base', 'kind': 'rotate', 'axis': [0, 0, 1], 'range': [-180, 180]})
  P.append(part('yoke_bar', 'oak', 'box', (0, 0, hz + 0.075), x=0.26, y=0.04, z=0.03))              # 1.36..1.39
  J.append(joint('glue_bar', 'glue', 'yoke_bar', 'yoke_base', (0, 0, hz + 0.06), material='resin'))
  for s in (-1, 1):
    tag = 'ab'[s > 0]
    P.append(part('arm_' + tag, 'oak', 'box', (s * 0.12, 0, hz + 0.195), x=0.02, y=0.04, z=0.21))   # 1.39..1.60 on the bar ends
    J.append(joint('wedge_arm_' + tag, 'wedge', 'arm_' + tag, 'yoke_bar', (s * 0.12, 0, hz + 0.09)))
  zc = hz + 0.2
  P.append(part('mirror', 'bronze', 'cylinder', (0, 0, zc), rot=[90, 0, 0], r=0.1, h=0.006))         # upright, 1.40..1.60
  P[-1]['finish'] = 'polished'
  P.append(part('axle', 'iron', 'cylinder', (0, 0, zc), rot=[0, 90, 0], r=0.005, h=0.26))
  J.append(joint('axle_mirror', 'press', 'axle', 'mirror', (0, 0, zc)))
  for s in (-1, 1):
    tag = 'ab'[s > 0]
    J.append(joint('axle_' + tag, 'hinge', 'axle', 'arm_' + tag, (s * 0.12, 0, zc), axis=[1, 0, 0], material='iron', d_m=0.01, l_m=0.03, through=['arm_' + tag]))
  MV.append({'part': 'mirror', 'kind': 'rotate', 'axis': [1, 0, 0], 'range': [-80, 80]})
  return dict(id='era4_heliograph', era='IV', name='(engine names it)', mount='ground', site={'place': 'rocky_hill'}, parts=P, joints=J, moves=MV,
              nets=[dict(id='flash', kind='flash', mirror='mirror', stands_on_m=6.0, observer_h_m=1.6)],
              uses=[{'use': 'signal', 'part': 'mirror'}, {'use': 'look', 'at': [0, -0.4, 1.5]}],
              claims={})


def relay_memory():
  """Two bits of memory: each bit is a pair of relays wired as cross-coupled NOR gates (a set/reset latch), so a
  short pulse on set or reset is kept after the pulse ends. The first store that holds what it was told."""
  P, J, MV = [], [], []
  P.append(part('board', 'oak', 'box', (0.19, 0.0, 0.01), x=0.46, y=0.12, z=0.02))
  names = ['q0', 'nq0', 'q1', 'nq1']
  for i, n in enumerate(names): relay(P, J, MV, '_' + n, 0.03 + 0.105 * i, 0)
  els = [dict(id='q0', gate='nor', inputs=['r0', 'nq0'], part='arm_q0'), dict(id='nq0', gate='nor', inputs=['s0', 'q0'], part='arm_nq0'),
         dict(id='q1', gate='nor', inputs=['r1', 'nq1'], part='arm_q1'), dict(id='nq1', gate='nor', inputs=['s1', 'q1'], part='arm_nq1')]
  def st(s0=0, r0=0, s1=0, r1=0, **out): return {'in': dict(s0=s0, r0=r0, s1=s1, r1=r1), 'out': out}
  seq = [st(q0=0, q1=0), st(s0=1, q0=1, q1=0), st(q0=1, q1=0), st(s1=1, q0=1, q1=1), st(q0=1, q1=1),
         st(r0=1, q0=0, q1=1), st(q0=0, q1=1), st(r1=1, q0=0, q1=0), st(q0=0, q1=0)]
  logic = dict(inputs=['s0', 'r0', 's1', 'r1'], outputs=['q0', 'q1'], elements=els, init={'q0': 0, 'nq0': 1, 'q1': 0, 'nq1': 1}, sequence=seq)
  logic_wires(P, J, els, logic['inputs'], [0.03 + 0.105 * i for i in range(len(names))])
  return dict(id='era5_relay_memory', era='V', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV, logic=logic,
              uses=[{'use': 'switch', 'part': 'arm_q0'}, {'use': 'write'}, {'use': 'read'}], claims={})


def bird_loft():
  """Era II messenger-bird loft: a pine box on an oak post set in a stone footing, well off the ground. Birds come in
  through a slot between two front boards, land on a ledge and push through a hinged trap flap that only swings in.
  Messages travel in a reed capsule tied to the bird's leg; the bird flies home to this loft."""
  P, J, MV = [], [], []
  P.append(part('footing', 'granite', 'box', (0, 0, 0.175), x=0.9, y=0.9, z=0.35))                  # 0..0.35
  P.append(part('post', 'oak', 'cylinder', (0, 0, 1.45), r=0.07, h=2.2))                              # 0.35..2.55
  J.append(joint('pin_post', 'peg', 'post', 'footing', (0, 0, 0.35), axis=[0, 0, 1], material='oak', d_m=0.04, l_m=0.36, through=['footing']))
  # oak knee braces from the post to the floor's underside, lashed at both ends
  for s, tag in ((1, 'e'), (-1, 'w')):
    P.append(part('brace_' + tag, 'oak', 'rod_path', (0, 0, 0), r=0.025, points=[[s * 0.095, 0, 2.15], [s * 0.33, 0, 2.525]]))
    J.append(joint('brace_lo_' + tag, 'lash', 'brace_' + tag, 'post', (s * 0.07, 0, 2.15), material='bast_fibre', d_m=0.005, wraps=6))
  P.append(part('floor', 'pine', 'box', (0, 0, 2.565), x=0.86, y=0.66, z=0.03))                        # 2.55..2.58
  J.append(joint('peg_floor', 'peg', 'floor', 'post', (0, 0, 2.565), axis=[0, 0, 1], material='oak', d_m=0.018, l_m=0.15, through=['floor']))
  for s, tag in ((1, 'e'), (-1, 'w')):
    J.append(joint('brace_hi_' + tag, 'lash', 'brace_' + tag, 'floor', (s * 0.33, 0, 2.55), material='bast_fibre', d_m=0.005, wraps=6))
  zb = 2.58
  P.append(part('back', 'pine', 'box', (0, 0.29, zb + 0.23), x=0.84, y=0.02, z=0.46))                # back wall
  P.append(part('side_e', 'pine', 'box', (0.39, 0, zb + 0.23), x=0.02, y=0.56, z=0.46))
  P.append(part('side_w', 'pine', 'box', (-0.39, 0, zb + 0.23), x=0.02, y=0.56, z=0.46))
  P.append(part('front_low', 'pine', 'box', (0, -0.29, zb + 0.09), x=0.84, y=0.02, z=0.18))          # zb..zb+.18
  P.append(part('front_high', 'pine', 'box', (0, -0.29, zb + 0.39), x=0.84, y=0.02, z=0.14))         # zb+.32..zb+.46 (slot .14 high)
  for w, x, y in (('back', 0.3, 0.29), ('side_e', 0.39, 0.15), ('side_w', -0.39, 0.15), ('front_low', 0.3, -0.29)):
    J.append(joint('peg_' + w, 'peg', w, 'floor', (x, y, zb), axis=[0, 0, 1], material='oak', d_m=0.012, l_m=0.08, through=['floor']))
    J.append(joint('peg2_' + w, 'peg', w, 'floor', (-x if w != 'side_e' and w != 'side_w' else x, -y if w in ('side_e', 'side_w') else y, zb), axis=[0, 0, 1], material='oak', d_m=0.012, l_m=0.08, through=['floor']))
  for w, x in (('side_e', 0.39), ('side_w', -0.39)):   # the high front board is nailed... pegged into both side walls' edges
    J.append(joint('peg_fh_' + w, 'peg', 'front_high', w, (x, -0.29, zb + 0.39), axis=[0, 1, 0], material='oak', d_m=0.012, l_m=0.08, through=['front_high']))
  P.append(part('roof', 'pine', 'box', (0, -0.02, zb + 0.475), x=0.94, y=0.7, z=0.03))               # zb+.46..+.49, eaves over the slot
  for x, y in ((0.39, 0.25), (-0.39, 0.25), (0.39, -0.2), (-0.39, -0.2)):
    w = 'side_e' if x > 0 else 'side_w'
    J.append(joint('peg_roof_%s_%d' % (w, int(y * 100)), 'peg', 'roof', w, (x, y, zb + 0.46), axis=[0, 0, 1], material='oak', d_m=0.012, l_m=0.08, through=['roof']))
  # landing ledge on the low board's top edge, out in front of the slot
  P.append(part('ledge', 'pine', 'box', (0, -0.345, zb + 0.19), x=0.7, y=0.13, z=0.02))              # top at zb+.20
  for x in (-0.25, 0.25):
    J.append(joint('peg_ledge_%d' % int(x * 100), 'peg', 'ledge', 'front_low', (x, -0.29, zb + 0.18), axis=[0, 0, 1], material='oak', d_m=0.01, l_m=0.06, through=['ledge']))
  # trap: a flap hung in the slot under the high board on an oak pintle along its top edge; it swings inward only
  P.append(part('trap', 'pine', 'box', (0, -0.29, zb + 0.265), x=0.74, y=0.02, z=0.12))   # zb+.205..+.325: top 5 mm up in a groove in the high board
  J.append(joint('hinge_trap', 'hinge', 'trap', 'front_high', (0, -0.29, zb + 0.318), axis=[1, 0, 0], material='oak', d_m=0.006, l_m=0.76, through=['trap']))
  MV.append({'part': 'trap', 'kind': 'rotate', 'axis': [1, 0, 0], 'about': [0, -0.29, zb + 0.318], 'range': [0, 80]})
  # message capsule: a reed tube with a hide thong to tie on a leg, kept on the floor
  P.append(part('capsule', 'reed', 'tube', (0.2, 0.1, zb + 0.025), r_out=0.005, r_in=0.0035, h=0.05))
  J.append(joint('capsule_rest', 'rests_in', 'capsule', 'floor', (0.2, 0.1, zb)))
  net = dict(id='messenger', kind='messenger', loft='floor', entrance=['front_low', 'front_high'], ledge='ledge', trap='trap',
             bird={'mass_kg': 0.4, 'span_m': 0.65, 'fat_frac': 0.1, 'note': "the people's tamed homing bird (nature pipeline)"})
  return dict(id='era2_bird_loft', era='II', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV, nets=[net],
              uses=[{'use': 'signal', 'part': 'capsule'}, {'use': 'open', 'part': 'trap'}, {'use': 'look', 'at': [0, -0.8, 1.6]}],
              claims={'messenger.speed_kmh': 78.0, 'messenger.reach_km': 933.0})


def crystal_vote():
  """A crystal-contact vote board ('a mind on crystal'): three two-way keys set three lines to the plus or minus bus; three
  iron-wire resistors pull three pair nodes up; six fine copper points on pyrite (one-way contacts) pull a pair node down
  whenever either of its two lines is at minus (an AND of the pair); three more points pass any high pair node on to the
  output, whose many-turn relay lifts its armature: the board answers 1 when at least two keys say 1. Copper strips glued
  on an oak board are the nodes; six iron|brine|copper cells feed it. The gate solves the circuit for all eight rows."""
  import sys; sys.path.insert(0, os.path.dirname(HERE)); import materials as M, shapes as S
  P, J, MV = [], [], []
  nodes = {}
  def node(n, pid): nodes.setdefault(n, []).append(pid)
  lw = 0.0008; ZS = 0.022                                    # lead radius; strip top
  def lead(lid, pts, n, r=lw):
    P.append(part(lid, 'copper', 'rod_path', (0, 0, 0), r=r, points=[[round(v, 6) for v in q] for q in pts])); node(n, lid)
  P.append(part('board', 'oak', 'box', (0.27, 0, 0.01), x=0.58, y=0.46, z=0.02))             # x -0.02..0.56, y -0.23..0.23
  Y = dict(G=-0.14, P=-0.105, A=-0.07, B=-0.035, C=0.0, ab=0.035, bc=0.07, ac=0.105, O=0.14)
  for n, y in Y.items():
    x0 = 0.03 if n in 'ABC' else 0.10
    P.append(part('strip_' + n, 'copper', 'box', ((x0 + 0.54) / 2, y, 0.021), x=0.54 - x0, y=0.006, z=0.002)); node(n, 'strip_' + n)
    J.append(joint('glue_strip_' + n, 'glue', 'strip_' + n, 'board', ((x0 + 0.54) / 2, y, 0.02), material='resin'))
  # cells beside the board
  xs = [0.12 + 0.15 * k for k in range(6)]; yc = -0.30; top = 0.148 + lw; cells = []
  for k, x in enumerate(xs):
    t = str(k)
    P.append(part('pot_floor' + t, 'fired_clay', 'cylinder', (x, yc, 0.004), r=0.06, h=0.008))
    P.append(part('pot_wall' + t, 'fired_clay', 'tube', (x, yc, 0.068), r_out=0.06, r_in=0.052, h=0.12))
    J.append(joint('pot_seal' + t, 'glue', 'pot_wall' + t, 'pot_floor' + t, (x, yc + 0.056, 0.008), material='resin'))
    P.append(part('brine' + t, 'brine', 'cylinder', (x, yc, 0.053), r=0.0515, h=0.09)); P[-1]['loose'] = True
    P.append(part('iron' + t, 'iron', 'box', (x - 0.02, yc, 0.078), x=0.004, y=0.08, z=0.14))
    P.append(part('copper' + t, 'copper', 'box', (x + 0.02, yc, 0.078), x=0.004, y=0.08, z=0.14))
    cells.append({'anode': 'iron' + t, 'cathode': 'copper' + t, 'electrolyte': 'brine' + t})
    if k < 5:
      xn = xs[k + 1] - 0.02
      P.append(part('link' + t, 'copper', 'rod_path', (0, 0, 0), r=lw, points=[[x + 0.02, yc, top], [x + 0.02, yc, 0.19], [xn, yc, 0.19], [xn, yc, top]]))
      J.append(joint('solder_a' + t, 'solder', 'link' + t, 'copper' + t, (x + 0.02, yc, 0.1485), material='tin'))
      J.append(joint('solder_b' + t, 'solder', 'link' + t, 'iron' + str(k + 1), (xn, yc, 0.1485), material='tin'))
  x_an = xs[0] - 0.02; x_ca = xs[-1] + 0.02
  lead('lead_minus', [(x_an, yc, top), (x_an, yc, 0.23), (0.52, yc, 0.23), (0.52, Y['G'], 0.23), (0.52, Y['G'], ZS + lw)], 'G')
  J.append(joint('sol_minus_cell', 'solder', 'lead_minus', 'iron0', (x_an, yc, 0.1485), material='tin'))
  J.append(joint('sol_minus_strip', 'solder', 'lead_minus', 'strip_G', (0.52, Y['G'], ZS), material='tin'))
  lead('lead_plus', [(x_ca, yc, top), (x_ca, yc, 0.21), (0.53, yc, 0.21), (0.53, Y['P'], 0.21), (0.53, Y['P'], ZS + lw)], 'P')
  J.append(joint('sol_plus_cell', 'solder', 'lead_plus', 'copper5', (x_ca, yc, 0.1485), material='tin'))
  J.append(joint('sol_plus_strip', 'solder', 'lead_plus', 'strip_P', (0.53, Y['P'], ZS), material='tin'))
  # keys: a copper lever on a post standing on its line's strip; it swings flat between a plus stud (160 deg) and a minus stud (200 deg)
  keys = []; kl = 0
  for i, n in enumerate('ABC'):
    px, py = 0.045, Y[n]; R = 0.0275
    P.append(part('kpost_' + n, 'copper', 'cylinder', (px, py, 0.031), r=0.003, h=0.018)); node(n, 'kpost_' + n)   # .022..040
    J.append(joint('sol_kpost_' + n, 'solder', 'kpost_' + n, 'strip_' + n, (px, py, ZS), material='tin'))
    a = math.radians(160); d = (math.cos(a), math.sin(a))
    P.append(part('key_' + n, 'copper', 'box', (px + 0.0125 * d[0], py + 0.0125 * d[1], 0.042), rot=[0, 0, 160], x=0.03, y=0.006, z=0.004))
    J.append(joint('hinge_key_' + n, 'hinge', 'key_' + n, 'kpost_' + n, (px, py, 0.042), axis=[0, 0, 1], material='copper', d_m=0.002, l_m=0.024))
    MV.append({'part': 'key_' + n, 'kind': 'rotate', 'axis': [0, 0, 1], 'about': [px, py, 0.042], 'range': [0, 40]})
    for side, ang, tn in (('u', 160, 'P'), ('d', 200, 'G')):
      a = math.radians(ang); sx, sy = px + R * math.cos(a), py + R * math.sin(a)
      sid = 'stud_%s%s' % (side, n)
      P.append(part(sid, 'copper', 'cylinder', (sx, sy, 0.0275), r=0.003, h=0.025)); node(tn, sid)    # .015..040, 5 mm in the board
      J.append(joint('press_' + sid, 'press', sid, 'board', (sx, sy, 0.02)))
      wx, wy = sx + 0.0038 * math.cos(a), sy + 0.0038 * math.sin(a)
      h = 0.06 + 0.008 * kl; xk = 0.065 + 0.005 * kl; xd = 0.105 + 0.006 * kl; kl += 1
      lid = 'klead_%s%s' % (side, n)
      lead(lid, [(wx, wy, 0.03), (wx, wy, h), (xk, wy, h), (xk, Y[tn], h), (xd, Y[tn], h), (xd, Y[tn], ZS + lw)], tn)
      J.append(joint('sol_%s_stud' % lid, 'solder', lid, sid, (wx, wy, 0.03), material='tin'))
      J.append(joint('sol_%s_strip' % lid, 'solder', lid, 'strip_' + tn, (xd, Y[tn], ZS), material='tin'))
    keys.append({'input': n, 'lever': 'key_' + n, 'node': n, 'pivot': [px, py, 0.042], 'up': 'P', 'down': 'G', 'stud_up': 'stud_u' + n, 'stud_down': 'stud_d' + n})
  # diodes: copper cup on the cathode strip, pyrite pressed in, a stiff lead from the anode strip ending in a fine copper point
  pairs = [('ab', 'A'), ('ab', 'B'), ('bc', 'B'), ('bc', 'C'), ('ac', 'A'), ('ac', 'C'), ('ab', 'O'), ('bc', 'O'), ('ac', 'O')]
  diodes = []
  for k, (an, ca) in enumerate(pairs):
    x = 0.12 + 0.03 * k; yc_ = Y[ca]; t = '%d' % k; s = 1 if Y[an] > yc_ else -1
    P.append(part('cup' + t, 'copper', 'cylinder', (x, yc_, ZS + 0.003), r=0.005, h=0.006)); node(ca, 'cup' + t)
    J.append(joint('sol_cup' + t, 'solder', 'cup' + t, 'strip_' + ca, (x, yc_, ZS), material='tin'))
    P.append(part('crystal' + t, 'pyrite', 'box', (x, yc_, 0.030), x=0.006, y=0.006, z=0.006))   # .027..033, 1 mm into the cup
    J.append(joint('press_crystal' + t, 'press', 'crystal' + t, 'cup' + t, (x, yc_, 0.0275)))
    yb = yc_ + s * 0.008
    lead('dlead' + t, [(x, Y[an], ZS + lw), (x, Y[an], 0.06), (x, yb, 0.06), (x, yb, 0.042)], an)
    J.append(joint('sol_dlead' + t, 'solder', 'dlead' + t, 'strip_' + an, (x, Y[an], ZS), material='tin'))
    P.append(part('whisker' + t, 'copper', 'rod_path', (0, 0, 0), r=0.0002, points=[[x, yb, 0.0415], [x, yb, 0.040], [x, yc_, 0.036], [x, yc_, 0.0332]])); node(an, 'whisker' + t)
    J.append(joint('sol_whisker' + t, 'solder', 'whisker' + t, 'dlead' + t, (x, yb, 0.0415), material='tin'))
    MV.append({'part': 'whisker' + t, 'kind': 'rotate', 'axis': [0, 0, 1], 'range': [-10, 10]})
    diodes.append({'crystal': 'crystal' + t, 'whisker': 'whisker' + t, 'anode': an, 'cathode': ca})
  # resistors: thread-covered 0.1 mm iron wire on oak spools standing in the gap under each pair strip, 400 ohm each
  ir = M.get('iron')['sigma']; rw, ct, pitch, rc, Lh = 0.00005, 0.00003, 0.00016, 0.006, 0.024
  tpl = int(Lh / pitch)
  def ohms(layers):
    d = dict(r_coil=rc, r_wire=rw, pitch=pitch, turns=tpl, layers=layers, cover_t=ct); return S.coil_wire_length(d) / (ir * math.pi * rw ** 2)
  layers = min(range(1, 40), key=lambda n_: abs(ohms(n_) - 400))
  ro = rc + (2 * layers - 1) * (rw + ct)
  res = []
  for k, n in enumerate(('ab', 'bc', 'ac')):
    x = 0.41 + 0.045 * k; y = Y[n] - 0.0175; zc = 0.02 + 0.002 + Lh / 2
    P.append(part('spool_' + n, 'oak', 'cylinder', (x, y, 0.02 + (Lh + 0.004) / 2), r=rc - rw - ct, h=Lh + 0.004))
    J.append(joint('glue_spool_' + n, 'glue', 'spool_' + n, 'board', (x, y, 0.02), material='resin'))
    P.append(part('res_' + n, 'iron', 'coil', (x, y, zc), r_coil=rc, r_wire=rw, pitch=pitch, turns=tpl, layers=layers))
    P[-1]['covered'] = {'material': 'bast_fibre', 't_m': ct}
    J.append(joint('glue_res_' + n, 'glue', 'res_' + n, 'spool_' + n, (x + rc - rw - ct, y, zc), material='resin'))
    zt, zb = zc + Lh / 2, zc - Lh / 2; xo = x + ro + 0.004
    lead('rtop_' + n, [(x + rc, y, zt), (xo, y, zt), (xo, y, 0.075), (xo, Y['P'], 0.075), (xo, Y['P'], ZS + lw)], 'P')
    J.append(joint('sol_rtop_%s_coil' % n, 'solder', 'rtop_' + n, 'res_' + n, (x + rc, y, zt), material='tin'))
    J.append(joint('sol_rtop_%s_strip' % n, 'solder', 'rtop_' + n, 'strip_P', (xo, Y['P'], ZS), material='tin'))
    lead('rbot_' + n, [(x + rc, y, zb), (xo + 0.003, y, zb), (xo + 0.003, Y[n], zb), (xo + 0.003, Y[n], ZS + lw)], n)
    J.append(joint('sol_rbot_%s_coil' % n, 'solder', 'rbot_' + n, 'res_' + n, (x + rc, y, zb), material='tin'))
    J.append(joint('sol_rbot_%s_strip' % n, 'solder', 'rbot_' + n, 'strip_' + n, (xo + 0.003, Y[n], ZS), material='tin'))
    res.append({'part': 'res_' + n, 'a': 'P', 'b': n})
  # output relay: iron core, ~7000 turns of covered 0.1 mm copper, a light iron armature hinged on an oak post 0.5 mm over the core
  cx, cy = 0.30, 0.19
  P.append(part('core', 'iron', 'cylinder', (cx, cy, 0.04), r=0.01, h=0.06))            # z 0.01..0.07
  J.append(joint('press_core', 'press', 'core', 'board', (cx, cy, 0.015)))
  rl = int(0.04 / pitch); cl = 28
  P.append(part('coil_out', 'copper', 'coil', (cx, cy, 0.045), r_coil=0.0105 + rw + ct, r_wire=rw, pitch=pitch, turns=rl, layers=cl))
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': ct}
  J.append(joint('glue_coil_out', 'glue', 'coil_out', 'core', (cx + 0.0101, cy, 0.045), material='resin'))
  P.append(part('post_out', 'oak', 'box', (cx + 0.05, cy, 0.0675), x=0.012, y=0.02, z=0.095))  # 0.02..0.115
  J.append(joint('bolt_post_out', 'bolt', 'post_out', 'board', (cx + 0.05, cy, 0.02), axis=[0, 0, 1], material='iron', d_m=0.005, l_m=0.12))
  P.append(part('arm_out', 'iron', 'box', (cx + 0.022, cy, 0.0735), x=0.062, y=0.012, z=0.006))   # bottom 0.0705: 0.5 mm gap
  J.append(joint('hinge_arm_out', 'hinge', 'arm_out', 'post_out', (cx + 0.049, cy, 0.0735), axis=[0, 1, 0], material='iron', d_m=0.0015, l_m=0.034))
  MV.append({'part': 'arm_out', 'kind': 'rotate', 'axis': [0, 1, 0], 'range': [-2, 0]})
  rci = 0.0105 + rw + ct; hz = 0.045 - pitch * rl / 2; hzt = 0.045 + pitch * rl / 2; xo = cx + 0.0165
  lead('olead', [(cx + rci, cy, hz), (xo, cy, hz), (xo, Y['O'], hz), (xo, Y['O'], ZS + lw)], 'O')
  J.append(joint('sol_olead_coil', 'solder', 'olead', 'coil_out', (cx + rci, cy, hz), material='tin'))
  J.append(joint('sol_olead_strip', 'solder', 'olead', 'strip_O', (xo, Y['O'], ZS), material='tin'))
  lead('glead', [(cx + rci, cy, hzt), (xo, cy, hzt), (xo, 0.165, hzt), (xo, 0.165, 0.11), (xo, Y['G'], 0.11), (xo, Y['G'], ZS + lw)], 'G')
  J.append(joint('sol_glead_coil', 'solder', 'glead', 'coil_out', (cx + rci, cy, hzt), material='tin'))
  J.append(joint('sol_glead_strip', 'solder', 'glead', 'strip_G', (xo, Y['G'], ZS), material='tin'))
  net = dict(id='vote', kind='crystal', nodes=nodes, plus='P', minus='G', cells=cells, keys=keys, resistors=res, diodes=diodes,
             output={'coil': 'coil_out', 'core': 'core', 'armature': 'arm_out', 'node': 'O', 'to': 'G', 'lever': 0.55},
             truth=[0, 0, 0, 1, 0, 1, 1, 1])
  return dict(id='era6_crystal_vote', era='VI', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV, nets=[net],
              uses=[{'use': 'switch', 'part': 'key_A'}, {'use': 'switch', 'part': 'key_B'}, {'use': 'switch', 'part': 'key_C'}, {'use': 'look', 'at': [0.27, -0.5, 0.5]}],
              claims={'vote.rows': 8, 'vote.emf_V': 4.68})


def door_ring():
  """The smallest door the one stated rule allows people to walk through:
  a 1.8 m bore wound with 220 turns of 20 mm thread-covered copper bar in a steel band, on two granite cradles, fed at
  1150 V from the town line. It must reach the rule's 2.0 T at both faces and hold it while a person walks through."""
  P, J = [], []
  zc = 1.25; rc, rw, ct, pitch, tpl, lay = 0.91, 0.01, 0.001, 0.022, 22, 10
  ro = rc + (2 * lay - 1) * (rw + ct)
  P.append(part('winding', 'copper', 'coil', (0, 0, zc), rot=[90, 0, 0], r_coil=rc, r_wire=rw, pitch=pitch, turns=tpl, layers=lay))
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': ct}
  P.append(part('band', 'stainless_steel', 'tube', (0, 0, zc), rot=[90, 0, 0], r_out=ro + 0.041, r_in=ro + 0.001, h=0.5))
  J.append(joint('glue_band', 'glue', 'winding', 'band', (0, 0, zc - ro - 0.001), material='resin'))
  for s in (1, -1):
    x = 0.6 * s; zt = zc - math.sqrt((ro + 0.041) ** 2 - x ** 2)
    P.append(part('cradle_%d' % (s + 1), 'granite', 'box', (x, 0, zt / 2), x=0.3, y=0.6, z=zt))
    J.append(joint('seat_cradle_%d' % (s + 1), 'mortar', 'band', 'cradle_%d' % (s + 1), (x, 0, zt), material='lime_mortar'))   # bedded in mortar
  net = dict(id='door', kind='door', coil='winding', band='band', supply={'kind': 'line', 'volts': 1150.0, 'ohm': 0.002},
             crossing={'length_m': 2.0, 'speed_m_s': 1.5})
  return dict(id='eraB_door_ring', era='B', name='(engine names it)', mount='ground', parts=P, joints=J, moves=[], nets=[net],
              uses=[{'use': 'pass', 'at': [0, -1.5, 1.0]}], claims={'door.aperture_m': round(2 * (rc - rw - ct), 3)})


def ground_station():
  """A ground-current station: six iron|brine|copper cells, a tapping key and a relay wired to buzz (its armature breaks
  its own current) drive a chopped current out along a 400 m lead to a far copper plate and back through the soil into a
  near plate; a lodestone-cored earphone across the plates hears a twin station's buzz. No wire runs between stations."""
  d = line_station(); P, J, MV = d['parts'], d['joints'], d['moves']
  import sys; sys.path.insert(0, os.path.dirname(HERE)); import materials as M
  ids = {p['id'] for p in P}
  # two more cells on the same row (line_station has four at x -0.2 .. 0.25)
  y = 0.25; top = 0.148 + 0.0008
  for k, x in ((4, 0.40), (5, 0.55)):
    t = str(k)
    P.append(part('pot_floor' + t, 'fired_clay', 'cylinder', (x, y, 0.004), r=0.06, h=0.008))
    P.append(part('pot_wall' + t, 'fired_clay', 'tube', (x, y, 0.068), r_out=0.06, r_in=0.052, h=0.12))
    J.append(joint('pot_seal' + t, 'glue', 'pot_wall' + t, 'pot_floor' + t, (x, y + 0.056, 0.008), material='resin'))
    P.append(part('brine' + t, 'brine', 'cylinder', (x, y, 0.053), r=0.0515, h=0.09)); P[-1]['loose'] = True
    P.append(part('iron' + t, 'iron', 'box', (x - 0.02, y, 0.078), x=0.004, y=0.04, z=0.14))
    P.append(part('copper' + t, 'copper', 'box', (x + 0.02, y, 0.078), x=0.004, y=0.04, z=0.14))
    xp = x - 0.15 + 0.02; xn = x - 0.02; tp = str(k - 1)
    P.append(part('link' + tp, 'copper', 'rod_path', (0, 0, 0), r=0.0008, points=[[xp, y, top], [xp, y, 0.19], [xn, y, 0.19], [xn, y, top]]))
    J.append(joint('solder_a' + tp, 'solder', 'link' + tp, 'copper' + tp, (xp, y, 0.1485), material='tin'))
    J.append(joint('solder_b' + tp, 'solder', 'link' + tp, 'iron' + t, (xn, y, 0.1485), material='tin'))
  # the key lead now starts at the last cell
  wk = next(p for p in P if p['id'] == 'wire_key'); cx = 0.57
  wk['shape']['points'] = [[cx, y, top], [cx, y, 0.23], [-0.03, y, 0.23], [-0.03, -0.05, 0.08], [-0.03, -0.05, 0.0578]]
  next(j for j in J if j['id'] == 'solder_key_cell').update(b='copper5', at=[cx, y, 0.1485])
  # the line becomes a 150 m lead to the far plate; the near plate grows to 0.5 m square, off to the side of the cells
  ln = next(p for p in P if p['id'] == 'line'); ln.update(length_m=400.0); ln['id'] = 'lead_far'
  for j in J:
    if j['id'] == 'solder_line': j['a'] = 'lead_far'
  ep = next(p for p in P if p['id'] == 'earth_plate'); ep['at'] = [-1.0, 0.25, 0.0015]; ep['shape'].update(x=1.2, y=1.2)
  we = next(p for p in P if p['id'] == 'wire_earth'); we['shape']['points'] = [[-0.42, 0.25, 0.003], [-0.42, 0.25, 0.2], [-0.22, 0.25, 0.2], [-0.22, 0.25, top]]
  next(j for j in J if j['id'] == 'solder_earth_plate')['at'] = [-0.42, 0.25, 0.003]
  # the relay buzzes: its armature is the interrupter (the line station's sounder already moves)
  # earphone on the board, across the lead and the earth wire
  px, py = 0.1, 0.05
  P.append(part('phone_floor', 'oak', 'cylinder', (px, py, 0.022), r=0.03, h=0.004))
  J.append(joint('glue_phone_floor', 'glue', 'phone_floor', 'board', (px, py, 0.02), material='resin'))
  P.append(part('phone_case', 'oak', 'tube', (px, py, 0.034), r_out=0.03, r_in=0.026, h=0.02))
  J.append(joint('glue_phone_case', 'glue', 'phone_case', 'phone_floor', (px, py + 0.028, 0.024), material='resin'))
  P.append(part('phone_core', 'lodestone', 'cylinder', (px, py, 0.03375), r=0.006, h=0.0195))
  J.append(joint('glue_phone_core', 'glue', 'phone_core', 'phone_floor', (px, py, 0.024), material='resin'))
  P.append(part('phone_coil', 'copper', 'coil', (px, py, 0.0315), r_coil=0.0065, r_wire=0.0001, pitch=0.00026, turns=46, layers=36))   # ~4 mm deep winding: matched to the plates
  P[-1]['covered'] = {'material': 'bast_fibre', 't_m': 0.00003}
  J.append(joint('glue_phone_coil', 'glue', 'phone_coil', 'phone_core', (px + 0.0062, py, 0.0315), material='resin'))
  P.append(part('diaphragm', 'iron', 'cylinder', (px, py, 0.04415), r=0.028, h=0.0003))
  J.append(joint('glue_diaphragm', 'glue', 'diaphragm', 'phone_case', (px, py + 0.027, 0.044), material='resin'))
  P.append(part('wire_ph1', 'copper', 'rod_path', (0, 0, 0), r=0.0005, points=[[px, py - 0.008, 0.03], [px, py - 0.04, 0.03], [px, py - 0.04, 0.13], [0.34, py - 0.04, 0.13], [0.34, 0.0, 0.13], [0.34, 0.0, 0.0475]]))
  J.append(joint('solder_ph1_coil', 'solder', 'wire_ph1', 'phone_coil', (px, py - 0.008, 0.03), material='tin'))
  J.append(joint('hole_ph1', 'press', 'wire_ph1', 'phone_case', (px, py - 0.028, 0.03)))
  J.append(joint('solder_ph1_lead', 'solder', 'wire_ph1', 'lead_far', (0.34, 0.0, 0.047), material='tin'))
  P.append(part('wire_ph2', 'copper', 'rod_path', (0, 0, 0), r=0.0005, points=[[px + 0.008, py, 0.036], [px + 0.045, py, 0.036], [px + 0.045, py, 0.15], [-0.3, py, 0.15], [-0.3, 0.25, 0.15], [-0.3, 0.25, 0.1987]]))
  J.append(joint('solder_ph2_coil', 'solder', 'wire_ph2', 'phone_coil', (px + 0.008, py, 0.036), material='tin'))
  J.append(joint('hole_ph2', 'press', 'wire_ph2', 'phone_case', (px + 0.028, py, 0.036)))
  J.append(joint('solder_ph2_earth', 'solder', 'wire_ph2', 'wire_earth', (-0.3, 0.25, 0.1992), material='tin'))
  path = []
  for k in range(6):
    path += ['iron%d' % k, 'brine%d' % k, 'copper%d' % k] + (['link%d' % k] if k < 5 else [])
  path += ['wire_key', 'key_lever', 'key_anvil', 'wire_coil', 'coil', 'lead_far', 'earth_plate', 'wire_earth']
  cells = [{'anode': 'iron%d' % k, 'cathode': 'copper%d' % k, 'electrolyte': 'brine%d' % k} for k in range(6)]
  net = dict(id='ground', kind='ground', path=path, cells=cells, buzzer='arm',
             phone={'coil': 'phone_coil', 'magnet': 'phone_core', 'diaphragm': 'diaphragm', 'case': 'phone_case',
                    'wires': [['phone_coil', 'lead_far'], ['phone_coil', 'wire_earth']]})
  return dict(id='era7_ground_station', era='VII', name='(engine names it)', mount='ground', site={'soil_S_m': 0.01}, parts=P, joints=J, moves=MV,
              nets=[net], uses=[{'use': 'switch', 'part': 'key_lever'}, {'use': 'listen', 'part': 'diaphragm'}], claims={'ground.reach_km': 0.68})

def knock_station():
  """A rock-knocking station: a long pine beam swings on iron pins between two oak posts; one hauler pulls its far end
  down by a cord, lifting an oak log head pegged under the near end, and lets go: the log falls end-on onto a granite
  anvil seated on the bedrock. The knock runs out through the rock as a surface wave; a twin station hears it through a
  fired-clay bowl set rim-down on the rock. No wire and no line of sight between stations."""
  P, J, MV = [], [], []
  P.append(part('anvil', 'granite', 'box', (0, 0, 0.25), x=0.8, y=0.8, z=0.5))
  P.append(part('head', 'oak', 'cylinder', (0, 0, 0.95), r=0.12, h=0.9))
  P.append(part('beam', 'pine', 'box', (2.2, 0, 1.48), x=4.8, y=0.16, z=0.16))
  P.append(part('sill', 'pine', 'box', (2.0, 0, 0.08), x=0.44, y=1.0, z=0.16))
  for s, t in ((1, 'a'), (-1, 'b')):
    P.append(part('post_' + t, 'oak', 'box', (2.0, s * 0.14, 0.96), x=0.16, y=0.12, z=1.6))
    for k, dx in ((0, -0.13), (1, 0.13)):   # a cleat each side of the post foot, pegged down into the sill
      cid = 'cleat_%s%d' % (t, k)
      P.append(part(cid, 'oak', 'box', (2.0 + dx, s * 0.14, 0.31), x=0.1, y=0.12, z=0.3))
      J.append(joint('peg_' + cid, 'peg', cid, 'sill', (2.0 + dx, s * 0.14, 0.16), axis=[0, 0, 1], material='oak', d_m=0.03, l_m=0.5))
    # one peg straight through cleat, post foot and cleat
    J.append(joint('peg_foot_' + t + '0', 'peg', 'post_' + t, 'cleat_%s0' % t, (2.0 - 0.08, s * 0.14, 0.3), axis=[1, 0, 0], material='oak', d_m=0.03, l_m=0.4))
    J.append(joint('peg_foot_' + t + '1', 'peg', 'post_' + t, 'cleat_%s1' % t, (2.0 + 0.08, s * 0.14, 0.3), axis=[1, 0, 0], material='oak', d_m=0.03, l_m=0.4))
    J.append(joint('pin_' + t, 'pin', 'beam', 'post_' + t, (2.0, s * 0.08, 1.48), axis=[0, 1, 0], material='iron', d_m=0.04, l_m=0.3))
  J.append(joint('lash_head', 'lash', 'head', 'beam', (0, 0, 1.40), material='cord', d_m=0.01, wraps=10))   # bound up under the beam
  # a hand loop hanging from the far end, both ends tied round the beam
  P.append(part('haul_cord', 'cord', 'rod_path', (0, 0, 0), r=0.008, points=[[4.4, 0, 1.392], [4.5, 0, 0.5], [4.6, 0, 1.392]]))
  J.append(joint('lash_cord_a', 'lash', 'haul_cord', 'beam', (4.4, 0, 1.40), material='cord', d_m=0.008, wraps=6))
  J.append(joint('lash_cord_b', 'lash', 'haul_cord', 'beam', (4.6, 0, 1.40), material='cord', d_m=0.008, wraps=6))
  P.append(part('bowl_wall', 'fired_clay', 'tube', (-0.9, 0.8, 0.07), r_out=0.16, r_in=0.14, h=0.14))
  P.append(part('bowl_top', 'fired_clay', 'cylinder', (-0.9, 0.8, 0.1475), r=0.16, h=0.015))
  J.append(joint('fire_bowl', 'glue', 'bowl_top', 'bowl_wall', (-0.9, 0.95, 0.14), material='resin'))
  MV.append({'part': 'beam', 'kind': 'rotate', 'axis': [0, 1, 0], 'about': [2.0, 0, 1.48], 'range': [0, 25]})
  net = dict(id='knock', kind='knock', head='head', anvil='anvil', arm='beam', pivot='post_a', moving=['beam', 'head'],
             lift_deg=25, pull_at=[4.5, 0, 1.40], haulers=1, bowl='bowl_wall')
  return dict(id='era6_knock_station', era='VI', name='(engine names it)', mount='ground', site={'place': 'rocky_hill', 'rock': 'granite', 'rock_Q': 40},
              parts=P, joints=J, moves=MV, nets=[net], uses=[{'use': 'pull', 'part': 'haul_cord'}, {'use': 'listen', 'part': 'bowl_top'}],
              claims={'knock.reach_km': 0.24})


if __name__ == '__main__':
  for fn in (fire_relay, count_wheels, wire_relay, relay_adder, light_relay, tally_store, sky_cable, line_station, heliograph, relay_memory, spark_station, bird_loft, crystal_vote, door_ring, ground_station, knock_station):
    d = fn()
    for p in d['parts']:   # hook-up wire is thread-covered (bare only where soldered): touching wires do not connect
      sh = p['shape']
      if p['material'] == 'copper' and sh['kind'] == 'rod_path' and sh['r'] <= 0.001 and not p.get('line') and not p['id'].startswith('whisker'):
        p['covered'] = {'material': 'bast_fibre', 't_m': 0.0003}
    json.dump(d, open(os.path.join(HERE, d['id'] + '.json'), 'w'), indent=1); print('wrote', d['id'], len(d['parts']), 'parts')
