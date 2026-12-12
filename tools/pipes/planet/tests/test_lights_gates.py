# Planted-fault tests for settle.py + lights_gates.py: the clean planet passes; each gate FAILS the way generated
# night sides go wrong (even dust of lights, every town the same size, a glowing blanket, people on mountain tops,
# empty coasts, cities on the ice). Run from tools/pipes/planet:  python3 -m unittest tests.test_lights_gates
import os, sys, subprocess, tempfile, shutil, unittest
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, HERE)
import lights_gates as LG, settle
TMP = tempfile.mkdtemp(); C0 = N0 = S0 = L0 = None

def setUpModule():
  global C0, N0, S0, L0
  hp, cp, rp = (os.path.join(TMP, n) for n in ('h.npy', 'c.npz', 'r.npz'))
  for cmd in (['veyra_height.py', hp, '1024', '1209'], ['climate.py', hp, cp, '1024'], ['rivers.py', cp, rp]):
    subprocess.run([sys.executable, os.path.join(HERE, cmd[0])] + cmd[1:], check=True, capture_output=True)
  C0, N0 = dict(np.load(cp)), dict(np.load(rp)); S0 = settle.settle(C0, N0, 20000)
  L0, _ = settle.lights(S0, *C0['height'].shape)
def tearDownModule(): shutil.rmtree(TMP, ignore_errors=True)
def gate(S, L, k): return LG.run(C0, N0, S, L)['gates'][k]['verdict']
def spread(S, w):
  S = dict(S); land = C0['height'] > 0; w = np.where(land, w, 0.0); S['pop'] = (w / w.sum() * S0['pop'].sum()).astype(np.float32); return S

class Clean(unittest.TestCase):
  def test_all_pass(self):
    r = LG.run(C0, N0, S0, L0); self.assertEqual(r['verdict'], 'PASS', {k: v['value'] for k, v in r['gates'].items() if v['verdict'] != 'PASS'})

class Faults(unittest.TestCase):
  def test_even_same_size_towns(self):
    # towns of one size scattered evenly over the land (no cities, no regions): no rank-size law
    S = dict(S0); h = C0['height']; H, W = h.shape; rng = np.random.default_rng(2); n = 3000
    ii, jj = np.nonzero(h > 0); k = rng.choice(ii.size, n, replace=False)
    S['city_lat'] = 90 - (ii[k] + 0.5) * 180.0 / H; S['city_lon'] = (jj[k] + 0.5) * 360.0 / W - 180
    S['city_pop'] = np.full(n, 1e5); S['city_t'] = np.zeros(n, np.float32); L, _ = settle.lights(S, H, W)
    self.assertEqual(gate(S, L, 'zipf'), 'FAIL')
  def test_glowing_blanket(self):
    from PIL import Image
    land = np.asarray(Image.fromarray((C0['height'] > 0).astype(np.uint8) * 255).resize(L0.shape[::-1])) > 127
    self.assertEqual(gate(S0, np.where(land, 0.5, 0.0).astype(np.float32), 'dark'), 'FAIL')
  def test_even_dust(self):
    S = spread(S0, N0['cell_km2'].astype(np.float64))   # people per km2 the same everywhere
    self.assertEqual(gate(S, L0, 'rivers'), 'FAIL'); self.assertEqual(gate(S, L0, 'sparse'), 'FAIL')
  def test_mountain_people(self):
    S = spread(S0, np.maximum(C0['height'], 0).astype(np.float64) ** 2 * N0['cell_km2'])
    self.assertEqual(gate(S, L0, 'lowland'), 'FAIL')
  def test_empty_coasts(self):
    S = dict(S0); p = S0['pop'].copy(); p[S0['d_sea'] <= 100] = 0; S['pop'] = p
    self.assertEqual(gate(S, L0, 'coast'), 'FAIL')
  def test_ice_cities(self):
    S = dict(S0); p = S0['pop'].copy(); p[N0['icecap']] += 1e5; S['pop'] = p
    if N0['icecap'].any(): self.assertEqual(gate(S, L0, 'sparse'), 'FAIL')

class Model(unittest.TestCase):
  def test_irrigated_desert_valley(self):
    # a big river through a desert carries people (Nile): density near it far above the desert around
    K, d_riv, _ = settle.capacity(C0, N0); dry = (C0['koppen'] == 2) & (C0['height'] > 0)
    near, far = dry & (d_riv < 20), dry & (d_riv > 100)
    if near.sum() > 5 and far.sum() > 5: self.assertGreater(K[near].mean(), 3 * K[far].mean())

if __name__ == '__main__': unittest.main()
