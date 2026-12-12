# Unit tests for vehicles/stability.py on plain boxes (no Blender): a low-weighted closed box with a tall closed house
# rights itself from any heel; the same with its weight raised capsizes; a house with an open roof floods and only the
# hull floats it; a box heavier than its envelope sinks.
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import stability as S


def box_tris(lo, hi, skip=()):
  (x0, y0, z0), (x1, y1, z1) = lo, hi
  v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
  faces = {'bottom': (0, 1, 2, 3), 'top': (4, 5, 6, 7), 'front': (0, 1, 5, 4), 'back': (3, 2, 6, 7), 'left': (0, 3, 7, 4), 'right': (1, 2, 6, 5)}
  out = []
  for nm, (a, b, c, d) in faces.items():
    if nm in skip: continue
    out += [(v[a], v[b], v[c]), (v[a], v[c], v[d])]
  return out


HULL = ((0, -1.0, 0), (6, 1.0, 1.0)); HOUSE = ((1.5, -0.8, 1.0), (4.5, 0.8, 2.6))
LO, HI = (0, -1.0, 0), (6, 1.0, 2.6)


class Stability(unittest.TestCase):
  def run_(self, tris, G, mass, rng=180):
    return S.check(tris, LO, HI, G, mass, {'range_deg': rng}, step=0.05)

  def test_self_rights(self):   # 6 x 2 x 1 hull + 3 x 1.6 x 1.6 house, 5 t with G low in the hull
    rep, iss = self.run_(box_tris(*HULL) + box_tris(*HOUSE, skip=('bottom',)), (3, 0, 0.25), 5000.0)
    self.assertEqual(iss, [], rep)

  def test_weight_high_capsizes(self):
    rep, iss = self.run_(box_tris(*HULL) + box_tris(*HOUSE, skip=('bottom',)), (3, 0, 1.6), 5000.0)
    self.assertTrue(any('capsizes' in i for i in iss), rep)

  def test_open_house_floods(self):   # roof left open: the house fills, only the hull floats it, so it can't come back up
    rep, iss = self.run_(box_tris(*HULL) + box_tris(*HOUSE, skip=('bottom', 'top')), (3, 0, 0.25), 5000.0)
    self.assertTrue(any('capsizes' in i for i in iss), rep)
    self.assertLess(rep['envelope_m3'], 13.5)

  def test_sinks(self):
    rep, iss = self.run_(box_tris(*HULL), (3, 0, 0.3), 14000.0, rng=30)
    self.assertTrue(any('sinks' in i for i in iss), rep)


if __name__ == '__main__': unittest.main()
