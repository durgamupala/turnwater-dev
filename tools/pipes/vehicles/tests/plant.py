# Planted faults for the vehicle checks: exec'd inside invent/craft.py through CRAFT_PLANT, right after vehicles/forms.py
# has built a real vehicle and BEFORE the motion check (every part still its own object). PLANT_FAULT names one fault
# below; it breaks the built vehicle the way a real mistake would (a wheel pushed into its arch, a door hung on the wrong
# edge, a seat raised into the roof), runs the same checks craft.py runs (motion_check.py -> door_frames.py, wheel_fit.py,
# seats.py) and stops before the bake: the verdict is in OUT[:-4] + '.motion.json'. test_vehicle_faults.py drives it.
# PLANT_FAULT=none plants nothing: the real vehicle as built, which must pass.
import math as _pm
import mathutils as _pmu
from mathutils.bvhtree import BVHTree as _PB

_V = _pmu.Vector


def _mv(name):
  return next(m for m in MOVERS if m['name'] == name)


def _xf(objs, M_):
  for o in objs: o.matrix_world = M_ @ o.matrix_world
  bpy.context.view_layer.update()


def _shift(objs, d):
  _xf(objs, _pmu.Matrix.Translation(_V(d)))


def _box(name, centre, size):
  """a planted part: a plain box (a bracket, a stop, a shelf) added to the build like any other part"""
  bpy.ops.mesh.primitive_cube_add(size=1, location=centre); o = bpy.context.object; o.name = name; o.scale = size
  bpy.ops.object.transform_apply(scale=True); parts.append(o); return o


def _wheel_box(m):
  X = [o.matrix_world @ v.co for o in m['objs'] for v in o.data.vertices]
  lo = _V([min(p[k] for p in X) for k in range(3)]); hi = _V([max(p[k] for p in X) for k in range(3)]); return lo, hi, (lo + hi) / 2


def _about(objs, c, ang_deg, axis):
  c = _V(c); _xf(objs, _pmu.Matrix.Translation(c) @ _pmu.Matrix.Rotation(_pm.radians(ang_deg), 4, _V(axis)) @ _pmu.Matrix.Translation(-c))


def _use(kind):
  return next(i for i, u in enumerate(USE) if u[0] == kind)


def _under(p):
  """the part a seat point sits on: the first one straight below it"""
  best = None
  for o in parts:
    if o.type != 'MESH' or not len(o.data.polygons): continue
    t = _PB.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [q.vertices[:] for q in o.data.polygons])
    h = t.ray_cast(_V(p) + _V((0, 0, 0.02)), _V((0, 0, -1)), 1.0)
    if h[0] is not None and (best is None or h[3] < best[0]): best = (h[3], o)
  return best[1]


def wheel_sunk_inboard(veh, name, dy):   # a wheel pushed inboard on its axle: the tyre sits in the arch liner / frame
  m = _mv(name); lo, hi, c = _wheel_box(m); _shift(m['objs'], (0, -dy if c.y > 0 else dy, 0))


def wheel_shift(veh, name, d):   # a wheel moved bodily (lifted off the ground, or forward on a bent axle)
  _shift(_mv(name)['objs'], d)


def wheel_turn(veh, name, deg, axis):   # a wheel set out of true: toe (about z) or camber (about x) through its centre
  m = _mv(name); lo, hi, c = _wheel_box(m); _about(m['objs'], c, deg, axis)


def steer_bracket(veh, name):   # a bracket 3 cm inboard of the tyre's front shoulder: clear straight ahead, in the way on lock
  m = _mv(name); lo, hi, c = _wheel_box(m); s = 1 if c.y > 0 else -1; yi = lo.y if s > 0 else hi.y; R = (hi.z - lo.z) / 2
  _box('brake_hose_bracket', (c.x + 0.6 * R, yi - s * 0.06, c.z), (0.05, 0.06, 0.12))


def bump_stop(veh, name, clear):   # a bump stop over the tyre, CLEAR m above it: the wheel can't ride its full bump
  m = _mv(name); lo, hi, c = _wheel_box(m)
  _box('bump_stop', (c.x, c.y, hi.z + clear + 0.02), (0.12, (hi.y - lo.y) * 0.6, 0.04))


def spec(veh, key, val):   # a wrong value in the spec (read by the checks from F)
  F[key] = val


def door_pivot(veh, name, d):   # a hinge line moved off where the door was built for it
  m = _mv(name); m['pivot'] = list(_V(m['pivot']) + _V(d))


def door_hinge_far_edge(veh, name):   # hung on the wrong edge: the hinge line moved to the door's other upright edge
  m = _mv(name); xs = [(o.matrix_world @ v.co).x for o in m['objs'] for v in o.data.vertices]; p = _V(m['pivot'])
  m['pivot'] = [min(xs) if abs(p.x - max(xs)) < abs(p.x - min(xs)) else max(xs), p.y, p.z]


def door_flip(veh, name):   # the swing's sign flipped: it opens into the vehicle
  m = _mv(name); m['open_deg'] = -m['open_deg']


def door_no_plug(veh, name):   # a plug door hung as a plain swing door: no push out of its frame before it turns
  m = _mv(name); m['plug'] = None


def door_proud(veh, name, d):   # a panel sitting proud of (or sunk into) its opening, hinge moved with it
  m = _mv(name); _shift(m['objs'], d); m['pivot'] = list(_V(m['pivot']) + _V(d))


def door_scale(veh, name, k):   # a panel cut too big (overlaps its frame) or too small (gaps all round)
  m = _mv(name); X = [o.matrix_world @ v.co for o in m['objs'] for v in o.data.vertices]
  c = sum(X, _V()) / len(X); _xf(m['objs'], _pmu.Matrix.Translation(c) @ _pmu.Matrix.Scale(k, 4) @ _pmu.Matrix.Translation(-c))


def seat_raised(veh, kind, dz):   # a seat set too high: cushion and seat point raised into the roof
  i = _use(kind); u = USE[i]; o = _under(u[1:4]); _shift([o], (0, 0, dz)); USE[i] = (u[0], u[1], u[2], u[3] + dz)


def seat_point(veh, kind, d):   # the seat point written in the wrong place (a person would be put there)
  i = _use(kind); u = USE[i]; USE[i] = (u[0], u[1] + d[0], u[2] + d[1], u[3] + d[2])


def seat_shelf(veh, kind, above):   # a shelf fitted ABOVE m over a seat: no room for the head
  u = USE[_use(kind)]; _box('parcel_shelf', (u[1], u[2], u[3] + above), (0.5, 0.5, 0.03))


FAULTS = {   # name: (vehicle, how, args, the check and reason that must report it)
  'none': None,
  'wheel_sunk_inboard': ('era7_hatchback', wheel_sunk_inboard, ('wheel_rear_left', 0.12)),
  'cart_wheel_on_bed': ('era2_cart', wheel_sunk_inboard, ('wheel_left', 0.10)),
  'bicycle_wheel_into_frame': ('era5_bicycle', wheel_shift, ('wheel_rear', (0.12, 0, 0))),
  'wheel_floating': ('era7_hatchback', wheel_shift, ('wheel_front_right', (0, 0, 0.03))),
  'jet_main_wheel_floating': ('era7_lightjet', wheel_shift, ('main_wheel_left', (0, 0, 0.04))),
  'wheel_toe_out': ('era7_hatchback', wheel_turn, ('wheel_front_left', 6.0, (0, 0, 1))),
  'cart_wheel_wobble': ('era2_cart', wheel_turn, ('wheel_right', 7.0, (1, 0, 0))),
  'biplane_wheel_toe': ('era6_biplane', wheel_turn, ('wheel_left', 5.0, (0, 0, 1))),
  'axle_bent_forward': ('era7_hatchback', wheel_shift, ('wheel_rear_right', (0.06, 0, 0))),
  'steer_blocked': ('era7_hatchback', steer_bracket, ('wheel_front_left',)),
  'steer_range_tiny': ('era7_hatchback', spec, ('steer_deg', 4.0)),
  'bump_blocked': ('era7_hatchback', bump_stop, ('wheel_rear_right', 0.03)),
  'door_hinge_inboard': ('era7_hatchback', door_pivot, ('door_front_left', (0, -0.05, 0))),
  'door_hinge_wrong_edge': ('era7_hatchback', door_hinge_far_edge, ('door_rear_right',)),
  'tailgate_swings_in': ('era7_hatchback', door_flip, ('tailgate',)),
  'bonnet_halves_same_way': ('era5_motorcar', door_flip, ('bonnet_left',)),
  'airstair_folds_up_wrong': ('era7_lightjet', door_flip, ('cabin_door',)),
  'door_proud': ('era7_hatchback', door_proud, ('door_front_right', (0, -0.02, 0))),
  'bonnet_lifted': ('era7_hatchback', door_proud, ('bonnet', (0, 0, 0.04))),
  'tailgate_too_big': ('era7_hatchback', door_scale, ('tailgate', 1.04)),
  'door_too_small': ('era7_hatchback', door_scale, ('door_rear_left', 0.97)),
  'seat_into_roof': ('era7_hatchback', seat_raised, ('drive', 0.2)),
  'seat_point_in_bench': ('era7_hatchback', seat_point, ('sit', (0, 0, -0.12))),
  'shelf_over_seat': ('era7_lightjet', seat_shelf, ('sit', 0.5)),
  'glider_seat_point_under_floor': ('era5_glider', seat_point, ('sit', (0, 0, -0.08))),
  'drop_side_hinged_on_deck': ('era5_truck', door_pivot, ('drop_side_left', (0, -0.012, 0.03))),   # hinge on the deck corner: the straps swing into the board ends
  'drop_side_swings_in': ('era5_truck', door_flip, ('drop_side_right',)),
  'tailgate_off_its_posts': ('era5_truck', door_proud, ('tailgate', (-0.02, 0, 0))),
  'coach_lock_blocked': ('era4_coach', steer_bracket, ('wheel_front_left',)),   # a bracket in the turntable's sweep
  'coach_door_swings_in': ('era4_coach', door_flip, ('door_left',)),
  'coach_boot_lid_lifted': ('era4_coach', door_proud, ('rear_boot', (0, 0, 0.04))),
  'smokebox_door_swings_in': ('era4_locomotive', door_flip, ('smokebox_door',)),
  'fire_door_off_its_frame': ('era4_locomotive', door_proud, ('fire_door', (-0.03, 0, 0))),
  'cab_gate_swings_in': ('era4_locomotive', door_flip, ('cab_gate_left',)),
  'pannier_lid_swings_in': ('era2_packsaddle', door_flip, ('pannier_lid_left',)),
  'pannier_lid_lifted': ('era2_packsaddle', door_proud, ('pannier_lid_right', (0, 0, 0.04))),
  'van_door_off_its_stop': ('era4_goodsvan', door_proud, ('door_left', (0.04, 0, 0))),
  'van_door_off_its_rail': ('era4_goodsvan', door_pivot, ('door_right', (0, 0, 0.12))),
  'van_brake_block_on_tyre': ('era4_goodsvan', wheel_shift, ('wheel_front_left', (-0.01, 0, 0))),
  'carriage_door_swings_in': ('era4_carriage', door_flip, ('door_2_left',)),
  'carriage_door_proud': ('era4_carriage', door_proud, ('door_1_right', (0, -0.02, 0))),
  'carriage_seat_point_in_bench': ('era4_carriage', seat_point, ('passenger', (0, 0, -0.12))),
  'tipper_hinge_forward': ('era5_tipper', door_pivot, ('tipper_body', (0.4, 0, 0))),
  'tipper_body_lifted': ('era5_tipper', door_proud, ('tipper_body', (0, 0, 0.04))),
  'roller_front_roll_floating': ('era5_roller', wheel_shift, ('wheel_front', (0, 0, 0.03))),
  'roller_fork_blocked': ('era5_roller', steer_bracket, ('wheel_front',)),
  'roller_rear_roll_inboard': ('era5_roller', wheel_sunk_inboard, ('wheel_rear_left', 0.12)),
  'lifeboat_door_swings_in': ('era7_lifeboat', door_flip, ('aft_door',)),
  'lifeboat_hatch_lifted': ('era7_lifeboat', door_proud, ('fore_hatch', (0, 0, 0.02))),
  'heli_main_rotor_low': ('era7_helicopter', door_proud, ('main_rotor', (0, 0, -0.3))),
  'heli_tail_rotor_into_fin': ('era7_helicopter', door_proud, ('tail_rotor', (0, -0.3, 0))),
  'heli_pilot_door_swings_in': ('era7_helicopter', door_flip, ('pilot_door_left',)),
  'balloon_valve_opens_up': ('era4_balloon', door_flip, ('valve',)),
  'balloon_valve_jammed_in_seat': ('era4_balloon', door_proud, ('valve', (0, 0, 0.01))),
  'speedboat_prop_into_leg': ('era7_speedboat', door_proud, ('propeller', (0.07, 0, 0))),
  'speedboat_engine_hatch_lifted': ('era7_speedboat', door_proud, ('engine_hatch', (0, 0, 0.02))),
  'speedboat_locker_swings_in': ('era7_speedboat', door_flip, ('fore_hatch',)),
  'propplane_door_swings_in': ('era7_propplane', door_flip, ('cabin_door_left',)),
  'propplane_prop_in_cowl': ('era7_propplane', door_proud, ('propeller', (-0.17, 0, 0))),
  'sub_hatch_swings_in': ('era7_submersible', door_flip, ('hatch',)),
  'sub_thruster_off_centre': ('era7_submersible', door_proud, ('stern_thruster_port', (0, 0.06, 0))),
  'airliner_door_swings_in': ('era7_airliner', door_flip, ('door_fwd',)),
  'airliner_door_unplugged': ('era7_airliner', door_no_plug, ('door_aft',)),
  'airliner_fan_off_centre': ('era7_airliner', door_proud, ('fan_port', (0, 0.05, 0))),
  'airliner_cargo_door_swings_in': ('era7_airliner', door_flip, ('cargo_door',)),
  'cruise_lifeboat_swings_in': ('era7_cruiseship', door_flip, ('lifeboat_port_aft',)),
  'cruise_davit_into_house': ('era7_cruiseship', door_proud, ('lifeboat_starboard_fwd', (0, -0.1, 0))),
  'tug_door_swings_in': ('era6_steamer', door_flip, ('wheelhouse_door',)),
  'tug_hook_into_beam': ('era6_steamer', door_proud, ('towing_hook', (0.1, 0, 0))),
}

_PF = os.environ.get('PLANT_FAULT', 'none')
if FAULTS.get(_PF):
  _veh, _how, _args = FAULTS[_PF]
  assert it['id'] == _veh, 'fault %s is planted in %s, not %s' % (_PF, _veh, it['id'])
  _how(_veh, *_args); print('PLANTED', _PF)
bpy.context.view_layer.update()
exec(open(os.path.join(os.path.dirname(VEH), 'motion_check.py')).read())
print('PLANT_DONE', _PF)
sys.exit(0)
