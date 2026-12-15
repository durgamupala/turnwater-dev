"""Planted-fault tests for Highward's two rules: real physics (highward/physics.py inside vehicles/fit_vehicle.py, plus
hw_rules.py) and the lift mineral (vacuum-cell lift = ISA air density x cell volume, nothing else; cross_check.py ties
the lift hull to the cabin it carries and the dock to the cabin it boards).

  python3 -m unittest discover -s tools/pipes/highward/tests -p 'test_*.py' -v

Part 1 needs no Blender (hw_rules.py, cross_check.py; a few seconds).
Part 2 runs the real fit gate on every built Highward item (9 specs) and then on planted faults: a number in a copy of
the spec, or the built mesh changed by plant_fault.py (a rail cut down, a box in a doorway, glass swapped for steel).
Every clean item must PASS and every fault must go red with its own message. It needs built items:
  HW_BUILDS=DIR   one folder per item id holding <id>_lod_bl.glb and raw_5.use.json (tests/build_items.sh DIR makes
                  them on CPU: craft at a 128 px bake -> lod -> fit, about 2-6 min an item, 4 in parallel)
  BLENDER_CMD     blender, or minds/bpy_blender.sh with BPY_PYTHON=<python with bpy 4.5> (the default)
Without HW_BUILDS, part 2 is skipped.
"""
import copy, json, os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(HERE); PIPES = os.path.dirname(HW)
sys.path.insert(0, HW)
import hw_rules  # noqa: E402
import cross_check  # noqa: E402

SPECS = os.path.join(HW, 'specs')
IDS = sorted(f[:-5] for f in os.listdir(SPECS) if f.endswith('.json'))
def spec(id_):
  with open(os.path.join(SPECS, id_ + '.json')) as f_: return json.load(f_)

def patched(sp, patch):
  """copy of a spec with dotted keys set ('fit.girder_h': 0.9, 'engine.lift.altitude_m': 0)"""
  s = copy.deepcopy(sp)
  for k, v in patch.items():
    d = s; ks = k.split('.')
    for x in ks[:-1]: d = d.setdefault(x, {})
    if callable(v): d[ks[-1]] = v(d.get(ks[-1]))
    else: d[ks[-1]] = v
  return s


# ------------------------------------------------------------------ part 1: no Blender
class ISA(unittest.TestCase):
  def test_density_table(self):
    # ICAO standard atmosphere densities (kg/m3); Highward's lift and every flying check rest on these
    for h, rho in ((0, 1.2250), (1000, 1.1117), (2000, 1.0066), (3000, 0.9093), (5000, 0.7364)):
      self.assertAlmostEqual(hw_rules.isa_rho(h), rho, delta=0.002, msg='ISA at %d m' % h)

  def test_lift_is_density_times_cells(self):
    self.assertAlmostEqual(hw_rules.vacuum_lift_kg(1.0066, 1000.0, 0.9), 905.94, places=2)


class SpecRules(unittest.TestCase):
  def test_every_clean_spec_passes(self):
    for id_ in IDS:
      s = spec(id_)
      with self.subTest(id_): self.assertEqual(hw_rules.spec_issues(s['fit'], s['engine']), [])

  def test_coefficient_outside_real_limits_fails(self):
    # keel_r_share: the limit was widened to 2.5 decks on 13 Dec (cell roof drawn; districts use 2.0), so 1.2 is now
    # a real keel and the planted fault must lie past 2.5
    bad = {'cell_share': 0.99, 'keel_r_share': 3.0, 'figure_of_merit': 0.95, 'duct_gain': 1.8, 'wh_per_kg': 900,
           'cl_max': 2.4, 'oswald': 1.3, 'cd0': 0.01, 'gsm': 20, 'crowd_kpa': 2.5, 'rope_k': 1.6, 'sag': 0.4}
    self.assertEqual(set(bad), set(hw_rules.REAL_LIMITS), 'every limit has a planted fault')
    for k, v in bad.items():
      with self.subTest(k):
        iss = hw_rules.limit_issues({k: v}); self.assertEqual(len(iss), 1); self.assertIn(k, iss[0])
    self.assertEqual(hw_rules.limit_issues({'cell_share': 0.0}), ['cell_share 0.0 outside real limits (0.0-0.95): vacuum cells fill at most 95 % of an envelope: frames, walkways and fan ducts take the rest'])

  def test_flying_things_are_judged_at_highward(self):
    for id_, patch in (('hw_lift_hull', {'engine.lift.altitude_m': 500}), ('hw_skytram_cabin', {'engine.lift.altitude_m': 0}),
                       ('hw_sky_plaza', {'fit.altitude_m': 1000}), ('hw_sky_skiff', {'fit.altitude_m': 0}), ('hw_escape_glider', {'fit.altitude_m': 0})):
      s = patched(spec(id_), patch)
      with self.subTest(id_): self.assertIn('below Highward', ' '.join(hw_rules.spec_issues(s['fit'], s['engine'])))
    # a mast or a bridge may be judged in denser air (more wind load): not a flying check
    s = spec('hw_mooring_mast'); self.assertEqual(s['fit']['altitude_m'], 0); self.assertEqual(hw_rules.altitude_issues(s['fit'], s['engine']), [])

  def test_battery_counted_must_be_weighed(self):
    s = patched(spec('hw_sky_skiff'), {'fit.battery_kg': 300})
    self.assertIn('battery 300 kg counted', ' '.join(hw_rules.spec_issues(s['fit'], s['engine'])))


def _cross_fits():
  """the three items cross_check joins, as their fit.json would read (numbers from a CPU build, 12 Dec review)"""
  t = {'fit': {'bbox_spec': [9.6, 3.0, 6.2]}, 'function': {'gross_kg': 9592.2, 'gross_lift_kg': 11000.0, 'hull_volume_needed_m3': 12022.0, 'floor_z_m': 0.573, 'board_half_w_m': 1.54},
       'features': [{'name': n, 'pos_m': [4.8 + x, 0, 1]} for n, x in (('door_port_fwd', 0.44), ('door_port_aft', -0.44), ('door_starboard_fwd', 0.44), ('door_starboard_aft', -0.44))]}
  h = {'function': {'hull_volume_m3': 18865.0, 'cell_share': 0.92, 'lift_kg': 17468, 'hull_kg': 5100}}
  d = {'function': {'edge_y_m': -2.0, 'platform_top_z_m': 0.57}}
  return {cross_check.TRAM: t, cross_check.HULL: h, cross_check.DOCK: d}


class CrossRules(unittest.TestCase):
  def test_clean_pair_passes(self):
    self.assertEqual(cross_check.check(_cross_fits())[0], [])

  def test_hull_sized_for_a_lighter_cabin_fails(self):
    f = _cross_fits(); f[cross_check.TRAM]['function']['gross_lift_kg'] = 12000.0
    self.assertIn('lift hull carries', ' '.join(cross_check.check(f)[0]))

  def test_hull_with_too_few_cells_fails(self):
    f = _cross_fits(); f[cross_check.HULL]['function']['hull_volume_m3'] = 12000.0
    self.assertIn('vacuum cells', ' '.join(cross_check.check(f)[0]))

  def test_pair_at_different_heights_fails(self):
    sp = {cross_check.HULL: patched(spec(cross_check.HULL), {'engine.lift.altitude_m': 2500})}
    self.assertIn('judged at', ' '.join(cross_check.check(_cross_fits(), sp)[0]))

  def test_dock_not_level_with_cabin_fails(self):
    f = _cross_fits(); f[cross_check.TRAM]['function']['floor_z_m'] = 1.0
    self.assertIn('not level boarding', ' '.join(cross_check.check(f)[0]))

  def test_screen_doors_facing_no_cabin_door_fail(self):
    sp = {cross_check.DOCK: patched(spec(cross_check.DOCK), {'fit.doors_x': [-2.6, 2.6]})}
    self.assertIn('faces no cabin door', ' '.join(cross_check.check(_cross_fits(), sp)[0]))


# ------------------------------------------------------------------ part 2: the fit gate on built items
BUILDS = os.environ.get('HW_BUILDS')
BL = os.environ.get('BLENDER_CMD') or os.path.join(PIPES, 'minds', 'bpy_blender.sh')
FIT = os.path.join(PIPES, 'vehicles', 'fit_vehicle.py'); PLANT = os.path.join(HERE, 'plant_fault.py')
TMP = {}

# (name, item, spec patch, geometry ops, words that must appear in the fit issues). Positions: fit frame (x, y from
# the centre, z from the lowest point). Numbers are read off the clean builds' fit.json (function block).
FAULTS = [
  # glass bridge: girders, crowd, rail, width, glass floor
  ('bridge_shallow_girders', 'hw_glass_bridge', {'fit.girder_h': 0.9}, None, ['deflection', 'first vertical frequency']),
  ('bridge_thin_girder_walls', 'hw_glass_bridge', {'fit.girder_t': 0.004}, None, ['girder stress']),
  ('bridge_light_crowd', 'hw_glass_bridge', {'fit.crowd_kpa': 2.5}, None, ['crowd_kpa']),
  ('bridge_rail_cut_down', 'hw_glass_bridge', {}, [{'op': 'drop_faces', 'box': [[-15, 1.0, 2.55], [15, 2.2, 3.5]]}], ['handrail']),
  ('bridge_planter_in_the_way', 'hw_glass_bridge', {}, [{'op': 'add_box', 'c': [0.37, 0.6, 2.2], 's': [1.2, 0.5, 1.2]}], ['clear width']),
  ('bridge_steel_floor', 'hw_glass_bridge', {}, [{'op': 'material', 'from': 'glass', 'to': 0}], ['walking surface is not glass']),
  # lift hull: lift mineral
  ('hull_overloaded', 'hw_lift_hull', {'fit.carries_kg': 20000}, None, ['lift']),
  ('hull_cells_fill_envelope', 'hw_lift_hull', {'fit.cell_share': 0.99}, None, ['cell_share']),
  ('hull_judged_low', 'hw_lift_hull', {'engine.lift.altitude_m': 500}, None, ['below Highward']),
  ('hull_drawn_slimmer', 'hw_lift_hull', {}, [{'op': 'scale', 'box': [[-40, -20, 0], [40, 20, 40]], 'k': [1, 0.8, 0.8], 'about': [0, 0, 16.2]}], ['envelope']),
  # pocket plaza: lift mineral, rim rail, gate
  ('plaza_crowded', 'hw_sky_plaza', {'fit.crowd_people': 400}, None, ['lift']),
  ('plaza_shallow_keel', 'hw_sky_plaza', {'fit.keel_d': 40.0}, None, ['lift']),
  ('plaza_cells_fill_keel', 'hw_sky_plaza', {'fit.cell_share': 0.99}, None, ['cell_share']),
  ('plaza_keel_wider_than_deck', 'hw_sky_plaza', {'fit.keel_r_share': 3.0}, None, ['keel_r_share']),   # 13 Dec: up to 2.5 decks wide is allowed (cell roof drawn)
  ('plaza_judged_low', 'hw_sky_plaza', {'fit.altitude_m': 1000}, None, ['below Highward']),
  ('plaza_keel_drawn_slimmer', 'hw_sky_plaza', {}, [{'op': 'scale', 'box': [[-30, -30, 0], [30, 30, 74]], 'k': [0.85, 0.85, 1], 'about': [0, 0, 0]}], ['keel envelope drawn']),
  ('plaza_rim_rail_cut_down', 'hw_sky_plaza', {}, [{'op': 'drop_faces', 'box': [[-13, -13, 76.15], [-10, 13, 77.6]]}], ['rim handrail']),
  # district island: lift for deck + towers (weighed from their built model) + crowd, towers on the deck, edge rail
  ('island_third_tower', 'hw_district_island', {'fit.towers': lambda t: t + [{'id': 'e8_highward_tower', 'x': 0.0, 'y': 0.0, 'w': 24.0, 'd': 8.0}]}, None, ['lift']),
  ('island_shallow_keel', 'hw_district_island', {'fit.keel_d': 800.0}, None, ['lift']),
  ('island_judged_low', 'hw_district_island', {'fit.altitude_m': 1000}, None, ['below Highward']),
  ('island_tower_over_street', 'hw_district_island', {'fit.towers': lambda t: [dict(t[0], y=30.0)] + t[1:]}, None, ['ring street']),
  ('island_unweighed_tower', 'hw_district_island', {'fit.towers': lambda t: [dict(t[0], id='e8_unbuilt_tower')] + t[1:]}, None, ['no weighed result']),
  ('island_tower_on_small_pad', 'hw_district_island', {'fit.towers': lambda t: [dict(t[0], w=8.0, d=6.0)] + t[1:]}, None, ['kN/m2']),
  ('island_rail_cut_down', 'hw_district_island', {}, [{'op': 'drop_faces', 'box': [[-48.5, -48.5, 370.6], [-45, 48.5, 372]]}], ['edge handrail']),
  ('island_heavy_green_roof', 'hw_district_island', {'fit.green_t': 0.4}, None, ['lift']),   # a 40 cm intensive roof is drawn 5x thicker and weighed from the build: the keel can't carry it
  # keel variants (12 Dec): lift is reckoned from the spec's keel shape (hw_rules.keel_r) and must match the keel drawn
  ('lobed_keel_claimed_round', 'hw_district_island_lobed', {'fit.keel_lobe_depth': 0.0}, None, ['envelope drawn']),
  ('tiered_keel_claimed_round', 'hw_district_island_tiered', {'fit.keel_tiers': []}, None, ['envelope drawn']),
  ('tiered_keel_drawn_thin', 'hw_district_island_tiered', {}, [{'op': 'scale', 'box': [[-50, -50, 0], [50, 50, 1480]], 'k': [0.9, 0.9, 1.0], 'about': [0, 0, 0]}], ['envelope drawn']),
  # sky skiff: hover, disk loading, battery
  ('skiff_small_battery', 'hw_sky_skiff', {'fit.battery_kg': 60, 'fit.extra_kg': [{'what': 'battery', 'kg': 60}, {'what': 'four motors + controllers', 'kg': 60}]}, None, ['hover endurance']),
  ('skiff_small_fans', 'hw_sky_skiff', {'fit.duct_r': 0.4}, None, ['disk loading']),
  ('skiff_battery_not_weighed', 'hw_sky_skiff', {'fit.battery_kg': 300}, None, ['battery 300 kg counted']),
  ('skiff_dream_cells', 'hw_sky_skiff', {'fit.wh_per_kg': 900}, None, ['wh_per_kg']),
  ('skiff_dream_rotor', 'hw_sky_skiff', {'fit.figure_of_merit': 0.95}, None, ['figure_of_merit']),
  ('skiff_judged_at_sea_level', 'hw_sky_skiff', {'fit.altitude_m': 0}, None, ['below Highward']),
  # mooring mast: pull, legs, footing, rail, ladder
  ('mast_storm_gust', 'hw_mooring_mast', {'fit.gust_ms': 70.0}, None, ['head sway', 'uplift']),
  ('mast_slender_legs', 'hw_mooring_mast', {'fit.leg_d': 0.08, 'fit.leg_t': 0.004}, None, ['buckling']),
  ('mast_not_anchored', 'hw_mooring_mast', {'fit.anchor': None}, None, ['no anchor']),
  ('mast_weak_bolts', 'hw_mooring_mast', {'fit.anchor.bolt_d_mm': 16, 'fit.anchor.bolts_per_foot': 1}, None, ['anchor bolts hold']),
  ('mast_short_pile', 'hw_mooring_mast', {'fit.anchor.pile_l_m': 1.0}, None, ['pile pull-out']),
  ('mast_dream_soil', 'hw_mooring_mast', {'fit.anchor.pile_qs_kPa': 400}, None, ['pile_qs_kPa']),
  ('mast_head_rail_cut_down', 'hw_mooring_mast', {}, [{'op': 'drop_faces', 'box': [[1.4, -4, 28.75], [4, 4, 31]]}], ['head platform rail']),
  ('mast_ladder_rungs_missing', 'hw_mooring_mast', {}, [{'op': 'drop_faces', 'box': [[-0.5, -1.4, 0.9], [0.5, -0.6, 2.9]]}], ['ladder rungs']),
  # sky dock: platform to cabin, doors, canopy
  ('dock_door_blocked', 'hw_sky_dock', {}, [{'op': 'add_box', 'c': [0.0, -1.65, 1.17], 's': [0.4, 0.3, 1.0]}], ['screen door clear width']),
  ('dock_low_canopy', 'hw_sky_dock', {}, [{'op': 'add_box', 'c': [0, 0.3, 2.7], 's': [2.0, 1.0, 0.05]}], ['canopy headroom']),
  # sky-tram cabin: payload, height, doors
  ('tram_payload_short', 'hw_skytram_cabin', {'fit.payload_kg': 3000.0}, None, ['payload']),
  ('tram_overcrowded', 'hw_skytram_cabin', {'fit.standing': 80}, None, ['payload']),
  ('tram_judged_low', 'hw_skytram_cabin', {'engine.lift.altitude_m': 0}, None, ['below Highward']),
  # escape glider: stall, glide, carry, coefficients
  ('glider_sail_misstated', 'hw_escape_glider', {'fit.sail_m2': 14.0}, None, ['sail_m2 built']),
  ('glider_drawn_narrow', 'hw_escape_glider', {}, [{'op': 'scale', 'box': [[-9, -9, -1], [9, 9, 9]], 'k': [1, 0.5, 1], 'about': [0, 0, 0]}], ['span_m built', 'sail_m2 built', 'glide ratio']),
  ('glider_heavy_pilot', 'hw_escape_glider', {'fit.pilot_kg': 160.0}, None, ['stall speed']),
  ('glider_draggy', 'hw_escape_glider', {'fit.cd0': 0.1}, None, ['glide ratio']),
  ('glider_heavy', 'hw_escape_glider', {'fit.extra_kg': [{'what': 'prone harness + reserve parachute', 'kg': 27.0}]}, None, ['> 35 kg']),
  ('glider_dream_lift', 'hw_escape_glider', {'fit.cl_max': 2.4}, None, ['cl_max']),
  ('glider_dream_span', 'hw_escape_glider', {'fit.oswald': 1.3}, None, ['oswald']),
  ('glider_dream_drag', 'hw_escape_glider', {'fit.cd0': 0.01}, None, ['cd0']),
  # rope tower: the ropes that catch a cabin, the column, the anchorage, the ring rail, the ladder
  ('tower_thin_rope', 'hw_rope_tower', {'fit.rope_d_mm': 20}, None, ['track rope safety']),
  ('tower_dream_rope', 'hw_rope_tower', {'fit.rope_k': 1.6}, None, ['rope_k']),
  ('tower_thin_wall', 'hw_rope_tower', {'fit.leg_t': 0.002}, None, ['D/t']),
  ('tower_weak_legs', 'hw_rope_tower', {'fit.leg_d': 0.06, 'fit.leg_t': 0.005}, None, ['leg']),
  ('tower_column_misstated', 'hw_rope_tower', {'fit.col_d0': 2.0}, None, ['column']),
  ('tower_few_bolts', 'hw_rope_tower', {'fit.anchor.bolts': 2}, None, ['holding-down bolt']),
  ('tower_storm', 'hw_rope_tower', {'fit.gust_ms': 100.0}, None, ['pile pull-out']),   # lattice (13 Dec): stiff enough that a 70 m/s gust sways 48 mm; the piles go first
  ('tower_ring_rail_cut', 'hw_rope_tower', {}, [{'op': 'drop_faces', 'box': [[-2.6, -2.6, 27.3], [2.6, 2.6, 28.2]]}], ['ring rail']),
  ('tower_rungs_missing', 'hw_rope_tower', {}, [{'op': 'drop_faces', 'box': [[-3.6, -0.3, 0.9], [-2.9, 0.3, 3.0]]}], ['ladder rungs']),
  # lift cell: the lift mineral on one cell, and the cradle that keeps a parked spare down
  ('cell_heavy_wall', 'hw_lift_cell', {'fit.shell_kg_m2': 0.4}, None, ['would not float']),
  ('cell_judged_low', 'hw_lift_cell', {'fit.altitude_m': 0}, None, ['below Highward']),
  ('cell_cradle_too_light', 'hw_lift_cell', {'fit.density': 300}, None, ['drift off']),
  ('cell_drawn_slimmer', 'hw_lift_cell', {}, [{'op': 'scale', 'box': [[-2, -2, 0.15], [2, 2, 2.3]], 'k': [0.85, 0.85, 1], 'about': [0, 0, 0]}], ['cell envelope drawn']),
  # paper glider
  ('paper_card_stock', 'hw_paper_glider', {'fit.gsm': 200}, None, ['mass']),
  ('paper_tissue', 'hw_paper_glider', {'fit.gsm': 20}, None, ['gsm']),
  ('paper_tail_heavy', 'hw_paper_glider', {}, [{'op': 'scale', 'box': [[-1, -1, -1], [1, 1, 1]], 'k': [-1, 1, 1], 'about': [0, 0, 0]}], ['balance point']),
  ('paper_folds_not_drawn', 'hw_paper_glider', {}, [{'op': 'drop_islands', 'max_m2': 0.006}], ['folds are not all drawn']),
]


def _fit(id_, sp, glb, out):
  os.makedirs(out, exist_ok=True); p = os.path.join(out, 'item.json')
  with open(p, 'w') as f_: json.dump(sp, f_)
  env = dict(os.environ, USE_JSON=os.path.join(BUILDS, id_, 'raw_5.use.json'))
  r = subprocess.run([BL, '-b', '-P', FIT, '--', glb, p, os.path.join(out, 'fit')], env=env, capture_output=True, text=True, timeout=1800)
  fj = os.path.join(out, 'fit', 'fit.json')
  if not os.path.exists(fj): raise AssertionError('fit gate crashed on %s:\n%s' % (id_, (r.stdout + r.stderr)[-2000:]))
  return json.load(open(fj))


def _glb(id_, ops, out):
  src = os.path.join(BUILDS, id_, id_ + '_lod_bl.glb')
  if not ops: return src
  dst_dir = os.path.join(out, 'model'); os.makedirs(dst_dir, exist_ok=True); dst = os.path.join(dst_dir, id_ + '.glb')
  mv = os.path.join(BUILDS, id_, 'movers.json')
  if os.path.exists(mv): shutil.copy(mv, dst_dir)
  r = subprocess.run([BL, '-b', '-P', PLANT, '--', src, dst, json.dumps(ops)], capture_output=True, text=True, timeout=1800)
  if 'PLANT_DONE' not in r.stdout: raise AssertionError('plant_fault failed:\n%s' % (r.stdout + r.stderr)[-2000:])
  return dst


def _have(id_): return BUILDS and os.path.exists(os.path.join(BUILDS, id_, id_ + '_lod_bl.glb'))


# Items that are red as specced (Wavecairn's call how to fix: see the report). Their faults are planted on a BASE copy
# that passes, so each planted fault is the only thing red.
# (12 Dec review: the plaza keel was widened to 0.76 of the deck, so it lifts 36 t + 60 people with > 5 % spare)
KNOWN_RED = {}
BASE = {}

# (12 Dec review: the pair used to be red as specced; the hull now carries the cabin's 11,000 kg, the dock platform is
# built at the cabin floor and its one screen door pair faces the cabin's one double door each side)
def _cross_base():
  return {i: spec(i) for i in (cross_check.HULL, cross_check.DOCK, cross_check.TRAM, cross_check.TOWER)}

# (name, spec patches by id, fit.json patches by id, words)
CROSS_FAULTS = [
  ('hull_sized_for_a_lighter_cabin', {cross_check.HULL: {'fit.carries_kg': lambda v: v - 1200}}, {}, 'lift hull carries'),
  ('hull_too_few_cells', {}, {cross_check.HULL: {'function.hull_volume_m3': 10000}}, 'vacuum cells'),
  ('hull_at_another_height', {cross_check.HULL: {'engine.lift.altitude_m': 2500}}, {}, 'judged at'),
  ('platform_above_the_floor', {}, {cross_check.DOCK: {'function.platform_top_z_m': lambda v: v + 0.2}}, 'not level boarding'),
  ('cabin_line_off_the_edge', {cross_check.DOCK: {'fit.track_y': lambda v: v - 0.15}}, {}, 'edge gap'),
  ('cabin_line_into_the_edge', {cross_check.DOCK: {'fit.track_y': lambda v: v + 0.06}}, {}, 'strike the edge'),
  ('cabin_wider_than_drawn', {}, {cross_check.TRAM: {'function.board_half_w_m': lambda v: v + 0.06}}, 'strike the edge'),
  ('cabin_door_without_screen_door', {cross_check.DOCK: {'fit.doors_x': [4.0]}}, {}, 'has no screen door'),
  ('ropes_sized_for_a_lighter_cabin', {cross_check.TOWER: {'fit.catch_kg': lambda v: v - 2000}}, {}, 'catch'),
  ('screen_door_off_the_cabin_door', {cross_check.DOCK: {'fit.doors_x': [2.6]}}, {}, 'faces no cabin door'),
]


@unittest.skipUnless(BUILDS, 'HW_BUILDS not set: build the items with tests/build_items.sh DIR')
class FitGate(unittest.TestCase):
  @classmethod
  def setUpClass(cls):
    TMP['root'] = tempfile.mkdtemp(prefix='hw_rules_'); TMP['clean'] = {}
    for id_ in IDS:
      if _have(id_): TMP['clean'][id_] = _fit(id_, spec(id_), _glb(id_, None, None), os.path.join(TMP['root'], 'clean', id_))

  @classmethod
  def tearDownClass(cls):
    if not os.environ.get('HW_KEEP'): shutil.rmtree(TMP['root'], ignore_errors=True)

  def test_every_item_is_built(self):
    self.assertEqual(sorted(TMP['clean']), IDS, 'built items missing in HW_BUILDS')

  def test_cross_rules_on_the_built_items(self):
    self.assertEqual(cross_check.check(TMP['clean'])[0], [])

  def test_cross_base_passes(self):
    self.assertEqual(cross_check.check(TMP['clean'], _cross_base())[0], [])

  def test_cross_faults_go_red(self):
    for name, patch, fit_patch, word in CROSS_FAULTS:
      with self.subTest(name):
        sp = _cross_base(); fits = copy.deepcopy(TMP['clean'])
        for id_, p_ in patch.items(): sp[id_] = patched(sp[id_], p_)
        for id_, p_ in fit_patch.items(): fits[id_] = patched(fits[id_], p_)
        self.assertIn(word, ' '.join(cross_check.check(fits, sp)[0]), name)

  def test_known_red_base_copies_pass(self):
    for id_, base in sorted(BASE.items()):
      if id_ not in TMP['clean']: continue
      with self.subTest(id_):
        fj = _fit(id_, patched(spec(id_), base(TMP['clean'][id_])), _glb(id_, None, None), os.path.join(TMP['root'], 'base', id_))
        self.assertEqual(fj['fit']['issues'], [])


def _clean_test(id_):
  def t(self):
    if id_ not in TMP['clean']: self.skipTest('not built')
    self.assertEqual(TMP['clean'][id_]['fit']['issues'], [], id_)
  t.__doc__ = 'clean build of %s passes the fit gate and its physics' % id_
  return unittest.expectedFailure(t) if id_ in KNOWN_RED else t


def _fault_test(name, id_, patch, ops, words):
  def t(self):
    if id_ not in TMP['clean']: self.skipTest('not built')
    base = BASE[id_](TMP['clean'][id_]) if id_ in BASE else {}
    out = os.path.join(TMP['root'], 'fault', name)
    fj = _fit(id_, patched(spec(id_), dict(base, **patch)), _glb(id_, ops, out), out)
    msg = ' | '.join(fj['fit']['issues'])
    self.assertEqual(fj['fit']['verdict'], 'FIX', '%s passed: %s' % (name, json.dumps(fj['function'])[:600]))
    for w in words: self.assertIn(w, msg, name)
  t.__doc__ = 'planted fault %s on %s goes red (%s)' % (name, id_, ', '.join(words))
  return t


for _id in IDS: setattr(FitGate, 'test_clean_%s' % _id, _clean_test(_id))
for _f in FAULTS: setattr(FitGate, 'test_fault_%s' % _f[0], _fault_test(*_f))


if __name__ == '__main__':
  unittest.main()
