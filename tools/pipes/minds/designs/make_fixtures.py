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
#   era6_line_station earth-return wire line station: 4 cells in series, key, sounder, 5 km reach (engine MNA solver)
#   era6_sky_cable    end mast of a strung line: sag and pull of the wires, guy ropes, mast buckling (span physics)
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
  P, J = [], []
  P.append(part('footing', 'granite', 'box', (0, 0, 0.15), x=1.6, y=1.6, z=0.3))
  r = 0.08; z = 0.3 + r; layers = 8
  for k in range(layers):
    along_x = k % 2 == 0
    for s in (-1, 1):
      pid = 'log%d%s' % (k, 'ab'[s > 0])
      at = (0, s * 0.6, z) if along_x else (s * 0.6, 0, z)
      P.append(part(pid, 'pine', 'cylinder', at, rot=[0, 90, 0] if along_x else [90, 0, 0], r=r, h=1.5))
    if k:   # lash one crossing of each layer to the layer below with bast cord
      J.append(joint('lash%d' % k, 'lash', 'log%da' % k, 'log%da' % (k - 1), (-0.6, -0.6, z - r), fastener_wraps=None, material='cord', d_m=0.008, wraps=8))
    z += 2 * r
  top = z - r
  P.append(part('fire_dish', 'fired_clay', 'cylinder', (0, 0, top + 0.04), r=0.75, h=0.08))
  P.append(part('charcoal_bed', 'charcoal', 'cylinder', (0, 0, top + 0.08 + 0.05), r=0.55, h=0.1))
  for j in J: j['fastener'].pop('fastener_wraps', None)
  reach = (math.sqrt(2 * 6.34e6 * (top + 0.18)) + math.sqrt(2 * 6.34e6 * 1.6)) / 1000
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
  """One electromagnet relay on the shared board: iron core pressed in, a 10-layer copper winding glued on, an iron
  armature hinged on a bolted oak post 1 mm above the core."""
  P.append(part('core' + tag, 'iron', 'cylinder', (cx, cy, 0.04), r=0.01, h=0.06))            # z 0.01..0.07
  J.append(joint('press_core' + tag, 'press', 'core' + tag, 'board', (cx, cy, 0.015)))
  P.append(part('coil' + tag, 'copper', 'coil', (cx, cy, 0.045), r_coil=0.0105, r_wire=0.0002, pitch=0.0004, turns=110, layers=10))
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
              claims={'drive.emf_V': 0.78, 'drive.current_A': 0.060})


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
  stand('lamp', -0.15, zc - 0.03 - 0.012)
  P.append(part('lamp', 'beeswax', 'sphere', (-0.15, 0, zc), r=0.012))
  J.append(joint('lamp_seat', 'glue', 'lamp', 'stand_lamp', (-0.15, 0, zc - 0.012), material='resin'))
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
    J.append(joint('tie_' + tag, 'lash', 'line_' + tag, 'insulator_' + tag, (0.12, y, 6.03), material='copper', d_m=0.002, wraps=6))
    wires.append('line_' + tag)
    ax, ay = -4.0, 2.5 * s
    P.append(part('anchor_' + tag, 'granite', 'box', (ax, ay, 0.2), x=0.8, y=0.8, z=0.4))   # a dead-man stone, mu 0.5 on soil
    d = math.hypot(ax, ay); top = [0.08 * ax / d, 0.08 * ay / d, 5.4]; bot = [ax, ay, 0.4]
    P.append(part('guy_' + tag, 'cord', 'rod_path', (0, 0, 0), r=0.006, points=[top, bot]))
    P[-1]['twisted'] = True
    J.append(joint('guy_top_' + tag, 'lash', 'guy_' + tag, 'mast', top, material='cord', d_m=0.006, wraps=6))
    J.append(joint('guy_foot_' + tag, 'lash', 'guy_' + tag, 'anchor_' + tag, bot, material='cord', d_m=0.006, wraps=4))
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
  return dict(id='era6_line_station', era='VI', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV,
              nets=[dict(id='line', kind='electric', path=path, cells=cells, **{'return': 'earth'},
                         drives={'coil': 'coil', 'core': 'core', 'armature': 'arm'})],
              uses=[{'use': 'switch', 'part': 'key_lever'}, {'use': 'connect', 'part': 'line'}],
              claims={'line.emf_V': round(emf, 3)})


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
  return dict(id='era4_heliograph', era='IV', name='(engine names it)', mount='ground', parts=P, joints=J, moves=MV,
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


if __name__ == '__main__':
  for fn in (fire_relay, count_wheels, wire_relay, relay_adder, light_relay, tally_store, sky_cable, line_station, heliograph, relay_memory):
    d = fn(); json.dump(d, open(os.path.join(HERE, d['id'] + '.json'), 'w'), indent=1); print('wrote', d['id'], len(d['parts']), 'parts')
