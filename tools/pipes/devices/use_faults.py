# Planted-fault tests for the devices use_check gate (CPU only).
# Each case takes one real item, plants ONE realistic design fault in its own copy, and expects the gate to fail it
# with a plain reason that names the fault (the needle). Every real item, and an untouched round-trip copy of each
# base item, must still pass. A case that the gate gets wrong makes the run exit 1.
#   python3 use_faults.py SRC_DIR WORK_DIR [--gate path/to/use_check.py] [case ...]
#     SRC_DIR holds the built items (ID_bl.glb, as smoke.sh makes them); BL=/path/to/python-with-bpy or blender
#   (inside Blender) use_faults.py -- plant SRC_DIR WORK_DIR case ...   writes WORK_DIR/<case>.glb
import os, sys, json, math, subprocess

# name, base item, what is planted (plain words), needle the gate's reason must contain
CASES = [
  ('grip_thick',        'claw_hammer',       'hammer handle swollen to 62 mm across',                         'grip too thick'),
  ('grip_thick_meta',   'claw_hammer',       'same fat handle, with the recipe declaring grip_max_mm 120',  'grip too thick'),
  ('grip_thin',         'screwdriver',       'screwdriver handle shrunk to 13 mm',                          'grip too thin'),
  ('lever_out_of_reach','fire_extinguisher', 'squeeze lever moved down the cylinder, 270 mm from the hand', 'out of reach'),
  ('hatchet_bit_to_hand','iron_hatchet',     'head hung so the bit faces down the haft at the hand',        'faces the hand'),
  ('knife_edge_to_hand','bronze_knife',      'blade set across the grip, edge turned toward the fingers',   'faces the hand'),
  ('knife_blunt',       'bronze_knife',      'edge ground flat, 4 mm thick',                                'edge not sharp'),
  ('hammer_face_turned','claw_hammer',       'head set crooked on the handle, face turned 45 deg',          'striking face turned'),
  ('phone_port_blocked','smartphone',        'a lug moulded right in front of the USB-C port',              'no clearance'),
  ('laptop_port_blocked','laptop',           'a foot block standing in front of the charge port',           'no clearance'),
  ('torch_bung',        'flashlight',        'a fixed rubber bung moulded over the charge port',            'no clearance'),
  ('torch_flap_glued',  'flashlight',        'port flap glued shut, no hinge',                              'not a hinged part'),
  ('camera_zoom_fused', 'camera',            'zoom ring moulded into the fixed barrel',                     'not a separate turning part'),
  ('camera_shutter_sunk','camera',           'shutter button set 1.5 mm down into the top plate',           'jams when pressed'),
  ('bow_overdrawn',     'hunting_bow',       'draw set to 0.8 m with the same 0.78 m arrows',               'shorter than'),
  ('tape_lock_jammed',  'tape_measure',      'lock button sunk 2 mm into the case top',                     'jams while sliding'),
  ('phone_port_sunk',   'smartphone',        'USB-C socket sunk 6 mm inside the frame, no opening',         'no clearance'),
  ('camera_wrong_cable','camera',            'the boxed charger fits USB-A, the camera has USB-C',          'no cable or charger'),
  ('compass_lid_low',   'pocket_compass',    'lid hinge set 3 mm down and in, into the case',               'hits the body while opening'),
  ('laptop_lid_sliver', 'laptop',            'lid hinge stops 10 deg open',                                 'opens only'),
  ('pliers_jam',        'pliers',            'jaw swings the wrong way, into the other handle',             'jams'),
  ('pliers_frozen',     'pliers',            'pivot with no travel (riveted solid)',                        'cannot turn'),
  ('radio_knob_sunk',   'valve_radio',       'tuning knob pushed 2 mm into the cabinet',                    'jams'),
  ('phone_stop_in_dial','desk_telephone',    'finger stop set down into the finger wheel',                  'jams'),
  ('tape_mouth_blocked','tape_measure',      'a bumper moulded across the tape mouth',                      'jams while sliding out'),
  ('tape_no_travel',    'tape_measure',      'tape blade that cannot leave the case',                       'no travel'),
  ('phone_key_loose',   'smartphone',        'volume key floating 2 mm off the frame',                      'stands'),
  ('adze_wrap_floats',  'stone_adze',        'middle sinew wrap let out 15 %, standing off blade and haft', 'floats'),
  ('adze_wrap_sunk',    'stone_adze',        'middle sinew wrap drawn in 20 %, through blade and haft',     'sunk'),
  ('pump_bar_offcentre','pump_drill',        'crossbar bored 6 mm off centre, its bore wall on the spindle', 'catches on crossbar'),
  ('pump_cord_long',    'pump_drill',        'cord 10 cm longer: the stroke runs the bar into the flywheel',  'hits the flywheel'),
  ('pump_fly_loose',    'pump_drill',        'flywheel slipped loose on the spindle (not fixed to it)',       'does not turn with'),
]
BASES = sorted({c[1] for c in CASES})

def plant(src, work, names):
  import bpy
  from mathutils import Vector, Matrix
  def tw(o):
    v = o.get('tw'); return json.loads(v) if isinstance(v, str) else None
  for name in names:
    case = next(c for c in CASES if c[0] == name) if name in [c[0] for c in CASES] else None
    base = case[1] if case else name[len('roundtrip_'):]
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(src, base + '_bl.glb'))
    objs = list(bpy.context.scene.objects)
    root = next(o for o in objs if tw(o) and not tw(o).get('content') and tw(o).get('kind') in ('household', 'device', 'tool'))
    meta = tw(root)
    def O(n): return bpy.data.objects[n]
    def lods(stem): return [o for o in objs if o.type == 'MESH' and o.name.startswith(stem + '_LOD')]
    def set_tw(o, **kw): d = tw(o) or {}; d.update(kw); o['tw'] = json.dumps(d)
    def set_use(un, **kw):
      for u in meta['uses']:
        if u['name'] == un: u.update(kw)
      if un in bpy.data.objects: set_tw(O(un), **kw)
    def use(un): return next(u for u in meta['uses'] if u['name'] == un)
    def warp(stem, f, keep=lambda w: True):
      # move every vertex of every LOD of a part through f, in world space
      for o in lods(stem):
        M = o.matrix_world; Mi = M.inverted()
        for v in o.data.vertices:
          w = M @ v.co
          if keep(w): v.co = Mi @ f(w)
        o.data.update()
    def scale_about_x(c_y, c_z, s): return lambda w: Vector((w.x, c_y + (w.y - c_y) * s, c_z + (w.z - c_z) * s))
    def rot(pivot, deg, axis=(0, 0, 1)):
      R = Matrix.Rotation(math.radians(deg), 3, Vector(axis)); p = Vector(pivot); return lambda w: p + R @ (w - p), R
    def move_node(n, d):
      o = O(n); o.matrix_world = Matrix.Translation(Vector(d)) @ o.matrix_world
    def add_box(n, lo, hi):
      bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)]); b = bpy.context.object
      b.scale = [hi[i] - lo[i] for i in range(3)]; bpy.ops.object.transform_apply(scale=True); b.name = n + '_LOD0'; b.data.name = n
      mw = b.matrix_world.copy(); b.parent = root; b.matrix_world = mw; b.data.materials.append(next(iter(bpy.data.materials)))
    if name == 'grip_thick' or name == 'grip_thick_meta':
      warp('claw_hammer_handle', scale_about_x(0, 0.0, 2.2), keep=lambda w: w.x < 0.25)   # underside stays on the ground
      if name.endswith('meta'): set_use('use_hold', grip_max_mm=120)
    elif name == 'grip_thin':
      warp('screwdriver_handle', scale_about_x(0, 0.0095, 0.25), keep=lambda w: w.x < 0.12)
    elif name == 'lever_out_of_reach':
      move_node('fire_extinguisher_lever', (0.11, 0, -0.25)); move_node('use_squeeze', (0.11, 0, -0.25))
    elif name in ('hatchet_bit_to_hand', 'knife_edge_to_hand'):
      if name.startswith('hatchet'): parts, un, piv = ['iron_hatchet_head', 'iron_hatchet_bit'], 'use_chop', (0.352, 0, 0.0125)
      else: parts, un, piv = ['bronze_knife_blade'], 'use_cut', (0.11, 0, 0.009)
      f, R = rot(piv, -90)
      for p in parts: warp(p, f)
      u = use(un); set_use(un, edge=[list(f(Vector(e))) for e in u['edge']], cut_dir=list(R @ Vector(u['cut_dir'])))
      O(un).location = f(O(un).matrix_world.translation)
      if name.startswith('hatchet'): O('use_split').location = O(un).location
    elif name == 'knife_blunt':
      warp('bronze_knife_blade', lambda w: Vector((w.x, w.y, 0.009 + math.copysign(max(abs(w.z - 0.009), 0.002), w.z - 0.009 or 1))))
    elif name == 'hammer_face_turned':
      f = rot((0.31, 0, 0.0135), 45)[0]
      for p in ('claw_hammer_head', 'claw_hammer_face', 'claw_hammer_claw1', 'claw_hammer_claw-1'): warp(p, f)
      for n in ('use_strike', 'use_pull'): O(n).location = f(O(n).matrix_world.translation)
    elif name == 'phone_port_blocked':
      add_box('smartphone_lug', (-0.008, -0.083, 0.001), (0.008, -0.0735, 0.008))
    elif name == 'laptop_port_blocked':
      add_box('laptop_portfoot', (-0.166, 0.022, 0.002), (-0.1555, 0.038, 0.016))
    elif name == 'torch_bung':
      add_box('flashlight_bung', (0.1345, -0.0045, 0.0365), (0.1455, 0.0045, 0.043))
    elif name == 'torch_flap_glued':
      set_tw(O('flashlight_flap'), joint='fixed')
    elif name == 'camera_zoom_fused':
      set_tw(O('camera_zoom'), joint='fixed')
    elif name == 'camera_shutter_sunk':
      move_node('camera_shutter', (0, 0, -0.0015))
    elif name == 'bow_overdrawn':
      set_use('use_draw', draw_m=0.8)
    elif name == 'tape_lock_jammed':
      move_node('tape_measure_lock', (0, 0, -0.002))
    elif name == 'phone_port_sunk':
      warp('smartphone_port', lambda w: w + Vector((0, 0.006, 0))); move_node('use_charge', (0, 0.006, 0))
    elif name == 'camera_wrong_cable':
      for c in meta.get('contents', []):
        if c.get('port') == 'usb_c': c['port'] = 'usb_a'
    elif name == 'compass_lid_low':
      move_node('pocket_compass_lid', (0, -0.003, -0.003))
    elif name == 'laptop_lid_sliver':
      set_tw(O('laptop_lid'), open_deg=-10)
    elif name == 'pliers_jam':
      set_tw(O('pliers_upper'), range_deg=[0, 25])
    elif name == 'pliers_frozen':
      set_tw(O('pliers_upper'), range_deg=[0, 0])
    elif name == 'radio_knob_sunk':
      move_node('valve_radio_knob_tune', (0, 0.002, 0))
    elif name == 'phone_stop_in_dial':
      ax = Vector(tw(O('desk_telephone_dial'))['axis']).normalized(); warp('desk_telephone_fingerstop', lambda w: w - ax * 0.004)
    elif name == 'tape_mouth_blocked':
      add_box('tape_measure_bumper', (0.079, -0.016, 0.0), (0.087, 0.016, 0.014))
      add_box('tape_measure_bumper_rail', (0.030, 0.012, 0.0), (0.087, 0.016, 0.014))
    elif name == 'tape_no_travel':
      set_tw(O('tape_measure_blade'), range_m=[0, 0])
    elif name == 'phone_key_loose':
      move_node('smartphone_key_vol_up', (-0.002, 0, 0))
    elif name in ('adze_wrap_floats', 'adze_wrap_sunk'):
      w0 = [o for o in lods('stone_adze_wrap2') if o.name.startswith('stone_adze_wrap2_LOD0')] or lods('stone_adze_wrap2')
      c_ = sum((w0[0].matrix_world @ v.co for v in w0[0].data.vertices), Vector()) / len(w0[0].data.vertices); k_ = 1.15 if name.endswith('floats') else 0.80
      warp('stone_adze_wrap2', lambda w: c_ + (w - c_) * k_)
    elif name == 'pump_bar_offcentre':
      ax_ = Vector(use('use_spin')['axis']).normalized(); move_node('pump_drill_bar', ax_.orthogonal().normalized() * 0.006)
    elif name == 'pump_cord_long':
      set_use('use_spin', cord_len_m=use('use_spin')['cord_len_m'] + 0.10)
    elif name == 'pump_fly_loose':
      for o in lods('pump_drill_flywheel'): mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
    elif case: raise SystemExit('no planter for ' + name)
    root['tw'] = json.dumps(meta); bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=os.path.join(work, name + '.glb'), export_format='GLB', export_extras=True)
    print('PLANTED', name)

def run(src, work, gate, only):
  BL = os.environ.get('BL', 'blender')
  def blender(script, *args):
    cmd = [BL, script, '--', *args] if not BL.endswith('blender') else [BL, '-b', '-P', script, '--', *args]
    return subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, SCAN_OFFLINE='1'))
  os.makedirs(work, exist_ok=True)
  cases = [c for c in CASES if not only or c[0] in only]
  todo = [c[0] for c in cases] + ['roundtrip_' + b for b in sorted({c[1] for c in cases})]
  p = blender(os.path.abspath(__file__), 'plant', src, work, *todo)
  # pip bpy (CPU) segfaults at exit after a good run: judge by what was planted
  if p.returncode and p.stdout.count('PLANTED ') < len(todo): print(p.stdout[-2000:], p.stderr[-2000:]); raise SystemExit('planting failed')
  bad = 0; got = {}
  for n in todo:
    out = os.path.join(work, n + '_use.json'); blender(gate, os.path.join(work, n + '.glb'), out)
    rep = json.load(open(out)) if os.path.exists(out) else {'verdict': 'ERROR', 'checks': {}}
    fails = {k: v for k, v in rep['checks'].items() if not v.get('pass', True)}
    got[n] = (rep['verdict'], [v.get('why', '') for v in fails.values()], fails)
  for n in todo:
    v, whys, fails = got[n]; case = next((c for c in cases if c[0] == n), None)
    if case is None:
      ok = v == 'PASS'; line = '%-4s %-22s untouched copy of %s -> %s' % ('ok' if ok else 'BAD', n, n[10:], v)
    else:
      hit = [w for w in whys if case[3] in w]; ok = v == 'FIX' and bool(hit)
      line = '%-4s %-22s %s -> %s: %s' % ('ok' if ok else 'MISS', n, case[2], v, (hit or whys or ['(no reason given)'])[0][:150])
      other = [k for k, f in fails.items() if case[3] not in f.get('why', '')]
      if other: line += '  [also failed: %s]' % ', '.join(other)[:150]
    bad += not ok; print(line)
  print('USE_FAULTS %s %d/%d (%d planted faults, %d untouched copies)' % ('PASS' if not bad else 'FAIL', len(todo) - bad, len(todo), len(cases), len(todo) - len(cases)))
  return bad

if __name__ == '__main__':
  if '--' in sys.argv and sys.argv[sys.argv.index('--') + 1] == 'plant':
    a = sys.argv[sys.argv.index('--') + 2:]; plant(a[0], a[1], a[2:])
  else:
    a = sys.argv[1:]; gate = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'use_check.py')
    if '--gate' in a: i = a.index('--gate'); gate = os.path.abspath(a[i + 1]); del a[i:i + 2]
    sys.exit(1 if run(os.path.abspath(a[0]), os.path.abspath(a[1]), gate, a[2:]) else 0)
