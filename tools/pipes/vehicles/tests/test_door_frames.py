"""Planted-fault tests for door_frames.py: each rule must catch the fault it is written for, and a clean panel must pass.
Small boxes stand in for a body, a door, a lamp, a wheel; door_frames.py runs on them exactly as it runs in craft.py.

  python -m unittest discover -s tools/pipes/vehicles/tests -p 'test_*.py'      (with bpy 4.5, as Wavecairn's Blender)
"""
import json, math, os, tempfile, unittest

import bpy  # noqa: I001 (bpy first: it puts bmesh on the path)
import bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
DOOR_FRAMES = os.path.join(os.path.dirname(HERE), 'door_frames.py')


def box(name, lo, hi):
  bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)])
  o = bpy.context.object; o.name = name; o.scale = [b - a for a, b in zip(lo, hi)]
  bpy.ops.object.transform_apply(scale=True); return o


class Scene:
  """a 2 m x 1 m x 1 m body standing 0.3 m off the ground, with a 1 m door on its +y side hinged at its front edge"""

  def __init__(self, gap=0.004):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    self.parts = [box('body', (-1, -0.5, 0.3), (1, 0.5, 1.3))]
    self.door = box('door', (-0.5, 0.5 + gap, 0.4), (0.5, 0.52 + gap, 1.1)); self.parts.append(self.door)
    # rear swings out (+y): about +z at the front edge, just outboard of the skin
    self.movers = [{'name': 'door', 'kind': 'door', 'objs': [self.door], 'pivot': (0.5, 0.525 + gap, 0.75), 'axis': (0, 0, 1), 'open_deg': -68.0, 'rest': 'shut'}]

  def add(self, o): self.parts.append(o); return o

  def run(self, steer=34.0, bump=0.05):
    out = os.path.join(tempfile.mkdtemp(), 'raw_1.glb')
    ns = {'bpy': bpy, 'bmesh': bmesh, 'os': os, 'MOVERS': self.movers, 'parts': self.parts, 'FPS': 60, 'STEER': steer, 'BUMP': bump, 'OUT': out}
    with open(DOOR_FRAMES) as f: exec(f.read(), ns)
    with open(out[:-4] + '.motion.json') as f: return json.load(f)['door_frames']


def faults(rep, scenario=None, hits=None):
  return [f for f in rep['faults'] if (scenario is None or scenario in f['scenarios']) and (hits is None or f['hits'].startswith(hits))]


class DoorFrames(unittest.TestCase):

  def test_clean_door_passes(self):
    rep = Scene().run()
    self.assertEqual(rep['verdict'], 'PASS', rep['issues'])
    self.assertAlmostEqual(rep['panels']['door']['shut_gap_m'], 0.004, places=3)
    self.assertGreater(rep['panels']['door']['samples'], 60)   # in-between samples on top of the 60 frames

  def test_shut_panel_sunk_into_a_part(self):   # a lamp poking into the shut door: the old check let it pass for good
    s = Scene(); s.add(box('lamp', (-0.45, 0.45, 0.9), (-0.35, 0.515, 1.0)))
    self.assertTrue(faults(s.run(), 'gap', 'lamp (shut)'))

  def test_no_shut_gap(self):   # the door welded to the body
    rep = Scene(gap=0.0).run()
    self.assertTrue(faults(rep, 'gap'))

  def test_hit_only_between_frames(self):   # a thin post the door's tail passes near frame 0.5 and misses at frames 0 and 1
    s = Scene(); a = math.radians(68.0 * math.sin(math.pi * 0.5 / 60)); r = 0.95
    c = (0.5 - r * math.cos(a) - 0.015 * math.sin(a), 0.529 + r * math.sin(a) - 0.015 * math.cos(a))   # mid-thickness, at r
    s.add(box('post', (c[0] - 0.004, c[1] - 0.004, 0.6), (c[0] + 0.004, c[1] + 0.004, 0.9)))
    f = faults(s.run(), 'alone', 'post')
    self.assertTrue(f)
    self.assertTrue(all(fr != int(fr) for fr in f[0]['frames']), f[0]['frames'])   # only in-between samples saw it

  def test_hit_only_with_the_wheel_at_full_lock(self):   # just past the door's full-open line; turned 34 deg, it reaches in
    s = Scene(); w = s.add(box('tyre', (0.40, 0.83, 0.5), (0.52, 1.13, 1.0)))
    s.movers.append({'name': 'wheel_front_left', 'kind': 'wheel', 'objs': [w], 'centre': (0.46, 0.98, 0.75), 'steer_axis': (0, 0, 1)})
    rep = s.run()
    self.assertFalse(faults(rep, 'alone'), rep['issues'])
    self.assertTrue(faults(rep, 'lock_right') or faults(rep, 'lock_left'), rep['issues'])

  def test_hit_only_with_the_wheel_on_full_bump(self):   # a tyre 2 cm under the door's path, riding up 5 cm
    s = Scene(); w = s.add(box('tyre', (0.0, 0.62, 0.0), (0.4, 0.9, 0.38)))
    s.movers.append({'name': 'wheel_rear_left', 'kind': 'wheel', 'objs': [w], 'centre': (0.2, 0.76, 0.19), 'steer_axis': None})
    rep = s.run()
    self.assertFalse(faults(rep, 'alone'), rep['issues'])
    self.assertTrue(faults(rep, 'bump'), rep['issues'])

  def test_two_panels_that_meet_only_when_both_swing(self):   # bonnet halves on a centre hinge, each folding 95 deg
    s = Scene()
    for sg, nm in ((1, 'half_left'), (-1, 'half_right')):
      o = s.add(box(nm, (-0.4, 0.002, 1.304) if sg > 0 else (-0.4, -0.5, 1.304), (0.4, 0.5, 1.324) if sg > 0 else (0.4, -0.002, 1.324)))
      s.movers.append({'name': nm, 'kind': 'door', 'objs': [o], 'pivot': (0, 0, 1.33), 'axis': (1, 0, 0), 'open_deg': sg * 95.0, 'rest': 'shut'})
    rep = s.run()
    self.assertFalse(faults(rep, 'alone'), rep['issues'])
    self.assertTrue(faults(rep, 'together'), rep['issues'])

  def test_panel_swinging_under_the_ground(self):   # a flap hinged low that folds down past the body's lowest point
    s = Scene(); f = s.add(box('flap', (-0.3, -0.524, 0.35), (0.3, -0.504, 0.85)))
    s.movers.append({'name': 'flap', 'kind': 'door', 'objs': [f], 'pivot': (0, -0.529, 0.35), 'axis': (1, 0, 0), 'open_deg': 150.0, 'rest': 'shut'})
    self.assertTrue(faults(s.run(), 'alone', 'ground'))

  def test_hinge_off_the_panel(self):
    s = Scene(); s.movers[0]['pivot'] = (0.8, 0.8, 0.75)
    self.assertTrue(faults(s.run(), 'hinge'))

  def test_hinge_hardware_on_the_hinge_line_is_allowed(self):   # a hinge pin through the door's front edge
    s = Scene(); s.add(box('pin', (0.49, 0.515, 0.7), (0.51, 0.535, 0.8)))
    rep = s.run()
    self.assertFalse(faults(rep, hits='pin'), rep['issues'])


class Slider(Scene):
  """the same body with a 0.5 m sliding leaf on its +y side hung from a rail above it: two hanger plates outboard of the
  rail and a roller on top of it (the only contact, on the track line), sliding 0.9 m along +x"""

  def __init__(self, slide=0.9, rest='shut', gap=0.004):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    self.parts = [box('body', (-1, -0.5, 0.3), (1, 0.5, 1.3)), box('rail', (-0.6, 0.508, 1.13), (1.1, 0.52, 1.142))]
    x0 = 0.9 if rest == 'open' else 0.0   # a stowed leaf is built open and slides back to shut
    objs = [box('leaf', (-0.5 + x0, 0.5 + gap, 0.35), (x0, 0.52 + gap, 1.1))]
    for xh in (-0.42, -0.12):
      objs.append(box('hanger', (xh + x0, 0.522 + gap, 1.09), (xh + 0.04 + x0, 0.53 + gap, 1.17)))
      objs.append(box('roller', (xh + x0, 0.508, 1.141), (xh + 0.04 + x0, 0.53 + gap, 1.16)))   # sits 1 mm into the rail top
    self.parts += objs; self.leaf = objs
    self.movers = [{'name': 'leaf', 'kind': 'door', 'objs': objs, 'pivot': (0, 0.514, 1.136), 'axis': (0, 0, 1), 'open_deg': 0.0,
                    'rest': rest, 'slide': (-slide if rest == 'open' else slide, 0, 0)}]


class SlidingDoors(unittest.TestCase):
  """sliding leaves (Highward cabin and platform screen doors): the track line stands in for the hinge line"""

  def test_clean_slider_passes(self):   # the roller rests on the rail: contact on the track line is allowed
    rep = Slider().run()
    self.assertEqual(rep['verdict'], 'PASS', rep['issues'])
    self.assertAlmostEqual(rep['panels']['leaf']['slide_m'], 0.9, places=3)
    self.assertGreater(rep['panels']['leaf']['samples'], 60)

  def test_stowed_open_slider_passes_and_gap_is_read_shut(self):   # a platform screen door built stowed open
    rep = Slider(rest='open').run()
    self.assertEqual(rep['verdict'], 'PASS', rep['issues'])
    self.assertAlmostEqual(rep['panels']['leaf']['shut_gap_m'], 0.004, places=3)

  def test_no_travel(self):   # declared sliding but moves nowhere: the old check read this as a 0 deg swing
    self.assertTrue(faults(Slider(slide=0.0).run(), 'hinge', 'slide'))

  def test_track_off_the_leaf(self):   # the track line 0.4 m above the hangers: the leaf hangs from nothing
    s = Slider(); s.movers[0]['pivot'] = (0, 0.514, 1.6)
    self.assertTrue(faults(s.run(), 'hinge', 'track line'))

  def test_welded_leaf(self):   # no shut gap to the body
    self.assertTrue(faults(Slider(gap=0.0).run(), 'gap'))

  def test_overslide_into_a_post(self):   # a column 0.55 m past the open leaf: clear at 0.9 m of travel, hit at 1.5 m
    s = Slider(); s.add(box('column', (1.45, 0.5, 0.4), (1.5, 0.56, 1.0)))
    self.assertFalse(faults(s.run(), hits='column'))
    s = Slider(slide=1.5); s.add(box('column', (1.45, 0.5, 0.4), (1.5, 0.56, 1.0)))
    self.assertTrue(faults(s.run(), 'alone', 'column'))

  def test_rail_bracket_off_the_track_line(self):   # a bracket dropping into the leaf's path 4 cm under the rail
    s = Slider(); s.add(box('bracket', (0.2, 0.505, 1.09), (0.25, 0.523, 1.14)))
    self.assertTrue(faults(s.run(), 'alone', 'bracket'))

  def test_hit_only_between_frames(self):   # a 4 mm handle fin passes an 8 mm stop between frames 0 and 1 (4.7 cm apart)
    s = Slider(); fin = box('handle', (-0.102, 0.524, 0.6), (-0.098, 0.56, 0.9)); s.parts.append(fin); s.movers[0]['objs'].append(fin)
    s.add(box('stop', (-0.084, 0.54, 0.6), (-0.076, 0.58, 0.9)))
    f = faults(s.run(), 'alone', 'stop')
    self.assertTrue(f)
    self.assertTrue(all(fr != int(fr) for fr in f[0]['frames']), f[0]['frames'])


if __name__ == '__main__':
  unittest.main()
