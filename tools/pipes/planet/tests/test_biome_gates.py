# Planted-fault tests for biome_gates.py (each climate zone's land colour vs the same zone on Earth). A synthetic
# 'Earth' is coloured by its own model climate (desert tan, forest green); a copy passes, and the ways a patch
# mosaic goes wrong fail: forest patches on the deserts, everything one colour, the whole land too bright.
# Run from tools/pipes/planet:  python3 -m unittest tests.test_biome_gates
import os, sys, unittest
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import biome_gates as BG, climate as CL

def world(seed=3, H=128, W=256):
  rng = np.random.default_rng(seed); K = np.zeros((H, W), np.uint8); lat = CL.lat_of(H); A = np.abs(lat)[:, None] * np.ones((1, W))
  land = rng.random((H, W)) < 0.35
  K[land & (A < 20)] = 1; K[land & (A >= 20) & (A < 32) & (rng.random((H, W)) < 0.6)] = 2; K[land & (A >= 20) & (A < 32) & (K == 0)] = 3
  K[land & (A >= 32) & (A < 50)] = 4; K[land & (A >= 50)] = 5
  col = {1: (0.08, 0.16, 0.06), 2: (0.60, 0.48, 0.32), 3: (0.42, 0.38, 0.26), 4: (0.16, 0.22, 0.10), 5: (0.20, 0.24, 0.16)}
  img = np.zeros((H, W, 3), np.float32) + np.array([0.03, 0.06, 0.15])
  for k, c in col.items(): img[K == k] = c
  return img * (1 + 0.05 * rng.standard_normal((H, W, 1))).astype(np.float32), K, lat

class BiomeGate(unittest.TestCase):
  def setUp(self): self.e, self.K, self.lat = world(); self.es = BG.zone_stats(self.e, self.K, self.lat)
  def j(self, img): return BG.judge(self.es, BG.zone_stats(img, self.K, self.lat))
  def test_copy_passes(self):
    v, _, _ = world(seed=3); self.assertEqual(self.j(v)['verdict'], 'PASS', self.j(v)['issues'])
  def test_forest_on_deserts(self):
    v = self.e.copy(); v[self.K == 2] = (0.08, 0.16, 0.06); r = self.j(v)
    self.assertEqual(r['verdict'], 'FIX'); self.assertTrue(any('deserts not brighter' in i for i in r['issues']))
  def test_one_colour(self):
    v = self.e.copy(); v[self.K > 0] = self.e[self.K > 0].mean(0); self.assertEqual(self.j(v)['verdict'], 'FIX')
  def test_too_bright(self):
    self.assertEqual(self.j(np.clip(self.e * 1.35, 0, 1))['verdict'], 'FIX')
  def test_tiny_zone_ignored(self):
    es = dict(self.es); es['BW'] = (0.005,) + es['BW'][1:]; self.assertEqual(BG.judge(es, self.es)['verdict'], 'PASS')

if __name__ == '__main__': unittest.main()
