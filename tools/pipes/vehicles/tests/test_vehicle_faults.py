"""Planted-fault tests for the vehicle checks (motion_check.py, door_frames.py, wheel_fit.py, seats.py).

Two kinds:
  Small   boxes and tori stand in for a body, a wheel and a seat; wheel_fit.py and seats.py run on them exactly as in
          craft.py (seconds, always run).
  Real    each fault in tests/plant.py is planted in a real vehicle crafted from its spec (CPU, a minute each); the
          checks must fail it for its own reason, and every vehicle as built must pass. Opt in, they take ~8 minutes
          on 4 cores:  VEHICLE_FAULTS=1 [VEHICLE_FAULT_JOBS=4] [VEHICLE_FAULT_ONLY=door_proud,none:era7_hatchback]

  python -m unittest discover -s tools/pipes/vehicles/tests -p 'test_*.py'      (with bpy 4.5, as Wavecairn's Blender)
"""
import concurrent.futures, json, math, os, re, subprocess, sys, tempfile, unittest

import bpy  # noqa: I001 (bpy first: it puts bmesh on the path)
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); VEH = os.path.dirname(HERE)
INVENT = os.path.join(VEH, '..', 'invent'); SRC = os.path.abspath(os.path.join(VEH, '..', '..', '..'))


# ---------------------------------------------------------------- small scenes
def box(name, lo, hi):
  bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)])
  o = bpy.context.object; o.name = name; o.scale = [b - a for a, b in zip(lo, hi)]
  bpy.ops.object.transform_apply(scale=True); return o


def tyre(name, c, R=0.3, w=0.18):
  """a tyre ring at c, axle along y, and a hub; one spoke to break the symmetry like a real alloy"""
  bpy.ops.mesh.primitive_torus_add(major_radius=R - w / 2, minor_radius=w / 2, major_segments=48, minor_segments=12, location=c, rotation=(math.pi / 2, 0, 0))
  t = bpy.context.object; t.name = name; bpy.ops.object.transform_apply(rotation=True)
  hub = box(name + '_hub', (c[0] - 0.06, c[1] - 0.06, c[2] - 0.06), (c[0] + 0.06, c[1] + 0.06, c[2] + 0.06))
  spoke = box(name + '_spoke', (c[0], c[1] - 0.02, c[2] - 0.02), (c[0] + 0.15, c[1] + 0.02, c[2] + 0.02))
  return [t, hub, spoke]


class Car:
  """a 2 m body box 0.35-1.0 m up between two pairs of wheels on axles 1.4 m apart, a seat inside, an open roof"""

  def __init__(self):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    self.parts = [box('body', (-1.0, -0.6, 0.35), (1.0, 0.6, 0.55))]
    self.movers = []; self.F = {}; self.use = []
    for x, nm in ((0.7, 'front'), (-0.7, 'rear')):
      for y, side in ((0.75, 'left'), (-0.75, 'right')):
        ob = tyre('wheel_%s_%s' % (nm, side), (x, y, 0.3)); self.parts += ob
        self.movers.append({'name': 'wheel_%s_%s' % (nm, side), 'kind': 'wheel', 'objs': ob, 'steer_axis': [0, 0, 1] if nm == 'front' else None, 'suspended': True})
        self.parts.append(box('axle_%s_%s' % (nm, side), (x - 0.02, y * 0.75, 0.28), (x + 0.02, y, 0.32)))   # stub axle into the hub
    self.parts.append(box('seat', (-0.2, -0.25, 0.55), (0.2, 0.25, 0.65))); self.use.append(('drive', 0.0, 0.0, 0.70))

  def wheel(self, name): return next(m for m in self.movers if m['name'] == name)

  def move(self, name, M):
    for o in self.wheel(name)['objs']: o.matrix_world = M @ o.matrix_world

  def run(self, script, steer=34.0, bump=0.05):
    bpy.context.view_layer.update(); out = os.path.join(tempfile.mkdtemp(), 'raw_1.glb')
    ns = {'bpy': bpy, 'bmesh': bmesh, 'os': os, 'MOVERS': self.movers, 'parts': self.parts, 'F': self.F, 'USE': self.use, 'FPS': 60,
          'STEER': steer, 'BUMP': bump, 'OUT': out, 'VEH': os.path.join(VEH, 'forms.py')}
    with open(os.path.join(VEH, script)) as f: exec(f.read(), ns)
    with open(out[:-4] + '.motion.json') as f: return json.load(f)


def rules(rep): return {x['rule'] for x in rep['faults']}


class WheelFit(unittest.TestCase):

  def test_clean_car_passes(self):
    rep = Car().run('wheel_fit.py')['wheels']; self.assertEqual(rep['faults'], [], rep['issues'])

  def test_centre_from_tyre_not_spokes(self):   # one spoke pulled a mean of every vertex 2 cm off the axle
    rep = Car().run('wheel_fit.py')['wheels']
    for nm, w in rep['wheels'].items(): self.assertLess(abs(w['centre'][2] - 0.3), 0.002, (nm, w['centre']))

  def test_tyre_into_body(self):
    c = Car(); c.parts.append(box('arch_liner', (0.55, 0.62, 0.3), (0.85, 0.7, 0.62)))   # a liner built into the tyre
    rep = c.run('wheel_fit.py')['wheels']; self.assertIn('rest', rules(rep)); self.assertTrue(any('arch_liner' in i for i in rep['issues']))

  def test_floating(self):
    c = Car(); c.move('wheel_rear_left', Matrix.Translation((0, 0, 0.03)))
    self.assertIn('ground', rules(c.run('wheel_fit.py')['wheels']))

  def test_off_ground_allowed_by_spec(self):   # a spare carried on the back
    c = Car(); c.move('wheel_rear_left', Matrix.Translation((0, 0, 0.03))); c.F['wheels_off_ground'] = ['wheel_rear_left']
    self.assertNotIn('ground', rules(c.run('wheel_fit.py')['wheels']))

  def test_toe(self):
    c = Car(); p = Vector((0.7, 0.75, 0.3)); c.move('wheel_front_left', Matrix.Translation(p) @ Matrix.Rotation(math.radians(5), 4, 'Z') @ Matrix.Translation(-p))
    self.assertIn('true', rules(c.run('wheel_fit.py')['wheels']))

  def test_axle_line(self):   # one rear wheel set 5 cm forward of its partner
    c = Car(); c.move('wheel_rear_right', Matrix.Translation((0.05, 0, 0)))
    rep = c.run('wheel_fit.py')['wheels']; self.assertTrue(any('not on one axle line' in i for i in rep['issues']), rep['issues'])

  def test_steer_range(self):
    self.assertIn('range', rules(Car().run('wheel_fit.py', steer=4.0)['wheels']))

  def test_bump_range(self):
    self.assertIn('range', rules(Car().run('wheel_fit.py', bump=0.005)['wheels']))


class Seats(unittest.TestCase):

  def test_open_seat_passes(self):
    rep = Car().run('seats.py')['seats']; self.assertEqual(rep['faults'], [], rep['issues'])

  def test_low_roof(self):
    c = Car(); c.parts.append(box('roof', (-1.0, -0.6, 1.3), (1.0, 0.6, 1.34)))
    rep = c.run('seats.py')['seats']; self.assertIn('head', rules(rep)); self.assertTrue(any('roof' in i for i in rep['issues']))

  def test_roof_high_enough(self):
    c = Car(); c.parts.append(box('roof', (-1.0, -0.6, 1.6), (1.0, 0.6, 1.64)))   # 0.95 m over the cushion (limit 0.9 m since 12 Dec)
    self.assertEqual(c.run('seats.py')['seats']['faults'], [])

  def test_cramped_roof(self):   # 0.85 m passed the first 0.78 m limit; real cars give 0.9-1.0
    c = Car(); c.parts.append(box('roof', (-1.0, -0.6, 1.5), (1.0, 0.6, 1.54)))
    self.assertIn('head', rules(c.run('seats.py')['seats']))

  def test_point_inside_cushion(self):
    c = Car(); c.use[0] = ('drive', 0.0, 0.0, 0.59)   # 6 cm down into the seat
    self.assertIn('inside', rules(c.run('seats.py')['seats']))

  def test_point_pressed_into_cushion_is_fine(self):   # 1 cm into the top: a body on a cushion
    c = Car(); c.use[0] = ('drive', 0.0, 0.0, 0.64)
    rep = c.run('seats.py')['seats']; self.assertEqual(rep['faults'], [], rep['issues']); self.assertAlmostEqual(rep['seats'][0]['seat_z'], 0.65, 2)

  def test_nothing_to_sit_on(self):
    c = Car(); c.use[0] = ('drive', 0.0, 0.0, 1.6)
    self.assertIn('seat', rules(c.run('seats.py')['seats']))

  def test_not_a_seat_kind(self):   # a door or load point is not judged as a seat
    c = Car(); c.use[0] = ('door', 0.0, 0.0, 0.59)
    with self.assertRaises(FileNotFoundError): c.run('seats.py')   # no seat points: seats.py writes nothing


# ---------------------------------------------------------------- real vehicles
# fault -> (what must be in one of its issues); every fault's vehicle also runs as built ('none') and must pass
EXPECT = {
  'wheel_sunk_inboard': 'wheel_rear_left sunk into', 'cart_wheel_on_bed': 'wheel_left sunk into', 'bicycle_wheel_into_frame': 'wheel_rear sunk into',
  'wheel_floating': 'wheel_front_right floats', 'jet_main_wheel_floating': 'main_wheel_left floats',
  'wheel_toe_out': 'out of parallel', 'cart_wheel_wobble': 'out of parallel', 'biplane_wheel_toe': 'out of parallel',
  'axle_bent_forward': 'not on one axle line', 'steer_blocked': 'wheel_front_left hits brake_hose_bracket',
  'steer_range_tiny': 'swept only 4.0 deg', 'bump_blocked': 'wheel_rear_right hits bump_stop',
  'door_hinge_inboard': 'door_front_left hits body', 'door_hinge_wrong_edge': 'door_rear_right hits body',
  'tailgate_swings_in': 'tailgate hits body', 'bonnet_halves_same_way': 'bonnet_left hits', 'airstair_folds_up_wrong': 'cabin_door hits',
  'door_proud': 'door_front_right hits nothing to shut against', 'bonnet_lifted': 'bonnet hits nothing to shut against',
  'tailgate_too_big': 'tailgate hits body (shut', 'door_too_small': 'door_rear_left hits nothing to shut against',
  'seat_into_roof': 'drive seat has', 'seat_point_in_bench': 'sit seat point is inside', 'shelf_over_seat': 'to parcel_shelf overhead',
  'glider_seat_point_under_floor': 'sit seat has',
  'drop_side_hinged_on_deck': 'drop_side_left hits', 'drop_side_swings_in': 'drop_side_right hits', 'tailgate_off_its_posts': 'tailgate hits nothing to shut against',
  'coach_lock_blocked': 'wheel_front_left hits brake_hose_bracket', 'coach_door_swings_in': 'door_left hits', 'coach_boot_lid_lifted': 'rear_boot hits nothing to shut against',
  'smokebox_door_swings_in': 'smokebox_door hits', 'fire_door_off_its_frame': 'fire_door hits nothing to shut against', 'cab_gate_swings_in': 'cab_gate_left hits',
  'pannier_lid_swings_in': 'pannier_lid_left hits', 'pannier_lid_lifted': 'pannier_lid_right hits nothing to shut against',
  'van_door_off_its_stop': 'door_left hits nothing to shut against', 'van_door_off_its_rail': 'door_right hits track line', 'van_brake_block_on_tyre': 'wheel_front_left sunk into',
  'carriage_door_swings_in': 'door_2_left hits', 'carriage_door_proud': 'door_1_right hits nothing to shut against', 'carriage_seat_point_in_bench': 'passenger seat point is inside',
  'tipper_hinge_forward': 'tipper_body hits Cube', 'tipper_body_lifted': 'tipper_body hits nothing to shut against',
  'roller_front_roll_floating': 'wheel_front floats', 'roller_fork_blocked': 'wheel_front hits brake_hose_bracket', 'roller_rear_roll_inboard': 'wheel_rear_left sunk into',
  'lifeboat_door_swings_in': 'aft_door hits', 'lifeboat_hatch_lifted': 'fore_hatch hits nothing to shut against',
  'heli_main_rotor_low': 'main_rotor hits', 'heli_tail_rotor_into_fin': 'tail_rotor hits', 'heli_pilot_door_swings_in': 'pilot_door_left hits',
  'balloon_valve_opens_up': 'valve hits', 'balloon_valve_jammed_in_seat': 'valve hits',
  'speedboat_prop_into_leg': 'propeller hits', 'speedboat_engine_hatch_lifted': 'engine_hatch hits nothing to shut against', 'speedboat_locker_swings_in': 'fore_hatch hits',
  'propplane_door_swings_in': 'cabin_door_left hits', 'propplane_prop_in_cowl': 'propeller hits',
  'sub_hatch_swings_in': 'hatch hits', 'sub_thruster_off_centre': 'stern_thruster_port hits',
  'airliner_door_swings_in': 'door_fwd hits', 'airliner_door_unplugged': 'door_aft hits', 'airliner_fan_off_centre': 'fan_port hits', 'airliner_cargo_door_swings_in': 'cargo_door hits', 'cruise_lifeboat_swings_in': 'lifeboat_port_aft hits', 'cruise_davit_into_house': 'lifeboat_starboard_fwd hits', 'tug_door_swings_in': 'wheelhouse_door hits', 'tug_hook_into_beam': 'towing_hook hits',
}


def plant_vehicles():
  s = open(os.path.join(HERE, 'plant.py')).read()
  return dict(re.findall(r"^  '([a-z0-9_]+)': \('([a-z0-9_]+)'", s, re.M))


@unittest.skipUnless(os.environ.get('VEHICLE_FAULTS'), 'real-vehicle planted faults take minutes: VEHICLE_FAULTS=1 to run them')
class RealVehicles(unittest.TestCase):

  @classmethod
  def setUpClass(cls):
    cls.out = tempfile.mkdtemp(prefix='vehicle_faults_'); blk = os.path.join(cls.out, 'blk'); os.makedirs(blk)
    subprocess.run([sys.executable, os.path.join(INVENT, 'brief.py'), os.path.join(VEH, 'specs'), os.path.join(cls.out, 'items.json')], check=True, capture_output=True)
    for it in json.load(open(os.path.join(cls.out, 'items.json')))['props']: json.dump(it, open(os.path.join(blk, it['id'] + '.json'), 'w'))
    fv = plant_vehicles(); runs = [(f, v) for f, v in fv.items()] + [('none:' + v, v) for v in sorted(set(fv.values()) | {'era2_plankboat'})]
    only = os.environ.get('VEHICLE_FAULT_ONLY')
    if only: runs = [r for r in runs if r[0] in only.split(',')]

    def one(r):
      name, veh = r; o = os.path.join(cls.out, name.replace(':', '_') + '.glb')
      env = dict(os.environ, CRAFT_PLANT=os.path.join(HERE, 'plant.py'), PLANT_FAULT=name.split(':')[0])
      p = subprocess.run([sys.executable, os.path.join(INVENT, 'craft.py'), '--', os.path.join(blk, veh + '.json'), os.path.join(SRC, 'public', 'tex', 'pbr'), o, '1', '64'], env=env, capture_output=True, text=True)
      try: rep = json.load(open(o[:-4] + '.motion.json'))
      except (OSError, ValueError): rep = {'verdict': 'NO REPORT', 'issues': [p.stdout[-800:] + p.stderr[-800:]]}
      return name, rep
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get('VEHICLE_FAULT_JOBS', '4'))) as ex: cls.reps = dict(ex.map(one, runs))

  def test_every_vehicle_as_built_passes(self):
    for name, rep in self.reps.items():
      if name.startswith('none:'):
        with self.subTest(name): self.assertEqual(rep['verdict'], 'PASS', rep.get('issues'))

  def test_every_fault_fails_for_its_reason(self):
    for name, rep in self.reps.items():
      if name.startswith('none:'): continue
      with self.subTest(name):
        self.assertEqual(rep['verdict'], 'FAIL', 'planted %s passed every check' % name)
        self.assertTrue(any(EXPECT[name] in i for i in rep['issues']), 'no issue says "%s": %s' % (EXPECT[name], rep['issues'][:6]))

  def test_every_fault_has_an_expectation(self):
    self.assertEqual(set(plant_vehicles()) - {'none'}, set(EXPECT))


if __name__ == '__main__':
  unittest.main()
