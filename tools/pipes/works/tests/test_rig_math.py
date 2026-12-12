# Works rig maths, no Blender: the coupling laws rig.py drives the machines with, and the glb clip writer.
#   python3 -m unittest tools/pipes/works/tests/test_rig_math.py -v
import os, sys, math, json, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rig_math as RM

def close(a, b, tol=1e-9): return all(abs(x - y) <= tol for x, y in zip(a, b))

class Quaternions(unittest.TestCase):
  def test_quat_between_takes_a_onto_b(self):
    for a, b in (((1, 0, 0), (0, 1, 0)), ((0, 0, 1), (0.3, -0.4, 0.5)), ((1, 2, 3), (-1, -2, -3)), ((0, 1, 0), (0, 1, 0))):
      q = RM.quat_between(a, b); self.assertTrue(close(RM.quat_rot(q, RM.unit(a)), RM.unit(b), 1e-9), (a, b))
  def test_rot_about_keeps_distance_to_axis(self):
    p = (1.0, 2.0, 0.5); c = (0.2, 0.0, 0.1); ax = (0.0, 0.3, 1.0)
    for ang in (0.3, 1.7, math.pi, 5.0):
      q = RM.rot_about(p, c, ax, ang); u = RM.unit(ax)
      d0 = RM.sub(p, c); d1 = RM.sub(q, c)
      self.assertAlmostEqual(RM.dot(d0, u), RM.dot(d1, u), places=9)
      self.assertAlmostEqual(RM.norm(d0), RM.norm(d1), places=9)

class Couplings(unittest.TestCase):
  def test_gear_sense_face_wheel_and_lantern(self):
    # a face wheel turning about x drives a lantern on an upright spindle beside its rim: the point where they mesh moves
    # the same way on both, so the lantern's sense follows from where it stands
    s1 = RM.gear_sense((1, 0, 0), (0, 0, 0), (0, 0, 1), (-0.2, 0, -1.0), (-0.05, 0, -1.0))
    s2 = RM.gear_sense((1, 0, 0), (0, 0, 0), (0, 0, 1), (-0.2, 0, 1.0), (-0.05, 0, 1.0))
    self.assertEqual(s1, -s2)   # lantern under the wheel turns the other way from one above it
  def test_gear_sense_spur_pair_turns_opposite(self):
    self.assertEqual(RM.gear_sense((0, 0, 1), (0, 0, 0), (0, 0, 1), (3, 0, 0), (1, 0, 0)), -1)
  def test_gear_sense_rejects_a_point_on_the_axis(self):
    with self.assertRaises(ValueError): RM.gear_sense((0, 0, 1), (0, 0, 0), (0, 0, 1), (3, 0, 0), (0, 0, 0))
  def test_rope_sense(self):
    # drum about +z at the origin, rope leaves its rim at +x toward +y: turning +z pays out
    self.assertEqual(RM.rope_sense((0, 0, 1), (0, 0, 0), (0.1, 0, 0), (0.1, 5, 0)), 1)
    self.assertEqual(RM.rope_sense((0, 0, 1), (0, 0, 0), (0.1, 0, 0), (0.1, -5, 0)), -1)
  def test_slider_crank_is_the_exact_law(self):
    r, L = 0.18, 1.2; c = (0, 0, 0); pin0 = (r, 0, 0); x0 = (r + L, 0, 0); u = (1, 0, 0)
    for phi in [k * math.pi / 12 for k in range(25)]:
      s = RM.slider_crank((0, 0, 1), c, pin0, x0, u, phi)
      pin = RM.rot_about(pin0, c, (0, 0, 1), phi); xh = RM.add(x0, RM.mul(u, s))
      self.assertAlmostEqual(RM.norm(RM.sub(xh, pin)), L, places=9)   # the rod keeps its length
      exact = r * math.cos(phi) + math.sqrt(L * L - (r * math.sin(phi)) ** 2) - (r + L)
      self.assertAlmostEqual(s, exact, places=9)
    self.assertAlmostEqual(RM.slider_crank((0, 0, 1), c, pin0, x0, u, math.pi), -2 * r, places=9)   # stroke = 2 r
  def test_slider_crank_rod_too_short(self):
    with self.assertRaises(ValueError): RM.slider_crank((0, 0, 1), (0, 0, 0), (0.5, 0, 0), (0.5, 0.3, 0), (0, 1, 0), math.pi / 2)
  def test_lever_lift_and_miss(self):
    # handle pinned at the origin turning about z; the eye 0.3 m out along x lifts a rod on y by 0.3 sin(theta)
    for th in (-0.4, 0.0, 0.2, 0.38):
      s, miss = RM.lever((0, 0, 1), (0, 0, 0), (0.3, 0, 0), (0, 1, 0), th)
      self.assertAlmostEqual(s, 0.3 * math.sin(th), places=9); self.assertAlmostEqual(miss, 0.3 * (1 - math.cos(th)), places=9)
  def test_loop_turns(self):
    self.assertEqual(RM.loop_turns([4.0]), 1); self.assertEqual(RM.loop_turns([40 / 9]), 9); self.assertEqual(RM.loop_turns([1.5, 2.5]), 2)
    self.assertIsNone(RM.loop_turns([math.pi]))
  def test_track(self):
    k = [[0, 0], [1, 10], [3, 10], [4, 0]]
    self.assertEqual(RM.track(k, -1), 0); self.assertEqual(RM.track(k, 0.5), 5); self.assertEqual(RM.track(k, 2), 10)
    self.assertEqual(RM.track(k, 9), 0); self.assertEqual(RM.track(k, 0.5, ease=True), 5)
    self.assertLess(RM.track(k, 0.25, ease=True), 2.5)   # eased: slow out of rest

class Glb(unittest.TestCase):
  def test_clip_roundtrip(self):
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'arm'}], 'buffers': [{'byteLength': 0}]}
    binc = bytearray(b'\x01\x02\x03')   # an odd-length BIN: the writer pads it
    times = [0.0, 0.5, 1.0]; q = [RM.quat_axis((0, 0, 1), a) for a in (0.0, 0.4, 0.8)]
    rows = [(x, y, z, w) for (w, x, y, z) in q]
    ai = RM.add_animation(j, binc, 'swing', times, [(0, 'rotation', rows), (0, 'translation', [(0, 0, 0), (0, 1, 0), (0, 2, 0)]),
                                                   (0, 'weights', [(0.0, 0.0), (1.0, 0.0), (0.0, 1.0)])])
    p = os.path.join(tempfile.mkdtemp(), 't.glb'); RM.glb_write(p, j, binc); j2, b2 = RM.glb_read(p)
    self.assertEqual(j2['animations'][0]['name'], 'swing'); self.assertEqual(len(b2) % 4, 0); self.assertEqual(b2[:3], b'\x01\x02\x03')
    s = RM.sample_animation(j2, b2, ai, 0.25)
    self.assertTrue(close(s[(0, 'translation')], (0, 0.5, 0), 1e-6)); self.assertTrue(close(s[(0, 'weights')], (0.5, 0.0), 1e-6))
    x, y, z, w = s[(0, 'rotation')]; self.assertAlmostEqual(RM.angle_of((w, x, y, z)), 0.2, places=3)
    acc = j2['accessors'][j2['animations'][0]['samplers'][0]['input']]
    self.assertEqual((acc['min'], acc['max']), ([0.0], [1.0]))   # glTF requires min/max on the time accessor
  def test_rocker_keeps_the_coupler_length(self):
    # a walking beam rocked by a crank (four-bar crank-rocker, pins offset along the axis): the coupler never changes
    # length, the beam is level at rest, and its swing is about asin(crank / tail arm) each way
    ax = (0, 1, 0); c = (-6.4, 0, 1.4); r = 0.204; pin0 = (-6.2, -0.25, 1.4); piv = (-3.6, 0, 3.3); at0 = (-6.2, -0.25, 3.3)
    L = RM.norm(RM.sub(at0, pin0)); sw = []
    for k in range(73):
      ph = 2 * math.pi * k / 72; ps = RM.rocker(ax, c, pin0, piv, at0, ph); sw.append(ps)
      B = RM.rot_about(at0, piv, ax, ps); P = RM.rot_about(pin0, c, ax, ph); self.assertAlmostEqual(RM.norm(RM.sub(B, P)), L, places=9)
    self.assertAlmostEqual(sw[0], 0.0, places=9); self.assertAlmostEqual(sw[-1], 0.0, places=6)
    amp = (max(sw) - min(sw)) / 2; self.assertAlmostEqual(amp, math.asin(r / 2.6), delta=0.01)
    with self.assertRaises(ValueError): RM.rocker(ax, c, (-6.4 + 3.0, -0.25, 1.4), piv, at0, math.pi)   # a crank longer than the linkage can follow
  def test_axes(self):
    self.assertEqual(RM.from_gl(RM.to_gl((1, 2, 3))), (1, 2, 3)); self.assertEqual(RM.to_gl((0, 0, 1)), (0, 1, 0))

if __name__ == '__main__': unittest.main()
